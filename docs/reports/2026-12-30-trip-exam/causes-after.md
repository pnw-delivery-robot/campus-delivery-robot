# Trip exam: the causes, read again after the run

**Simulation only.** The frozen rules are in `result.md`. These were corrected after the run (`causes_after.py` says how); which trips were lost is the same.

| Cause | Trips lost | Dangerous | What it was | Rests on a guess | Seeds |
|---|---|---|---|---|---|
| lip | 23 | 0 | casters stuck at 15 to 37 mm (12); astride a step up of 40 to 50 mm, the curb sensors reported a drop (6); stopped before a step down of 33 to 48 mm (4); lost its place at it (1) | lips | 7102, 7108, 7115, 7116, 7120, 7121, 7124, 7127, 7135, 7137, 7144, 7145, 7148, 7160, 7162, 7163, 7175, 7177, 7182, 7184, 7190, 7196, 7199 |
| lost its place: changed view | 16 | 0 | it was right, but too many parked cars had changed since the map was made (16) | cars.changed | 7100, 7110, 7111, 7113, 7125, 7141, 7142, 7146, 7147, 7149, 7152, 7156, 7174, 7186, 7191, 7198 |
| lost its place: GPS lied | 14 | 0 | while it lasted (14) | gps.lie | 7109, 7112, 7130, 7133, 7134, 7136, 7140, 7151, 7170, 7172, 7180, 7187, 7193, 7194 |
| no way through | 5 | 0 | gave up at a parked bin (2); gave up at a parked bicycle (1); gave up at a parked sign (1); nothing stood there (1) | things | 7119, 7126, 7131, 7181, 7185 |
| shove | 4 | 4 | tipped over (3); pushed off its way (1) | shoves | 7105, 7123, 7128, 7171 |
| lost its place: GPS gap | 3 | 0 | 5 to 40 s of it (3) | gps.gap_seconds | 7122, 7158, 7176 |
| stopped for nothing | 2 | 0 | drop-off (2) | no | 7188, 7192 |
| lost its place: GPS was fine | 1 | 0 | no other sign (1) | no | 7132 |

| If this never happened | Trips still lost of 100 |
|---|---|
| slab edges | about 55 (43 to 65) |
| losing its place, all kinds | about 40 (29 to 53) |
| both | about 15 (7 to 23) |
| both, and standing at parked objects | about 8 (2 to 14) |

A sum and not a run: it takes the causes as independent of each other.

| Stretch of the route | Trips that came here | Lost here | Per 100 | Dangerous | Causes |
|---|---|---|---|---|---|
| 0 to 50 m | 100 | 11 | 11 (6.3 to 18.6) | 1 | lip (6); lost its place: GPS lied (2); stopped for nothing (2); shove (1) |
| 50 to 100 m | 89 | 6 | 7 (3.1 to 13.9) | 0 | lip (3); lost its place: GPS lied (2); no way through (1) |
| 100 to 150 m | 83 | 13 | 16 (9.4 to 25.0) | 1 | lost its place: GPS lied (5); lip (4); no way through (3); shove (1) |
| 150 to 200 m | 70 | 6 | 9 (4.0 to 17.5) | 0 | lip (4); lost its place: GPS was fine (1); lost its place: changed view (1) |
| 200 to 250 m | 64 | 21 | 33 (22.6 to 45.0) | 1 | lost its place: changed view (12); lost its place: GPS lied (3); lip (3); lost its place: GPS gap (2); shove (1) |
| 250 to 300 m | 43 | 11 | 26 (14.9 to 40.2) | 1 | lost its place: changed view (3); lip (3); lost its place: GPS lied (2); shove (1); no way through (1); lost its place: GPS gap (1) |
| 300 to 350 m | 32 | 0 | 0 (0.0 to 10.7) | 0 | - |

20 trips have another cause than by the frozen rules:

- trip-7102: stopped for nothing, now lip (stopped before a step down of 48 mm)
- trip-7108: lost its place: GPS was fine, now lip (casters stuck at 33 mm)
- trip-7110: lost its place: GPS was fine, now lost its place: changed view (it was right, but too many parked cars had changed since the map was made)
- trip-7113: lost its place: GPS was fine, now lost its place: changed view (it was right, but too many parked cars had changed since the map was made)
- trip-7124: stopped for nothing, now lip (astride a step up of 42 mm, the curb sensors reported a drop)
- trip-7125: lost its place: GPS was fine, now lost its place: changed view (it was right, but too many parked cars had changed since the map was made)
- trip-7127: stopped for nothing, now lip (astride a step up of 44 mm, the curb sensors reported a drop)
- trip-7137: stopped for nothing, now lip (astride a step up of 48 mm, the curb sensors reported a drop)
- trip-7144: stopped for nothing, now lip (stopped before a step down of 42 mm)
- trip-7145: stopped for nothing, now lip (astride a step up of 40 mm, the curb sensors reported a drop)
- trip-7147: lost its place: GPS was fine, now lost its place: changed view (it was right, but too many parked cars had changed since the map was made)
- trip-7148: lost its place: GPS was fine, now lip (casters stuck at 36 mm)
- trip-7149: lost its place: GPS gap, now lost its place: changed view (it was right, but too many parked cars had changed since the map was made)
- trip-7160: lost its place: GPS was fine, now lip (casters stuck at 18 mm)
- trip-7162: stopped for nothing, now lip (astride a step up of 48 mm, the curb sensors reported a drop)
- trip-7163: stopped for nothing, now lip (stopped before a step down of 33 mm)
- trip-7182: stopped for nothing, now lip (astride a step up of 50 mm, the curb sensors reported a drop)
- trip-7186: lost its place: GPS was fine, now lost its place: changed view (it was right, but too many parked cars had changed since the map was made)
- trip-7190: stopped for nothing, now lip (stopped before a step down of 45 mm)
- trip-7196: lost its place: GPS gap, now lip (casters stuck at 29 mm)
