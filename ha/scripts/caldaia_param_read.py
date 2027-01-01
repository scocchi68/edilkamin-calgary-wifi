#!/usr/bin/env python3
"""Legge il valore attuale del parametro selezionato in input_select.caldaia_parametro
e lo scrive in input_number.caldaia_valore_parametro (precompila il campo Valore decimale)."""
import json
import os
import re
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

def get(url, timeout=10):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + TOKEN})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")

def post(url, data):
    req = urllib.request.Request(url, data=json.dumps(data).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.status

def esp_log():
    raw = get(ESP + "/api/log")
    raw = re.sub(r"\\x([0-9a-fA-F]{2})", r"\\u00\1", raw)
    return json.loads(raw)

def read_block(addr, length, wait=0.4, attempts=4):
    want = "%04X" % addr
    for _ in range(attempts):
        try:
            get(ESP + "/api/clear")
            get(ESP + "/api/sendhex?h=" + ("@E%04XRB%02X!!\r" % (addr, length)).encode("ascii").hex().upper())
        except Exception:
            time.sleep(0.4)
            continue
        time.sleep(wait)
        try:
            events = esp_log()
        except Exception:
            events = []
        for e in events:
            if e.get("dir") != "rx":
                continue
            try:
                txt = bytes.fromhex(e.get("hex", "")).decode("latin1")
            except Exception:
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

def main():
    sel = json.loads(get(HA + "/api/states/input_select.caldaia_parametro", 10))["state"]
    m = re.search(r"\(0x([0-9A-Fa-f]{4}),\s*(u8|u16)\)", sel)
    if not m:
        print("parametro non valido:", sel)
        return 1
    addr = int(m.group(1), 16)
    size = 1 if m.group(2) == "u8" else 2
    b = read_block(addr, size)
    if b is None:
        print("lettura fallita", sel)
        return 1
    val = int.from_bytes(b, "little")
    post(HA + "/api/services/input_number/set_value",
         {"entity_id": "input_number.caldaia_valore_parametro", "value": val})
    print("precompilato:", sel, "=", val)
    return 0

if __name__ == "__main__":
    sys.exit(main())
