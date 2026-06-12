"""Step 2 post-processing: clean raw point clouds from AxPlotToData into structured CSVs.

Operations per file:
  1. clip points to physical axis range (drops boundary-detection junk)
  2. assign each series_unique_id to a paper-stated bias voltage by shape rule
  3. sort by x, optionally bin/median to reduce extraction noise
  4. emit clean CSV: bias_V, x, y, kind  (kind ∈ {'S21', 'TF'})

S11 traces were NOT recovered from img-4/img-5 (right-axis dashed curves dropped by
the extractor). See step2_notes.md.
"""
import json
import csv
import os
from pathlib import Path

import numpy as np


HERE = Path(__file__).parent


def load_series(json_path):
    d = json.loads(Path(json_path).read_text())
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
    idx = np.argsort(s["x"])
    return {"sid": s["sid"], "x": s["x"][idx], "y": s["y"][idx]}


def bin_median(s, nbins):
    """Bin x into nbins equal-width windows; per bin emit (median x, median y)."""
    if len(s["x"]) == 0:
        return {"sid": s["sid"], "x": s["x"], "y": s["y"]}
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


# ---------- per-figure tagging rules ----------------------------------------

def tag_TF(series_list):
    """For DC TF: series with the highest peak-y is the highest reverse bias (-3 V).
    Then in descending peak order: -3 V, -2 V, -1 V."""
    peaks = [(s["y"].max(), i) for i, s in enumerate(series_list)]
    peaks.sort(reverse=True)
    bias_order = [-3.0, -2.0, -1.0]
    tagged = []
    for (_, i), V in zip(peaks, bias_order):
        s = series_list[i]
        tagged.append({"bias_V": V, **s})
    return tagged


def tag_S21_O(series_list):
    """O-band L: biases are -1, -2, -3 V. Higher reverse bias → wider 3-dB BW
    (less carrier accumulation → smaller capacitance → faster RF response).
    Series with the highest frequency where y > -3 dB → -3 V bias."""
    def f3dB(s):
        # find the largest x where y crosses -3 dB (S21 normalized 0 dB at low f)
        ix = np.where(s["y"] >= -3.0)[0]
        return s["x"][ix].max() if len(ix) else 0.0
    rank = sorted(((f3dB(s), i) for i, s in enumerate(series_list)), reverse=True)
    bias_order = [-3.0, -2.0, -1.0]
    return [{"bias_V": V, **series_list[i]} for (_, i), V in zip(rank, bias_order)]


def tag_S21_C(series_list):
    """C-band L: biases are -1, -3, -6 V. Same shape rule (higher BW → higher reverse)."""
    def f3dB(s):
        ix = np.where(s["y"] >= -3.0)[0]
        return s["x"][ix].max() if len(ix) else 0.0
    rank = sorted(((f3dB(s), i) for i, s in enumerate(series_list)), reverse=True)
    bias_order = [-6.0, -3.0, -1.0]
    return [{"bias_V": V, **series_list[i]} for (_, i), V in zip(rank, bias_order)]


# ---------- I/O -------------------------------------------------------------

def write_csv(path, tagged, kind):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["bias_V", "x", "y", "kind"])
        for s in tagged:
            for x, y in zip(s["x"], s["y"]):
                w.writerow([s["bias_V"], f"{x:.5g}", f"{y:.5g}", kind])
    print(f"wrote {path}  ({sum(len(s['x']) for s in tagged)} rows, "
          f"biases={[s['bias_V'] for s in tagged]})")


# ---------- main ------------------------------------------------------------

def main():
    # --- Fig. 2 top: C-band L S21 (left axis), x in GHz, y in dB rel.
    raw = load_series(HERE / "img-4_C-band_S21_S11_raw.json")
    cleaned = [bin_median(sort_by_x(clip(s, 0, 50, -5, 1.5)), nbins=60) for s in raw]
    tagged = tag_S21_C(cleaned)
    write_csv(HERE / "img-4_C-band_S21.csv", tagged, "S21")

    # --- Fig. 2 bottom: O-band L S21 (left axis), x in GHz
    raw = load_series(HERE / "img-5_O-band_S21_S11_raw.json")
    cleaned = [bin_median(sort_by_x(clip(s, 0, 50, -5, 2)), nbins=60) for s in raw]
    tagged = tag_S21_O(cleaned)
    write_csv(HERE / "img-5_O-band_S21.csv", tagged, "S21")

    # --- Fig. 3 O-band L DC TF
    raw = load_series(HERE / "img-6_O-band_DC_TF_raw.json")
    cleaned = [bin_median(sort_by_x(clip(s, -2.5, 2.0, 0, 1.05)), nbins=40) for s in raw]
    tagged = tag_TF(cleaned)
    write_csv(HERE / "img-6_O-band_DC_TF.csv", tagged, "TF")

    # --- Fig. 3 C-band L DC TF
    raw = load_series(HERE / "img-7_C-band_DC_TF_raw.json")
    cleaned = [bin_median(sort_by_x(clip(s, -2.9, 2.2, 0, 1.05)), nbins=40) for s in raw]
    tagged = tag_TF(cleaned)
    write_csv(HERE / "img-7_C-band_DC_TF.csv", tagged, "TF")


if __name__ == "__main__":
    main()
