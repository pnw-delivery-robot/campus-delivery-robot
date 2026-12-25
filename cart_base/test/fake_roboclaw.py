"""A fake RoboClaw at byte level: packets, CRC, its own timeout, a crude pair of motors. Its behaviour is OUR READING of the manual."""
import struct

from cart_base.roboclaw_core import crc16


class FakeRoboClaw:
    def __init__(self, status_bytes=4, reads_feed_timeout=True, saved_timeout=0):
        self.now = self.last_rx = 0.0
        self.status_bytes, self.reads_feed_timeout = status_bytes, reads_feed_timeout
        self.saved_timeout = self.timeout = saved_timeout       # factory: 0 = off
        self.limit, self.target, self.speed, self.enc = [0, 0], [0.0, 0.0], [0.0, 0.0], [0.0, 0.0]
        self.amps, self.volts, self.status, self.accel = [0.6, 0.6], 13.0, 0, 7000
        self.out, self.log = b"", []
        self.unplugged = self.mute = self.no_ack = False
        self.corrupt = 0.0; self.rng = None
        self.ignore = set()             # commands it acknowledges but does not carry out
        self.dead = [False, False]; self.enc_dead = [False, False]; self.timed_out = False

    # port side
    def flush_input(self): self.out = b""
    def read(self, n):
        if self.unplugged: raise OSError("no device")
        r, self.out = self.out[:n], self.out[n:]
        return r
    def write(self, b):
        if self.unplugged: raise OSError("no device")
        cmd, sets = b[1], len(b) > 2
        if self.mute: return
        if self.rng and self.rng.random() < self.corrupt: b = b[:-1] + bytes([b[-1] ^ 0x55])
        if sets and crc16(b[:-2]) != struct.unpack(">H", b[-2:])[0]: return      # invalid packet: no reply
        if sets or self.reads_feed_timeout: self.last_rx = self.now
        self.log.append((self.now, cmd, b[2:-2]))
        if sets:
            p = b[2:-2]
            if cmd not in self.ignore:
                if cmd == 14: self.timeout = p[0]
                elif cmd in (133, 134): self.limit[cmd - 133] = struct.unpack(">II", p)[0]
                elif cmd == 40: a, x, y = struct.unpack(">Iii", p); self.accel, self.target, self.timed_out = a, [x, y], False
                elif cmd == 94: self.saved_timeout = self.timeout
            if not self.no_ack: self.out = b"\xff"
            return
        r = {15: lambda: bytes([self.timeout]), 135: lambda: struct.pack(">II", self.limit[0], 0), 136: lambda: struct.pack(">II", self.limit[1], 0),
             24: lambda: struct.pack(">H", round(self.volts * 10)), 49: lambda: struct.pack(">hh", *(round(a * 100) for a in self.amps)),
             78: lambda: struct.pack(">II", *(int(e) & 0xFFFFFFFF for e in self.enc)),
             90: lambda: struct.pack(">I" if self.status_bytes == 4 else ">H", self.status)}[cmd]()
        r += struct.pack(">H", crc16(bytes(b[:2]) + r))
        if self.rng and self.rng.random() < self.corrupt: r = bytes([r[0] ^ 1]) + r[1:]
        self.out = r

    def power_cycle(self): self.timeout, self.limit, self.target = self.saved_timeout, [0, 0], [0, 0]

    def step(self, dt):
        self.now += dt
        if self.timeout and self.now - self.last_rx > self.timeout / 10: self.target, self.timed_out = [0, 0], True
        for i in (0, 1):
            goal = 0.0 if self.dead[i] else self.target[i]
            d = self.accel * dt
            self.speed[i] += max(-d, min(d, goal - self.speed[i]))
            if not self.enc_dead[i]: self.enc[i] += self.speed[i] * dt
