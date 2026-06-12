"""Prepare img-4 / img-5 for S11 re-extraction by erasing the LEFT (S21) axis
tick labels with a white rectangle so the extractor reads only the RIGHT (S11)
axis scale [-50, -10] dB. The plot area (curves) is preserved untouched.

Strategy:
  1. Paint white over the left-axis tick numbers + axis title (cols 0 .. ~85).
  2. Also paint white over the "-3 dB" horizontal-line annotation (it refers
     to the left-axis S21, not S11, and would confuse the extractor).
  3. Save as a new PNG for re-extraction.
"""
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).parent
ROOT = HERE.parent
PAPER = "04_Net 220 Gbps IMDD Transmssion in O-Band and C-Band With Silicon Photonic Traveling-Wave MZM"

def mask_left_axis(src_name, out_name, left_kill_until=130):
    """Paint a white rectangle over cols 0..left_kill_until to erase the left
    axis title + tick numbers. The plot box starts around col ~140 so the
    curves themselves are untouched."""
    im = Image.open(ROOT / src_name).convert("RGB")
    w, h = im.size
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, left_kill_until, h], fill="white")
    out = HERE / out_name
    im.save(out)
    print(f"{src_name}: erased cols [0..{left_kill_until}] → {out_name}  size={im.size}")
    return out

mask_left_axis(f"{PAPER}_img-4.png", "img-4_S11_only_crop.png", left_kill_until=130)
mask_left_axis(f"{PAPER}_img-5.png", "img-5_S11_only_crop.png", left_kill_until=130)
