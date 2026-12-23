#!/usr/bin/env python3
"""Minimal GDB Remote Serial Protocol (RSP) client for melonDS.

melonDS GDB stub ports (from ~/.config/melonDS/melonDS.toml):
  ARM9: localhost:3333   ARM7: localhost:3334

Usage:
  python3 tools/rsp_client.py query [port]     '?' halt-state query (NO halt)
  python3 tools/rsp_client.py read <addr> <n> [port]   hex-dump memory
  python3 tools/rsp_client.py reg [port]       read registers
  python3 tools/rsp_client.py cont <secs> [port]   run N secs, then detach

Safety rules (learned 2026-12-23, froze melonDS twice):
  - ALWAYS detach ('D') in finally, even on error, so the CPU resumes.
  - melonDS sends '+' ack BEFORE the '$T...' stop-reply packet; parse both.
  - Never leave a half-consumed packet on the socket.
"""
import socket
import sys
import time


class RSP:
    def __init__(self, host, port, timeout=5.0):
        self.s = socket.create_connection((host, port), timeout=timeout)
        self.s.settimeout(timeout)

    @staticmethod
    def _csum(data):
        return sum(data) & 0xFF

    def _read_pkt(self):
        """Read one $...#cc packet, skipping leading + / - acks."""
        while True:
            b = self.s.recv(1)
            if not b:
                raise ConnectionError("connection closed")
            if b in (b"+", b"-"):
                continue
            if b == b"$":
                break
        body = b""
        while True:
            b = self.s.recv(1)
            if not b:
                raise ConnectionError("connection closed")
            if b == b"#":
                break
            body += b
        csum = self.s.recv(2)
        if int(csum, 16) != self._csum(body):
            raise IOError("checksum mismatch: got %s want %02x" % (csum, self._csum(body)))
        return body

    def send(self, pkt, retries=3):
        """Send packet, wait for '+' ack, return response body."""
        wire = b"$" + pkt + b"#" + ("%02x" % self._csum(pkt)).encode()
        for _ in range(retries):
            self.s.sendall(wire)
            deadline = time.time() + 5.0
            while time.time() < deadline:
                b = self.s.recv(1)
                if not b:
                    raise ConnectionError("connection closed")
                if b == b"+":
                    return self._read_pkt()
                if b == b"-":
                    break  # nak -> resend
        raise IOError("no ack after retries")

    def interrupt(self):
        """Send Ctrl-C; melonDS replies '+' then '$T02...#cc'. Return stop reply."""
        self.s.sendall(b"\x03")
        deadline = time.time() + 5.0
        while time.time() < deadline:
            b = self.s.recv(1)
            if not b:
                raise ConnectionError("connection closed")
            if b == b"$":
                body = b""
                while True:
                    b2 = self.s.recv(1)
                    if not b2:
                        raise ConnectionError("connection closed")
                    if b2 == b"#":
                        break
                    body += b2
                self.s.recv(2)          # checksum
                self.s.sendall(b"+")   # ack the stop reply
                return body.decode(errors="replace")
            # '+' or other stray chars: keep waiting for '$'
        raise IOError("no stop reply after interrupt")

    def detach(self):
        """Best-effort detach so the emulator resumes."""
        try:
            self.s.settimeout(2.0)
            self.send(b"D", retries=1)
        except Exception:
            pass
        try:
            self.s.close()
        except Exception:
            pass


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(2)
    cmd = args[0]
    port = 3333
    if cmd == "query":
        pass
    elif cmd in ("read", "reg", "cont"):
        port = int(args[-1]) if args[-1].isdigit() and len(args) > 2 else 3333

    rsp = RSP("localhost", port)
    try:
        if cmd == "query":
            # '?' asks halt state WITHOUT halting the CPU. Safest probe.
            resp = rsp.send(b"?", retries=1)
            print("halt-state reply:", resp.decode(errors="replace"))
        elif cmd == "read":
            addr = int(args[1], 16)
            n = int(args[2])
            rsp.interrupt()
            pkt = rsp.send(b"m%08x,%02x" % (addr, n))
            data = bytes.fromhex(pkt)
            for i in range(0, len(data), 16):
                chunk = data[i:i + 16]
                print("%08x: %s  |%s|" % (
                    addr + i,
                    " ".join("%02x" % b for b in chunk),
                    "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)))
        elif cmd == "reg":
            rsp.interrupt()
            for reg in ("g", "p0", "p1", "p2", "p3", "p4", "p5", "p6",
                        "p7", "p8", "p9", "p10", "p11", "p12", "p13",
                        "p14", "p15", "p16"):
                try:
                    print("%s = %s" % (reg, rsp.send(reg.encode())))
                except Exception as e:
                    print("%s: %s" % (reg, e))
        elif cmd == "cont":
            secs = float(args[1])
            rsp.interrupt()
            rsp.send(b"c")
            time.sleep(secs)
            rsp.interrupt()
        else:
            print("unknown command:", cmd)
            sys.exit(2)
    finally:
        rsp.detach()  # ALWAYS resume the emulator


if __name__ == "__main__":
    main()