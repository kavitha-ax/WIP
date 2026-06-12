"""Step 3b: computed-vs-original replots.

For each figure with a reproducible model in reproduce.py, render the model
prediction next to the original figure image.
"""
from pathlib import Path

import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from reproduce import (
    BW_EO_eq1, S21_dB, SOLVER_INPUTS, efficiency_factor, load_params,
)

ROOT = Path(__file__).parent
BASE = "07_Slow-light silicon modulator with 110-GHz bandwidth - Han et al"


def panel(orig_img_id: str, title: str, plot_fn, out_name: str) -> None:
    fig = plt.figure(figsize=(12, 5))
    ax_o = fig.add_subplot(1, 2, 1)
    ax_o.imshow(mpimg.imread(ROOT / f"{BASE}_img-{orig_img_id}.png"))
    ax_o.set_title(f"Original Fig (img-{orig_img_id})", fontsize=10)
    ax_o.axis("off")
    ax_c = fig.add_subplot(1, 2, 2)
    plot_fn(ax_c)
    ax_c.set_title(f"Computed — {title}", fontsize=10)
    ax_c.grid(alpha=0.3)
    fig.tight_layout()
    out = ROOT / out_name
    fig.savefig(out, dpi=120, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {out.name}")


# ─── Fig 4D: headline S21 reproduction ────────────────────────────────────────
def fig4d(ax):
    p = load_params()
    BW_E = p["electrical_bandwidth_design"] * 1e9
    BW_O = p["optical_bandwidth_design"] * 1e9
    BW_meas = p["eo_bandwidth_measured"] * 1e9
    f = np.linspace(0.5e9, 130e9, 600)
    s21_model = np.array([S21_dB(fi, BW_E, BW_O) for fi in f])
    # Single-pole "EO-only" model for visual comparison
    s21_eo_only = np.array([-10*np.log10(1.0 + (fi/BW_meas)**2) for fi in f])

    # Overlay digitized measured curve (peak-normalized)
    df18 = pd.read_csv(ROOT / f"{BASE}_img-18_plot_data_FIXED.csv")
    meas = df18[df18.series_id == 0].sort_values("frequency").reset_index(drop=True)
    sm = meas.EO_response_S21.rolling(window=10, center=True, min_periods=3).median()
    peak = sm[meas.frequency < 50].max()
    meas_rel = sm - peak

    ax.plot(f/1e9, s21_model, "r-", lw=2,
            label=f"Cascaded poles (BW_E={BW_E/1e9:.0f}, BW_O={BW_O/1e9:.0f} GHz)")
    ax.plot(f/1e9, s21_eo_only, "g--", lw=1.5, alpha=0.7,
            label=f"Single-pole at 110 GHz")
    ax.scatter(meas.frequency, meas_rel, s=4, color="C0", alpha=0.5,
               label="Measured (digitized, peak-norm.)")
    ax.axhline(-3, color="gray", ls=":", lw=1)
    ax.axvline(BW_EO_eq1(BW_E, BW_O)/1e9, color="purple", ls=":", lw=1,
               label=f"Eq. 1 BW_EO={BW_EO_eq1(BW_E, BW_O)/1e9:.1f} GHz")
    ax.axvline(BW_meas/1e9, color="red", ls=":", lw=1,
               label="Measured 110 GHz")
    ax.set_xlabel("Frequency (GHz)")
    ax.set_ylabel("S21 (dB)")
    ax.set_xlim(0, 130)
    ax.set_ylim(-8, 1)
    ax.legend(fontsize=7, loc="lower left")


# ─── Fig 2E: η_eff(V) with back-fit η₀ ────────────────────────────────────────
def fig2e(ax):
    p = load_params()
    V_grid = np.linspace(0.1, 6.0, 100)
    # Reproduce low-doping curve using back-fit η₀ and the design n_g, V_bi
    eta_eff_model = [
        efficiency_factor(
            eta_0=SOLVER_INPUTS["eta_0"].nominal,
            V=V, V_bi=SOLVER_INPUTS["V_bi"].nominal,
            n_g=SOLVER_INPUTS["n_g"].nominal,
            N_r=p["resonators"], N_p=p["periods_per_supercell"],
            a=p["grating_period"] * 1e-9, lambda_0=p["center_wavelength"] * 1e-9,
        ) for V in V_grid
    ]
    df = pd.read_csv(ROOT / f"{BASE}_img-11_plot_data.csv")
    labels = ["Low doping (measured)", "Med doping (measured)", "High doping (measured)"]
    colors = ["C3", "C0", "C2"]
    for sid, grp in df.groupby("series_id"):
        gs = grp.sort_values("voltage_V")
        ax.plot(gs.voltage_V, gs.efficiency_factor, color=colors[int(sid)],
                lw=1.2, alpha=0.6, label=labels[int(sid)])
    ax.plot(V_grid, eta_eff_model, "k-", lw=2.5,
            label=f"Eq. 2 model (η₀={SOLVER_INPUTS['eta_0'].nominal:.2e}, "
                  f"V_bi={SOLVER_INPUTS['V_bi'].nominal:.1f} V)")
    ax.axhline(0.013, color="red", ls=":", lw=1, label="design 0.013 π/V")
    ax.axvline(4.0, color="gray", ls=":", lw=1)
    ax.scatter([4.0], [0.013], marker="*", s=200, color="black", zorder=5,
               label="design point")
    ax.set_xlabel("V (V)")
    ax.set_ylabel("η_eff (π/V)")
    ax.legend(fontsize=7)


# ─── Fig 4C passband: simple CROW Lorentzian envelope ─────────────────────────
def fig4c(ax):
    p = load_params()
    L0 = p["center_wavelength"]
    kappa = p["coupling_coefficient_measured"]
    delta_lambda = 2 * kappa * L0  # paper line 41
    lam = np.linspace(1540, 1560, 400)
    # Idealized flat-top: peak from -kappa*L0 to +kappa*L0, then -3 dB edges, then
    # sharp drop. Use a super-Gaussian as a band-pass envelope visualization only.
    halfwidth = delta_lambda / 2  # nm
    sg = -3 * (((lam - L0) / halfwidth) ** 4)  # super-Gaussian shape
    sg = np.clip(sg, -60, 0)

    df19 = pd.read_csv(ROOT / f"{BASE}_img-19_plot_data.csv")
    for sid, grp in df19.groupby("series_id"):
        gs = grp.sort_values("wavelength_nm")
        c = ["C0", "C3"][int(sid)]
        lbl = ["Experiment (digitized)", "Designed (digitized)"][int(sid)]
        ax.scatter(gs.wavelength_nm, gs.transmission_dB, s=4, color=c, alpha=0.5, label=lbl)
    ax.plot(lam, sg, "k-", lw=2,
            label=f"Super-Gaussian env. Δλ=2κλ₀={delta_lambda:.1f} nm")
    ax.axhline(-3, color="gray", ls=":", lw=1)
    ax.set_xlabel("λ (nm)")
    ax.set_ylabel("T (dB, normalized)")
    ax.set_xlim(1540, 1560)
    ax.set_ylim(-60, 5)
    ax.legend(fontsize=7)


if __name__ == "__main__":
    panel("18", "S21(f) = |H_E|²·|H_O|² + measured trace", fig4d, "replot_3b_fig4d.png")
    panel("11", "η_eff(V) — Eq. 2 with back-fit η₀ for low-doping",       fig2e, "replot_3b_fig2e.png")
    panel("19", "Fig 4C passband — super-Gaussian envelope with Δλ=2κλ₀", fig4c, "replot_3b_fig4c.png")
    print("\nStep 3b done.")
