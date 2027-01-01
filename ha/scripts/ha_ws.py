"""Minimal pure-stdlib Home Assistant WebSocket client (for scripts on HA host)."""
import base64
import json
import os
import socket
import struct


class HAWebSocket:
    def __init__(self, host='127.0.0.1', port=8123, token=None, timeout=15):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        req = ("GET /api/websocket HTTP/1.1\r\nHost: %s:%d\r\nUpgrade: websocket\r\n"
               "Connection: Upgrade\r\nSec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n" % (host, port, key))
        self.sock.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            buf += self.sock.recv(1024)
        self._buf = b""
        self._id = 0
        msg = self.recv_json()
        if msg.get("type") == "auth_required":
            self.send_json({"type": "auth", "access_token": token})
            msg = self.recv_json()
            if msg.get("type") != "auth_ok":
                raise RuntimeError("auth failed: %s" % msg)
        elif msg.get("type") != "auth_ok":
            raise RuntimeError("unexpected: %s" % msg)

    def _recv_exact(self, n):
        while len(self._buf) < n:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("socket closed")
            self._buf += chunk
        out, self._buf = self._buf[:n], self._buf[n:]
        return out

    def _read_frame(self):
        h = self._recv_exact(2)
        opcode = h[0] & 0x0F
        masked = h[1] & 0x80
        ln = h[1] & 0x7F
        if ln == 126:
            ln = struct.unpack(">H", self._recv_exact(2))[0]
        elif ln == 127:
            ln = struct.unpack(">Q", self._recv_exact(8))[0]
        mask = self._recv_exact(4) if masked else None
        payload = self._recv_exact(ln)
        if mask:
            payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        return opcode, payload

    def _send_frame(self, opcode, data=b""):
        if isinstance(data, str):
            data = data.encode("utf-8")
        mask = os.urandom(4)
        hdr = bytearray([0x80 | opcode])
        ln = len(data)
        if ln < 126:
            hdr.append(0x80 | ln)
        elif ln < 65536:
            hdr.append(0x80 | 126)
            hdr += struct.pack(">H", ln)
        else:
            hdr.append(0x80 | 127)
            hdr += struct.pack(">Q", ln)
        hdr += mask
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        self.sock.sendall(bytes(hdr) + masked)

    def send_json(self, obj):
        self._send_frame(0x1, json.dumps(obj))

    def recv_json(self):
        while True:
            opcode, payload = self._read_frame()
            if opcode == 0x1:
                return json.loads(payload.decode("utf-8"))
            if opcode == 0x8:
                raise ConnectionError("ws closed by server")
            if opcode == 0x9:
                self._send_frame(0xA, payload)

    def cmd(self, msg_type, **extra):
        self._id += 1
        my = self._id
        m = {"id": my, "type": msg_type}
        m.update(extra)
        self.send_json(m)
        while True:
            r = self.recv_json()
            if r.get("id") == my:
                if not r.get("success", False):
                    raise RuntimeError("ws error %s: %s" % (msg_type, r.get("error")))
                return r.get("result")

    def close(self):
        try:
            self._send_frame(0x8, b"")
        except Exception:  # noqa: BLE001
            pass
        try:
            self.sock.close()
        except Exception:  # noqa: BLE001
            pass
