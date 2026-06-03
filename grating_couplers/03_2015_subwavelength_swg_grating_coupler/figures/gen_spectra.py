"""Generate the spectra figures (paper Fig. 2(b) and Fig. 3(b)) + the 3-dB
bandwidth, by running the four configurations on the tidy3d cloud.

Fig. 2(b): P_up / P_down vs lambda for the uniform 10 deg & 27 deg couplers.
Fig. 3(b): CE(lambda) for all four configs. CE(lambda) uses a FIXED fiber
(aligned once at lambda0), so the overlap rolls off as the beam tilts with
wavelength -> that sets the bandwidth.

Outputs (in this figures/ folder): spectra_results.json, fig2b_updown.png,
fig3b_ce.png. Needs TIDY3D_API_KEY (see ../.env.secrets).

    python figures/gen_spectra.py
"""

from __future__ import annotations

import json
import os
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
NF = (td.C_0 / np.linspace(1.50, 1.60, 31)).tolist()  # near-field freqs across the band

CONFIGS = {
    "uniform_10deg": dict(maker="u", period=0.718, label="uniform 10deg", paper=-5.3),
    "uniform_27deg": dict(maker="u", period=0.810, label="uniform 27deg", paper=-2.6),
    "apodized": dict(maker="a", key="apodized_no_mirror", label="apodized (no mirror)", paper=-1.92),
    "apodized_mirror": dict(maker="a", key="apodized_mirror", label="apodized + mirror", paper=-0.67),
}


def build(name, cfg):
    if cfg["maker"] == "u":
        return M.make_sim(cfg["period"], 2.40, nf_freqs=NF)
    if name == "apodized_mirror":
        # robust ~50 nm Al (near-lossless), matching the fabricated device.
        return M.make_sim_apodized_stage(S.STAGES[cfg["key"]], add_mirror=True,
                                         t_al=0.050, al_dl=0.003, nf_freqs=NF)
    return M.make_sim_apodized_stage(S.STAGES[cfg["key"]], nf_freqs=NF)


def main(replot=False):
    if replot:
        # Re-plot from the committed spectra_results.json (no cloud).
        res = json.loads((HERE / "spectra_results.json").read_text())
        print("[--replot] using committed spectra_results.json (no cloud)")
    else:
        sims = {n: build(n, c) for n, c in CONFIGS.items()}
        bd = web.Batch(simulations=sims, verbose=True).run(path_dir=str(HERE / "_batch_spectra"))
        res = {n: M.spectral_kpis(bd[n]) for n in CONFIGS}
        (HERE / "spectra_results.json").write_text(json.dumps(res, indent=2, default=float))

    # ---- Fig. 3(b): CE(lambda) in dB, four configs (matches the paper's dB axis) ----
    fig, ax = plt.subplots(figsize=(8, 5))
    # Colors match the paper's Fig. 3(b): 10°=red, 27°=blue, apodized=black, +mirror=magenta.
    colors = {"uniform_10deg": "red", "uniform_27deg": "blue",
              "apodized": "black", "apodized_mirror": "magenta"}
    for n, c in CONFIGS.items():
        r = res[n]
        wl, eta = np.array(r["wl_nf_nm"]), np.array(r["eta_dB"])
        o = np.argsort(wl)
        ax.plot(wl[o], eta[o], color=colors[n], lw=2,
                label=f"{c['label']}: pk {r['peak_eta_dB']:.2f} dB, BW {r['bw_3dB_nm']:.0f} nm")
    ax.set_xlabel("wavelength (nm)"); ax.set_ylabel("coupling efficiency (dB)")
    ax.set_xlim(1500, 1600); ax.set_ylim(-12, 0)
    ax.set_title("Fig. 3(b) reproduction — CE(λ) in dB, four configs"); ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="lower center")
    fig.tight_layout(); fig.savefig(HERE / "fig3b_ce.png", dpi=130); plt.close(fig)

    # ---- Fig. 2(b): P_up / P_down for the uniform couplers ----
    fig, ax = plt.subplots(figsize=(8, 5))
    for n, col in (("uniform_10deg", "tab:blue"), ("uniform_27deg", "tab:red")):
        r = res[n]
        wl = np.array(r["wl_flux_nm"]); o = np.argsort(wl)
        ax.plot(wl[o], np.array(r["P_up_l"])[o] * 100, color=col, lw=2,
                label=f"P_up {CONFIGS[n]['label']}")
        ax.plot(wl[o], np.array(r["P_down_l"])[o] * 100, color=col, lw=1.3, ls="--",
                label=f"P_down {CONFIGS[n]['label']}")
    ax.set_xlabel("wavelength (nm)"); ax.set_ylabel("diffracted power (%)")
    ax.set_xlim(1500, 1600); ax.set_title("Fig. 2(b) reproduction — up/down power")
    ax.grid(alpha=0.3); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(HERE / "fig2b_updown.png", dpi=130); plt.close(fig)

    print(f"\n{'config':<22}{'peak CE':>9}{'peak λ':>9}{'3dB BW':>9}{'paper pk':>9}")
    for n, c in CONFIGS.items():
        r = res[n]
        print(f"{c['label']:<22}{r['peak_eta_dB']:>7.2f}dB{r['peak_wl_nm']:>8.0f}nm"
              f"{r['bw_3dB_nm']:>7.0f}nm{c['paper']:>8.2f}dB")
    print("\n(paper 3-dB BW = 60 nm, measured, apodized + mirror)")
    print("saved fig3b_ce.png, fig2b_updown.png, spectra_results.json")


if __name__ == "__main__":
    main(replot="--replot" in sys.argv)
