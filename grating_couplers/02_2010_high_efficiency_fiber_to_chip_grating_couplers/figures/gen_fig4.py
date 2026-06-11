"""Reproduce paper Fig. 4 — the (grating-period x duty-cycle) parameter sweep.

Fig. 4(a): central wavelength lambda_c vs grating period Lambda, one curve per
           duty cycle.
Fig. 4(b): peak coupling efficiency vs duty cycle, one curve per grating period.

Two sweep grids run on the single-device engine (gc_fdtd.py), 35 sims each:

  * ``etch70``  — the paper's nominal 70 nm etch. Main twin panels
                  ``fig4a_lambda_vs_period.png`` / ``fig4b_ce_vs_dc.png``.
  * ``etch100`` — the calibrated 100 nm etch (``gc_specs.T_ETCH_CALIBRATED``).
                  Individual panels ``fig4a_lambda_vs_period_etch100.png`` /
                  ``fig4b_ce_vs_dc_etch100.png``, shown in the notebook's
                  calibration section.

Scalar KPIs land in ``results/sweep_results.json``; raw per-simulation data is
kept under ``results/data/_batch_sweep70`` / ``_batch_sweep100`` (used later
for best-CE reporting alongside the scalar sweep KPIs).

Fig. 4(a) panels overlay the hand-digitized paper markers (the CSVs written by
extras/verify_digitization.py, loaded via gc_results) and omit the DC=0.25
series — the paper's Fig. 4(a) families start at DC=0.30. Fig. 4(b) keeps the
full 0.25-0.55 axis but is not overlaid: the hand-read CE markers carry
~0.05-0.1 dB scatter, so the paper image is the honest comparison (shown
side-by-side in the notebook).

    python figures/gen_fig4.py --run           # run grids missing from sweep_results.json
    python figures/gen_fig4.py --run --force   # re-run every grid
    python figures/gen_fig4.py                 # re-plot from the committed sweep_results.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "codes"))
import common  # noqa: E402
import gc_results as R  # noqa: E402  (digitized-paper-data loaders)
import gc_specs as S  # noqa: E402

common.load_dotenv()
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SWEEP_JSON = ROOT / "results" / "sweep_results.json"
BATCH_ROOT = ROOT / "results" / "data"

SWEEP_BANDWIDTH = 0.350  # 1.355-1.705 um — wide enough that no peak clips the band edge

# {grid key: (etch depth um, batch dir, plot label)}
GRIDS = {
    "etch70": (S.T_ETCH_NOMINAL, "_batch_sweep70", "twin etch=70 nm"),
    "etch100": (S.T_ETCH_CALIBRATED, "_batch_sweep100", "twin etch=100 nm"),
}
# The paper's Fig. 4(a) duty-cycle family starts at DC=0.30.
FIG4A_DUTY_CYCLES = [dc for dc in S.SWEEP_DUTY_CYCLES if round(dc, 2) >= 0.30]


def _load(p):
    p = Path(p)
    return json.loads(p.read_text()) if p.exists() else {}


def run_sweeps(force: bool = False) -> dict:
    """Run the (Lambda x DC) grid for every etch family not yet in
    sweep_results.json (all of them with ``force``); save after each grid."""
    import gc_fdtd as M  # lazy: only --run touches tidy3d

    out = _load(SWEEP_JSON)
    for key, (etch, batch_dir, _) in GRIDS.items():
        if out.get(key) and not force:
            print(f"[skip] {key} already in sweep_results.json ({len(out[key])} sims; "
                  f"--force to re-run)")
            continue
        print(f"\n== sweep {key} (etch={etch*1e3:.0f} nm), {len(S.SWEEP_PERIODS_NM)}x"
              f"{len(S.SWEEP_DUTY_CYCLES)} sims ==")
        (BATCH_ROOT / batch_dir).mkdir(parents=True, exist_ok=True)
        out[key] = M.run_sweep(t_etch_csi=etch, bandwidth=SWEEP_BANDWIDTH,
                               folder_name=f"vermeulen2010_{key}",
                               path_dir=BATCH_ROOT / batch_dir)
        SWEEP_JSON.write_text(json.dumps(out, indent=2, default=float))
        print(f"\nsaved {SWEEP_JSON} [{key}]")
    return out


def _by_period_dc(grid: dict) -> dict:
    """Reindex {tag: kpis} -> {(period_nm, dc): kpis}."""
    out = {}
    for r in grid.values():
        pp = r["params"]
        out[(int(round(pp["period"] * 1e3)), round(float(pp["duty_cycle"]), 2))] = r
    return out


def _plot_fig4a(g: dict, label: str, fname: str) -> None:
    """lambda_c vs period, one line per duty cycle (DC >= 0.30, as in the paper),
    digitized paper markers overlaid when present."""
    dig_a = R.digitized_fig4a()   # {dc: {"period_nm":[...], "lambda_c_nm":[...]}}
    fig, ax = plt.subplots(figsize=(6, 4.5))
    cmap = plt.cm.viridis(np.linspace(0, 0.92, len(FIG4A_DUTY_CYCLES)))
    for dc, col in zip(FIG4A_DUTY_CYCLES, cmap):
        xs, ys = [], []
        for per in S.SWEEP_PERIODS_NM:
            r = g.get((per, round(dc, 2)))
            if r:
                xs.append(per)
                ys.append(r["lambda_c_nm"])
        if xs:
            ax.plot(xs, ys, "-", color=col, marker="o", ms=3, lw=1.4)
        # paper overlay (digitized markers)
        sd = dig_a.get(round(dc, 2))
        if sd:
            ax.plot(sd["period_nm"], sd["lambda_c_nm"], "x", color=col, ms=7, mew=1.6)
        ax.plot([], [], "-", color=col, label=f"DC={dc:.2f}")  # legend proxy
    ax.plot([], [], "k-", label=label)
    if dig_a:
        ax.plot([], [], "kx", ms=7, mew=1.6, label="paper (digitized)")
    ax.set_xlabel("grating period Λ (nm)")
    ax.set_ylabel("central wavelength λc (nm)")
    ax.set_title(f"Fig. 4(a) — λc vs grating period — {label}")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, ncol=2)
    fig.tight_layout()
    fig.savefig(HERE / fname, dpi=140)
    plt.close(fig)
    print(f"saved {fname}")


def _plot_fig4b(g: dict, label: str, fname: str) -> None:
    """Peak CE vs duty cycle, one line per period."""
    fig, ax = plt.subplots(figsize=(6, 4.5))
    cmap = plt.cm.plasma(np.linspace(0, 0.88, len(S.SWEEP_PERIODS_NM)))
    for per, col in zip(S.SWEEP_PERIODS_NM, cmap):
        xs, ys = [], []
        for dc in S.SWEEP_DUTY_CYCLES:
            r = g.get((per, round(dc, 2)))
            if r:
                xs.append(dc)
                ys.append(r["ce_peak_db"])
        if xs:
            ax.plot(xs, ys, "-", color=col, marker="s", ms=3, lw=1.4)
        ax.plot([], [], "-", color=col, label=f"Λ={per} nm")
    ax.plot([], [], "k-", label=label)
    ax.set_xlabel("duty cycle (Si fraction)")
    ax.set_ylabel("peak coupling efficiency (dB)")
    ax.set_title(f"Fig. 4(b) — peak CE vs duty cycle — {label}")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, ncol=2)
    fig.tight_layout()
    fig.savefig(HERE / fname, dpi=140)
    plt.close(fig)
    print(f"saved {fname}")


def plot(res: dict) -> None:
    if res.get("etch70"):
        g70 = _by_period_dc(res["etch70"])
        _plot_fig4a(g70, GRIDS["etch70"][2], "fig4a_lambda_vs_period.png")
        _plot_fig4b(g70, GRIDS["etch70"][2], "fig4b_ce_vs_dc.png")
    if res.get("etch100"):
        g100 = _by_period_dc(res["etch100"])
        _plot_fig4a(g100, GRIDS["etch100"][2], "fig4a_lambda_vs_period_etch100.png")
        _plot_fig4b(g100, GRIDS["etch100"][2], "fig4b_ce_vs_dc_etch100.png")


def main() -> None:
    if "--run" in sys.argv:
        res = run_sweeps(force="--force" in sys.argv)
    else:
        res = _load(SWEEP_JSON)
        if not res:
            raise SystemExit("no sweep_results.json — run with --run first.")
        print("[replot] using committed sweep_results.json (no cloud)")
    plot(res)


if __name__ == "__main__":
    main()
