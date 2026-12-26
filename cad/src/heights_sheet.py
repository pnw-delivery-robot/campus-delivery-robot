# /// script
# dependencies = ["pyyaml", "matplotlib"]
# ///
"""A dimensioned side view: how high the camera, the LiDARs, the mast and the rest stand above the ground. Drawn from the model's own boxes.

    cd cad && cad run src/heights_sheet.py [folder]      # writes heights.png; default: the build guide's folder
"""
import sys
from pathlib import Path

import build123d as bd  # noqa: F401  (the model needs it)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle

import docs
import frame
from cart import place_links
from lib import params

SHOW = {"lower_rail_left": "#B8BcC2", "top_rail_left": "#B8BCC2", "upright_0_left": "#B8BCC2", "upright_1_left": "#B8BCC2", "mast": "#8FA3B8", "post": "#8FA3B8", "bucket": "#E8D9A8",
        "gnss_ground_plate": "#6FA8DC", "gnss_antenna": "#FFFFFF", "estop_box": "#F2C200", "sensor_l2": "#444444", "sensor_oak": "#444444", "sensor_c1": "#444444", "foot_tube": "#B8BCC2",
        "battery_20ah": "#2F6FB0", "electronics_cover": "#DDDDDD", "plate_antitip_left": "#6FA8DC", "bumper_foam": "#333333", "rear_light": "#D03030", "asa_tof_block_0": "#D9772B",
        "floor_hdpe": "#F4F1E6", "plate_l2_cheek_l": "#6FA8DC", "plate_l2": "#6FA8DC", "asa_c1_stool": "#D9772B"}


def main(folder):
    parts, _ = frame.build_parts()
    p = params.load()
    fig, ax = plt.subplots(figsize=(11, 9), dpi=130)
    for name, colour in SHOW.items():
        b = parts[name].bounding_box()
        ax.add_patch(Rectangle((b.min.X, b.min.Z), b.size.X, b.size.Z, facecolor=colour, edgecolor="#333333", linewidth=0.8, alpha=0.9))
    r, c = params.mm(p["wheel"]["radius"]), p["caster"]
    ax.add_patch(Circle((0, r), r, facecolor="#555555", edgecolor="black", alpha=0.55))
    cr = params.mm(c["radius"])
    ax.add_patch(Circle((params.mm(c["pin_x"]) - params.mm(c["trail"]), cr), cr, facecolor="#777777", edgecolor="black", alpha=0.6))
    a = p["anti_tip"]
    ax.add_patch(Circle((params.mm(a["axle_x"]), params.mm(a["clearance"]) + params.mm(a["wheel"]["radius"])), params.mm(a["wheel"]["radius"]), facecolor="#777777", edgecolor="black"))
    ax.axhline(0, color="black", linewidth=1.5)
    rows = sorted(docs.heights(parts).items(), key=lambda kv: -kv[1])
    x_text, last = 330, 1e9
    for label, z in rows:
        y = min(z, last - 30)                                # keep the labels apart
        last = y
        ax.plot([-520, 300], [z, z], color="#C03030", linewidth=0.5, linestyle=(0, (4, 3)))
        ax.plot([300, x_text - 5], [z, y], color="#C03030", linewidth=0.5)
        ax.text(x_text, y, f"{z:.0f} mm   {label}", va="center", fontsize=8.5)
    ax.annotate("", xy=(-560, max(z for _, z in rows)), xytext=(-560, 0), arrowprops={"arrowstyle": "<->", "color": "#C03030"})
    ax.annotate("front", xy=(250, -45), xytext=(120, -45), arrowprops={"arrowstyle": "->"}, va="center", fontsize=9)
    ax.set_xlim(-600, 900)
    ax.set_ylim(-70, 900)
    ax.set_aspect("equal")
    ax.set_xlabel("mm along the cart, from the middle of the drive wheels")
    ax.set_ylabel("mm above the ground")
    ax.set_title("Heights above the ground, seen from the left side (from the model; nothing built or measured)", fontsize=10)
    ax.grid(False)
    fig.tight_layout()
    folder.mkdir(parents=True, exist_ok=True)
    fig.savefig(folder / "heights.png")
    print("heights:", folder / "heights.png")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    main(Path(args[0]) if args else docs.REPORT)
