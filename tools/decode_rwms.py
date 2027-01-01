#!/usr/bin/env python3
"""
Interpreta i log prodotti da firmware/sniffer/sniffer.ino.

Uso:
    python decode_rwms.py capture.txt

Formato atteso delle righe dello sniffer:
    [    1234] 2B : 2A 1F
    [    5678] 5B : 00 21 01 2A ...

Lo script:
  - ricostruisce i frame
  - applica la regola Rwms  LOCATION = (CHECKSUM - DATA) & 0xFF
  - sui frame di 2 byte dice se la risposta e' plausibile (RAM 0x00 / EEPROM 0x20)
  - sui frame di 4 byte verifica il checksum di scrittura
  - stampa un riepilogo con quante risposte valide ha trovato

Nessuna dipendenza esterna.
"""

from __future__ import annotations

import re
import sys
from collections import Counter

FRAME_RE = re.compile(r"^\[\s*(\d+)\]\s*(\d+)B\s*:\s*(.*)$")


def parse(path: str):
    """Ritorna una lista di (timestamp_ms, [byte...])."""
    frames = []
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = FRAME_RE.match(line.strip())
            if not m:
                continue
            ts, _n, hexs = m.groups()
            try:
                data = [int(x, 16) for x in hexs.split()]
            except ValueError:
                continue
            if data:
                frames.append((int(ts), data))
    return frames


def find_shortest_pulse(path: str) -> None:
    """
    Euristica: legge la riga dell'autobaud, se presente nel file.
    (utile quando si concatenano i log dei due sketch)
    """
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if "baud stimati" in line:
                print(f"[autobaud] {line.strip()}\n")


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2

    path = sys.argv[1]
    find_shortest_pulse(path)

    frames = parse(path)
    if not frames:
        print("Nessun frame trovato. Controlla il formato del log.")
        return 1

    print(f"Frame totali: {len(frames)}\n")

    lengths = Counter(len(d) for _, d in frames)
    print("Distribuzione lunghezze:", dict(sorted(lengths.items())))
    print()

    ok = 0
    unknown = 0
    values = []

    for ts, data in frames:
        if len(data) == 2:                       # risposta a una lettura
            checksum, value = data
            loc = (checksum - value) & 0xFF
            if loc in (0x00, 0x20):
                ok += 1
                values.append((ts, loc, value))
                print(f"[{ts:>8}] RWMS  loc=0x{loc:02X}  data=0x{value:02X} ({value})")
            else:
                unknown += 1
                print(f"[{ts:>8}] ?     {data[0]:02X} {data[1]:02X}  "
                      f"(loc 0x{loc:02X} non valida)")

        elif len(data) == 4:                     # probabile scrittura
            loc, addr, value, checksum = data
            calc = (loc + addr + value) & 0xFF
            flag = "OK" if calc == checksum else "CK ERRORE"
            print(f"[{ts:>8}] WRITE loc=0x{loc:02X} addr=0x{addr:02X} "
                  f"data=0x{value:02X} ck=0x{checksum:02X}  [{flag}]")

        else:
            print(f"[{ts:>8}] frame {len(data)}B: "
                  + " ".join(f"{b:02X}" for b in data))

    print()
    print(f"Risposte Rwms valide : {ok}")
    print(f"Frame non riconosciuti: {unknown}")

    if ok == 0:
        print("\n=> Il protocollo NON sembra Rwms standard su questa scheda.")
        print("   Possibili cause: baud diverso, linea non collegata, variante")
        print("   Edilkamin proprietaria, oppure connettore RADIO non seriale.")
    else:
        print("\n=> Protocollo Rwms confermato: si passa a ESPHome.")
        if values:
            print("\nValori letti (RAM 0x21 = stato stufa):")
            for ts, loc, value in values[-20:]:
                print(f"   t={ts:>8} ms  loc=0x{loc:02X}  valore={value}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
