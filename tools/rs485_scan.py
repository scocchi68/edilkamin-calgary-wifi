#!/usr/bin/env python3
"""
Scanner Modbus RTU per la porta RS485 della caldaia Edilkamin/LINX LX-64.

Ipotesi di partenza (da un'altra Edilkamin con RS485):
    19200 baud, 8 data bit, 1 stop bit, parita' EVEN, slave 10
    holding register a partire da 1000
    coil 1001 = acceso/spento

Uso tipico
----------
    pip install pyserial

    # 1) sonda rapida con i parametri noti
    python rs485_scan.py --port COM5 --quick

    # 2) scansione completa (baud x parita' x slave)
    python rs485_scan.py --port COM5 --full

    # 3) quando hai trovato i parametri, scarica i registri
    python rs485_scan.py --port COM5 --dump --baud 19200 --parity E --addr 10

    # 4) ascolto passivo: il bus parla da solo?
    python rs485_scan.py --port COM5 --listen

Senza argomenti elenca le porte seriali disponibili.

Note hardware
-------------
- RS485 e' differenziale: collega A e B. Se non risponde, INVERTI A e B
  (e' l'errore piu' comune, non e' un guasto).
- Collega anche il GND se il morsetto lo prevede.
- Cavo twistato, terminazione 120 ohm solo se il bus e' lungo.
- Non collegare l'RS485 a 230 V e non toccare la scheda alimentata.
"""

from __future__ import annotations

import argparse
import sys
import time

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    print("Serve pyserial:  pip install pyserial")
    sys.exit(1)


# ---------------------------------------------------------------------
# Modbus RTU
# ---------------------------------------------------------------------

def crc16(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def with_crc(payload: bytes) -> bytes:
    c = crc16(payload)
    return payload + bytes([c & 0xFF, (c >> 8) & 0xFF])


def crc_ok(frame: bytes) -> bool:
    if len(frame) < 4:
        return False
    return crc16(frame[:-2]) == (frame[-2] | (frame[-1] << 8))


def req_read(slave: int, func: int, start: int, count: int) -> bytes:
    payload = bytes([
        slave,
        func,
        (start >> 8) & 0xFF, start & 0xFF,
        (count >> 8) & 0xFF, count & 0xFF,
    ])
    return with_crc(payload)


def transact(ser: "serial.Serial", frame: bytes, expect: int,
             timeout: float = 0.2) -> bytes:
    ser.reset_input_buffer()
    ser.write(frame)
    ser.flush()
    ser.timeout = timeout
    return ser.read(expect)


# ---------------------------------------------------------------------
# Porte seriali
# ---------------------------------------------------------------------

def show_ports() -> None:
    ports = list(list_ports.comports())
    if not ports:
        print("Nessuna porta seriale trovata.")
        return
    print("Porte disponibili:")
    for p in ports:
        print(f"  {p.device:<12} {p.description}")
    print("\nRipeti con --port COMx")


def open_port(port: str, baud: int, parity: str, stop: int) -> "serial.Serial":
    p = {"N": serial.PARITY_NONE,
         "E": serial.PARITY_EVEN,
         "O": serial.PARITY_ODD,
         "M": serial.PARITY_MARK,
         "S": serial.PARITY_SPACE}[parity.upper()]
    return serial.Serial(
        port=port,
        baudrate=baud,
        bytesize=8,
        parity=p,
        stopbits=serial.STOPBITS_ONE if stop == 1 else serial.STOPBITS_TWO,
        timeout=0.2,
    )


# ---------------------------------------------------------------------
# Probes
# ---------------------------------------------------------------------

def probe(ser: "serial.Serial", slave: int, timeout: float = 0.15) -> str | None:
    """
    Prova FC3, FC4 e FC1 su un indirizzo base.
    Ritorna una stringa descrittiva se la scheda risponde, altrimenti None.
    """
    trials = [
        ("holding 1000 (FC3)", req_read(slave, 3, 1000, 1), 7),
        ("holding 0    (FC3)", req_read(slave, 3, 0, 1), 7),
        ("input   1000 (FC4)", req_read(slave, 4, 1000, 1), 7),
        ("coil    1001 (FC1)", req_read(slave, 1, 1001, 1), 6),
        ("coil    0    (FC1)", req_read(slave, 1, 0, 1), 6),
    ]
    for label, frame, n in trials:
        resp = transact(ser, frame, n, timeout)
        if len(resp) >= 5 and resp[0] == slave and crc_ok(resp):
            if resp[1] & 0x80:
                return f"{label} -> eccezione 0x{resp[2]:02X} (risponde!)"
            return f"{label} -> {resp.hex(' ').upper()}"
    return None


def scan(ser_factory, slaves, bauds, parities, stops,
         quick: bool = False) -> list[tuple]:
    found = []

    if quick:
        combos = [(19200, "E", 1)]
    else:
        combos = [(b, p, s) for b in bauds for p in parities for s in stops]

    total = len(combos) * len(slaves)
    done = 0

    for baud, parity, stop in combos:
        try:
            ser = ser_factory(baud, parity, stop)
        except Exception as exc:
            print(f"  ! impossibile aprire a {baud} {parity}{stop}: {exc}")
            continue

        print(f"\n--- {baud} baud, 8{parity}{stop} ---")
        hit_this_combo = False

        for slave in slaves:
            done += 1
            res = probe(ser, slave)
            if res:
                hit_this_combo = True
                print(f"  [OK] slave {slave:>3} | {res}")
                found.append((baud, parity, stop, slave, res))
            else:
                print(f"  .    slave {slave:>3}", end="\r")

        if not hit_this_combo:
            print("  nessuna risposta".ljust(60))
        ser.close()

    print(f"\n\ncombinazioni provate: {done}")
    return found


def dump_registers(ser: "serial.Serial", slave: int,
                   start: int, count: int) -> None:
    print(f"\nDump holding registers {start}..{start + count - 1} "
          f"da slave {slave}\n")

    block = 20
    for base in range(start, start + count, block):
        n = min(block, start + count - base)
        resp = transact(ser, req_read(slave, 3, base, n), 5 + 2 * n, 0.4)

        if len(resp) < 5 or not crc_ok(resp) or (resp[1] & 0x80):
            print(f"[{base}] nessuna risposta valida: {resp.hex(' ').upper()}")
            continue

        for i in range(n):
            value = (resp[3 + 2 * i] << 8) | resp[4 + 2 * i]
            print(f"  reg {base + i:>5} = {value:>6}  (0x{value:04X})")


def listen(ser: "serial.Serial", seconds: float) -> None:
    print(f"\nAscolto passivo per {seconds:.0f} s "
          f"(il bus parla da solo?)\n")
    deadline = time.time() + seconds
    buf = bytearray()

    while time.time() < deadline:
        chunk = ser.read(64)
        if chunk:
            buf.extend(chunk)
            print("  " + chunk.hex(" ").upper())

    if not buf:
        print("  nessun dato: la scheda non trasmette spontaneamente")
        print("  -> e' lei che va interrogata (normale per Modbus slave)")


# ---------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(
        description="Scanner Modbus RTU per caldaia Edilkamin LX-64",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    ap.add_argument("--port", help="porta seriale (es. COM5, /dev/ttyUSB0)")
    ap.add_argument("--quick", action="store_true",
                    help="prova solo 19200 8E1")
    ap.add_argument("--full", action="store_true",
                    help="scansiona baud, parita' e slave")
    ap.add_argument("--baud", type=int, default=19200)
    ap.add_argument("--parity", default="E", help="N, E, O")
    ap.add_argument("--stop", type=int, default=1, choices=[1, 2])
    ap.add_argument("--addr", type=int, default=10, help="slave Modbus")
    ap.add_argument("--dump", action="store_true",
                    help="scarica i registri con i parametri indicati")
    ap.add_argument("--start", type=int, default=1000)
    ap.add_argument("--count", type=int, default=106)
    ap.add_argument("--listen", action="store_true",
                    help="ascolto passivo del bus")
    ap.add_argument("--seconds", type=float, default=20)

    args = ap.parse_args()

    if not args.port:
        show_ports()
        return 0

    def factory(baud, parity, stop):
        return open_port(args.port, baud, parity, stop)

    if args.listen:
        ser = factory(args.baud, args.parity, args.stop)
        listen(ser, args.seconds)
        ser.close()
        return 0

    if args.dump:
        ser = factory(args.baud, args.parity, args.stop)
        dump_registers(ser, args.addr, args.start, args.count)
        ser.close()
        return 0

    slaves = [args.addr] if not args.full else list(range(1, 33))
    bauds = [args.baud] if not args.full else [1200, 2400, 4800, 9600, 19200, 38400]
    parities = [args.parity] if not args.full else ["E", "N", "O"]
    stops = [args.stop] if not args.full else [1, 2]

    found = scan(factory, slaves, bauds, parities, stops, quick=args.quick)

    print()
    if found:
        print("=" * 60)
        print("TROVATA UNA RISPOSTA")
        for baud, parity, stop, slave, res in found:
            print(f"  {baud} 8{parity}{stop}  slave {slave}  {res}")
        print("=" * 60)
        print("\nProssimo passo: scarica i registri con i parametri trovati")
        print(f"  python rs485_scan.py --port {args.port} --dump "
              f"--baud {found[0][0]} --parity {found[0][1]} "
              f"--addr {found[0][3]}")
    else:
        print("Nessuna risposta.")
        print(" 1. inverti A e B sul morsetto RS485")
        print(" 2. controlla il GND")
        print(" 3. verifica nel menu service se il Modbus va abilitato")
        print(" 4. riprova con --full")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
