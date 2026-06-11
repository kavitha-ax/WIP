"""Generate paper Fig. 3(a): the apodization optimization surface.

Optimize the apodized coupler (no mirror, theta = 27 deg) over two knobs:
  * N_a   -- number of apodized periods (in [2,20]); the remaining (25 - N_a)
             periods inherit the uniform-27 deg tail.
  * the n_SWG apodization RANGE: n_SWG drops linearly from 2.80 (period 1) to a
             chosen end value (1.80 .. 2.60).
The labelled optimum is -1.92 dB (64.3 %) at N_a = 10 and range [2.80 -> 2.20].

The radiation angle is pinned at 27 deg, so the longitudinal pitch is chirped to
satisfy phase matching at every period, Lambda_z,i = lambda0 / (n_eff - sin 27),
with n_eff(n_SWG) a linear map anchored on the two endpoints
(n_SWG=2.80 -> 751 nm ; n_SWG=2.20 -> 847 nm). (N_a=10, end=2.20) reproduces
stage 3 exactly. Heavy batch (5 ranges x 10 N_a = 50 small 2-D sims, no mirror).

    python figures/gen_fig3a.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import tidy3d as td
from tidy3d import web

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "codes"))
import common  # noqa: E402
import gc_fdtd as M  # noqa: E402
import gc_specs as S  # noqa: E402

common.load_dotenv()
HERE = Path(__file__).resolve().parent
THETA = 27.0
SIN_T = float(np.sin(np.radians(THETA)))

# n_eff(n_SWG) linear map, anchored on the endpoints (theta = 27 deg).
_NEFF_280 = S.LAMBDA0 / S.LAMBDA_Z_APOD_START + SIN_T
_NEFF_220 = S.LAMBDA0 / S.LAMBDA_Z_APOD_END + SIN_T
_NEFF_SLOPE = (_NEFF_280 - _NEFF_220) / (S.N_SWG_APOD_START - S.N_SWG_APOD_END)


def n_eff(n_swg):
    return _NEFF_220 + _NEFF_SLOPE * (n_swg - S.N_SWG_APOD_END)


def lambda_z_for(n_swg):
    return S.LAMBDA0 / (n_eff(n_swg) - SIN_T)


N_A_LIST = list(range(2, 21, 2))                  # 2,4,...,20
NSWG_END_LIST = [1.80, 2.00, 2.20, 2.40, 2.60]
NTOT = S.N_PERIODS_TOTAL                            # 25


def make_stage(n_a: int, nswg_end: float) -> S.StageParams:
    t = np.linspace(0.0, 1.0, n_a)
    nswg_apod = S.N_SWG_APOD_START + t * (nswg_end - S.N_SWG_APOD_START)
    lz_apod = np.linspace(S.LAMBDA_Z_APOD_START, lambda_z_for(nswg_end), n_a)
    g_apod = S.G_APOD_START + t * (S.G_APOD_END - S.G_APOD_START)
    n_tail = NTOT - n_a
    return S.StageParams(
        key=f"na{n_a}_end{nswg_end:.2f}", label=f"N_a={n_a}, [2.80->{nswg_end:.2f}]",
        theta_deg=THETA, apodized=True, add_mirror=False, n_periods=NTOT,
        period_lengths=np.concatenate([lz_apod, np.full(n_tail, 0.810)]),
        nswg_trench=np.concatenate([nswg_apod, np.full(n_tail, S.N_SWG_UNIFORM)]),
        hole_widths_G=np.concatenate([g_apod, np.full(n_tail, S.G_UNIFORM)]),
        eta_db_paper=float("nan"), eta_pct_paper=float("nan"),
        p_up_paper=None, p_down_paper=None, overlap_paper=None,
        notes="Fig 3(a) optimization grid point.")


def main():
    sims = {f"na{na}_end{int(round(end*100))}": M.make_sim_apodized_stage(
                make_stage(na, end), add_mirror=False, min_steps=24)
            for end in NSWG_END_LIST for na in N_A_LIST}
    print(f"submitting {len(sims)} sims ...")
    bd = web.Batch(simulations=sims, verbose=True).run(path_dir=str(HERE / "_batch_fig3a"))

    eta_db = np.full((len(NSWG_END_LIST), len(N_A_LIST)), np.nan)
    eta_pct = np.full_like(eta_db, np.nan)
    for ie, end in enumerate(NSWG_END_LIST):
        for ia, na in enumerate(N_A_LIST):
            kp = M.full_kpis(bd[f"na{na}_end{int(round(end*100))}"])
            eta_db[ie, ia] = kp["eta_dB"]
            eta_pct[ie, ia] = kp["eta_total"] * 100.0
    (HERE / "fig3a_results.json").write_text(json.dumps(
        {"N_a": N_A_LIST, "nswg_end": NSWG_END_LIST,
         "eta_db": eta_db.tolist(), "eta_pct": eta_pct.tolist()}, indent=2))
    ie_b, ia_b = np.unravel_index(int(np.nanargmax(eta_db)), eta_db.shape)

    # ---- primary plot: paper-style 2-D map ----
    from scipy.interpolate import RectBivariateSpline
    yv, xv = np.array(NSWG_END_LIST), np.array(N_A_LIST, dtype=float)
    spline = RectBivariateSpline(yv, xv, eta_db, kx=3, ky=3)
    xf = np.linspace(xv.min(), xv.max(), 240)
    yf = np.linspace(yv.min(), yv.max(), 240)
    Zf = spline(yf, xf)
    fig, ax = plt.subplots(figsize=(7.2, 5))
    vmin = float(np.floor(np.nanmin(eta_db) * 10) / 10)
    pc = ax.pcolormesh(xf, yf, Zf, shading="gouraud", cmap="jet", vmin=vmin, vmax=-1.9)
    fig.colorbar(pc, ax=ax, label="Coupling efficiency [dB]")
    ax.contour(xf, yf, Zf, levels=np.arange(np.ceil(vmin), -1.9, 0.2),
               colors="k", linewidths=0.3, alpha=0.25)
    ax.axhline(2.20, color="w", ls="--", lw=1.0)
    ax.plot([10, 10], [yf.min(), 2.20], color="w", ls="--", lw=1.0)
    ax.plot(10, 2.20, "wo", ms=9, mec="k", zorder=6)
    ax.annotate("-1.92 dB", (10, 2.20), (7.3, 2.13), color="w", fontsize=11, fontweight="bold")
    ax.plot(N_A_LIST[ia_b], NSWG_END_LIST[ie_b], "k*", ms=15, mec="w", mew=0.8,
            zorder=6, label=f"our max ({eta_db[ie_b, ia_b]:.2f} dB)")
    ax.set_xlabel("Number of apodized periods $N_a$")
    ax.set_ylabel("Range of SWG indices")
    ax.set_yticks(NSWG_END_LIST); ax.set_yticklabels([f"2.8–{e:.1f}" for e in NSWG_END_LIST])
    ax.invert_yaxis()
    ax.set_xticks(N_A_LIST)
    ax.set_title("Fig. 3(a) reproduction — apodization optimization (no mirror, θ=27°)")
    ax.legend(loc="lower right", fontsize=8, framealpha=0.85)
    fig.tight_layout(); fig.savefig(HERE / "fig3a_map.png", dpi=140); plt.close(fig)

    # ---- supplementary: CE vs N_a, one curve per range ----
    fig, ax = plt.subplots(figsize=(8, 5))
    cmap = plt.cm.viridis(np.linspace(0, 0.9, len(NSWG_END_LIST)))
    for ie, end in enumerate(NSWG_END_LIST):
        ax.plot(N_A_LIST, eta_db[ie], "o-", color=cmap[ie], lw=1.8, ms=5, label=f"[2.80→{end:.2f}]")
    ax.plot(N_A_LIST[ia_b], eta_db[ie_b, ia_b], "r*", ms=18, mec="k", zorder=5,
            label=f"max {eta_db[ie_b, ia_b]:.2f} dB (N_a={N_A_LIST[ia_b]}, →{NSWG_END_LIST[ie_b]:.2f})")
    ax.axhline(-1.92, color="0.6", ls=":", lw=1)
    ax.text(N_A_LIST[0], -1.92, " paper optimum -1.92 dB", va="bottom", fontsize=7, color="0.4")
    ax.set_xlabel("number of apodized periods $N_a$"); ax.set_ylabel("coupling efficiency (dB)")
    ax.set_title("Fig. 3(a) reproduction — apodization optimization (no mirror, θ=27°)")
    ax.set_xticks(N_A_LIST); ax.grid(alpha=0.3); ax.legend(fontsize=8, title="n$_{SWG}$ range")
    fig.tight_layout(); fig.savefig(HERE / "fig3a_curves.png", dpi=140); plt.close(fig)

    print(f"\n  surface max: {eta_db[ie_b, ia_b]:.2f} dB ({eta_pct[ie_b, ia_b]:.1f} %) "
          f"at N_a={N_A_LIST[ia_b]}, range [2.80->{NSWG_END_LIST[ie_b]:.2f}]")
    print("  paper optimum: -1.92 dB (64.3 %) at N_a=10, range [2.80->2.20]")
    print("saved fig3a_map.png, fig3a_curves.png, fig3a_results.json")


if __name__ == "__main__":
    main()
