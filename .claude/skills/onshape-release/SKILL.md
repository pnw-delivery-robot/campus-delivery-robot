---
name: onshape-release
description: Freeze a cart design, export a named STEP assembly, tag a versioned release on GitHub and import it into Onshape for the mechanical team. Use when a first version is ready for the team to work in, or for manufacturing review.
---

# Onshape release

The cart is code, and Onshape gets snapshots of it. The team reviews by working in the snapshot (D-031), so their changes
must be brought back into the code before the next one: `cad-orchestrator`, step 9. Never replace a document they are
working in; import the next version as a new one.

1. All green: `cad run cad/src/checks.py` passes; `python tools/unity_look/build_all.py` passes (the Unity
   cart's `cart.json` repeats the params). The Gazebo smoke test is finalized at `gazebo-final` and not run.
2. Bump `meta.version` in `params/cart.yaml` (semver: geometry change = minor).
3. Export: `cad run cad/src/exports.py` → `cad/STEP/cart.step` and `cart_lid_open.step`.
4. Write `cad/RELEASE_NOTES.md` section for the version: what changed, `cad/checks.json` numbers,
   known issues (copy from log/STATUS.md).
5. Commit, PR, merge. Then tag: `git tag cad-v<version> && git push origin cad-v<version>`.
6. GitHub → Releases → new release from the tag; attach both STEP files and the six renders.
7. In Onshape: create a version-named document (`Cart v<version>`), Import → STEP, keep the
   assembly structure. Part names come from the CAD labels (tray, band, visor_rim, lid, rocker_arm,
   wheel …). Check mass properties after assigning materials in Onshape.
8. Log it: LOG.md entry with the release link.

Automation (Onshape REST API import) is possible later; it needs an API key, which would live in
the Discord resources channel and GitHub secrets, never in the repo.

## How to verify

The GitHub release has both STEP files, the Onshape document opens with all parts named, and the
release link is in LOG.md.
