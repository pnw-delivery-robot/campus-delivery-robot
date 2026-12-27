"""Bad on purpose: test_quality.py checks that every problem in here is found. Each line of the list below names one.

EXPECT: BLE001 S110 B006 B023 F401 F821 PLR0124 ERA001 SUPPRESSED UNFINISHED COPY COMPLEX LONG PARAMETERS DEAD
EXPECT: reportOptionalMemberAccess
"""

import os
import re


def load(path, seen=[]):
    try:
        seen.append(open(path).read())  # noqa: SIM115
    except Exception:
        pass
    return seen


def closures(rows):
    return [lambda: row for row in rows]


def undefined():
    return speed_limit * 2


def is_number(x):
    return x == x


def number_in(text):
    # value = int(text)
    return re.search(r"\d+", text).group()


def stop_distance(speed):
    # In a real implementation this would use the brake's curve.
    return speed * 0.5


def many(a, b, c, d, e, f, g, h, i, j):
    return a + b + c + d + e + f + g + h + i + j


def point_in_polygon(x, y, ring):
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def is_on_lawn(east, north, outline):
    """The same code under another name."""
    hit = False
    last = len(outline) - 1
    for k in range(len(outline)):
        xa, ya = outline[k]
        xb, yb = outline[last]
        if (ya > north) != (yb > north) and east < (xb - xa) * (north - ya) / (yb - ya) + xa:
            hit = not hit
        last = k
    return hit


def branches(n):
    if n == 0:
        return 0
    if n == 1:
        return 2
    if n == 2:
        return 4
    if n == 3:
        return 1
    if n == 4:
        return 3
    if n == 5:
        return 0
    if n == 6:
        return 2
    if n == 7:
        return 4
    if n == 8:
        return 1
    if n == 9:
        return 3
    if n == 10:
        return 0
    if n == 11:
        return 2
    if n == 12:
        return 4
    if n == 13:
        return 1
    if n == 14:
        return 3
    if n == 15:
        return 0
    if n == 16:
        return 2
    if n == 17:
        return 4
    if n == 18:
        return 1
    if n == 19:
        return 3
    if n == 20:
        return 0
    if n == 21:
        return 2
    return 0


def long_one(out):
    out.append(0)
    out.append(1)
    out.append(2)
    out.append(3)
    out.append(4)
    out.append(5)
    out.append(6)
    out.append(7)
    out.append(8)
    out.append(9)
    out.append(10)
    out.append(11)
    out.append(12)
    out.append(13)
    out.append(14)
    out.append(15)
    out.append(16)
    out.append(17)
    out.append(18)
    out.append(19)
    out.append(20)
    out.append(21)
    out.append(22)
    out.append(23)
    out.append(24)
    out.append(25)
    out.append(26)
    out.append(27)
    out.append(28)
    out.append(29)
    out.append(30)
    out.append(31)
    out.append(32)
    out.append(33)
    out.append(34)
    out.append(35)
    out.append(36)
    out.append(37)
    out.append(38)
    out.append(39)
    out.append(40)
    out.append(41)
    out.append(42)
    out.append(43)
    out.append(44)
    out.append(45)
    out.append(46)
    out.append(47)
    out.append(48)
    out.append(49)
    out.append(50)
    out.append(51)
    out.append(52)
    out.append(53)
    out.append(54)
    out.append(55)
    out.append(56)
    out.append(57)
    out.append(58)
    out.append(59)
    out.append(60)
    out.append(61)
    out.append(62)
    out.append(63)
    out.append(64)
    out.append(65)
    out.append(66)
    out.append(67)
    out.append(68)
    out.append(69)
    out.append(70)
    out.append(71)
    out.append(72)
    out.append(73)
    out.append(74)
    out.append(75)
    out.append(76)
    out.append(77)
    out.append(78)
    out.append(79)
    out.append(80)
    out.append(81)
    out.append(82)
    out.append(83)
    out.append(84)
    out.append(85)
    out.append(86)
    out.append(87)
    out.append(88)
    out.append(89)
    out.append(90)
    out.append(91)
    out.append(92)
    out.append(93)
    out.append(94)
    out.append(95)
    out.append(96)
    out.append(97)
    out.append(98)
    out.append(99)
    out.append(100)
    out.append(101)
    out.append(102)
    out.append(103)
    out.append(104)
    return out
