"""Generate the measurement-comparison figure: the fabrication-bias BLUE SHIFT.

The measured peak sits at 1535 nm (vs the 1550-nm design); the paper attributes
this to a ~7-nm fabrication bias toward larger hole widths (larger G -> lower
n_SWG -> the CE peak blue-shifts). We sweep an effective hole-width bias on the
flagship (apodized + mirror) and check the peak shift, holding the fiber facet
ANGLE fixed (only the position re-aligns per device, as in the measurement).

bias -> n_SWG: the apodization map n_SWG(G) has slope (2.20-2.80)/(0.194-0.104) =
-6.667 /um, so a +bias_nm hole bias shifts every period's n_SWG by
nswg_delta = -6.667e-3 * bias_nm.

Outputs: blueshift_results.json, blueshift.png. Needs TIDY3D_API_KEY.

    python figures/gen_blueshift.py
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
NF = (td.C_0 / np.linspace(1.50, 1.60, 31)).tolist()
SLOPE = (S.N_SWG_APOD_END - S.N_SWG_APOD_START) / (S.G_APOD_END - S.G_APOD_START)  # /um (~-6.667)
BIASES_NM = [0.0, 7.0, 14.0]


def _peak_par(wl, eta):
    wl = np.array(wl); eta = np.array(eta); o = np.argsort(wl); wl, eta = wl[o], eta[o]
    i = int(np.argmax(eta))
    if 0 < i < len(wl) - 1:
        x1, x2, x3 = wl[i-1], wl[i], wl[i+1]; y1, y2, y3 = eta[i-1], eta[i], eta[i+1]
        d = (x1-x2)*(x1-x3)*(x2-x3)
        if d != 0:
            a = (x3*(y2-y1)+x2*(y1-y3)+x1*(y3-y2))/d
            b_ = (x3**2*(y1-y2)+x2**2*(y3-y1)+x1**2*(y2-y3))/d
            if a != 0:
                return -b_/(2*a)
    return wl[i]


def main():
    st = S.STAGES["apodized_mirror"]
    sims = {f"bias{int(b)}": M.make_sim_apodized_stage(st, add_mirror=True, t_al=0.050,
            al_dl=0.003, nf_freqs=NF, nswg_delta=SLOPE * (b / 1e3)) for b in BIASES_NM}
    bd = web.Batch(simulations=sims, verbose=True).run(path_dir=str(HERE / "_batch_blueshift"))

    theta0 = M.spectral_kpis(bd["bias0"])["theta0_deg"]  # fixed facet angle from nominal
    res = {}
    fig, ax = plt.subplots(figsize=(8, 5))
    cols = {0.0: "black", 7.0: "tab:red", 14.0: "tab:orange"}
    for b in BIASES_NM:
        r = M.spectral_kpis(bd[f"bias{int(b)}"], fixed_theta=theta0)
        r["peak_wl_nm"] = _peak_par(r["wl_nf_nm"], r["eta_l"])
        res[b] = r
        wl, eta = np.array(r["wl_nf_nm"]), np.array(r["eta_l"]) * 100
        o = np.argsort(wl)
        ax.plot(wl[o], eta[o], color=cols[b], lw=2,
                label=f"bias +{b:.0f} nm: peak {r['peak_wl_nm']:.0f} nm, {r['peak_eta_dB']:.2f} dB")
    ax.axvline(1550, color="0.6", ls=":", lw=1); ax.axvline(1535, color="0.6", ls=":", lw=1)
    ax.text(1550, ax.get_ylim()[1]*0.5, "1550 (design)", rotation=90, va="center", fontsize=7)
    ax.text(1535, ax.get_ylim()[1]*0.5, "1535 (measured)", rotation=90, va="center", fontsize=7)
    ax.set_xlabel("wavelength (nm)"); ax.set_ylabel("coupling efficiency (%)")
    ax.set_title("Measurement comparison — fabrication-bias blue shift (apodized + mirror)")
    ax.grid(alpha=0.3); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(HERE / "blueshift.png", dpi=130); plt.close(fig)
    (HERE / "blueshift_results.json").write_text(json.dumps(res, indent=2, default=float))

    p0 = res[0.0]["peak_wl_nm"]
    print(f"\n{'bias (nm)':>10}{'peak λ (nm)':>13}{'shift (nm)':>12}{'peak CE (dB)':>14}")
    for b in BIASES_NM:
        r = res[b]
        print(f"{b:>10.0f}{r['peak_wl_nm']:>13.0f}{r['peak_wl_nm']-p0:>12.1f}{r['peak_eta_dB']:>14.2f}")
    shift7 = res[7.0]["peak_wl_nm"] - p0
    print(f"\n  +7 nm bias -> {shift7:.0f} nm shift   [paper: ~15 nm blue shift, 1550->1535]")
    print("saved blueshift.png, blueshift_results.json")


if __name__ == "__main__":
    main()
