#!/usr/bin/env python3
"""Poll caldaia Calgary via ESP32 (rs485_probe) e aggiorna sensori HA solo se cambiano.

Config: HA_URL / CALDAIA_ESP_URL (env), token in HA_TOKEN, HA_TOKEN_FILE o /config/.caldaia_token.

Pensato per shell_command di HA (ogni minuto). Attivo solo se
input_boolean.log_caldaia e' 'on'. Stato precedente in .caldaia_state.json.
Risposta seriale validata (indirizzo, lunghezza, stato 00) con retry: scarta frame sporchi.
"""
import json
import os
import re
import struct
import subprocess
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ESP = os.environ.get("CALDAIA_ESP_URL", "http://192.168.1.146")
HA = os.environ.get("HA_URL", "http://127.0.0.1:8123")


def _load_token():
    tok = os.environ.get("HA_TOKEN", "").strip()
    if tok:
        return tok
    for _p in (os.environ.get("HA_TOKEN_FILE", ""), "/config/.caldaia_token", os.path.join(HERE, ".ha_token")):
        if _p and os.path.exists(_p):
            return open(_p, encoding="utf-8").read().strip()
    raise SystemExit("Token HA mancante: imposta HA_TOKEN oppure crea /config/.caldaia_token")


TOKEN = _load_token()
STATE = os.path.join(HERE, ".caldaia_state.json")
LOG = os.path.join(HERE, "caldaia_log.csv")
FLAG = "input_boolean.log_caldaia"


def ha_get(path):
    req = urllib.request.Request(HA + path, headers={"Authorization": "Bearer " + TOKEN})
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.read().decode("utf-8", "replace")


def ha_post(path, data):
    body = json.dumps(data).encode()
    req = urllib.request.Request(
        HA + path, data=body, method="POST",
        headers={"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.read().decode("utf-8", "replace")


def esp_get(path, timeout=6, tries=3):
    last = None
    for k in range(tries):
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


def read_block(kind, addr, length, wait=0.4, attempts=3):
    """Legge un blocco validando la risposta esatta: @<kind><addr4>WB<len2><hex><stato2>\\r."""
    want_addr = "%04X" % addr
    for attempt in range(attempts):
        s = "@%s%04XRB%02X!!\r" % (kind, addr, length)
        hx = s.encode("ascii").hex().upper()
        try:
            esp_get("/api/clear")
            esp_get("/api/sendhex?h=" + hx)
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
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
                b = bytes.fromhex(e.get("hex", ""))
                txt = b.decode("latin1")
            except Exception:  # noqa: BLE001
                continue
            if len(txt) != 13 + 2 * length:
                continue
            if txt[0] != "@" or txt[1] != kind or txt[6] != "W" or txt[7] != "B":
                continue
            if txt[2:6].upper() != want_addr or txt[-1] != "\r":
                continue
            try:
                n = int(txt[8:10], 16)
            except ValueError:
                continue
            if n != length:
                continue
            if txt[10 + 2 * n:12 + 2 * n] != "00":
                continue
            try:
                return bytes.fromhex(txt[10:10 + 2 * n])
            except ValueError:
                continue
        time.sleep(0.25)
    return None


def put(vals, key, value, lo, hi):
    """Accetta solo valori plausibili (scarta letture sporche)."""
    try:
        f = float(value)
    except (TypeError, ValueError):
        return
    if lo <= f <= hi:
        vals[key] = value


def main():
    try:
        st = json.loads(ha_get("/api/states/" + FLAG))["state"]
    except Exception:  # noqa: BLE001
        return
    if st != "on":
        return

    vals = {}
    y = read_block("Y", 0, 7)
    if y and len(y) >= 6 and 20 <= y[0] <= 40 and 1 <= y[1] <= 31 and 1 <= y[2] <= 12:
        vals["ora"] = "%02d/%02d/%04d %02d:%02d:%02d" % (
            y[1], y[2], 2000 + y[0], y[3], y[4], y[5])

    h = read_block("E", 0, 0x20)
    if h and len(h) >= 0x18:
        # 0x000E puo' valere 1 o 2 quando la caldaia e' accesa: normalizza a 0/1
        raw_flag = h[0x0E]
        put(vals, "flag_on", "1" if raw_flag else "0", 0, 1)
        vals["flag_raw"] = str(raw_flag)
        put(vals, "flag_16", str(h[0x16]), 0, 255)
        # 0x0016 = modalita' di lavoro: 0 = Modula Potenze (set acqua), 1 = ClimaComfort
        if "flag_16" in vals:
            try:
                vals["modo"] = "ClimaComfort" if int(vals["flag_16"]) == 1 else "Modula Potenze"
            except ValueError:
                pass
        # 0x001D = setpoint acqua x10 (decimi di C) - valore autorevole, uguale in ogni modalita'
        wset = h[0x1D] | (h[0x1E] << 8)
        if 250 <= wset <= 850:
            vals["set"] = "%g" % (wset / 10.0)

    # temperature
    h2 = read_block("E", 0x160, 0x20)
    if h2 and len(h2) >= 0x10:
        put(vals, "cand_16e", str(h2[0x0E]), 0, 110)      # 0x016E ritorno (°C)

    b1 = read_block("E", 0x1B0, 0x20)
    if b1 and len(b1) >= 0x20:
        put(vals, "tfumi", str(b1[0x14]), 0, 450)          # 0x01C4 = Tc termocoppia fumi (°C)
        put(vals, "cand_1bd", str(b1[0x0D]), 0, 450)       # 0x01BD (valore interno, da capire)
        put(vals, "aria", str(b1[0x0A]), 0, 60)            # 0x01BA = portata aria (g/s)
        put(vals, "potenza", str(b1[0x09]), 1, 5)          # 0x01B9 = potenza attuale P1..P5

    tm = read_block("E", 0x210, 0x10)
    if tm and len(tm) >= 0x10:
        w = tm[0x0E] | (tm[0x0F] << 8)                    # 0x021E..0x021F: 657 = 65.7 °C
        if 200 < w < 1100:
            vals["tm_num"] = "%.1f" % (w / 10.0)
        w2 = tm[0x02] | (tm[0x03] << 8)                   # 0x0212: PASCAL misurato (Pa)
        if 20 < w2 < 600:
            vals["pascal"] = str(w2)

    c = read_block("E", 0xE0, 0x20)
    if c and len(c) >= 0x18:
        put(vals, "start_ac", str(struct.unpack_from("<H", c, 0xEA - 0xE0)[0]), 0, 2000)
        put(vals, "pell_kg", str(struct.unpack_from("<H", c, 0xE6 - 0xE0)[0]), 1500, 2500)
        put(vals, "time_go_p1", str(struct.unpack_from("<H", c, 0xEE - 0xE0)[0]), 0, 600)
        put(vals, "time_go_p2", str(struct.unpack_from("<H", c, 0xF0 - 0xE0)[0]), 0, 600)
        put(vals, "time_go_p3", str(struct.unpack_from("<H", c, 0xF2 - 0xE0)[0]), 0, 600)
        put(vals, "time_go_p4", str(struct.unpack_from("<H", c, 0xF4 - 0xE0)[0]), 0, 600)
        put(vals, "time_go_p5", str(struct.unpack_from("<H", c, 0xF6 - 0xE0)[0]), 0, 600)

    # riserva pellet (kg): 0x0137 (RAM), affidabile (il testo del display resta in vecchie pagine)
    kb = read_block("E", 0x132, 0x32)
    if kb and len(kb) > 5:
        put(vals, "kg", str(kb[5]), 0, 110)

    # testo del display (RAM): blocchi da 0x32 (max accettato dalla scheda)
    t = b""
    for off in (0x280, 0x2B2, 0x2E4):
        blk = read_block("E", off, 0x32)
        if blk:
            t += blk
    if t:
        asc = " ".join("".join(chr(x) if 32 <= x < 127 else " " for x in t).split())
        m = re.search(r"TERMOST\.?\s*STATO\s+(ON|OFF)", asc)
        if m:
            vals["termostato"] = m.group(1)
        m = re.search(r"P(\d)\s+Tm\s*(\d+)", asc)
        if m:
            put(vals, "tm", m.group(2), 20, 99)
        m = re.search(r"Kg\s*\d+\s*h\s*(\d+)", asc)
        if m:
            put(vals, "autonomia", m.group(1), 0, 999)
        m = re.search(r"Air\s+(\d+|--)", asc)
        if m:
            vals["air"] = m.group(1)
        m = re.search(r"Tb\s+(--[\d.]+|--\.?-)", asc)
        if m:
            vals["tb"] = m.group(1)

    try:
        prev = json.load(open(STATE))
    except Exception:  # noqa: BLE001
        prev = {}

    # consumo pellet stimato = kg riserva / ore autonomia (stima della scheda)
    try:
        kgv = float(vals.get("kg", prev.get("kg")))
        hv = float(vals.get("autonomia", prev.get("autonomia")))
        if hv > 0 and 0 < kgv <= 110:
            c = kgv / hv
            if 0.3 <= c <= 10:
                vals["consumo"] = "%.2f" % c
    except (TypeError, ValueError):
        pass

    # caldaia senza richiesta ON (flag 0x0E = 0): spenta/standby -> azzera i valori che in RAM
    # restano congelati dall'ultimo ciclo di spegnimento (aria/pascal/potenza) e la stima
    try:
        on_flag = int(float(vals.get("flag_on", prev.get("flag_on"))))
    except (TypeError, ValueError):
        on_flag = None
    if on_flag == 0:
        vals["aria"] = "0"
        vals["pascal"] = "0"
        vals["potenza"] = "0"
        vals["consumo"] = "0.00"

    # in accensione/WARMUP (P5) il display mostra un countdown al posto delle ore di autonomia:
    # la stima kg/h non e' disponibile -> "n/d" (anche se nel buffer RAM resta una pagina "h" vecchia)
    try:
        pot = int(float(vals.get("potenza", prev.get("potenza", -1))))
    except (TypeError, ValueError):
        pot = -1
    if on_flag == 1 and pot == 5:
        vals["autonomia"] = "n/d"
        vals["consumo"] = "n/d"

    # consumo REALE = delta contatore Pell. Kg CAT (0x00E6) sulle ore di funzionamento
    hist_path = os.path.join(HERE, ".caldaia_pell_hist.json")
    now = time.time()
    try:
        kg_now = int(float(vals.get("pell_kg", prev.get("pell_kg"))))
        on_now = int(float(vals.get("flag_on", prev.get("flag_on"))))
    except (TypeError, ValueError):
        kg_now = on_now = None
    if kg_now is not None and on_now is not None:
        try:
            hist = json.load(open(hist_path))
        except Exception:  # noqa: BLE001
            hist = []
        if not hist or now - hist[-1][0] >= 30:
            hist.append([now, kg_now, on_now])
        hist = [h for h in hist if now - h[0] <= 4 * 3600] or hist[-1:]
        try:
            json.dump(hist, open(hist_path, "w"))
        except Exception:  # noqa: BLE001
            pass
        if on_now == 0:
            vals["consumo_reale"] = "0.00"
        else:
            win = [h for h in hist if now - h[0] <= 3 * 3600]
            dkg = 0.0
            dton = 0.0
            for a, b in zip(win, win[1:]):
                dk = b[1] - a[1]
                if dk < 0:
                    dkg = 0.0
                    dton = 0.0
                    continue
                if a[2] == 1:
                    dkg += dk
                    dton += b[0] - a[0]
            if dton >= 1200 and dkg >= 1:
                rate = dkg / dton * 3600.0
                if 0.2 <= rate <= 8:
                    vals["consumo_reale"] = "%.2f" % rate

    # se un parametro non e' stato letto in questo giro, mantieni il precedente
    merged = dict(prev)
    merged.update(vals)

    # key: (friendly_name, icon, unita', device_class)
    meta = {
        "tm_num": ("Mandata Tm", "mdi:thermometer-water", "\u00b0C", "temperature"),
        "tm": ("Mandata Tm (display)", "mdi:thermometer-water", "\u00b0C", "temperature"),
        "tfumi": ("T fumi Tc", "mdi:smoke", "\u00b0C", "temperature"),
        "cand_1bd": ("Fumi 0x1BD", "mdi:smoke", "\u00b0C", "temperature"),
        "cand_16e": ("Ritorno", "mdi:thermometer-chevron-down", "\u00b0C", "temperature"),
        "set": ("Set mandata", "mdi:thermostat", "\u00b0C", "temperature"),
        "aria": ("Portata aria", "mdi:weather-windy", "g/s", None),
        "pascal": ("Pascal", "mdi:gauge", "Pa", None),
        "autonomia": ("Autonomia pellet", "mdi:clock-outline", "h", None),
        "consumo": ("Consumo pellet (stima)", "mdi:fire", "kg/h", None),
        "consumo_reale": ("Consumo pellet reale", "mdi:fire", "kg/h", None),
        "kg": ("Riserva pellet (scheda)", "mdi:weight", "kg", None),
        "pell_kg": ("Pellet Kg CAT", "mdi:counter", "kg", None),
        "potenza": ("Potenza", "mdi:fire", None, None),
        "start_ac": ("Start AC n.", "mdi:counter", None, None),
        "time_go_p1": ("Time Go P1", "mdi:timer-outline", None, None),
        "time_go_p2": ("Time Go P2", "mdi:timer-outline", None, None),
        "time_go_p3": ("Time Go P3", "mdi:timer-outline", None, None),
        "time_go_p4": ("Time Go P4", "mdi:timer-outline", None, None),
        "time_go_p5": ("Time Go P5", "mdi:timer-outline", None, None),
        "flag_on": ("Flag ON", "mdi:flag", None, None),
        "flag_raw": ("Flag 0x0E grezzo", "mdi:flag", None, None),
        "flag_16": ("Flag 0x16 (modo: 1=ClimaComfort)", "mdi:flag", None, None),
        "modo": ("Modalit\u00e0 caldaia", "mdi:fire-circle", None, None),
        "ora": ("Orologio scheda", "mdi:clock-outline", None, None),
        "tb": ("T boiler (Tb)", "mdi:thermometer", "\u00b0C", None),
        "termostato": ("Termostato esterno", "mdi:switch", None, None),
        "air": ("Air (display)", "mdi:weather-windy", "g/s", None),
    }
    changed = {k: v for k, v in vals.items() if prev.get(k) != v}
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    # Ripubblica SEMPRE tutti i valori: gli entity creati via API /api/states
    # spariscono se HA si riavvia; il log CSV resta solo sulle variazioni.
    for k, v in vals.items():
        fname, icon, unit, dclass = meta.get(k, ("Caldaia " + k, "mdi:fire", None, None))
        attrs = {
            "friendly_name": fname,
            "icon": icon,
            "last_changed_log": ts,
        }
        if unit:
            attrs["unit_of_measurement"] = unit
        if dclass:
            attrs["device_class"] = dclass
        try:
            ha_post("/api/states/sensor.calgary_" + k, {
                "state": v,
                "attributes": attrs,
            })
        except Exception:  # noqa: BLE001
            pass
    if changed:
        try:
            with open(LOG, "a") as f:
                for k, v in changed.items():
                    f.write("%s,%s,%s\n" % (ts, k, v))
        except Exception:  # noqa: BLE001
            pass
    json.dump(merged, open(STATE, "w"))

    # se l'entita dei parametri (creata via API da caldaia_regen_params.py) manca
    # dopo un riavvio di HA, rigenerala automaticamente
    try:
        ha_get("/api/states/sensor.caldaia_parametri")
    except Exception:  # noqa: BLE001
        try:
            subprocess.run(["python3", os.path.join(HERE, "caldaia_regen_params.py")], timeout=150, check=False)
        except Exception:  # noqa: BLE001
            pass


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001
        import traceback
        with open(os.path.join(HERE, "caldaia_poll.err"), "a") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + traceback.format_exc() + "\n")
