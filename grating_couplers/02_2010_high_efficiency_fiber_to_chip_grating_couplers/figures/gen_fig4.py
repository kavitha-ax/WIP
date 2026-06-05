"""Reproduce paper Fig. 4 — the (grating-period x duty-cycle) parameter sweep.

Fig. 4(a): central wavelength lambda_c vs grating period Lambda, one curve per
           duty cycle.
Fig. 4(b): peak coupling efficiency vs duty cycle, one curve per grating period.

Both panels are drawn for the nominal 70 nm etch (solid) and the calibrated
100 nm etch (dashed); the calibrated etch is the one whose lambda_c lands on the
paper's measured values (see cross_validation/). Each panel is overlaid against
the hand-digitized paper markers (the CSVs written by extras/verify_digitization.py,
loaded via gc_results) when present — otherwise the twin curves are drawn alone and
the notebook shows the paper image beside them.

    python figures/gen_fig4.py --run      # 2 x 30 cloud sims -> sweep_results.json + PNGs
    python figures/gen_fig4.py            # re-plot from the committed sweep_results.json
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
SWEEP_JSON = HERE / "sweep_results.json"

SWEEP_BANDWIDTH = 0.350  # 1.355-1.705 um — wide enough that no peak clips the band edge


def _load(p):
    p = Path(p)
    return json.loads(p.read_text()) if p.exists() else {}


def run_sweeps() -> dict:
    """Run the full grid at etch=70 nm and etch=100 nm; return the combined dict."""
    import gc_fdtd as M  # lazy: only --run touches tidy3d
    out = {}
    for tag, etch, sub in (("etch70", S.T_ETCH_NOMINAL, "_batch_sweep70"),
                           ("etch100", S.T_ETCH_CALIBRATED, "_batch_sweep100")):
        print(f"\n== sweep {tag} (etch={etch*1e3:.0f} nm), {len(S.SWEEP_PERIODS_NM)}x"
              f"{len(S.SWEEP_DUTY_CYCLES)} sims ==")
        out[tag] = M.run_sweep(t_etch_csi=etch, bandwidth=SWEEP_BANDWIDTH,
                               folder_name=f"vermeulen2010_{tag}", path_dir=HERE / sub)
    SWEEP_JSON.write_text(json.dumps(out, indent=2, default=float))
    print(f"\nsaved {SWEEP_JSON}")
    return out


def _by_period_dc(grid: dict) -> dict:
    """Reindex {tag: kpis} -> {(period_nm, dc): kpis}."""
    out = {}
    for r in grid.values():
        pp = r["params"]
        out[(int(round(pp["period"] * 1e3)), round(float(pp["duty_cycle"]), 2))] = r
    return out


def plot(res: dict) -> None:
    # Fig. 4(a) overlays the hand-read paper markers (digitization there is
    # accurate, |Δλc| <= ~4 nm). Fig. 4(b) does NOT: its hand-read CE markers
    # carry ~0.05-0.1 dB scatter (the curves aren't even monotonic), so the twin
    # Fig. 4(b) is shown alone and compared to the paper image side-by-side in the
    # notebook instead.
    dig_a = R.digitized_fig4a()   # {dc: {"period_nm":[...], "lambda_c_nm":[...]}}
    g70 = _by_period_dc(res.get("etch70", {}))
    g100 = _by_period_dc(res.get("etch100", {}))

    # ---- Fig. 4(a): lambda_c vs period, one line per duty cycle ----
    fig, ax = plt.subplots(figsize=(6, 4.5))
    cmap = plt.cm.viridis(np.linspace(0, 0.92, len(S.SWEEP_DUTY_CYCLES)))
    for dc, col in zip(S.SWEEP_DUTY_CYCLES, cmap):
        for grid, ls, lab in ((g70, "-", None), (g100, "--", None)):
            xs, ys = [], []
            for per in S.SWEEP_PERIODS_NM:
                r = grid.get((per, round(dc, 2)))
                if r:
                    xs.append(per)
                    ys.append(r["lambda_c_nm"])
            if xs:
                ax.plot(xs, ys, ls, color=col, marker="o", ms=3, lw=1.4)
        # paper overlay (digitized markers)
        sd = dig_a.get(round(dc, 2))
        if sd:
            ax.plot(sd["period_nm"], sd["lambda_c_nm"], "x", color=col, ms=7, mew=1.6)
        ax.plot([], [], "-", color=col, label=f"DC={dc:.2f}")  # legend proxy
    ax.plot([], [], "k-", label="twin etch=70 nm")
    ax.plot([], [], "k--", label="twin etch=100 nm")
    if dig_a:
        ax.plot([], [], "kx", ms=7, mew=1.6, label="paper (digitized)")
    ax.set_xlabel("grating period Λ (nm)")
    ax.set_ylabel("central wavelength λc (nm)")
    ax.set_title("Fig. 4(a) — λc vs grating period")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, ncol=2)
    fig.tight_layout()
    fig.savefig(HERE / "fig4a_lambda_vs_period.png", dpi=140)
    plt.close(fig)

    # ---- Fig. 4(b): peak CE vs duty cycle, one line per period ----
    fig, ax = plt.subplots(figsize=(6, 4.5))
    cmap = plt.cm.plasma(np.linspace(0, 0.88, len(S.SWEEP_PERIODS_NM)))
    for per, col in zip(S.SWEEP_PERIODS_NM, cmap):
        for grid, ls in ((g70, "-"), (g100, "--")):
            xs, ys = [], []
            for dc in S.SWEEP_DUTY_CYCLES:
                r = grid.get((per, round(dc, 2)))
                if r:
                    xs.append(dc)
                    ys.append(r["ce_peak_db"])
            if xs:
                ax.plot(xs, ys, ls, color=col, marker="s", ms=3, lw=1.4)
        ax.plot([], [], "-", color=col, label=f"Λ={per} nm")
    ax.plot([], [], "k-", label="twin etch=70 nm")
    ax.plot([], [], "k--", label="twin etch=100 nm")
    ax.set_xlabel("duty cycle (Si fraction)")
    ax.set_ylabel("peak coupling efficiency (dB)")
    ax.set_title("Fig. 4(b) — peak CE vs duty cycle")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, ncol=2)
    fig.tight_layout()
    fig.savefig(HERE / "fig4b_ce_vs_dc.png", dpi=140)
    plt.close(fig)
    print("saved fig4a_lambda_vs_period.png, fig4b_ce_vs_dc.png")


def main() -> None:
    if "--run" in sys.argv:
        res = run_sweeps()
    else:
        res = _load(SWEEP_JSON)
        if not res:
            raise SystemExit("no sweep_results.json — run with --run first.")
        print("[replot] using committed sweep_results.json (no cloud)")
    plot(res)


if __name__ == "__main__":
    main()
