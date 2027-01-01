#!/usr/bin/env python3
"""Rilegge i parametri EEPROM dalla caldaia (via ESP32) e aggiorna la tabella
"Parametri caldaia" nella dashboard HA (vista parametri) via WebSocket.
Chiamato dopo ogni scrittura riuscita (caldaia_write_param.py) e a richiesta.
"""
import json
import os
import re
import struct
import sys
import time
import urllib.request
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from ha_ws import HAWebSocket  # noqa: E402

ESP = os.environ.get("CALDAIA_ESP_URL", "http://192.168.1.146")
HA = os.environ.get("HA_URL", "http://127.0.0.1:8123")
DASH = os.environ.get("CALDAIA_DASHBOARD", "caldaia-dashboard")
WWW = os.environ.get("HA_WWW", "/config/www")
LOG = os.path.join(HERE, "caldaia_regen.err")


def _load_token():
    tok = os.environ.get("HA_TOKEN", "").strip()
    if tok:
        return tok
    for _p in (os.environ.get("HA_TOKEN_FILE", ""), "/config/.caldaia_token", os.path.join(HERE, ".ha_token")):
        if _p and os.path.exists(_p):
            return open(_p, encoding="utf-8").read().strip()
    raise SystemExit("Token HA mancante: imposta HA_TOKEN oppure crea /config/.caldaia_token")


HA_TOKEN = _load_token()


def esp_get(path, timeout=8, tries=4):
    last = None
    for _ in range(tries):
        try:
            with urllib.request.urlopen(ESP + path, timeout=timeout) as r:
                return r.read().decode("latin1")
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(0.4)
    raise last


def esp_log():
    raw = esp_get("/api/log")
    raw = re.sub(r"\\x([0-9a-fA-F]{2})", r"\\u00\1", raw)
    return json.loads(raw)


def read_block(addr, length, wait=0.45, attempts=6):
    want = "%04X" % addr
    for _ in range(attempts):
        try:
            esp_get("/api/clear")
            esp_get("/api/sendhex?h=" + ("@E%04XRB%02X!!\r" % (addr, length)).encode("ascii").hex().upper())
        except Exception:  # noqa: BLE001
            time.sleep(0.4)
            continue
        time.sleep(wait)
        try:
            events = esp_log()
        except Exception:  # noqa: BLE001
            events = []
        for e in events:
            if e.get("dir") != "rx":
                continue
            try:
                txt = bytes.fromhex(e.get("hex", "")).decode("latin1")
            except Exception:  # noqa: BLE001
                continue
            if len(txt) != 13 + 2 * length or txt[0] != "@" or txt[1] != "E":
                continue
            if txt[2:6].upper() != want or txt[6] != "W" or txt[7] != "B" or txt[-1] != "\r":
                continue
            if int(txt[8:10], 16) != length or txt[10 + 2 * length:12 + 2 * length] != "00":
                continue
            return bytes.fromhex(txt[10:10 + 2 * length])
        time.sleep(0.2)
    return None


def read_mem():
    buf = bytearray(0x180)
    todo = list(range(0, 0x180, 0x32))
    missing = []
    for rnd in range(8):
        missing = []
        for off in todo:
            ln = min(0x32, 0x180 - off)
            d = read_block(off, ln)
            if d is None:
                missing.append(off)
            else:
                buf[off:off + ln] = d
        if not missing:
            break
        todo = missing
        time.sleep(1.2)
    if missing:
        raise IOError("blocchi mancanti: %s" % [hex(x) for x in missing])
    return bytes(buf)


COLORS = ['#e53935', '#fb8c00', '#8e24aa', '#1e88e5', '#43a047']

def build_md(b):
    def hexs(off, ln):
        return b[off:off + ln].hex().upper()

    def rd(off, ln):
        return "@E%04XRB%02X!!" % (off, ln)

    def cwrap(color, text):
        return '<font color="%s">%s</font>' % (color, text)

    def chunks(off, ln, kind):
        if kind == 'u8':
            return [hexs(off + i, 1) for i in range(ln)], [b[off + i] for i in range(ln)]
        return ([hexs(off + 2 * i, 2) for i in range(ln // 2)],
                [struct.unpack_from('<H', b, off + 2 * i)[0] for i in range(ln // 2)])

    def dec_md(off, ln, kind):
        _, vals = chunks(off, ln, kind)
        if len(vals) == 1:
            return cwrap(COLORS[0], str(vals[0]))
        return " \u00b7 ".join(cwrap(COLORS[i], str(v)) for i, v in enumerate(vals))

    def wr_md(off, ln, kind):
        ch, vals = chunks(off, ln, kind)
        if len(ch) == 1:
            return "`@E%04XWB%02X`%s`!!`" % (off, ln, cwrap(COLORS[0], ch[0]))
        inner = "".join(cwrap(COLORS[i], c) for i, c in enumerate(ch))
        return "`@E%04XWB%02X`%s`!!`" % (off, ln, inner)

    R1 = [
        ("Air P1\u2026P5 (g/s)", 0x30, 5, 'u8', "portata ventola fumi obiettivo per potenza"),
        ("Air 1Low\u20265Low", 0xC6, 5, 'u8', "ventola al limite basso dell'autoregolazione"),
        ("Air 1High\u20265High", 0xCB, 5, 'u8', "ventola al limite alto dell'autoregolazione"),
        ("F.smoke OFF", 0x37, 1, 'u8', "ventola in spegnimento"),
        ("PASCAL P1\u2026P5 (Pa)", 0xD0, 10, 'u16', "depressione obiettivo in camera per potenza"),
        ("PASCAL clock / caldo", 0xDB, 2, 'u8', "riferimenti bassi"),
        ("AC min / max (Pa)", 0xDD, 4, 'u16', "finestra pressione in accensione (allarme flusso aria fuori)"),
        ("Temp Test 1\u20265 (\u00b0C)", 0xBB, 10, 'u16', "soglie temperatura della regolazione automatica"),
        ("Time Reg.", 0xC5, 1, 'u8', "intervallo di regolazione (s)"),
        ("Pellet P1\u2026P5 (%)", 0x95, 10, 'u16', "pellet nominale per potenza (\u00d710: 180=18.0%)"),
        ("Pellet AC / AR / PW (%)", 0x9F, 6, 'u16', "accensione / autoregolazione / pre-warm (\u00d710)"),
        ("Pellet P1L\u2026P5L (%)", 0xA5, 10, 'u16', "pellet minimo autoregolazione (\u00d710)"),
        ("Pellet P1H\u2026P5H (%)", 0xAF, 10, 'u16', "pellet massimo autoregolazione (\u00d710)"),
        ("Coclea MAX (%)", 0xB9, 2, 'u16', "limite massimo coclea (\u00d710: 850 = 85%)"),
        ("Wash Timer 1\u20265 (s)", 0x104, 10, 'u16', "intervallo wash per potenza (s: 1200/1200/900/900/600 = 20/20/15/15/10 min)"),
        ("Wash Time 1\u20265 (s)", 0x10E, 5, 'u8', "durata wash per potenza (s)"),
        ("Plus 1\u20265 timer (s)", 0x113, 10, 'u16', "intervallo Plus (s: 1800 = 30 min)"),
        ("Plus 1\u20265 time (s)", 0x11D, 10, 'u16', "durata impulso Plus (s)"),
        ("Delta P2\u2026P5", 0x139, 8, 'u16', "isteresi di cambio potenza (\u00d710 \u00b0C)"),
    ]
    R2 = [
        ("Delta S. / T.Start / T.Stop", 0x23, 6, 'u16', "soglie di bilanciamento, avvio, arresto (\u00b0C)"),
        ("T.max E.", 0xE2, 2, 'u16', "limite massimo"),
        ("WARMUP TIME", 0x154, 1, 'u8', "durata riscaldamento iniziale (min)"),
        ("TIME UP / DN POWER", 0x155, 2, 'u8', "tempi di salita/discesa potenza (s)"),
        ("TIMEOUT ECO", 0x14A, 1, 'u8', "timeout funzione ECO (s)"),
        ("Time Fan OFF", 0x14B, 2, 'u16', "post-ventilazione allo spegnimento (s)"),
        ("START PUMP / STOP PUMP", 0x141, 4, 'u16', "consenso circolatore (\u00d710 \u00b0C)"),
        ("LOAD 2\u00b0C T.MAX / TIME", 0x150, 4, 'u16', "caricamento coclea 2 (\u00d710 \u00b0C / s)"),
        ("COCLEA 2 WORK", 0x157, 1, 'u8', "lavoro coclea 2 (%)"),
        ("Corrente Min / Max", 0x160, 4, 'u16', "protezione motoriduttore coclea"),
        ("Brake Time", 0x165, 1, 'u8', "freno coclea (Calgary)"),
        ('Door open / T.MAX H2O (90)', 0x12F, 1, 'u8', '90: Door open 90 % oppure T.MAX H2O 90 °C (da verificare)'),
        ('Load Pel (s)', 0x133, 1, 'u8', 'carico pellet in accensione (45 s)'),
        ('AC Final Wash (s)', 0x135, 1, 'u8', 'lavaggio finale accensione (60 s)'),
        ('Clock CLR / Time Go C1', 0x138, 1, 'u8', '15 (da verificare: Clock CLR Time 15 h / Time Go C1)'),
        ('CO CLIMA DELTA (°C)', 0x145, 1, 'u8', 'delta clima (2 °C)'),
        ('Param 0x0146', 0x146, 1, 'u8', '100 (da identificare: cambia 100↔90)'),
        ('Param 0x0148', 0x148, 1, 'u8', '0 (da identificare: cambia 0→10→20)'),
        ('STOP ECO.T.', 0x14D, 1, 'u8', 'flag: 0 = OFF, 1 = ON (STOP ECO.T. era OFF)'),
        ('BUZZER', 0x14E, 1, 'u8', 'flag: 1 = ON, 0 = OFF'),
        ('Flag 0x014F', 0x14F, 1, 'u8', 'flag ON (Comfort clima / RGS.RIVA? da verificare)'),

        ("Riserva pellet", 0x137, 1, 'u8', "contabile scheda (kg)"),
        ("Serv.UTE", 0xE4, 2, 'u16', "servizio utente (kg)"),
        ("0x016A", 0x16A, 1, 'u8', "termostato esterno disattivato \u2192 serve per l'ON seriale (1=abilitato)"),
    ]
    out = []
    out.append("## Parametri caldaia (EEPROM, aggiornato %s)" % time.strftime("%d/%m/%Y %H:%M"))
    out.append("")
    out.append("Tutti i frame finiscono con **CR (0x0D)** (sottointeso). Lettura: `@E<addr>RB<len>!!\\r`; "
               "scrittura: `@E<addr>WB<len>`**`<dati hex>`**`!!\\r` (u16 little-endian). "
               "I valori in decimale e i byte hex del dato nella scrittura sono colorati. "
               "Nei gruppi di pi\u00f9 valori ogni numero è colorato e lo stesso colore vale per hex e decimale: "
               "<font color=\"#e53935\">1\u00b0 rosso</font> \u00b7 <font color=\"#fb8c00\">2\u00b0 arancio</font> \u00b7 "
               "<font color=\"#8e24aa\">3\u00b0 viola</font> \u00b7 <font color=\"#1e88e5\">4\u00b0 blu</font> \u00b7 "
               "<font color=\"#43a047\">5\u00b0 verde</font> (es. Air P1 <font color=\"#e53935\">25</font> = byte <font color=\"#e53935\">19</font>). "
               "Per l'ESP32: `/api/sendhex?h=<hex del frame>`.")
    out.append("")

    def table(title, rows):
        out.append("### " + title)
        out.append("")
        out.append("| Parametro | Lettura ASCII | Valore letto (decimale) | Scrittura ASCII | Valore scritto (decimale) | A cosa serve |")
        out.append("|---|---|---|---|---|---|")
        for name, off, ln, kind, desc in rows:
            dv = dec_md(off, ln, kind)
            out.append("| %s `0x%04X` | `%s` | %s | %s | %s | %s |" % (
                name, off, rd(off, ln), dv, wr_md(off, ln, kind), dv, desc))
        out.append("")

    table("Combustione \u00b7 aria \u00b7 potenza", R1)
    table("Accensione \u00b7 spegnimento \u00b7 protezioni", R2)
    out.append("### Contatori live (sola lettura)")
    out.append("")
    out.append("| Voce | Offset | Lettura ASCII |")
    out.append("|---|---|---|")
    out.append("| Pell. Kg CAT (kg consumati totali) | `0x00E6` u16 | `@E00E6RB02!!` |")
    out.append("| Start AC N\u00b0 | `0x00EA` u16 | `@E00EARB02!!` |")
    out.append("| Time Go runtime P1\u2026P5 | `0x00EE\u20260x00F6` u16 | `@E00EERB02!!` (P1), `@E00F2RB02!!` (P3) ecc. |")
    out.append("| temp C2 (0,1 \u00b0C) | `0x0168` u16 | `@E0168RB02!!` |")
    out.append("")
    out.append("_Decifrati il 31/12: Pellet 0x0095\u20130x00BA, Wash Timer 0x0104\u20130x010C, "
               "Wash Time 0x010E\u20130x0112, Plus timer 0x0113\u20130x011C, temp C2 0x0168. "
               "Restano runtime 0x0170\u20130x019A. Dettagli in docs/mappa-eeprom.md._")
    return "\n".join(out)


def update_dashboard(md):
    _u = urlparse(HA)
    ws = HAWebSocket(host=_u.hostname or "127.0.0.1", port=_u.port or 8123, token=HA_TOKEN)
    try:
        cfg = ws.cmd("lovelace/config", url_path=DASH)
        pv = next(v for v in cfg["views"] if v.get("path") == "parametri")
        done = False
        for sec in pv.get("sections", []):
            for c in sec.get("cards", []):
                if c.get("type") == "markdown" and str(c.get("content", "")).startswith("## Parametri caldaia"):
                    c["content"] = md
                    done = True
        if done:
            ws.cmd("lovelace/config/save", url_path=DASH, config=cfg)
    finally:
        ws.close()


ROWS = [(0x30, 5, 'u8'), (0xC6, 5, 'u8'), (0xCB, 5, 'u8'), (0x37, 1, 'u8'), (0xD0, 10, 'u16'),
        (0xDB, 2, 'u8'), (0xDD, 4, 'u16'), (0xBB, 10, 'u16'), (0xC5, 1, 'u8'), (0x104, 10, 'u16'),
        (0x11D, 10, 'u16'), (0x139, 8, 'u16'), (0x23, 6, 'u16'), (0xE2, 2, 'u16'), (0x154, 1, 'u8'),
        (0x155, 2, 'u8'), (0x14A, 1, 'u8'), (0x14B, 2, 'u16'), (0x141, 4, 'u16'), (0x150, 4, 'u16'),
        (0x157, 1, 'u8'), (0x160, 4, 'u16'), (0x165, 1, 'u8'), (0x137, 1, 'u8'), (0xE4, 2, 'u16'),
        (0x16A, 1, 'u8'),
        (0x95, 10, 'u16'), (0x9F, 6, 'u16'), (0xA5, 10, 'u16'), (0xAF, 10, 'u16'), (0xB9, 2, 'u16'),
        (0x10E, 5, 'u8'), (0x113, 10, 'u16'), (0x168, 2, 'u16'),
        (0x12F, 1, 'u8'), (0x133, 1, 'u8'), (0x135, 1, 'u8'), (0x138, 1, 'u8'), (0x145, 1, 'u8'), (0x146, 1, 'u8'), (0x148, 1, 'u8'), (0x14D, 1, 'u8'), (0x14E, 1, 'u8'), (0x14F, 1, 'u8')]


def build_vals(b):
    vals = {}
    for off, ln, kind in ROWS:
        if kind == 'u8':
            for i in range(ln):
                vals["%04X" % (off + i)] = b[off + i]
        else:
            for i in range(ln // 2):
                vals["%04X" % (off + 2 * i)] = struct.unpack_from('<H', b, off + 2 * i)[0]
    return vals


def post_state(b):
    body = json.dumps({"state": time.strftime("%d/%m/%Y %H:%M:%S"),
                       "attributes": {"friendly_name": "Caldaia parametri", "icon": "mdi:tune",
                                      "vals": build_vals(b)}}).encode()
    req = urllib.request.Request(HA + "/api/states/sensor.caldaia_parametri", data=body,
                                 method="POST",
                                 headers={"Authorization": "Bearer " + HA_TOKEN, "Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=15).read()


def save_snapshot(b):
    import csv
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    rows = [("timestamp", "offset", "tipo", "valore", "hex")]
    for off, ln, kind in ROWS:
        if kind == 'u8':
            vals = [b[off + i] for i in range(ln)]
            hexs = [b[off + i:off + i + 1].hex().upper() for i in range(ln)]
            step = 1
        else:
            vals = [struct.unpack_from('<H', b, off + 2 * i)[0] for i in range(ln // 2)]
            hexs = [b[off + 2 * i:off + 2 * i + 2].hex().upper() for i in range(ln // 2)]
            step = 2
        for i, (v, h) in enumerate(zip(vals, hexs)):
            rows.append((ts, "0x%04X" % (off + i * step), kind, str(v), h))
    try:
        for dst in (os.path.join(HERE, "caldaia_params.csv"), os.path.join(WWW, "caldaia_parametri.csv")):
            with open(dst, "w", newline="") as f:
                csv.writer(f, delimiter=";").writerows(rows)
        with open(os.path.join(HERE, "caldaia_params.json"), "w") as f:
            json.dump({"ts": ts, "vals": build_vals(b)}, f, indent=1)
    except Exception:  # noqa: BLE001
        pass


def main():
    b = read_mem()
    md = build_md(b)
    try:
        update_dashboard(md)
    except Exception:  # noqa: BLE001
        pass
    post_state(b)
    save_snapshot(b)
    print("ok: parametri aggiornati", time.strftime("%H:%M:%S"))


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001
        import traceback
        with open(LOG, "a") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + traceback.format_exc() + "\n")
        sys.exit(1)
