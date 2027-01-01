#!/usr/bin/env python3
"""Probe seriale per il protocollo Omnicard (9600 8N1, TTL/FTDI).

Richiede pyserial:  pip install pyserial

Esempi:
  python omnicard_probe.py --port COM5 --listen 5
  python omnicard_probe.py --port COM5 --probe
  python omnicard_probe.py --port COM5 --send "@E0000RB0E!!\\r"
  python omnicard_probe.py --port COM5 --probe --delay 0.3
"""
import argparse
import sys
import time

import serial

DEFAULT_FRAMES = [
    b"@E0000RB0E!!\r",
    b"@e0000rb0e!!\r",
    b"@E0000RB000E!!\r",
]


def fmt(b: bytes) -> str:
    hx = " ".join(f"{c:02X}" for c in b)
    asc = "".join(chr(c) if 32 <= c < 127 else "." for c in b)
    return f"{hx}  |{asc}|"


def read_for(ser: serial.Serial, seconds: float) -> bytes:
    out = b""
    t_end = time.time() + seconds
    while time.time() < t_end:
        n = ser.in_waiting
        if n:
            out += ser.read(n)
        else:
            time.sleep(0.02)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True, help="es. COM5")
    ap.add_argument("--baud", type=int, default=9600)
    ap.add_argument("--listen", type=float, default=0.0,
                    help="solo ascolto passivo per N secondi")
    ap.add_argument("--probe", action="store_true",
                    help="invia i frame di lettura Omnicard di default")
    ap.add_argument("--send", action="append", default=[],
                    help="frame ASCII da inviare (usare \\r per CR); ripetibile")
    ap.add_argument("--delay", type=float, default=0.5,
                    help="attesa risposta dopo ogni frame (s)")
    ap.add_argument("--prelisten", type=float, default=0.0,
                    help="ascolto passivo prima di inviare (s)")
    a = ap.parse_args()

    frames = []
    if a.probe:
        frames += DEFAULT_FRAMES
    for s in a.send:
        frames.append(s.encode("latin1").decode("unicode_escape").encode("latin1"))

    try:
        ser = serial.Serial(a.port, a.baud, bytesize=8, parity="N",
                            stopbits=1, timeout=0.05)
    except Exception as e:  # noqa: BLE001
        print(f"ERRORE apertura {a.port}: {e}")
        return 1

    try:
        if a.prelisten > 0:
            print(f"[pre-listen {a.prelisten:.1f}s] ...")
            data = read_for(ser, a.prelisten)
            print("  RX:", fmt(data) if data else "(nessun byte)")

        if a.listen > 0 and not frames:
            print(f"[listen {a.listen:.1f}s] ...")
            data = read_for(ser, a.listen)
            print("  RX:", fmt(data) if data else "(nessun byte)")

        for f in frames:
            print(f"TX [{len(f)}]: {fmt(f)}")
            ser.write(f)
            ser.flush()
            data = read_for(ser, a.delay)
            print("  RX:", fmt(data) if data else "(nessun byte)")
    finally:
        ser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
