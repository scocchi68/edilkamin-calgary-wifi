#!/usr/bin/env python3
"""WARMUP dinamico caldaia Edilkamin Calgary (scheda LX64, protocollo Omnicard).

La scheda ripete sempre la sequenza di accensione + WARMUP (WARMUP TIME, default
10 min a P5/Pellet PW): non esiste una "partenza a caldo". Quando l'acqua e' gia'
calda il warmup lungo e' inutile e costa ~0,5 kg di pellet per accensione.

Questo script, PRIMA di accendere (modalita' "pre"):
  - legge la temperatura mandata Tm (0x021E) dalla scheda (fallback sensore HA)
  - se Tm >= soglia (default 55 C) scrive WARMUP TIME (0x0154) = valore caldo
    (default 4 min), altrimenti lo lascia/riporta a 10 min
  - verifica sempre la rilettura; in caso di errore lascia 10 (fail-safe)
Dopo lo spegnimento (modalita' "reset") riporta WARMUP TIME = 10 min.
Tutto e' annullabile con input_boolean.caldaia_warmup_dinamico = off.

Uso: python3 caldaia_warmup.py pre|reset|status
"""
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ESP = os.environ.get("CALDAIA_ESP_URL", "http://192.168.1.146")
HA = os.environ.get("HA_URL", "http://127.0.0.1:8123")
LOG = os.path.join(HERE, "caldaia_warmup.log")

ADDR_WARMUP = 0x0154
ADDR_TM = 0x021E
ADDR_FLAG = 0x000E

FREDDO_MIN = 10          # valore di default WARMUP TIME (scheda)
CALDO_MIN_DEFAULT = 4    # warmup ridotto quando l'acqua e' calda
SOGLIA_DEFAULT = 55.0    # Tm (C) oltre la quale si usa il warmup ridotto
VALORE_MIN = 1
VALORE_MAX = 10          # mai oltre il default di fabbrica per il warmup "caldo"


def load_token():
    tok = os.environ.get("HA_TOKEN", "").strip()
    if tok:
        return tok
    for p in (os.environ.get("HA_TOKEN_FILE", ""), "/config/.caldaia_token",
              os.path.join(HERE, ".ha_token")):
        if p and os.path.exists(p):
            return open(p, encoding="utf-8").read().strip()
    raise SystemExit("Token HA mancante")


TOKEN = load_token()


def ha_get_text(path):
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


def ha_state(entity, default=None):
    try:
        return json.loads(ha_get_text("/api/states/" + entity)).get("state", default)
    except Exception:
        return default


def ha_num(entity, default):
    try:
        v = float(ha_state(entity, default))
        return v
    except (TypeError, ValueError):
        return float(default)


def ha_bool(entity, default=True):
    s = ha_state(entity, None)
    if s is None:
        return default
    return str(s).lower() == "on"


def esp_get(path, timeout=8, tries=4):
    last = None
    for _ in range(tries):
        try:
            with urllib.request.urlopen(ESP + path, timeout=timeout) as r:
                return r.read().decode("latin1")
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(0.5)
    raise last


def esp_log():
    raw = esp_get("/api/log")
    raw = re.sub(r"\\x([0-9a-fA-F]{2})", r"\\u00\1", raw)
    return json.loads(raw)


def read_block(addr, length, wait=0.45, attempts=4):
    want = "%04X" % addr
    for _ in range(attempts):
        try:
            esp_get("/api/clear")
            frame = "@E%04XRB%02X!!\r" % (addr, length)
            esp_get("/api/sendhex?h=" + frame.encode("ascii").hex().upper())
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
                txt = bytes.fromhex(e.get("hex", "")).decode("latin1")
            except Exception:  # noqa: BLE001
                continue
            if len(txt) != 13 + 2 * length or txt[:2] != "@E" or txt[6:8] != "WB":
                continue
            if txt[2:6].upper() != want or txt[-1] != "\r":
                continue
            if int(txt[8:10], 16) != length or txt[10 + 2 * length:12 + 2 * length] != "00":
                continue
            return bytes.fromhex(txt[10:10 + 2 * length])
        time.sleep(0.25)
    return None


def read_u8(addr):
    b = read_block(addr, 1)
    return b[0] if b else None


def read_u16(addr):
    b = read_block(addr, 2)
    return (b[0] | (b[1] << 8)) if b else None


def write_one(addr, value, retries=3):
    """Scrive 1 byte, attende ACK 00 e verifica la rilettura."""
    data = bytes([value & 0xFF])
    frame = ("@E%04XWB01%s!!\r" % (addr, data.hex().upper())).encode("ascii")
    for _ in range(retries):
        try:
            esp_get("/api/clear")
            esp_get("/api/sendhex?h=" + frame.hex().upper())
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
            continue
        time.sleep(0.8)
        ack = False
        try:
            for e in esp_log():
                if e.get("dir") != "rx":
                    continue
                try:
                    txt = bytes.fromhex(e.get("hex", "")).decode("latin1")
                except Exception:  # noqa: BLE001
                    continue
                if txt.startswith("@E%04X" % addr) and len(txt) >= 9 and txt[6] == "\x06":
                    ack = (txt[7:9] == "00")
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.4)
        back = read_u8(addr)
        if back == value:
            return True, ack, back
        time.sleep(0.3)
    return False, False, read_u8(addr)


def log_rec(rec):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:  # noqa: BLE001
        pass


def publish(state, attrs):
    try:
        a = {"friendly_name": "Caldaia warmup dinamico", "icon": "mdi:fire-alert"}
        a.update(attrs)
        ha_post("/api/states/sensor.caldaia_warmup", {"state": state, "attributes": a})
    except Exception:  # noqa: BLE001
        pass


def tm_dalla_scheda():
    v = read_u16(ADDR_TM)
    if v is not None:
        tm = v / 10.0
        if 5.0 <= tm <= 95.0:
            return tm, "scheda"
    hs = ha_state("sensor.calgary_tm_num", None)
    try:
        tm = float(hs)
        if 5.0 <= tm <= 95.0:
            return tm, "ha"
    except (TypeError, ValueError):
        pass
    return None, "n/d"


def config():
    abilitato = ha_bool("input_boolean.caldaia_warmup_dinamico", True)
    caldo = int(round(ha_num("input_number.caldaia_warmup_caldo", CALDO_MIN_DEFAULT)))
    caldo = max(VALORE_MIN, min(VALORE_MAX, caldo))
    soglia = ha_num("input_number.caldaia_warmup_soglia", SOGLIA_DEFAULT)
    return abilitato, caldo, soglia


def stato_corrente():
    tm, src = tm_dalla_scheda()
    cur = read_u8(ADDR_WARMUP)
    return tm, src, cur


def main():
    mode = sys.argv[1].strip().lower() if len(sys.argv) > 1 else "status"
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    abilitato, caldo, soglia = config()
    base_attr = {"caldo_min": caldo, "freddo_min": FREDDO_MIN, "soglia": soglia,
                 "dinamico": abilitato, "ultima_azione": mode, "ts": ts}

    if mode == "status":
        tm, src, cur = stato_corrente()
        print(json.dumps({"tm": tm, "tm_fonte": src, "warmup_time": cur,
                          "dinamico": abilitato, "caldo_min": caldo, "soglia": soglia},
                         ensure_ascii=False))
        return 0

    if mode == "reset":
        cur = read_u8(ADDR_WARMUP)
        if cur is None:
            rec = {"ts": ts, "azione": "reset", "esito": "errore", "motivo": "lettura fallita"}
            log_rec(rec)
        elif cur == FREDDO_MIN:
            rec = {"ts": ts, "azione": "reset", "esito": "ok", "valore": cur, "scritto": False}
            log_rec(rec)
        else:
            ok, ack, back = write_one(ADDR_WARMUP, FREDDO_MIN)
            rec = {"ts": ts, "azione": "reset", "esito": "ok" if ok else "errore",
                   "da": cur, "valore": FREDDO_MIN, "rilettura": back, "ack": ack,
                   "scritto": True}
            log_rec(rec)
        tm, src, cur2 = stato_corrente()
        attr = dict(base_attr)
        attr.update({"tm": tm, "tm_fonte": src, "valore": cur2,
                     "esito": rec.get("esito")})
        publish("standby %s'" % cur2, attr)
        print(json.dumps(rec, ensure_ascii=False))
        return 0

    if mode != "pre":
        print("Uso: caldaia_warmup.py pre|reset|status")
        return 2

    # ---- pre (prima dell'accensione) ----
    flag = read_u8(ADDR_FLAG)
    if flag is not None and flag != 0:
        rec = {"ts": ts, "azione": "pre", "esito": "skip", "motivo": "caldaia gia' accesa",
               "flag": flag}
        log_rec(rec)
        print(json.dumps(rec, ensure_ascii=False))
        return 0

    tm, src = tm_dalla_scheda()
    if not abilitato:
        target = FREDDO_MIN
        modo = "disattivato"
    elif tm is not None and tm >= soglia:
        target = caldo
        modo = "caldo"
    else:
        target = FREDDO_MIN
        modo = "freddo"

    cur = read_u8(ADDR_WARMUP)
    rec = {"ts": ts, "azione": "pre", "modo": modo, "tm": tm, "tm_fonte": src,
           "soglia": soglia, "caldo_min": caldo, "prima": cur, "target": target}
    if cur is None:
        rec.update({"esito": "errore", "motivo": "lettura WARMUP TIME fallita"})
        log_rec(rec)
        publish("errore lettura", dict(base_attr, tm=tm, tm_fonte=src, esito="errore"))
        print(json.dumps(rec, ensure_ascii=False))
        return 0
    if cur == target:
        rec.update({"esito": "ok", "scritto": False, "valore": cur})
        log_rec(rec)
        publish("%s %s'" % (modo, cur), dict(base_attr, tm=tm, tm_fonte=src, valore=cur,
                                              modo=modo, esito="ok"))
        print(json.dumps(rec, ensure_ascii=False))
        return 0

    ok, ack, back = write_one(ADDR_WARMUP, target)
    rec.update({"esito": "ok" if ok else "errore", "scritto": True, "ack": ack,
                "rilettura": back, "valore": back if back is not None else target})
    log_rec(rec)
    if ok:
        publish("%s %s'" % (modo, target), dict(base_attr, tm=tm, tm_fonte=src, valore=target,
                                                modo=modo, esito="ok"))
    else:
        publish("errore scrittura", dict(base_attr, tm=tm, tm_fonte=src,
                                         valore=back, modo=modo, esito="errore"))
    print(json.dumps(rec, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        try:
            log_rec({"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "azione": "err",
                     "errore": repr(exc)})
        except Exception:
            pass
        print("ERR", exc)
        sys.exit(0)
