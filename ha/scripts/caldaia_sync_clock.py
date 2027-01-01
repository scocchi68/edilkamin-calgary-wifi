#!/usr/bin/env python3
"""Sincronizza l'orologio della scheda Calgary con l'ora locale del host HA (PC).
Protocollo: @Y0000WB07<YY DD MM hh mm ss dow>!!\r (dow: 0=dom, 1=lun, ... 6=sab)."""
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ESP = os.environ.get("CALDAIA_ESP_URL", "http://192.168.1.146")
LOG = os.path.join(HERE, "caldaia_writes.log")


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


def main():
    lt = time.localtime()
    y = lt.tm_year - 2000
    dd, mm = lt.tm_mday, lt.tm_mon
    hh, mi, ss = lt.tm_hour, lt.tm_min, lt.tm_sec
    dow = (lt.tm_wday + 1) % 7  # Python: lun=0..dom=6 -> protocollo: dom=0..sab=6
    data = bytes([y, dd, mm, hh, mi, ss, dow])
    req = ("@Y0000WB07%s!!\r" % data.hex().upper()).encode("ascii")
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    ack = None
    for _ in range(3):
        try:
            esp_get("/api/clear")
            esp_get("/api/sendhex?h=" + req.hex().upper())
        except Exception:  # noqa: BLE001
            time.sleep(0.4)
            continue
        time.sleep(0.5)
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
            if txt.startswith("@Y0000") and len(txt) >= 9 and txt[6] == "\x06":
                ack = (txt[7:9] == "00")
        if ack is not None:
            break
        time.sleep(0.3)

    # rilettura orologio
    back = None
    for _ in range(3):
        try:
            esp_get("/api/clear")
            esp_get("/api/sendhex?h=" + ("@Y0000RB07!!\r").encode("ascii").hex().upper())
        except Exception:  # noqa: BLE001
            continue
        time.sleep(0.5)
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
            if len(txt) == 27 and txt.startswith("@Y0000WB07") and txt[-1] == "\r":
                try:
                    back = list(bytes.fromhex(txt[10:24]))
                except ValueError:
                    pass
                break
        if back:
            break

    rec = {"ts": ts, "azione": "sync_clock", "inviato": "%02d/%02d/%04d %02d:%02d:%02d dow=%d" % (dd, mm, 2000 + y, hh, mi, ss, dow),
           "frame": "@Y0000WB07%s!!\\r" % data.hex().upper(), "ack": ack, "rilettura": back}
    try:
        with open(LOG, "a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:  # noqa: BLE001
        pass
    print(json.dumps(rec, ensure_ascii=False))
    return 0 if (ack and back) else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001
        import traceback
        with open(os.path.join(HERE, "caldaia_sync_clock.err"), "a") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + traceback.format_exc() + "\n")
        sys.exit(1)
