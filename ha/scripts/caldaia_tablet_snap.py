#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Snapshot per la dashboard caldaia ospitata da Home Assistant (/local/caldaia/).

Ogni minuto legge gli stati via API REST di Home Assistant e scrive:
  /config/www/caldaia/data.json     (stessi campi del NAS: ts, state, crono, clima, s, vals, ...)
  /config/www/caldaia/storico.csv   (ts;stato;tm;set;potenza;consumo_reale, ultime 48 h = 2880 righe)

Config (env):
  HA_URL          default http://127.0.0.1:8123
  HA_TOKEN / HA_TOKEN_FILE / /config/.caldaia_token
  CALDAIA_OUT_DIR default /config/www/caldaia
"""
import json
import os
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HA = os.environ.get("HA_URL", "http://127.0.0.1:8123").rstrip("/")
OUT = os.environ.get("CALDAIA_OUT_DIR", "/config/www/caldaia")


def _load_token():
    tok = os.environ.get("HA_TOKEN", "").strip()
    if tok:
        return tok
    for _p in (os.environ.get("HA_TOKEN_FILE", ""), "/config/.caldaia_token", os.path.join(HERE, ".ha_token")):
        if _p and os.path.exists(_p):
            return open(_p, encoding="utf-8").read().strip()
    raise SystemExit("Token HA mancante: imposta HA_TOKEN oppure crea /config/.caldaia_token")


TOKEN = _load_token()


def state_obj(entity_id):
    try:
        req = urllib.request.Request(HA + "/api/states/" + entity_id, headers={"Authorization": "Bearer " + TOKEN})
        with urllib.request.urlopen(req, timeout=8) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception:  # noqa: BLE001
        return {}


def st(entity_id):
    return str(state_obj(entity_id).get("state", ""))


def num(v):
    return "" if v is None else str(v)


SENSOR_KEYS = ("tm tm_num set tfumi cand_1bd cand_16e tb potenza aria pascal consumo_reale consumo autonomia "
               "flag_on flag_16 ora start_ac pell_kg kg time_go_p1 time_go_p2 time_go_p3 time_go_p4 time_go_p5").split()


def main():
    os.makedirs(OUT, exist_ok=True)
    ts = time.strftime("%d/%m/%Y %H:%M:%S")
    climate = state_obj("climate.edilkamin")
    ca = climate.get("attributes") or {}
    s = {k: st("sensor.calgary_" + k) for k in SENSOR_KEYS}
    params = state_obj("sensor.caldaia_parametri")
    vals = (params.get("attributes") or {}).get("vals") or {}
    if not isinstance(vals, dict):
        vals = {}
    data = {
        "ts": ts,
        "state": st("sensor.stato_caldaia"),
        "richiesta": st("binary_sensor.richiesta_caldaia_cronotermostati"),
        "modifica": st("input_boolean.caldaia_modifica_abilitata"),
        "log": st("input_boolean.log_caldaia"),
        "programma": st("sensor.stato_programmazione_caldaia"),
        "seriale": st("switch.caldaia_seriale"),
        "crono": {
            "giorno": st("binary_sensor.cronotermostato_giorno"),
            "notte": st("binary_sensor.cronotermostato_notte"),
            "taverna": st("binary_sensor.cronotermostato_taverna"),
        },
        "clima": {
            "state": str(climate.get("state", "")),
            "set": num(ca.get("temperature")),
            "cur": num(ca.get("current_temperature")),
            "action": str(ca.get("hvac_action", "")),
        },
        "s": s,
        "params_ts": str(params.get("state", "")),
        "vals": vals,
    }
    tmp = os.path.join(OUT, ".data.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, os.path.join(OUT, "data.json"))

    hist = os.path.join(OUT, "storico.csv")
    lines = []
    if os.path.exists(hist):
        try:
            lines = open(hist, encoding="utf-8").read().splitlines()
        except Exception:  # noqa: BLE001
            lines = []
    lines.append(";".join([ts, data["state"], s.get("tm_num", ""), s.get("set", ""), s.get("potenza", ""), s.get("consumo_reale", "")]))
    lines = lines[-2880:]
    tmp = os.path.join(OUT, ".storico.tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(tmp, hist)


if __name__ == "__main__":
    try:
        main()
    except Exception as ex:  # noqa: BLE001
        sys.stderr.write("caldaia_tablet_snap: %s\n" % ex)
        sys.exit(1)
