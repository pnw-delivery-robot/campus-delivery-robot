"""Sizes chosen here, not measured. Every one is written into the manifest's "defaults"."""
from __future__ import annotations

DEFAULTS = {
    "bay_m": (3.0, "m", "window bay width on a wall without a counted number of bays"),
    "end_margin_m": (0.9, "m", "plain wall kept at each end of a wall before the first window bay"),
    "parapet_m": (0.6, "m", "parapet above the roof membrane on buildings taller than 6 m (coping top = measured height)"),
    "parapet_low_m": (0.35, "m", "parapet on buildings 6 m tall or lower"),
    "coping_m": (0.15, "m", "height of the coping cap at the top of the parapet"),
    "coping_lip_m": (0.03, "m", "how far the coping cap stands out from the wall face (visual only, no collider)"),
    "window_recess_m": (0.12, "m", "glass plane behind the wall face"),
    "window_w_m": (1.5, "m", "punched window width"),
    "window_h_m": (1.65, "m", "punched window height"),
    "sill_above_floor_m": (0.9, "m", "window sill above its storey's floor"),
    "sill_project_m": (0.04, "m", "window sill projection from the wall face (visual only)"),
    "frame_w_m": (0.05, "m", "window and door frame member width"),
    "door_single_w_m": (0.914, "m", "single door leaf opening (3 ft)"),
    "door_double_w_m": (1.829, "m", "double door opening (6 ft)"),
    "door_h_m": (2.134, "m", "door leaf height (7 ft)"),
    "door_transom_m": (0.61, "m", "glazed transom over a door where the notes say so"),
    "door_sidelight_m": (0.46, "m", "glazed side light beside a door where the notes say so"),
    "overhead_w_m": (3.048, "m", "overhead (roll-up, dock) door width (10 ft)"),
    "overhead_h_m": (3.048, "m", "overhead door height (10 ft)"),
    "leaf_t_m": (0.045, "m", "door leaf thickness"),
    "door_end_offset_m": (0.3, "m", "'at the end of a wall' = one door width plus this from the corner to the near jamb"),
    "door_gap_m": (0.3, "m", "wall between two door units side by side"),
    "canopy_depth_m": (1.8, "m", "door canopy projection where the notes say a canopy"),
    "porch_depth_m": (2.4, "m", "porch roof projection where the notes say a porch"),
    "canopy_t_m": (0.25, "m", "canopy slab thickness"),
    "garage_bay_m": (6.1, "m", "parking structure bay between brick piers (one 20 ft module)"),
    "door_open_s": (1.2, "s", "door animation length (task)"),
}


def D(k):
    return DEFAULTS[k][0]
