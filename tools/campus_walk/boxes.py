"""The boxes of the measuring sheet: sheet.py draws them, survey.py reads them. A box is called table.row.column, such as ramp.B1.left."""
from __future__ import annotations

MM = [("left", "Left|mm", 33), ("middle", "Middle|mm", 35), ("right", "Right|mm", 33), ("up_down", "Up or|down?", 37)]
WHERE = [("stop", "Last|letter", 36), ("metres", "Metres|past it", 38)]
ABOUT = [("name", "Name", 104), ("date", "Date", 74), ("phone", "Phone", 96), ("weather", "Weather", 86)]

# table -> its columns (name, heading with | between two lines, width in points); the first one holds the row's label and is no box
COLUMNS = {
    "ramp": [("", "Spot", 58), ("what", "Ramp, step|or flush?", 66), *MM, ("steepest", "Steepest|slope, °", 49), ("bottom", "Bottom|slope, °", 49)],
    "step": [("", "No.", 24), *WHERE, *MM, ("angle", "Angle|°", 36), ("slope", "Slope|before, °", 50), ("photo", "Photo|no.", 38)],
    "width": [("", "Spot", 142), ("width", "Clear|width, m", 72), ("tilt", "Side|tilt, °", 72), ("low", "Low side,|L or R", 74)],
    "thing": [("", "No.", 24), ("what", "What", 112), *WHERE, ("side", "On your|L or R", 44), ("free", "Free walk|left, cm", 58), ("photo", "Photo|no.", 48)],
}
LABELS = {                                             # row -> what the sheet calls it; a letter of the map gets its metres
    "ramp": {k: k for k in ("A", "B1", "B2", "C1", "C2", "E1", "E2", "F")},
    "step": {str(n): str(n) for n in range(1, 13)},
    "width": {"A_door": "Door at A, opening", "C2": "C2", "C2-D1": "Halfway, C2 to D1", "D1": "D1", "D1-D2": "Halfway, D1 to D2", "D2": "D2",
              "D2-D3": "Halfway, D2 to D3", "D3": "D3", "E2": "E2", "F_door": "Door at F, opening"},
    "thing": {str(n): str(n) for n in range(1, 8)},
}
LOOSE = ("loose.1.text", "loose.2.text")
CHECKED = "checked.steps"
MORE = "checked.more"                                  # not on the sheet: is there a note with more steps than its rows? For a table that corrects a sheet
ROWS = tuple([f"about.{name}" for name, *_ in ABOUT] + [f"{t}.{row}.{name}" for t, rows in LABELS.items() for row in rows for name, *_ in COLUMNS[t][1:]]
             + [CHECKED, *LOOSE])
