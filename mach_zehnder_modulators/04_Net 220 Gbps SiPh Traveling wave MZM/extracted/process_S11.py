"""Post-process the S11 extraction outputs into clean CSVs.

img-4 (C-band): the extractor read y values on the LEFT S21 axis scale [-5, 1].
Remap via the pixel mapping (both axes share the same pixel y-range):
   y_S11 = -10 + (40 / 6) * (y_S21_extracted - 1)
since (S21 top = +1, bottom = -5) → (S11 top = -10, bottom = -50).

img-5 (O-band): the extractor read y on the correct RIGHT S11 axis [-50, -10],
so no remap is needed.

Both files contain 4 series but only 3 are real S11 curves (one per bias). Filter
the 4th spurious series by null depth — real S11 curves have a deep null
between 12 and 25 GHz.
"""
import json
import csv
from pathlib import Path
import numpy as np

HERE = Path(__file__).parent


def load(fn):
    d = json.loads(Path(fn).read_text())
    out = []
    for s in d["series_points"]:
        xs = np.array([p["x_value"] for p in s["points"]])
        ys = np.array([p["y_value"] for p in s["points"]])
        out.append({"sid": s["series_unique_id"], "x": xs, "y": ys})
    return out


def clip(s, xmin, xmax, ymin, ymax):
    m = (s["x"] >= xmin) & (s["x"] <= xmax) & (s["y"] >= ymin) & (s["y"] <= ymax)
    return {"sid": s["sid"], "x": s["x"][m], "y": s["y"][m]}


def sort_by_x(s):
    i = np.argsort(s["x"])
    return {"sid": s["sid"], "x": s["x"][i], "y": s["y"][i]}


def bin_median(s, nbins):
    if len(s["x"]) == 0:
        return s
    edges = np.linspace(s["x"].min(), s["x"].max(), nbins + 1)
    idx = np.digitize(s["x"], edges) - 1
    idx[idx == nbins] = nbins - 1
    xs, ys = [], []
    for b in range(nbins):
        m = idx == b
        if m.sum() >= 2:
            xs.append(np.median(s["x"][m]))
            ys.append(np.median(s["y"][m]))
    return {"sid": s["sid"], "x": np.array(xs), "y": np.array(ys)}


def remap_S21_to_S11(s):
    """Pixel-shared axes: y_S21 ∈ [-5, +1] ↔ y_S11 ∈ [-50, -10] (top=+1/-10, bot=-5/-50)."""
    y_s11 = -10.0 + (40.0 / 6.0) * (s["y"] - 1.0)
    return {"sid": s["sid"], "x": s["x"], "y": y_s11}


def filter_real_S11(series_list, null_window=(12, 25)):
    """Keep series that have a deep S11 null inside the expected window [GHz].
    A real S11 has min(y) < -20 dB inside that window. Spurious traces from
    leftover S21 anti-alias don't dip that deep."""
    keep = []
    for s in series_list:
        m = (s["x"] >= null_window[0]) & (s["x"] <= null_window[1])
        if not m.any():
            continue
        local_min = s["y"][m].min()
        if local_min < -20:
            keep.append((local_min, s))
    keep.sort()  # ascending by null depth (deepest first)
    return [s for _, s in keep]


def tag_S11(series_list, bias_order):
    """Tag biases. Heuristic: assume deepest null → strongest impedance mismatch
    feature, which in this geometry happens at the highest reverse bias (lowest
    junction capacitance, sharpest resonance). bias_order should be ordered
    [most-negative, ..., least-negative]."""
    tagged = []
    for V, s in zip(bias_order, series_list):
        tagged.append({"bias_V": V, **s})
    return tagged


def write_csv(path, tagged, kind="S11"):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["bias_V", "x", "y", "kind"])
        for s in tagged:
            for x, y in zip(s["x"], s["y"]):
                w.writerow([s["bias_V"], f"{x:.5g}", f"{y:.5g}", kind])
    biases = [s["bias_V"] for s in tagged]
    n_rows = sum(len(s["x"]) for s in tagged)
    print(f"wrote {path.name}  ({n_rows} rows, biases={biases})")


def process_img4():
    """C-band L. Extracted on S21 scale → remap to S11."""
    raw = load(HERE / "img-4_S11_only_solidless_data.json")
    # First remap all 4 series.
    remapped = [remap_S21_to_S11(s) for s in raw]
    # Clip to S11 plot range [-50, -5] and frequency [0, 50] GHz.
    clipped = [clip(s, 0, 50, -50, -5) for s in remapped]
    # Sort and bin.
    cleaned = [bin_median(sort_by_x(s), nbins=60) for s in clipped]
    real = filter_real_S11(cleaned)
    print(f"  C-band: {len(cleaned)} input series → {len(real)} kept after null filter")
    # C-band biases per Fig. 2: -6V, -3V, -1V.
    tagged = tag_S11(real[:3], bias_order=[-6.0, -3.0, -1.0])
    write_csv(HERE / "img-4_C-band_S11.csv", tagged)


def process_img5():
    """O-band L. Extracted on correct S11 scale."""
    raw = load(HERE / "img-5_S11_only_solidless_data.json")
    clipped = [clip(s, 0, 50, -50, -5) for s in raw]
    cleaned = [bin_median(sort_by_x(s), nbins=60) for s in clipped]
    real = filter_real_S11(cleaned)
    print(f"  O-band: {len(cleaned)} input series → {len(real)} kept after null filter")
    # O-band biases per Fig. 2: -3V, -2V, -1V.
    tagged = tag_S11(real[:3], bias_order=[-3.0, -2.0, -1.0])
    write_csv(HERE / "img-5_O-band_S11.csv", tagged)


if __name__ == "__main__":
    process_img4()
    process_img5()
