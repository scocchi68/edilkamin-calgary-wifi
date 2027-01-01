#!/usr/bin/env python3
"""Allinea le elettrovalvole zona ECHO BUS (M13 OUT1/2/3) ai VERI ingressi
cronotermostati (M7 IN2 giorno, M10 IN3 taverna, M5 IN2 notte).

Le uscite M13 OUT1-3 sono monostabili (1 minuto): vanno ritriggerate finche'
il cronotermostato chiama. Gli ingressi sono letti live con /api/read.
Uscite: M13 OUT1 = giorno, OUT2 = taverna, OUT3 = notte.
"""
import json
import os
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
EB = os.environ.get("ECHOBUS_URL", "http://192.168.1.25")
HA = os.environ.get("HA_URL", "http://127.0.0.1:8123")
STATE = os.path.join(HERE, ".echobus_valvole_state.json")
LOG = os.path.join(HERE, "echobus_valvole.log")
# La taverna e' tenuta spenta per scelta: ignorata finche' ECHOBUS_TAVERNA!=1
TAVERNA_ON = os.environ.get("ECHOBUS_TAVERNA", "0") == "1"

# (nome, modulo input, maschera input, uscita M13 (1-based))
ZONES = (
    ("giorno", 7, 0x02, 1),
    ("notte", 5, 0x02, 3),
    ("taverna", 10, 0x04, 2),
)


def http_json(url, timeout=6, tries=3):
    last = None
    for _ in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(0.25)
    raise last


def eb_get_status():
    return http_json(EB + "/api/status", timeout=6)


def eb_read(addr):
    try:
        d = http_json(EB + "/api/read?addr=%d" % addr, timeout=5, tries=2)
        if d.get("ok"):
            return int(d.get("in", 0) & 0xFF)
    except Exception:  # noqa: BLE001
        pass
    return None


def eb_set_out(out, on):
    try:
        d = http_json(EB + "/api/out?addr=13&out=%d&on=%d" % (out, 1 if on else 0), timeout=5, tries=1)
        return bool(d.get("ok"))
    except Exception:  # noqa: BLE001
        return False


def ha_token():
    for p in (os.environ.get("HA_TOKEN_FILE", ""), "/config/.caldaia_token",
              os.path.join(HERE, ".ha_token")):
        if p and os.path.exists(p):
            return open(p, encoding="utf-8").read().strip()
    return ""


def publish(state, attrs):
    tok = ha_token()
    if not tok:
        return
    try:
        a = {"friendly_name": "ECHO BUS valvole riscaldamento", "icon": "mdi:valve"}
        a.update(attrs)
        body = json.dumps({"state": state, "attributes": a}).encode()
        req = urllib.request.Request(HA + "/api/states/sensor.echobus_valvole", data=body,
                                     method="POST",
                                     headers={"Authorization": "Bearer " + tok,
                                              "Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=6).read()
    except Exception:  # noqa: BLE001
        pass


def log_line(txt):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), txt))
    except Exception:  # noqa: BLE001
        pass


def main():
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    try:
        st = eb_get_status()
    except Exception as e:  # noqa: BLE001
        log_line("ERR status: %r" % e)
        publish("errore", {"ts": ts, "errore": repr(e)})
        return 0

    mods = {m.get("a"): m for m in st.get("modules", [])}
    m13 = mods.get(13, {})
    out_cur = int(m13.get("out", 0) or 0)

    # ingressi live (fallback: cache di /api/status)
    inputs = {}
    for name, mod, mask, _out in ZONES:
        val = eb_read(mod)
        if val is None:
            val = int(mods.get(mod, {}).get("in", 0) or 0)
        inputs[name] = bool(val & mask)

    active = {name: (inputs[name] and (name != "taverna" or TAVERNA_ON)) for name, _m, _k, _o in ZONES}
    desired_bits = 0
    for name, _mod, _mask, outn in ZONES:
        if active[name]:
            desired_bits |= (1 << (outn - 1))

    # prima i ritrigger ON delle zone attive, poi gli OFF delle inattive
    errs = 0
    for name, _mod, _mask, outn in ZONES:
        bit = 1 << (outn - 1)
        if active[name]:
            if not eb_set_out(outn, True):
                errs += 1
        elif out_cur & bit:
            if not eb_set_out(outn, False):
                errs += 1

    # verifica finale (breve attesa)
    time.sleep(0.3)
    try:
        st2 = eb_get_status()
        m13b = {m.get("a"): m for m in st2.get("modules", [])}.get(13, {})
        out_now = int(m13b.get("out", 0) or 0)
    except Exception:  # noqa: BLE001
        out_now = None

    prev = {}
    try:
        prev = json.load(open(STATE, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        prev = {}
    changed = (prev.get("desired") != desired_bits) or (prev.get("inputs") != inputs)
    if changed:
        log_line("inputs=%s active=%s taverna_abil=%s desired=0x%02X out_prima=0x%02X out_dopo=%s errs=%d"
                 % (inputs, active, TAVERNA_ON, desired_bits, out_cur,
                    ("0x%02X" % out_now) if out_now is not None else "?", errs))
    try:
        json.dump({"ts": ts, "inputs": inputs, "desired": desired_bits,
                   "out_cur": out_cur, "out_now": out_now, "errs": errs},
                  open(STATE, "w", encoding="utf-8"))
    except Exception:  # noqa: BLE001
        pass

    state = "G=%d N=%d T=%d" % (int(active["giorno"]), int(active["notte"]), int(active["taverna"]))
    publish(state, {"giorno": active["giorno"], "notte": active["notte"],
                    "taverna": active["taverna"], "taverna_input": inputs["taverna"],
                    "taverna_abilitata": TAVERNA_ON,
                    "out": out_now if out_now is not None else out_cur,
                    "ts": ts, "errori": errs})
    print(json.dumps({"ts": ts, "inputs": inputs, "desired": desired_bits,
                      "out_before": out_cur, "out_after": out_now, "errs": errs}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        log_line("ERR %r" % exc)
        print("ERR", exc)
        sys.exit(0)
