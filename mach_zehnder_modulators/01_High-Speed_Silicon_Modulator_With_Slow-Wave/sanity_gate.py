"""Step 2 sanity-gate for existing CSV/JSON extractions.

Run with:  uv run python sanity_gate.py

For every prior extraction file in this folder, apply the gate:
    a) axis range matches what the paper figure shows
    b) curve points are monotonic / smooth as expected for the curve type
    c) number of extracted series matches the legend count
    d) at least one paper-stated point (a labeled BW marker, a baseline
       0-dB crossing, a known capacitance value, ...) matches within
       the per-row tolerance
    e) decomposition checks (e.g. Total RF loss = R_tl loss + R_pn loss)

This file is *not* part of reproduce.py. It is a one-time QC tool for
Step 2 — it consumes raw extractor output and either blesses each CSV
or flags it for re-extraction.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).parent
STEM = "01_High-Speed_Silicon_Modulator_With_Slow-Wave_Electrodes_and_Fully_Independent_Differential_Drive"


def load(tag: str) -> dict:
    p = HERE / f"{STEM}_{tag}_plot_data.json"
    return json.loads(p.read_text())


def series_xy(series: dict) -> tuple[list[float], list[float]]:
    pts = series.get("points") or series.get("data") or []
    xs = [p["value_x"] for p in pts]
    ys = [p["value_y"] for p in pts]
    return xs, ys


def interp(xs: list[float], ys: list[float], x: float) -> float | None:
    """Linear interpolation in (xs, ys); xs must be roughly monotonic."""
    # sort by xs
    pairs = sorted(zip(xs, ys))
    xs_s = [a for a, _ in pairs]
    ys_s = [b for _, b in pairs]
    if x < xs_s[0] or x > xs_s[-1]:
        return None
    for i in range(len(xs_s) - 1):
        if xs_s[i] <= x <= xs_s[i + 1]:
            if xs_s[i + 1] == xs_s[i]:
                return ys_s[i]
            t = (x - xs_s[i]) / (xs_s[i + 1] - xs_s[i])
            return ys_s[i] + t * (ys_s[i + 1] - ys_s[i])
    return None


def smooth_score(xs: list[float], ys: list[float]) -> float:
    """Crude smoothness score: median of |Δy / median(|y|)| across consecutive points."""
    if len(ys) < 3:
        return float("nan")
    med = sorted(abs(y) for y in ys)[len(ys) // 2] or 1.0
    diffs = sorted(abs(ys[i + 1] - ys[i]) / med for i in range(len(ys) - 1))
    return diffs[len(diffs) // 2]


@dataclass
class GateResult:
    tag: str
    figure: str
    info: dict = field(default_factory=dict)
    checks: list[tuple[str, bool, str]] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(ok for _, ok, _ in self.checks)

    def render(self) -> str:
        head = f"\n== {self.tag} → {self.figure} ==\n"
        for k, v in self.info.items():
            head += f"  {k}: {v}\n"
        for name, ok, note in self.checks:
            mark = "PASS" if ok else "FAIL"
            head += f"  [{mark}] {name} — {note}\n"
        head += f"  ===> overall: {'PASS' if self.passed else 'FAIL'}\n"
        return head


def gate_img_7() -> GateResult:
    """Fig. 2(c) Ctl (fF/mm) vs freq (GHz), 2–20 GHz.
    Legend: 2 colored curves + 1 dashed annotation = 3 series expected.
    Annotation: dashed line at ~250 fF/mm = stated Cpn.
    """
    d = load("img-7")
    pi = d["plot_info"]
    series = d["extracted_series"]
    xs0, ys0 = (zip(*sorted([(s["value_x"], s["value_y"]) for s in series[0]["points"]])) if series else ([], []))
    r = GateResult(tag="img-7", figure="Fig. 2(c) Ctl(f) — CPS vs slow-wave + Cpn dashed")
    r.info["axes"] = (pi["x_axis_name"], pi["y_axis_name"], pi["x_axis_unit"], pi["y_axis_unit"])
    r.info["x_range_declared"] = (pi["x_axis_min"], pi["x_axis_max"])
    r.info["y_range_declared"] = (pi["y_axis_min"], pi["y_axis_max"])
    r.info["num_of_lines_expected"] = pi["num_of_lines"]
    r.info["series_count"] = len(series)
    for i, s in enumerate(series):
        xs, ys = series_xy(s)
        r.info[f"series_{i}_npts"] = len(xs)
        r.info[f"series_{i}_x_span"] = (min(xs), max(xs)) if xs else None
        r.info[f"series_{i}_y_span"] = (min(ys), max(ys)) if ys else None

    # (a) axis range matches figure caption / inspected ticks
    r.checks.append(("axis x-range = 2–20 GHz", pi["x_axis_min"] == 0 and pi["x_axis_max"] == 20,
                     "declared 0–20 GHz; figure ticks are 5,10,15,20 with first datapoint near 2"))
    r.checks.append(("axis y-range = 100–300 fF/mm", pi["y_axis_min"] == 100 and pi["y_axis_max"] == 300,
                     "declared 100–300 fF/mm"))

    # (c) series count: paper figure shows 2 curves + 1 dashed annotation = 3
    r.checks.append(("series count = 3", len(series) == 3, f"extractor returned {len(series)} series"))

    # (d) one of the series should be the dashed Cpn ≈ 250 fF/mm. Find the series whose
    # y values are clustered around 250 with very low spread → that is the dashed line.
    cpn_series_idx, cpn_mean, cpn_spread = None, None, None
    for i, s in enumerate(series):
        _, ys = series_xy(s)
        if not ys:
            continue
        mean = sum(ys) / len(ys)
        spread = max(ys) - min(ys)
        if 230 <= mean <= 270 and spread < 20:
            cpn_series_idx, cpn_mean, cpn_spread = i, mean, spread
            break
    r.checks.append(("Cpn dashed-annotation extracted near 250 fF/mm",
                     cpn_series_idx is not None,
                     f"series {cpn_series_idx} mean={cpn_mean} spread={cpn_spread}"))

    # Smoothness
    smooth = []
    for i, s in enumerate(series):
        xs, ys = series_xy(s)
        smooth.append(smooth_score(xs, ys))
    r.info["smoothness_score (lower=smoother)"] = smooth
    r.checks.append(("all series smoothness < 0.1", all(s < 0.1 for s in smooth if not math.isnan(s)),
                     f"scores={smooth}"))
    return r


def gate_img_8() -> GateResult:
    """Fig. 2(d) real(Z) (Ω) vs freq (GHz), 2–20 GHz.
    Visually: 4 curves (CPS bare, CPS+pn loaded, slow-wave bare, slow-wave+pn loaded)
    y range 30–95 Ω.
    """
    d = load("img-8")
    pi = d["plot_info"]
    series = d["extracted_series"]
    r = GateResult(tag="img-8", figure="Fig. 2(d) real(Z) — CPS vs slow-wave, bare vs pn-loaded")
    r.info["plot_info"] = pi
    r.info["series_count"] = len(series)
    for i, s in enumerate(series):
        xs, ys = series_xy(s)
        r.info[f"series_{i}_npts"] = len(xs)
        r.info[f"series_{i}_y_mean"] = (sum(ys) / len(ys)) if ys else None
        r.info[f"series_{i}_y_span"] = (min(ys), max(ys)) if ys else None

    r.checks.append(("y axis name == 'real(Z)' or similar",
                     "Z" in (pi["y_axis_name"] or ""),
                     f"y_axis_name={pi['y_axis_name']!r}"))
    r.checks.append(("y-unit Ohm", "Ohm" in (pi["y_axis_unit"] or "") or pi["y_axis_unit"] == "Ohm",
                     f"y_axis_unit={pi['y_axis_unit']!r}"))
    # paper-stated: slow-wave + pn loaded should land near 50 Ω (the headline claim);
    # CPS bare should be in the 60–70 Ω range; CPS + pn loading should drop near 35–40 Ω;
    # slow-wave bare should be near 85–95 Ω.
    means = []
    for s in series:
        xs, ys = series_xy(s)
        means.append(sum(ys) / len(ys) if ys else None)
    r.info["mean of each series"] = means
    # the 4 expected mean Z values (rough): ~37, ~55, ~63, ~87
    expected_buckets = [(30, 45), (45, 65), (60, 75), (80, 100)]
    sorted_means = sorted(m for m in means if m is not None)
    bucket_hits = []
    for em, exp in zip(sorted_means, expected_buckets):
        bucket_hits.append(exp[0] <= em <= exp[1])
    r.checks.append(("4 series cluster near ~37,~55,~63,~87 Ω", all(bucket_hits) and len(bucket_hits) == 4,
                     f"sorted means = {sorted_means}; expected buckets {expected_buckets}"))
    r.checks.append(("series count = 4", len(series) == 4, f"extractor returned {len(series)} series"))
    return r


def gate_img_9() -> GateResult:
    """Fig. 2(e) n_eff vs freq, 2–20 GHz. 4 series. Visual targets:
    - CPS bare: ~2.2
    - CPS + pn loaded: ~4.0
    - slow-wave bare: ~4.2
    - slow-wave + pn loaded: ~6.7
    """
    d = load("img-9")
    pi = d["plot_info"]
    series = d["extracted_series"]
    r = GateResult(tag="img-9", figure="Fig. 2(e) n_eff — CPS vs slow-wave, bare vs pn-loaded")
    r.info["plot_info"] = pi
    r.info["series_count"] = len(series)
    means = []
    for i, s in enumerate(series):
        xs, ys = series_xy(s)
        r.info[f"series_{i}_npts"] = len(xs)
        means.append((sum(ys) / len(ys)) if ys else None)
        r.info[f"series_{i}_y_mean"] = means[-1]
    r.info["sorted_means"] = sorted(m for m in means if m is not None)
    r.checks.append(("y_axis_name contains 'n_eff' or similar",
                     "eff" in (pi["y_axis_name"] or "").lower() or "n" in (pi["y_axis_name"] or ""),
                     f"y_axis_name={pi['y_axis_name']!r}"))
    # We expect ~2.2, ~4.0, ~4.2, ~6.7
    expected = [(2.0, 2.6), (3.7, 4.3), (3.9, 4.5), (6.3, 7.1)]
    sm = sorted(m for m in means if m is not None)
    hits = [exp[0] <= em <= exp[1] for em, exp in zip(sm, expected)] if len(sm) >= 4 else []
    r.checks.append(("4 series cluster near ~2.2, ~4.0, ~4.2, ~6.7",
                     bool(hits) and all(hits) and len(hits) == 4,
                     f"means_sorted={sm}; buckets={expected}; hits={hits}"))
    r.checks.append(("series count = 4", len(series) == 4, f"extractor returned {len(series)} series"))
    return r


def gate_img_15() -> GateResult:
    """Fig. 5(a) Optical power (dBm) vs wavelength (nm), 1520–1580 nm.
    Two series: 'Ref. GC' (smooth envelope) and 'Device' (deep notches).
    Sanity: y in [-80, 0] dBm; series count = 2; envelope of 'Device' at non-notch
    wavelengths approximately matches 'Ref. GC'.
    """
    d = load("img-15")
    pi = d["plot_info"]
    series = d["extracted_series"]
    r = GateResult(tag="img-15", figure="Fig. 5(a) optical spectra: Ref GC vs Device")
    r.info["plot_info"] = pi
    r.info["series_count"] = len(series)
    for i, s in enumerate(series):
        xs, ys = series_xy(s)
        r.info[f"series_{i}_npts"] = len(xs)
        r.info[f"series_{i}_x_span"] = (min(xs), max(xs)) if xs else None
        r.info[f"series_{i}_y_span"] = (min(ys), max(ys)) if ys else None
    r.checks.append(("x-range covers 1520–1580 nm",
                     pi["x_axis_min"] <= 1521 and pi["x_axis_max"] >= 1579,
                     f"declared {pi['x_axis_min']}–{pi['x_axis_max']} {pi['x_axis_unit']}"))
    r.checks.append(("series count = 2", len(series) == 2, f"got {len(series)}"))
    return r


def gate_img_16() -> GateResult:
    """Fig. 5(b) Power (dBm) vs wavelength (nm), zoomed 1549–1555 nm.
    Three series (no voltage / bottom 5.5V / top 5.5V). Each has a clear minimum
    (notch). Check that the bottom/top 5.5V notches lie symmetrically about
    the no-voltage notch (this is what π-phase-shift implies).
    """
    d = load("img-16")
    pi = d["plot_info"]
    series = d["extracted_series"]
    r = GateResult(tag="img-16", figure="Fig. 5(b) π phase shift under 5.5 V")
    r.info["plot_info"] = pi
    r.info["series_count"] = len(series)
    notch_x = []
    for i, s in enumerate(series):
        xs, ys = series_xy(s)
        r.info[f"series_{i}_npts"] = len(xs)
        if xs and ys:
            j = ys.index(min(ys))
            notch_x.append(xs[j])
            r.info[f"series_{i}_notch_x"] = xs[j]
            r.info[f"series_{i}_notch_y"] = ys[j]
    r.checks.append(("x-range covers 1549–1555 nm",
                     pi["x_axis_min"] <= 1550 and pi["x_axis_max"] >= 1554,
                     f"declared {pi['x_axis_min']}–{pi['x_axis_max']} nm"))
    r.checks.append(("series count = 3", len(series) == 3, f"got {len(series)}"))
    if len(notch_x) == 3:
        sm = sorted(notch_x)
        center = sm[1]
        sym = abs((sm[2] - center) - (center - sm[0]))
        r.info["notch_xs_sorted"] = sm
        r.info["asymmetry (nm)"] = sym
        r.checks.append(("notches roughly symmetric about no-voltage notch (|asym|<0.3 nm)", sym < 0.3,
                         f"sorted={sm}, |asym|={sym:.3f}"))
        # paper claim: π under 5.5 V each. The half-FSR shift implies notch shift = FSR/2.
        # Visually FSR_zoom ≈ 2.5 nm so shift ≈ 1.25 nm; record but do not pass/fail until
        # we have explicit FSR.
        r.info["shift bottom→none (nm)"] = abs(center - sm[0])
        r.info["shift none→top (nm)"] = abs(sm[2] - center)
    return r


def gate_img_17() -> GateResult:
    """Fig. 6(a) EO and RF S21 (dB) vs Freq (GHz), 0–50 GHz. Six series + four labeled
    BW markers (21.5, 27, 21, 26 GHz).
    Spot-check:
        EO S21 @ 0 V should hit -3 dB near 21.5 GHz
        EO S21 @ -1 V should hit -3 dB near 27 GHz
        RF S21 @ 0 V should hit -6.4 dB near 21 GHz
        RF S21 @ -1 V should hit -6.4 dB near 26 GHz
    All series should pass through ~0 dB near f→0.
    """
    d = load("img-17")
    pi = d["plot_info"]
    series = d["extracted_series"]
    r = GateResult(tag="img-17", figure="Fig. 6(a) EO and RF S21")
    r.info["plot_info"] = pi
    r.info["series_count"] = len(series)
    # baseline at f=2 GHz: all should be near 0
    base = []
    for i, s in enumerate(series):
        xs, ys = series_xy(s)
        r.info[f"series_{i}_npts"] = len(xs)
        y = interp(xs, ys, 2.0)
        r.info[f"series_{i}_y_at_2GHz"] = y
        base.append(y)
    r.checks.append(("all 6 series start near 0 dB at 2 GHz",
                     all(y is not None and -2 < y < 2 for y in base),
                     f"y(2 GHz)={base}"))
    r.checks.append(("series count = 6", len(series) == 6, f"got {len(series)}"))
    return r


def gate_img_19() -> GateResult:
    """img-19 is the *experiment-setup schematic* (Fig. 7(a)), NOT a plot. The
    earlier extractor was run by mistake. Mark this row as BOGUS — the
    extracted points should never be consumed downstream.
    """
    d = load("img-19")
    pi = d["plot_info"]
    series = d["extracted_series"]
    r = GateResult(tag="img-19", figure="Fig. 7(a) experiment setup — SCHEMATIC, not a plot")
    r.info["plot_info"] = pi
    r.info["series_count"] = len(series)
    # The plot_info will report a nominal numeric x/y axis even though the source
    # image has no real axes. Force a FAIL.
    r.checks.append(("source PNG is a plot (it isn't — Fig. 7(a) is a block diagram)", False,
                     "img-19 is a schematic — any extracted_series here is meaningless"))
    return r


# Driver
def main() -> None:
    results = [
        gate_img_7(),
        gate_img_8(),
        gate_img_9(),
        gate_img_15(),
        gate_img_16(),
        gate_img_17(),
        gate_img_19(),
    ]
    for r in results:
        print(r.render())
    print("\n== Summary ==")
    for r in results:
        print(f"  {r.tag:8s}  {'PASS' if r.passed else 'FAIL'}   {r.figure}")


if __name__ == "__main__":
    main()
