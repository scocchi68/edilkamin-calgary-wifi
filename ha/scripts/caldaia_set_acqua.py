#!/usr/bin/env python3
"""Imposta il setpoint ACQUA della caldaia Calgary (0x001D, u16 x10 in decimi di C).

Verificato 01/01/2027: 0x001D = 680 -> 68.0 C, 640 -> 64.0 C; il firmware aggiorna
subito la tabella soglie potenze 0x0191.. (Set, Set-2, Set-4, Set-6, Set-8).
Nota: per arrivare a 64 C reali conviene impostare 67-68 C (la regolazione con
Delta P 2 C assesta 2-3 C sotto il set).

Uso: python3 caldaia_set_acqua.py 67.5
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import caldaia_warmup as w  # noqa: E402  (stesso protocollo/HTTP)

ADDR_SET = 0x001D
MIN_C, MAX_C = 30.0, 80.0
LOG = os.path.join(HERE, "caldaia_set_acqua.log")


def read_u16(addr):
    b = w.read_block(addr, 2)
    return (b[0] | (b[1] << 8)) if b else None


def write_u16(addr, value, retries=3):
    data = value.to_bytes(2, "little")
    frame = ("@E%04XWB02%s!!\r" % (addr, data.hex().upper())).encode("ascii")
    for _ in range(retries):
        try:
            w.esp_get("/api/clear")
            w.esp_get("/api/sendhex?h=" + frame.hex().upper())
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
            continue
        time.sleep(0.8)
        ack = False
        try:
            for e in w.esp_log():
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
        back = read_u16(addr)
        if back == value:
            return True, ack, back
        time.sleep(0.3)
    return False, ack, read_u16(addr)


def log_rec(rec):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:  # noqa: BLE001
        pass


def main():
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    if len(sys.argv) < 2 or sys.argv[1].strip().lower() == "status":
        cur = read_u16(ADDR_SET)
        print(json.dumps({"set_C": cur / 10.0 if cur is not None else None}, ensure_ascii=False))
        return 0
    try:
        gradi = float(sys.argv[1].replace(",", "."))
    except ValueError:
        print("ERR: valore in gradi C non valido")
        return 2
    if not (MIN_C <= gradi <= MAX_C):
        print("RIFIUTATO: fuori intervallo %.1f..%.1f C" % (MIN_C, MAX_C))
        return 3
    target = int(round(gradi * 10))
    cur = read_u16(ADDR_SET)
    if cur == target:
        rec = {"ts": ts, "set_C": target / 10.0, "scritto": False, "esito": "ok"}
        log_rec(rec)
        print(json.dumps(rec, ensure_ascii=False))
        return 0
    ok, ack, back = write_u16(ADDR_SET, target)
    rec = {"ts": ts, "prima_C": cur / 10.0 if cur is not None else None, "target_C": target / 10.0,
           "ack": ack, "rilettura_C": back / 10.0 if back is not None else None,
           "scritto": True, "esito": "ok" if ok else "errore"}
    log_rec(rec)
    print(json.dumps(rec, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        try:
            log_rec({"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "errore": repr(exc)})
        except Exception:
            pass
        print("ERR", exc)
        sys.exit(0)
