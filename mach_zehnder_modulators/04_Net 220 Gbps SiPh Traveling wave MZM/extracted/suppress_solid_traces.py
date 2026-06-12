"""S11 recovery pipeline:
  (1) Suppress solid S21 traces by connected-component size → dashed S11 dominates.
  (2) Whitewash the left S21 axis labels so the extractor reads the right S11 scale.
  (3) Whitewash legend box, "-3 dB" annotation, and arrow callouts.
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
import colorsys

HERE = Path(__file__).parent
ROOT = HERE.parent
PAPER = "04_Net 220 Gbps IMDD Transmssion in O-Band and C-Band With Silicon Photonic Traveling-Wave MZM"

SOLID_CC_MIN = 250


def color_masks(rgb):
    rgb_f = rgb.astype(np.float32) / 255.0
    H, W, _ = rgb.shape
    hsv = np.zeros((H, W, 3), dtype=np.float32)
    for i in range(H):
        for j in range(W):
            hsv[i, j] = colorsys.rgb_to_hsv(*rgb_f[i, j])
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    black = (v < 0.35) & (s < 0.5)
    red = ((h < 0.05) | (h > 0.95)) & (s > 0.5) & (v > 0.4)
    blue = (h > 0.55) & (h < 0.72) & (s > 0.5) & (v > 0.3)
    return {"red": red, "blue": blue, "black": black}


def suppress_solid_for_color(rgb, mask, solid_cc_min):
    labels, n_cc = ndi.label(mask)
    sizes = ndi.sum_labels(mask, labels, range(1, n_cc + 1))
    erased = 0
    for cc_id, size in zip(range(1, n_cc + 1), sizes):
        if size > solid_cc_min:
            rgb[labels == cc_id] = [255, 255, 255]
            erased += int(size)
    return erased, n_cc, int((sizes > solid_cc_min).sum())


def whitewash(rgb, box):
    """box = (x0, y0, x1, y1) in pixel coords; paint white."""
    rgb[box[1]:box[3], box[0]:box[2]] = 255


def process(src_name, out_name, layout):
    src = ROOT / src_name
    rgb = np.asarray(Image.open(src).convert("RGB")).copy()
    H, W, _ = rgb.shape
    print(f"\n{src_name}: ({W}, {H})")

    # Suppress solid traces by CC size, per color.
    masks = color_masks(rgb)
    for color, m in masks.items():
        total = int(m.sum())
        if total == 0:
            continue
        erased, n_cc, n_big = suppress_solid_for_color(rgb, m, SOLID_CC_MIN)
        print(f"  {color}: {total} px, {n_cc} CCs, {n_big} solid → erased {erased} ({100*erased/total:.0f}%)")

    # Whitewash regions that aren't data.
    for box in layout["whiteout"]:
        whitewash(rgb, box)
        print(f"  whitewashed box {box}")

    Image.fromarray(rgb).save(HERE / out_name)
    print(f"  saved → {out_name}")


# Per-image layouts. Coordinates are (x0, y0, x1, y1).
# Discovered by visually inspecting the source images.
# img-4: 894 × 594, img-5: 895 × 621.
# Minimal whiteouts only — extractor breaks if we erase too much context.
# Both axes are kept; the extractor will pick whichever scale matches the
# dominant remaining curves (now the dashed S11, since the solid S21 CCs are gone).
LAYOUT_img4 = {"whiteout": []}
LAYOUT_img5 = {"whiteout": []}

process(f"{PAPER}_img-4.png", "img-4_S11_only_solidless.png", LAYOUT_img4)
process(f"{PAPER}_img-5.png", "img-5_S11_only_solidless.png", LAYOUT_img5)
