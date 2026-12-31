"""A fake RoboClaw at byte level: packets, CRC, its own timeout, a crude pair of motors. Its behaviour is OUR READING of the manual."""
import math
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
        self.bridge = [1, 1]                                    # -1: encoder reversed, speed control runs away; 'short': full voltage whatever is asked
        self.stuck_amps = [None, None]; self.wobble = 0.0       # a live sensor never reads the same for long
        self.dead = [False, False]; self.enc_dead = [False, False]; self.enc_reversed = [False, False]; self.timed_out = False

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
            if cmd not in self.ignore: self.carry_out(cmd, b[2:-2])
            if not self.no_ack: self.out = b"\xff"
            return
        if cmd in self.hides: return
        r = self.answer(cmd)
        r += struct.pack(">H", crc16(bytes(b[:2]) + r))
        if self.rng and self.rng.random() < self.corrupt: r = bytes([r[0] ^ 1]) + r[1:]
        self.out = r
    hides = frozenset()                                 # reads that it never answers
    logic_volts = None                                  # V at its own supply; None: the same as the motors'
    def carry_out(self, cmd, p):
        if cmd == 14: self.timeout = p[0]
        elif cmd in (133, 134): self.limit[cmd - 133] = struct.unpack(">II", p)[0]
        elif cmd == 40: a, x, y = struct.unpack(">Iii", p); self.accel, self.target, self.timed_out = a, [x, y], False
        elif cmd == 34: self.target, self.timed_out = [0.0, 0.0], False; self.bridge = [1 if b == -1 else b for b in self.bridge]     # duty 0: no speed control left to fool
        elif cmd == 94: self.saved_timeout = self.timeout
    def answer(self, cmd):
        return {15: lambda: bytes([self.timeout]), 135: lambda: struct.pack(">II", self.limit[0], 0), 136: lambda: struct.pack(">II", self.limit[1], 0),
                24: lambda: struct.pack(">H", round(self.volts * 10)), 25: lambda: struct.pack(">H", round((self.volts if self.logic_volts is None else self.logic_volts) * 10)), 49: lambda: struct.pack(">hh", *(round(a * 100) for a in self.shown())),
                48: lambda: struct.pack(">hh", *(round(32767 * max(-1.0, min(1.0, x))) for x in self.duty())),
                78: lambda: struct.pack(">II", *(int(e) & 0xFFFFFFFF for e in self.enc)),
                90: lambda: struct.pack(">I" if self.status_bytes == 4 else ">H", self.status)}[cmd]()

    def power_cycle(self): self.timeout, self.limit, self.target = self.saved_timeout, [0, 0], [0, 0]

    # a motor of 1.3 ohm and 13.9 V per m/s; 3305 counts per m
    def back_emf(self, i): return 13.9 * self.speed[i] / 3305
    def real_amps(self):
        return [a if b == 1 else ((1 if b == "short" else math.copysign(1, self.target[i])) * self.volts - self.back_emf(i)) / 1.3 for i, (a, b) in enumerate(zip(self.amps, self.bridge))]
    def shown(self): self.wobble = 0.03 - self.wobble; return [a + self.wobble if s is None else s for a, s in zip(self.real_amps(), self.stuck_amps)]
    def duty(self):
        """What the RoboClaw believes it gives. Speed control asks for less when the wheel is too fast."""
        return [(a * 1.3 + self.back_emf(i)) / self.volts if b == 1 else math.copysign(1, self.target[i]) if b == -1 else (self.target[i] / 3305 * 13.9 + 40 * (self.target[i] - self.speed[i]) / 3305) / self.volts
                for i, (a, b) in enumerate(zip(self.amps, self.bridge))]

    def step(self, dt):
        self.now += dt
        if self.timeout and self.now - self.last_rx > self.timeout / 10: self.target, self.timed_out = [0, 0], True
        for i in (0, 1):
            goal = 0.0 if self.dead[i] else self.target[i] if self.bridge[i] == 1 else 2775 if self.bridge[i] == "short" else math.copysign(2775, self.target[i])     # 0.84 m/s
            d = self.accel * dt
            self.speed[i] += max(-d, min(d, goal - self.speed[i]))
            if not self.enc_dead[i]: self.enc[i] += self.speed[i] * dt * (-1 if self.enc_reversed[i] else 1)
