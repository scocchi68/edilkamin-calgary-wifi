#!/usr/bin/env python3
"""Scrive UN parametro EEPROM della caldaia Calgary via ESP32, in decimale,
SOLO se il flag di sicurezza input_boolean.caldaia_modifica_abilitata e' ON.

Uso: python3 caldaia_write_param.py "Air P1 (0x0030, u8)" 26
"""
import json
import os
import re
import subprocess
import sys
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
FLAG = "input_boolean.caldaia_modifica_abilitata"
LOG = os.path.join(HERE, "caldaia_writes.log")

# limiti di sicurezza per singolo parametro (min, max)
LIM = {
    0x30: (0, 60), 0x31: (0, 60), 0x32: (0, 60), 0x33: (0, 60), 0x34: (0, 60),
    0xC6: (0, 60), 0xC7: (0, 60), 0xC8: (0, 60), 0xC9: (0, 60), 0xCA: (0, 60),
    0xCB: (0, 60), 0xCC: (0, 60), 0xCD: (0, 60), 0xCE: (0, 60), 0xCF: (0, 60),
    0x37: (0, 120),
    0xD0: (0, 400), 0xD2: (0, 400), 0xD4: (0, 400), 0xD6: (0, 400), 0xD8: (0, 400),
    0xDB: (0, 200), 0xDC: (0, 200), 0xDD: (0, 600), 0xDF: (0, 600),
    0xBB: (0, 400), 0xBD: (0, 400), 0xBF: (0, 400), 0xC1: (0, 400), 0xC3: (0, 400),
    0xC5: (1, 255),
    0x104: (0, 7200), 0x106: (0, 7200), 0x108: (0, 7200), 0x10A: (0, 7200), 0x10C: (0, 7200),
    0x11D: (0, 600), 0x11F: (0, 600), 0x121: (0, 600), 0x123: (0, 600), 0x125: (0, 600),
    0x139: (0, 100), 0x13B: (0, 100), 0x13D: (0, 100), 0x13F: (0, 100),
    0x23: (0, 200), 0x25: (0, 400), 0x27: (0, 600),
    0xE2: (0, 5000), 0x154: (1, 60), 0x155: (1, 300), 0x156: (1, 300),
    0x14A: (0, 300), 0x14B: (0, 3600),
    0x141: (0, 1000), 0x143: (0, 1000),
    0x150: (0, 1000), 0x152: (0, 600),
    0x157: (0, 100), 0x160: (0, 1000), 0x162: (0, 1000),
    0x165: (0, 100), 0x137: (0, 200), 0xE4: (0, 5000), 0x16A: (0, 1),
    0x95: (0, 1000), 0x97: (0, 1000), 0x99: (0, 1000), 0x9B: (0, 1000), 0x9D: (0, 1000),
    0x9F: (0, 1000), 0xA1: (0, 1000), 0xA3: (0, 1000),
    0xA5: (0, 1000), 0xA7: (0, 1000), 0xA9: (0, 1000), 0xAB: (0, 1000), 0xAD: (0, 1000),
    0xAF: (0, 1000), 0xB1: (0, 1000), 0xB3: (0, 1000), 0xB5: (0, 1000), 0xB7: (0, 1000), 0xB9: (0, 1000),
    0x10E: (0, 300), 0x10F: (0, 300), 0x110: (0, 300), 0x111: (0, 300), 0x112: (0, 300),
    0x113: (0, 7200), 0x115: (0, 7200), 0x117: (0, 7200), 0x119: (0, 7200), 0x11B: (0, 7200),
    0x12F: (0, 100), 0x133: (0, 200), 0x135: (0, 300), 0x138: (0, 100), 0x145: (0, 10),
    0x146: (0, 100), 0x148: (0, 100), 0x14D: (0, 1), 0x14E: (0, 1), 0x14F: (0, 1),
}


def ha_get(path):
    req = urllib.request.Request(HA + path, headers={"Authorization": "Bearer " + TOKEN})
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.read().decode("utf-8", "replace")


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


def log(rec):
    with open(LOG, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def read_block(kind, addr, length, wait=0.45, attempts=4):
    want = "%04X" % addr
    for _ in range(attempts):
        try:
            esp_get("/api/clear")
            esp_get("/api/sendhex?h=" + ("@%s%04XRB%02X!!\r" % (kind, addr, length)).encode("ascii").hex().upper())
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
            if len(txt) != 13 + 2 * length or txt[0] != "@" or txt[1] != kind:
                continue
            if txt[2:6].upper() != want or txt[6] != "W" or txt[7] != "B" or txt[-1] != "\r":
                continue
            if int(txt[8:10], 16) != length or txt[10 + 2 * length:12 + 2 * length] != "00":
                continue
            return bytes.fromhex(txt[10:10 + 2 * length])
        time.sleep(0.25)
    return None


def write_and_ack(addr, data, wait=0.6, attempts=3):
    """Scrive data all'indirizzo e aspetta ACK 00 dalla scheda (@E<addr>\x06<stato>\r)."""
    req = ("@E%04XWB%02X%s!!\r" % (addr, len(data), data.hex().upper())).encode("ascii")
    for _ in range(attempts):
        try:
            esp_get("/api/clear")
            esp_get("/api/sendhex?h=" + req.hex().upper())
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
            if txt.startswith("@E%04X" % addr) and len(txt) >= 9 and txt[6] == "\x06":
                return txt[7:9] == "00"
        time.sleep(0.3)
    return False


def main():
    parametro = sys.argv[1] if len(sys.argv) > 1 else ""
    valore_s = sys.argv[2] if len(sys.argv) > 2 else ""
    ts = time.strftime("%Y-%m-%d %H:%M:%S")

    # 1) flag di sicurezza
    try:
        flag = json.loads(ha_get("/api/states/" + FLAG))["state"]
    except Exception as ex:  # noqa: BLE001
        print("ERR flag:", ex)
        log({"ts": ts, "esito": "errore", "motivo": "flag non leggibile: %s" % ex, "parametro": parametro, "valore": valore_s})
        return 1
    if flag != "on":
        print("BLOCCATO: flag di modifica parametri OFF")
        log({"ts": ts, "esito": "rifiutato", "motivo": "flag OFF", "parametro": parametro, "valore": valore_s})
        return 2

    # 2) parametro
    m = re.search(r"\(0x([0-9A-Fa-f]{4}),\s*(u8|u16)\)", parametro)
    if not m:
        print("ERR parametro non riconosciuto:", parametro)
        log({"ts": ts, "esito": "errore", "motivo": "parametro non valido", "parametro": parametro})
        return 3
    addr = int(m.group(1), 16)
    size = 1 if m.group(2) == "u8" else 2

    # 3) valore decimale + range
    try:
        value = int(str(valore_s).strip())
    except ValueError:
        print("ERR valore non decimale:", valore_s)
        log({"ts": ts, "esito": "errore", "motivo": "valore non numerico", "parametro": parametro, "valore": valore_s})
        return 4
    max_generic = 255 if size == 1 else 65535
    lo, hi = LIM.get(addr, (0, max_generic))
    if value < lo or value > hi or value < 0 or value > max_generic:
        print("RIFIUTATO: valore %d fuori intervallo sicuro [%d..%d] per %s" % (value, lo, hi, parametro))
        log({"ts": ts, "esito": "rifiutato", "motivo": "fuori range [%d..%d]" % (lo, hi), "parametro": parametro,
             "offset": "0x%04X" % addr, "valore": value})
        return 5

    # 4) lettura attuale (backup del valore)
    old_b = read_block("E", addr, size)
    if old_b is None:
        print("ERR lettura parametro attuale fallita", parametro)
        log({"ts": ts, "esito": "errore", "motivo": "lettura iniziale fallita", "parametro": parametro, "offset": "0x%04X" % addr})
        return 6
    old = int.from_bytes(old_b, "little")

    # 5) scrittura + ACK + verifica
    new_b = value.to_bytes(size, "little")
    ack = write_and_ack(addr, new_b, wait=0.8, attempts=4)
    time.sleep(0.4)
    back = read_block("E", addr, size, wait=0.45, attempts=5)
    back_v = int.from_bytes(back, "little") if back is not None else None
    # la rilettura e' la verifica decisiva: se il valore nuovo e' in scheda la scrittura e' riuscita
    ok = (back_v == value)
    rec = {"ts": ts, "esito": "ok" if ok else "fallito", "parametro": parametro, "offset": "0x%04X" % addr,
           "size": size, "vecchio": old, "nuovo": value, "data_hex": new_b.hex().upper(),
           "frame": "@E%04XWB%02X%s!!\\r" % (addr, size, new_b.hex().upper()),
           "ack": bool(ack), "rilettura": back_v}
    log(rec)
    print(json.dumps(rec, ensure_ascii=False))
    if ok:
        # aggiorna da sola la tabella "Parametri caldaia" in dashboard
        try:
            subprocess.run([sys.executable, os.path.join(HERE, "caldaia_regen_params.py")], timeout=120, check=False)
        except Exception:  # noqa: BLE001
            pass
    return 0 if ok else 7


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception:  # noqa: BLE001
        import traceback
        with open(os.path.join(HERE, "caldaia_write_param.err"), "a") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + traceback.format_exc() + "\n")
        sys.exit(1)
