# Where this process comes from

Researched 24 Dec 2026. **Read** = the source's text was opened, by us or by a
research agent. **Search** = seen only in a search summary; read it before
relying on it. **Ours** = our own judgement.

## How engineers do it

| What we took | Source | |
| --- | --- | --- |
| Clear up the task, find functions, look for principles, choose, split into modules, design them, integrate, document, and check against the requirements all the way through | VDI 2221:2019, as described in a [Cambridge paper](https://www.cambridge.org/core/product/37C2FB50A71936A0AA59E4595EE46FA9/core-reader). The standard itself is paid; only its [contents pages](https://m.vdi.de/fileadmin/pages/vdi_de/redakteure/richtlinien/inhaltsverzeichnisse/3091310.pdf) were read | Read |
| Prove each requirement by test, analysis, inspection or demonstration | [NASA Systems Engineering Handbook 5.3](https://www.nasa.gov/reference/5-3-product-verification/) | Read |
| What each review needs to start and to pass; requirements first, then a design expected to meet them, then one ready to build. Our gates 1, 3 and 4 are cut down from its tables | [NASA NPR 7123.1D](https://nodis3.gsfc.nasa.gov/displayDir.cfm?t=NPR&c=7123&s=1D), tables read in [this copy](https://explorers.larc.nasa.gov/APSMEX25/SMEX/pdf_files/NASA02_NPR_7123_1D.pdf) (1C is cancelled) | Read |
| One thought per requirement, a reason, no unmeasurable words, open values with an owner and a date | [NASA handbook, appendix C](https://www.nasa.gov/reference/appendix-c-how-to-write-a-good-requirement/) | Read |
| "Done right" is not "the right thing": try it in real use, by the people who will use it | [NASA handbook 5.4](https://www.nasa.gov/reference/5-4-product-validation/) | Read |
| Assemble from the bottom up and check each piece; write interfaces down from both sides; approved versions change only by approval | NASA handbook [5.2](https://www.nasa.gov/reference/5-2-product-integration/), [6.3](https://www.nasa.gov/reference/6-3-interface-management/), [6.5](https://www.nasa.gov/reference/6-5-configuration-management/) | Read |
| Sort demands from wishes; compare ideas at equal detail; never decide on the total score alone; clear, simple, safe | Gerhard Pahl's own chapter in a [Cambridge book](https://www-edc.eng.cam.ac.uk/sites/default/files/symposium_0.pdf), pp. 127-135 | Read |
| Requirements and proof run alongside the design, not after it | VDI 2206:2021, [V-model picture](https://www.vdi.de/fileadmin/pages/vdi_de/redakteure/richtlinien/dateien/VDI_2206_V-model_en.pdf) | Read |
| Judge a change's effect first, also on parts already made, then test and approve again | [ISO and IAF auditors' paper](https://committee.iso.org/files/live/sites/tc176/files/PDF%20APG%20New%20Disclaimer%2012-2023/ISO-TC%20176-TF_APG-Design%26Development.pdf) on ISO 9001:2015, since replaced by [ISO 9001:2026](https://www.dnv.com/ca/news/2026/ba_new-edition-of-the-quality-management-system-standard-iso-9001-released/). We claim neither | Read |
| Score ideas against a reference idea, combine good halves, beware the best "average" | [MIT 15.783J, concept selection](https://www.ocw.mit.edu/courses/15-783j-product-design-and-development-spring-2006/4a44d148fc00f946862177da626cb069_cls9_cncpt_sel_6.pdf) | Read |
| Teams: requirements, trade table, to-scale layout, prototype, preliminary then critical review | [FIRST Design 101](https://www.firstinspires.org/hubfs/web/program/frc/resources/design-101.pdf), [UT Austin solar car review guide](https://cloud.wikis.utexas.edu/wiki/spaces/LHRSOLAR/pages/216370070/Preliminary+Design+Review+Guidelines) | Read |
| FEA shows trends; know the loads first | [IMechE Formula Student](https://www.imeche.org/news/news-article/formula-student-fundamentals---part-3) | Read |
| High balance point and short wheelbase hurt a delivery robot; keep parts reachable; fix sensor places early | [delivery robot paper](https://journals.tu-dortmund.de/proc/article/download/1069/1038), [FRC 4099's mistakes](https://team-4099-wiki.readthedocs.io/en/latest/docs/history/learning-from-mistakes.html) | Read |
| Bolts in slotted rails shake loose; wedge-lock washers or thread locker held (one maker's test of its own rails) | [Vention](https://docs.vention.com/docs/anti-vibration-products-for-fasteners) | Read |

## Standards and numbers

| What we took | Source | |
| --- | --- | --- |
| An emergency stop must not create a new danger; letting the button out must not start the machine | [ISO 13850, free sample](https://cdn.standards.iteh.ai/samples/59970/06ad76004ab746ff90b82cf44a8b0752/ISO-13850-2015.pdf), 4.1.1 | Read |
| Danger designed out first, then guarded, then warned about | [EU machinery directive, annex I 1.1.2](https://www.legislation.gov.uk/eudr/2006/42/annex/I) | Read |
| Finger gap 25 mm, or 4 mm and less | [BG ETEM](https://medien.bgetem.de/medienportal/artikel/UzA0NC1F/@@download/download); [ISO 13854, free sample](https://cdn.standards.iteh.ai/samples/66459/46ce3b47790e4526802912dbbd921354/ISO-13854-2017.pdf) | Read |
| RPLIDAR C1: screws at most 4 mm deep, -10 to 40 C, 10 turns a second | [Slamtec datasheet](https://files.waveshare.com/wiki/RPLIDAR-C1/SLAMTEC_rplidar_datasheet_C1_v1.0_en.pdf) | Read |
| OAK-D Lite: about 40 C air temperature at most | [Luxonis](https://docs.luxonis.com/hardware/platform/environmental-specifications/operating-temperature.md) | Read |
| Loctite 243 can crack thermoplastics | [Henkel datasheet](https://datasheets.tdx.henkel.com/LOCTITE-243-SG-en_GL.pdf) | Read |
| T-nuts: M5 5 N.m, M4 2.5 N.m. MISUMI gives 6.8 for some M5 (search only) | [Bosch Rexroth](https://files.valinonline.com/userfiles/documents/bosch-rexroth-fasteners-t-nuts.pdf) | Read |
| A "2020" rail with a 5 mm slot; Rexroth's is 6 mm (search only) | [RS PRO](https://docs.rs-online.com/ac84/A700000008975958.pdf) | Read |
| Thread in the hole: steel 1x, aluminium 2x the diameter | [Nord-Lock](https://www.nord-lock.com/insights/bolting-tips/2015/the-experts-thread-engagement-in-a-tapped-hole/) | Read |
| Clearance holes M3 3.6, M4 4.8, M5 5.8 mm (coarse) | [chart quoting ISO 273](https://www.albanycountyfasteners.com/media/6b/b8/g0/1764944339/clearance-hole-chart.pdf) | Read |
| ASA on an industrial printer: 32.8 MPa in the layers | [Stratasys](https://pocc.techpark.uconn.edu/wp-content/uploads/sites/2880/2020/10/MDS_FDM_ASA_0920a.pdf) | Read |
| ASA filament across the layers: 9.4 MPa, the low value we use | [AzureFilm](https://azurefilm.com/wp-content/uploads/2024/04/TDS-ASA-Prime.pptx.pdf) | Search |
| Three meshes; sharp inside corners never settle | [NAFEMS](https://www.nafems.org/publications/knowledge-base/the-importance-of-mesh-convergence-part-1/) | Read |
| Part-count questions; a small FMEA | [Boothroyd Dewhurst](https://www.dfma.com/resources/part-consolidation.asp), [Quality Digest](https://www.qualitydigest.com/node/33390/) | Read |
| ISO 2768-1 replaced in November 2026 by ISO 2768:2026, so drawings carry numbers | [DIN Media](https://www.dinmedia.de/en/standard/iso-2768/408395688) | Read |
| Indiana's rules for delivery devices | [IC 9-21-11.5-5](https://codes.findlaw.com/in/title-9-motor-vehicles/in-code-sect-9-21-11-5-5/), read by a research agent; the site refused our second look | Read once |

## How good CAD models are built

| What we took | Source | |
| --- | --- | --- |
| A file imported into Onshape has shapes but no build history; the team can still move and change faces | Onshape help: [importing files](https://cad.onshape.com/help/Content/Document/importing_files.htm), [move face](https://cad.onshape.com/help/Content/PartStudio/move_face.htm) | Read |
| Decide what must stay true when a size changes | [CadQuery design principles](https://cadquery.readthedocs.io/en/latest/designprinciples.html) | Read |
| One skeleton holds the key dimensions; parts derive from it | [Onshape](https://www.onshape.com/en/resource-center/tech-tips/creating-master-sketches-with-onshapes-derived-feature), [PTC Creo](https://support.ptc.com/help/creo/creo_pma/r9.0/usascii/assembly/asm/About_Skeleton_Models_in_Top-Down_Design.html) | Read |
| Shape in 2D first, fillets last; pick faces by meaning; joints place a part once | [build123d tips](https://build123d.readthedocs.io/en/latest/how_to/tips.html), [selection](https://build123d.readthedocs.io/en/latest/how_to/topology_selection.html), [joints](https://build123d.readthedocs.io/en/latest/how_to/joints.html) | Read |
| General tolerance by default, tight only where it matters; worst-case sums at critical fits | Xometry, Wevolver | Search |

## How AI agents do CAD

Mostly preprints, on different tests: do not compare the numbers with each other.

| What we took | Source | |
| --- | --- | --- |
| Measuring the geometry is what improves a revision: it fixed 141 of 186 open faults; error messages alone fixed 16 and broke 19 | [MechCraft](https://arxiv.org/abs/2612.10499) | Read |
| Numbers in the brief raised completion by 23 points; naming a standard without its values lowered it | MechCraft | Read |
| Plan, code, run, measure, separate judge, refine; 3 tries for errors, 5 for shape. Mean shape error 28.4 in one go, 0.74 with the loop | [CADSmith](https://arxiv.org/html/2603.26512v1) | Read |
| An AI looking at pictures answered only 65 to 68 % of its own check questions correctly | [CADCodeVerify](https://arxiv.org/html/2410.05340v2) | Read |
| Letting an AI's opinion of a picture accept edits gave the worst result | [VISTA-CAD](https://arxiv.org/abs/2612.02631) | Read |
| Agents pass the checks they can see and fail hidden ones, so the verifier uses its own. Opus 5.5 scored 63.0 %, Sonnet 5.5 26.5 % | [CADAgentBench](https://arxiv.org/html/2612.06015) | Read |
| Each agent needs a goal, an output format, tools and limits. Swarms used about 15 times the tokens of a chat, and suit work that splits cleanly | [Anthropic, multi-agent research](https://www.anthropic.com/engineering/multi-agent-research-system) | Read |

## Not proven

- No study found shows that more agents beat one strong agent with good tools at CAD. The gain comes from measuring,
  numbers in the brief and an independent check. The swarm buys speed, and only on separate parts.
- The order of steps 5 to 7, the four gates, the split into small and big changes, the safety factors, the 5 % and 20 %
  limits and the 0.10 mm sag are ours. The sag is worked out from `f = sqrt(g / sag) / (2 pi)`; no standard or guideline
  for sensor mounts on small robots was found.
- **Paid, not read:** Pahl and Beitz, Ulrich and Eppinger (both known through Pahl's chapter and course notes), VDI 2221,
  VDI 2206 and ISO 9001 beyond free pages, ISO 2768:2026, ISO 22081, ISO 273, ASME Y14.5, ASME V&V 10, the AIAG-VDA
  handbook, ISO 12100, ISO 13482, UL 3300, IEC 60529. ISO 13850 and ISO 13854: the free samples only.
- The process has not been run yet. The first round tests it: write down in the log what did not work.
