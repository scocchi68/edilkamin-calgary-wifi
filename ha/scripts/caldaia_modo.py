#!/usr/bin/env python3
"""Modalita' di lavoro caldaia Edilkamin Calgary (scheda LX64, protocollo Omnicard).

Il flag 0x0016 (RAM, "flag_16") seleziona la modalita':
  0 = MODULA POTENZE  -> obiettivo = temperatura ACQUA (Set 64-68 C), modulazione P5..P1
  1 = CLIMA COMFORT   -> obiettivo = temperatura AMBIENTE dal radiocomando; se manca
                         il segnale ambiente (Air -- C) o l'ambiente e' raggiunto la
                         scheda resta in P1 (termosifoni tiepidi).
Con il controllo ON/OFF via seriale/HA la modalita' corretta e' MODULA POTENZE.

Uso: python3 caldaia_modo.py modula|comfort|status
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import caldaia_warmup as w  # noqa: E402  (stesso protocollo/HTTP)

ADDR_MODO = 0x0016
LOG = os.path.join(HERE, "caldaia_modo.log")
MODI = {0: "Modula Potenze", 1: "ClimaComfort"}


def log_rec(rec):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:  # noqa: BLE001
        pass


def publish(state, attrs):
    try:
        a = {"friendly_name": "Caldaia modalita' di lavoro", "icon": "mdi:fire-circle"}
        a.update(attrs)
        w.ha_post("/api/states/sensor.caldaia_modo", {"state": state, "attributes": a})
    except Exception:  # noqa: BLE001
        pass


def main():
    cmd = sys.argv[1].strip().lower() if len(sys.argv) > 1 else "status"
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    cur = w.read_u8(ADDR_MODO)
    if cmd == "status":
        print(json.dumps({"flag16": cur, "modo": MODI.get(cur, "?")}, ensure_ascii=False))
        return 0
    targets = {"modula": 0, "comfort": 1}
    if cmd not in targets:
        print("Uso: caldaia_modo.py modula|comfort|status")
        return 2
    target = targets[cmd]
    if cur is None:
        rec = {"ts": ts, "azione": cmd, "esito": "errore", "motivo": "lettura 0x0016 fallita"}
        log_rec(rec)
        print(json.dumps(rec, ensure_ascii=False))
        return 0
    if cur == target:
        rec = {"ts": ts, "azione": cmd, "esito": "ok", "flag16": cur, "scritto": False}
        log_rec(rec)
        publish(MODI.get(cur, "?"), {"flag16": cur, "azione": cmd, "esito": "ok", "ts": ts})
        print(json.dumps(rec, ensure_ascii=False))
        return 0
    ok, ack, back = w.write_one(ADDR_MODO, target)
    rec = {"ts": ts, "azione": cmd, "esito": "ok" if ok else "errore", "prima": cur,
           "target": target, "ack": ack, "rilettura": back, "scritto": True}
    log_rec(rec)
    publish(MODI.get(back if back is not None else target, "?"),
            {"flag16": back, "azione": cmd, "esito": rec["esito"], "ts": ts})
    print(json.dumps(rec, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        try:
            log_rec({"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "azione": "err", "errore": repr(exc)})
        except Exception:
            pass
        print("ERR", exc)
        sys.exit(0)
