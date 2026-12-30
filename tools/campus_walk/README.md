# From a walk with a ruler to numbers for the trip exam

The trip exam guesses how high the steps in the concrete are, how wide the walk is and what stands on it. These scripts put measured numbers in
place of the guesses. NOT TESTED ON HARDWARE: every test here uses made-up sheets, made-up phone recordings and a pretended GPS receiver.

| You have | You run |
| --- | --- |
| The [measuring sheet](../../docs/survey/measuring-sheet.pdf), typed in | `python tools/campus_walk/survey.py --sheet sheet.pdf --out ~/campus-survey` |
| A photo of a sheet filled in by pen | `python tools/campus_walk/survey.py --blank answers.csv`, type it in, then `--sheet answers.csv` |
| Loose texts and photos | type them into a table as below, then `--notes notes.csv` |
| A GPS receiver and a laptop | `python tools/campus_walk/gps_log.py --port /dev/ttyACM0 --out ~/gps-there` |

They need `pip install pyyaml numpy pypdf`, and `pyserial` for a receiver. Add to `survey.py` what else there is: `--walk there.zip` (Sensor Logger's "CSV in Zip File",
may be given twice), `--pins pins.csv` (or a KML file), `--gps survey-gps.json`, and `--fix answers.csv` for a box that was wrong.

## What comes out

- `survey.json`: what the exam takes, with `bash exam/run.sh --survey ~/campus-survey/survey.json --out ~/exam-runs/survey`.
- `report.md`: read this first. It lists what still has to be asked, what was read with an assumption, and every height as it was written.

**The steps go into `survey.json` only when somebody looked at the whole walk and every step can be read.** The exam takes them in place of all its guessed
ones, so half a walk would look smoother than it is. Until then the program ends with 1, and the report says what to ask. Width and things on the
walk go in by themselves.

## Loose texts

One line per thing somebody wrote. The letters are those of the [map](../../docs/survey/route_survey_stops.png).

```csv
what,where,height,across,up_down,angle,width,side,free,words
step,20 m after C2,14,whole,up,0,,,,"bump 14mm all the way across 20m after C2"
step,B1,12/15/9,,down,,,,,left middle right at the ramp
nothing,C1,,,,,,,,smooth at C1
nothing,C2 to D1,,,,,,,,no bumps until D1
not measured,D1 to D2,,,,,,,,it was dark
checked,D2 to F,,,,,,,,every bump here has its own line
width,halfway D1 to D2,,,,,2.6,,,
bin,3 m before D2,,,,,,left,140,
drop,D1 to D2,9 cm,,,,,right,,the grass is 9 cm lower
```

- **nothing** is a measurement: somebody looked, and there is no step over 5 mm. **not measured**, or no line at all, is not.
- Whatever else stands in the first column, such as a crack or a hole, is a step and needs a height. A thing in the way has a `side` and `free` instead.
- **drop** is ground beside the walk that lies lower. It goes into the report, not into the exam. Over 8 cm is marked: in simulation the loaded cart can tip off
  about 10 cm backwards and 12 cm forwards when it meets the edge at an angle, and never off 8.
- `height` is in mm, or with its unit; `across` is whole, left or right; `free` is the walk left beside a thing, in cm; `width` is in m.
- `up_down` and the sides are as seen on the way to Calumet Hall. `where` may be a photo's latitude and longitude.

## The GPS logger

Carry the receiver along the whole route, once in each direction, each in a folder of its own. Type a letter and Enter at each stop, and end with Ctrl-C. A pulled plug or a full
stop of the laptop loses nothing: `--replay ~/gps-there/raw.nmea --out ~/again` makes the report again.

It is made for any receiver that speaks NMEA over USB. Its speed is that of the LG290P kit on the parts list, by the maker's page. The receiver
reaches centimetres only while it gets corrections over the internet, and **the logger sends it none**: another program has to. Without them the report says
so and makes no exam entries. A gap counts as long as the cart needs for its metres at the speed in `params/cart.yaml`, or as long as it took, whichever is longer; at the two
doors only the metres count.

## What such a walk does not say

Whether the receiver ever claims centimetres and is wrong, how the cart's casters take a real step, its grip and its brakes. One walk is one hour of one
day: satellites, trees and parked bicycles change.

## Files

`survey.py` puts everything together. `written.py` reads what people write ("1 1/2 in", "~14", "8%"), `notes.py` the loose texts, `phone.py` the recordings and pins,
`route_stops.py` has the letters in metres along the route, `boxes.py` names the sheet's boxes and `sheet.py` draws the sheet. The tests are
`tools/tests/test_campus_walk.py` and `tools/tests/test_gps_log.py`.
