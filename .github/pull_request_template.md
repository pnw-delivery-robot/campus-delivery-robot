## What and why

<!-- One or two sentences. Link the issue: Closes #12 -->

## Evidence

<!-- Test output, a render, a plot, a screenshot. Sim results are "simulation only". -->

## Checklist

- [ ] Log entry added (a new file in `log/entries/`); `log/STATUS.md` and `log/state.yaml` updated if a state changed
- [ ] New functions: searched for existing ones first (`python tools/quality/functions.py "what it does"`); what I found:
- [ ] `python tools/quality/check.py` has no new findings
- [ ] Changed geometry or mass? Changed `params/cart.yaml`, ran `cad run src/checks.py`; provisional choices are marked (D-031)
- [ ] Simulator changes: `python tools/unity_look/build_all.py` and `python -m pytest unity_bridge/tests` pass; Unity's `CampusBatch.Report` and EditMode tests pass if `unity/` changed (`CLAUDE.md` section 6)
- [ ] No secrets, `.env` files, webhook URLs, PUIDs, emails or footage of real people
