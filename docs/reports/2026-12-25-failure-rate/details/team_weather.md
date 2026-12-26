# Weather and heat: how often wind, pushes and wet ground really happen

**Verdict.** The simulators meet strong gusts and pushes far too often: a gust over 18 m/s at the cart belongs in about 0.05 % of 12-minute trips, not 11 % of runs. But a real shove is stronger than what we simulate: 200 N peak and 50 N.s, against 30 to 60 N. Push chances rest on thin data.

## Wind (Gary airport, 249,461 observations, plus daytime tables)

| At the airport, 10 m, mean wind | All year | Daytime | Jan | Apr | Jul | Oct |
|---|---|---|---|---|---|---|
| over 8.9 m/s, % | 2.9 | 3.4 | 4.0 | 5.1 | 0.6 | 2.5 |

| Chance per 12-min trip of a gust at the cart, % | over 10 | over 12 | over 15 | over 18 | over 25 m/s |
|---|---|---|---|---|---|
| Old simulation (per run) | 30 | 30 | 23 | 11 | 0 |
| Any day of the year | 4.5 | 1.6 | 0.3 | 0.05 | 0.0005 |
| Same, beside a bad corner | 18 | 9 | 2.9 | 0.8 | 0.04 |
| Same, windier Midway | 8.4 | 3.5 | 0.8 | 0.2 | 0.005 |
| Allowed day | 1.3 | 0.2 | 0.006 | 0.0002 | about 0 |
| Allowed day, bad corner | 11 | 3.7 | 0.5 | 0.04 | about 0 |

Allowed day = the airport shows mean 8 m/s (18 mph) or less and gust 12 m/s (27 mph) or less, no storm watch, dry, 0 to 26 C, daylight. Wind alone allows 91 % of daytime hours. This card is a proposal.

**Conversion.** Gust = mean x 1.55 (1.45 to 1.65) for 12 minutes. From 10 m to 0.5 m the mean falls to 0.48 (0.35 to 0.57), a gust to about 0.65 (0.45 in shelter, 1.0 at a corner). The bad corner uses 0.7 to 1.3, assumed. This is the largest uncertainty; walking the route with a wind meter would narrow it.

**Check.** The formula gives about 0.2 % of daytime hours with an airport gust over 45 mph. An old Illinois report counts 1.3 to 2.3 such days a year at Midway: same order. I found no table of measured gusts.

## Pushes

| Event | Chance per trip | Size | Basis |
|---|---|---|---|
| Bump in passing | 2 % (0.2 to 6.7) | 20 to 90 N, 0.1 to 0.3 s | 12 zero-gap meetings in about 5,200 campus robot passes; 10 such spots a trip and usual force assumed |
| Leaning on it | 0.5 % | 20 to 150 N for 1 to 10 s | unknown, placeholder |
| Deliberate touch, mostly light | 1 % (0.1 to 3.3) | kick, grab | a maker says under 1 % of 100,000 trips; UK video shows 2 in 12 h |
| Hard shove | 0.1 % | 200 N peak, 50 N.s; steady two-hand push averages 460 N on good grip | size sourced, chance assumed |

**Worse than before:** by hand sum (assumed centre of mass 0.35 m up) about 11 N.s at 0.7 m tips the cart forward if its drive wheels hold. A hard shove brings four times that.

ISO/TS 15066 limits what a robot may do to people, not how hard people push. ISO 13482 and IEC push-test numbers were not readable; EN 17843 was not checked.

## Ground

| Ground | Days a year | Rubber grip |
|---|---|---|
| Rain, no snow | about 96 (26 %) | 0.45 to 0.80 (car tyres) |
| Snow on the ground, 1 inch or more | 46 (13 %) | 0.10 to 0.20 |
| Ice | not found | 0.03 to 0.10; shoes measured 0.08 wet, 0.20 dry |
| Wet leaves | about 21 wet days in Oct and Nov | 0.10 to 0.40; no small-wheel test found |

A path is wet in perhaps 10 % of trips (assumed).

## How to use it

1. `ranges_v3.yaml` has both scenarios. A run lasts 32 s but may stand for a 12-minute trip: say which, the chances differ about 4 to 20 times.
2. Report two numbers: failures with these chances, and what happens when a push or an 18 m/s gust is forced. Rare is not safe.
3. Failures will drop because the test changed, not because the cart improved. Say so.

**Not checked:** Lansing airport, hourly rain, real gusts on the campus.

Sources: all URLs are in the yaml; main ones [Gary wind](https://mesonet.agron.iastate.edu/sites/windrose.phtml?station=GYY&network=IN_ASOS), [campus robots](https://rosap.ntl.bts.gov/view/dot/67559/dot_67559_DS1.pdf), [push forces](https://pmc.ncbi.nlm.nih.gov/articles/PMC11543874/).
