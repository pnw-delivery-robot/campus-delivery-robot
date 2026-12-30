#!/usr/bin/env python3
"""Draws the measuring sheet: two pages for whoever walks from SULB to Calumet Hall, 5.5 x 11 in, as wide as a phone, and it prints.

    pip install reportlab
    python tools/campus_walk/sheet.py docs/survey/measuring-sheet.pdf

Its boxes can be typed in, and survey.py reads them. Look at the pages as pictures after a change: words can run into each other.
"""
from __future__ import annotations

import sys

import boxes
from reportlab.lib.colors import HexColor, white
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas
from route_stops import STOPS, latlon, route

W, H, M = 396, 792, 18                                 # points: the page and its margin
WIDE = W - 2 * M
INK, GREY, LINE, BAND, BLUE, RED, WOOD, GROUND = map(HexColor, ("#111111", "#555555", "#9a9a9a", "#efefef", "#0b57d0", "#c5221f", "#b07a3c", "#d4d4d4"))
PLAIN, BOLD = "Helvetica", "Helvetica-Bold"


class Sheet:
    """A canvas and how far down the page is used"""

    def __init__(self, path: str):
        self.c = canvas.Canvas(path, pagesize=(W, H), invariant=1)
        self.c.setTitle("Measuring sheet: SULB to Calumet Hall")
        self.y = H - M
        line = route()
        self.spot = {k: latlon(*line.at(s)) for k, s in STOPS.items()}

    def write(self, x: float, y: float, text: str, size: float = 9.5, font: str = PLAIN, color=INK) -> float:
        """-> where the text ends"""
        self.c.setFont(font, size)
        self.c.setFillColor(color)
        self.c.drawString(x, y, text)
        return x + stringWidth(text, font, size)

    def words(self, text: str, size: float = 9.5, gap: float = 3.0, color=INK, hang: float = 0, lead: float = 1.24) -> None:
        """A paragraph with **bold** in it. Punctuation right after bold words stays with them."""
        self.y -= size
        x, start, apart = M, M, False
        for i, part in enumerate(text.split("**")):
            font = BOLD if i % 2 else PLAIN
            for k, word in enumerate(part.split(" ")):
                if not word:
                    continue
                stuck = k == 0 and not apart
                space = 0 if x == start or stuck else size * .28
                if x + space + stringWidth(word, font, size) > W - M and not (stuck and len(word) == 1):
                    self.y -= size * lead
                    x = start = M + hang
                    space = 0
                x = self.write(x + space, self.y, word, size, font, color)
            apart = part.endswith(" ")
        self.y -= gap + size * .22

    def head(self, text: str, note: str = "") -> None:
        self.y -= 22
        self.c.setFillColor(INK)
        self.c.rect(M, self.y, WIDE, 17, stroke=0, fill=1)
        self.write(M + 5, self.y + 4.5, text, 11, BOLD, white)
        self.write(W - M - 5 - stringWidth(note, PLAIN, 9.5), self.y + 4.5, note, 9.5, PLAIN, white)
        self.y -= 3

    def box(self, name: str, x: float, w: float, h: float, tip: str) -> None:
        self.c.acroForm.textfield(name=name, tooltip=tip, x=x + 1, y=self.y - h + 1, width=w - 2, height=h - 2, fontSize=10, borderWidth=0,
                                  borderColor=None, fillColor=white, textColor=INK, forceBorder=False, fieldFlags="")

    def table(self, key: str, h: float) -> None:
        columns, rows, top, start = boxes.COLUMNS[key], boxes.LABELS[key], 24, self.y
        edges = [M]
        for *_, w in columns:
            edges.append(edges[-1] + w)
        self.c.setFillColor(BAND)
        self.c.rect(M, start - top, edges[-1] - M, top, stroke=0, fill=1)
        for x, (_, title, w) in zip(edges, columns):
            for i, part in enumerate(title.split("|")):
                self.write(x + (w - stringWidth(part, BOLD, 8.6)) / 2, start - (10 if "|" in title else 15) - 10 * i, part, 8.6, BOLD)
        self.y -= top
        for row, label in rows.items():
            self.label(label, edges[0], columns[0][2], h)
            for x, (name, title, w) in zip(edges[1:], columns[1:]):
                self.box(f"{key}.{row}.{name}", x, w, h, f"{label}: {title.replace('|', ' ')}")
            self.y -= h
        self.c.setStrokeColor(LINE)
        self.c.setLineWidth(.6)
        self.c.grid(edges, [start, *(self.y + i * h for i in range(len(rows), -1, -1))])
        self.y -= 4

    def label(self, text: str, x: float, w: float, h: float) -> None:
        at = self.y - h / 2 - 3.5
        if text not in STOPS:
            self.write(x + 4, at, text)
            return
        end = self.write(x + 4, at, text, 10.5, BOLD, BLUE)
        self.c.setStrokeColor(BLUE)
        self.c.setLineWidth(.6)
        self.c.line(x + 4, at - 1.5, end, at - 1.5)
        lat, lon = self.spot[text]
        self.c.linkURL(f"https://www.google.com/maps/search/?api=1&query={lat:.6f},{lon:.6f}", (x, self.y - h, x + w, self.y), relative=0)
        self.write(end + 3, at, f"{STOPS[text]:g} m", 9, PLAIN, GREY)

    def step_picture(self) -> None:
        """The stick on the high side, and the gap under it"""
        c, x, y = self.c, W - M - 128, self.y - 50
        for color, box in ((GROUND, (x, y, 58, 22)), (GROUND, (x + 58, y, 70, 10)), (WOOD, (x + 14, y + 22, 100, 5))):
            c.setFillColor(color)
            c.rect(*box, stroke=0, fill=1)
        c.setStrokeColor(RED)
        c.setLineWidth(1.2)
        c.line(x + 76, y + 11, x + 76, y + 21)
        for tip, back in ((11, 3), (21, -3)):
            c.line(x + 76, y + tip, x + 73.5, y + tip + back)
            c.line(x + 76, y + tip, x + 78.5, y + tip + back)
        self.write(x + 82, y + 12.5, "this gap", 9, BOLD, RED)
        self.write(x + 14, y + 30, "stick", 8.5, PLAIN, GREY)
        self.write(x + 5, y + 7, "high side", 8.5, PLAIN, GREY)

    def line_to_write_on(self, name: str, title: str, x: float, w: float) -> None:
        end = self.write(x, self.y - 12, title, 9, PLAIN, GREY) + 3
        self.box(name, end, x + w - end - 4, 17, title)
        self.c.setStrokeColor(LINE)
        self.c.setLineWidth(.6)
        self.c.line(end, self.y - 16, x + w - 6, self.y - 16)


def first_page(s: Sheet) -> None:
    s.words("**SULB to Calumet Hall: measuring sheet**", 14, 2)
    s.words("Use the map with letters A to F. **Left and right are as you face Calumet Hall.** Type in the boxes, or print it and use a pen. "
            "Photos of the ground only: no people, faces or plates.", 9.8)
    x = M
    for name, title, w in boxes.ABOUT:
        s.line_to_write_on(f"about.{name}", title, x, w)
        x += w
    s.y -= 21
    at = s.y
    for part in ("**Measuring a step.** Lay the stick on the", "high side and measure the gap under it,", "in mm. Do it left, middle and right, about",
                 "55 cm wide in all. Write 0 where it's level."):
        s.words(part, 9.8, 0)
    end, s.y = s.y, at
    s.step_picture()
    s.y = end - 1
    s.head("1. First 20 minutes: ramps and doors")
    s.words("Tap a letter to open the spot in Maps. The map is a computer's guess, so a ramp may be a few metres away. "
            "**At B2 and C1 write \"flush\" if there's nothing.** Slope: phone level on the stick, along the way you walk.", gap=4)
    s.table("ramp", 18.5)
    s.words("Left, middle, right: the step at the ramp's bottom, or at the door. Up or down: as you walk to Calumet Hall.", 9, 0, GREY)
    s.head("2. Every other step over 5 mm")
    s.words("Where: the last letter you passed, and metres past it (a big step is about 0.75 m). Angle: 0 if the edge runs straight "
            "across the walk. Slope before: only for steps over 15 mm.", gap=4)
    s.table("step", 18.5)
    s.words("More than 12? Go on in a note, in the same order.", 9, 0, GREY)
    s.line_to_write_on(boxes.CHECKED, "Did you check the whole walk for steps? Yes, or as far as:", M, WIDE)
    s.y -= 17


def second_page(s: Sheet) -> None:
    s.head("3. Width and side tilt")
    s.words("Tape straight across the walk. Tilt: phone level on the stick, across the walk.", gap=4)
    s.table("width", 16.5)
    s.head("4. Always in the way, and narrow spots")
    s.words("Bins, signs, benches, posts, walls. Free walk: from the thing to the other edge of the walk.", gap=4)
    s.table("thing", 16.5)
    s.words("Loose ground, grates, puddles (what, last letter, metres past it):", gap=2)
    for name in boxes.LOOSE:
        s.c.setStrokeColor(LINE)
        s.c.rect(M, s.y - 16.5, WIDE, 16.5, stroke=1, fill=0)
        s.box(name, M, WIDE, 16.5, "Loose ground, grates, puddles")
        s.y -= 16.5
    s.y -= 4
    apps = {"Sensor Logger": (
        "1. Turn on **Location, Accelerometer, Gyroscope, Gravity** and **Barometer** (skip any your phone lacks).",
        "2. In your phone's settings, set its location to **Always** (Android: Allow all the time), with precise location on.",
        "3. In the app's settings, turn on **Standardise Units & Frame**.",
        "4. Start at door A. Hold the phone flat, top edge forward. At each letter stand still for 10 seconds, tap the **pencil** and type the letter.",
        "5. Stop at door F. Make a second recording on the way back.",
        "6. Open each recording, tap **Export**, choose **CSV in Zip File**, and send both zips."), "Scaniverse": (
        "1. When it asks, choose **Classic**. It needs no account.",
        "2. New Scan, **Mesh**. Medium size for a ramp, small for a step. No Mesh on your phone? Use **Splat**.",
        "3. Lay the ruler beside it, press record, and walk slowly around it. Move the phone, don't just turn it.",
        "4. Process with **Area** for a ramp, **Detail** for a step.",
        "5. Name it with the letter. Share, Export Model, **OBJ** (for a Splat, **PLY**), and send the file.")}
    for app, steps in apps.items():
        s.head(app, "free, iPhone and Android")
        for text in steps:
            s.words(text, gap=.6, hang=11, lead=1.2)


def main(path: str) -> None:
    s = Sheet(path)
    first_page(s)
    left = s.y - M
    s.c.showPage()
    s.y = H - M + 5
    second_page(s)
    if min(left, s.y - M) < 0:
        raise SystemExit("the words run off the page")
    s.c.save()


if __name__ == "__main__":
    main(sys.argv[1])
