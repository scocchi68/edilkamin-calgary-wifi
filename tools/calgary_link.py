#!/usr/bin/env python3
"""Link al protocollo Omnicard sulla seriale della Calgary via ESP32-S3 (rs485_probe).

Il firmware rs485_probe espone:
  GET /api/status, /api/log, /api/clear, /api/send?t=..., /api/sendhex?h=...
(default: env CALDAIA_ESP oppure http://192.168.1.146)

Protocollo (9600 8N1, ASCII):
  richiesta:  @<tipo><addr4 hex>R B<len2 hex>!!\\r
  risposta:   @<tipo><addr4 hex>W B<len2 hex><dati hex><stato2 hex>\\r   (stato 00 = OK)

Esempi CLI:
  python tools/calgary_link.py status
  python tools/calgary_link.py read E 0 14
  python tools/calgary_link.py dump E 0 512 out/eeprom.bin
  python tools/calgary_link.py send "@Y0000RB07!!"
  python tools/calgary_link.py log
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_BASE = os.environ.get("CALDAIA_ESP", "http://192.168.1.146")


def _fix_json(raw: str) -> str:
    # il firmware stampa i byte non stampabili come \xHH: JSON non valido
    return re.sub(r"\\x([0-9a-fA-F]{2})", r"\\u00\1", raw)


class Link:
    def __init__(self, base: str = DEFAULT_BASE, timeout: float = 6.0):
        self.base = base.rstrip("/")
        self.timeout = timeout

    # ---------------- low level ----------------
    def _get(self, path: str) -> str:
        with urllib.request.urlopen(self.base + path, timeout=self.timeout) as r:
            return r.read().decode("latin1")

    def status(self) -> dict:
        return json.loads(self._get("/api/status"))

    def clear(self) -> None:
        self._get("/api/clear")

    def log(self) -> list:
        raw = self._get("/api/log")
        try:
            return json.loads(raw)
        except ValueError:
            return json.loads(_fix_json(raw))

    def send_hex(self, h: str) -> None:
        self._get("/api/sendhex?h=" + h)

    def send_ascii(self, s: str) -> None:
        self._get("/api/send?t=" + urllib.parse.quote(s, safe=""))

    # ---------------- protocol ----------------
    @staticmethod
    def frame(kind: str, addr: int, length: int, data: bytes = None) -> bytes:
        """Crea un frame: lettura (data None) o scrittura."""
        if data is None:
            s = "@%s%04XRB%02X!!\r" % (kind, addr, length)
        else:
            s = "@%s%04XWB%02X%s!!\r" % (kind, addr, length, data.hex().upper())
        return s.encode("ascii")

    @staticmethod
    def parse_response(raw: bytes):
        """Ritorna (kind, addr, op, length, data, status) da una risposta.

        Due formati:
          - dati:  @<tipo><addr4>W B<len2><dati hex><stato2>\\r
          - ACK:   @<tipo><addr4>\\x06<stato2>\\r   (risposta alle scritture; op='ACK')
        """
        s = raw.decode("latin1").strip("\r\n")
        if len(s) >= 9 and s[0] == "@" and s[6] == "\x06":
            kind = s[1]
            addr = int(s[2:6], 16)
            status = int(s[7:9], 16) if len(s) >= 9 and s[7:9].strip("\r\n ") else None
            return kind, addr, "ACK", 0, b"", status
        if len(s) < 13 or s[0] != "@" or s[7] != "B":
            raise ValueError("risposta non valida: %r" % raw)
        kind = s[1]
        addr = int(s[2:6], 16)
        op = s[6]
        length = int(s[8:10], 16)
        data = bytes.fromhex(s[10:10 + 2 * length])
        status = int(s[10 + 2 * length:12 + 2 * length], 16)
        return kind, addr, op, length, data, status

    def xfer(self, req: bytes, wait: float = 0.5) -> list:
        """Pulisce il log, manda il frame, aspetta e ritorna gli eventi del log."""
        self.clear()
        self.send_hex(req.hex().upper())
        time.sleep(wait)
        return self.log()

    def request(self, req: bytes, wait: float = 0.5, retries: int = 2):
        """Manda un frame e ritorna la prima risposta RX parsata (o None)."""
        for k in range(retries + 1):
            evs = self.xfer(req, wait)
            for e in evs:
                if e.get("dir") == "rx":
                    raw = bytes.fromhex(e["hex"])
                    try:
                        return self.parse_response(raw)
                    except ValueError:
                        continue
            time.sleep(0.15)
        return None

    def read(self, kind: str, addr: int, length: int, wait: float = 0.5, retries: int = 2) -> bytes:
        r = self.request(self.frame(kind, addr, length), wait=wait, retries=retries)
        if r is None:
            raise IOError("nessuna risposta a %s %04X len %d" % (kind, addr, length))
        k, a, op, ln, data, status = r
        if status != 0:
            raise IOError("stato %02X per %s %04X len %d" % (status, kind, addr, length))
        if ln != length:
            raise IOError("len risposta %d != %d" % (ln, length))
        return data

    def write(self, kind: str, addr: int, data: bytes, wait: float = 0.5, retries: int = 2):
        r = self.request(self.frame(kind, addr, len(data), data), wait=wait, retries=retries)
        if r is None:
            raise IOError("nessuna risposta (write) %s %04X" % (kind, addr))
        return r

    def dump(self, kind: str, start: int, size: int, chunk: int = 0x32, wait: float = 0.5,
             progress=None) -> bytes:
        """Legge size byte da start in blocchi da chunk (max 0x80)."""
        out = bytearray()
        addr = start
        while len(out) < size:
            n = min(chunk, size - len(out))
            data = self.read(kind, addr, n, wait=wait)
            out += data
            addr += n
            if progress:
                progress(addr, size)
        return bytes(out)


def _main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Link Omnicard via ESP32 (rs485_probe)")
    ap.add_argument("--base", default=DEFAULT_BASE, help="URL ESP32 (default %(default)s)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status")
    sub.add_parser("log")
    sub.add_parser("clear")

    p = sub.add_parser("read", help="legge un blocco: kind addr len (addr/len in hex o dec)")
    p.add_argument("kind")
    p.add_argument("addr", type=lambda x: int(x, 0))
    p.add_argument("length", type=lambda x: int(x, 0))
    p.add_argument("--wait", type=float, default=0.5)

    p = sub.add_parser("write", help="scrive un blocco: kind addr hexdata")
    p.add_argument("kind")
    p.add_argument("addr", type=lambda x: int(x, 0))
    p.add_argument("data")

    p = sub.add_parser("dump", help="dump di memoria: kind addr size file")
    p.add_argument("kind")
    p.add_argument("addr", type=lambda x: int(x, 0))
    p.add_argument("size", type=lambda x: int(x, 0))
    p.add_argument("file")
    p.add_argument("--chunk", type=lambda x: int(x, 0), default=0x32)
    p.add_argument("--wait", type=float, default=0.5)

    p = sub.add_parser("send", help="invia testo ASCII (+CR)")
    p.add_argument("text")

    a = ap.parse_args(argv)
    lk = Link(a.base)

    if a.cmd == "status":
        print(json.dumps(lk.status(), ensure_ascii=False))
    elif a.cmd == "log":
        for e in lk.log():
            print("%8.2f %s %s %r" % (e["t"] / 1000.0, e["dir"], e["hex"], e["ascii"]))
    elif a.cmd == "clear":
        lk.clear()
        print("ok")
    elif a.cmd == "read":
        d = lk.read(a.kind, a.addr, a.length, wait=a.wait)
        print(d.hex().upper())
        print("".join(chr(c) if 32 <= c < 127 else "." for c in d))
    elif a.cmd == "write":
        r = lk.write(a.kind, a.addr, bytes.fromhex(a.data))
        print("risposta:", r)
    elif a.cmd == "dump":
        def prog(addr, size):
            print("  %04X / %04X" % (addr, size), file=sys.stderr)
        d = lk.dump(a.kind, a.addr, a.size, chunk=a.chunk, wait=a.wait, progress=prog)
        with open(a.file, "wb") as f:
            f.write(d)
        print("scritti %d byte in %s" % (len(d), a.file))
    elif a.cmd == "send":
        lk.clear()
        lk.send_ascii(a.text + "\r" if not a.text.endswith("\r") else a.text)
        time.sleep(a.wait if hasattr(a, "wait") else 0.5)
        for e in lk.log():
            print("%8.2f %s %s %r" % (e["t"] / 1000.0, e["dir"], e["hex"], e["ascii"]))
    return 0


if __name__ == "__main__":
    sys.exit(_main())
