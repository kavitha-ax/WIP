"""Peak-CE comparison: single-device engine vs the fiber-to-fiber replica.

The paper's −1.6 dB peak CE is a **fiber-to-fiber** measurement: two identical
couplers joined by a 300 µm waveguide, per-coupler efficiency = insertion
loss / 2. This figure overlays the twin's single-device CE spectrum against
the two-coupler replica's per-coupler spectra (IL/2 — the paper's own
arithmetic — plus the fiber→chip and chip→fiber decompositions) and the paper
value, and writes the scalar comparison to ``results/max_ce_comparison.json``.

The two normalization paths are independent (measured launched mode power for
the single device; a 1 W tilted GaussianBeam for the replica), so their
agreement validates the single-device CE normalization end-to-end.

Replay only (no cloud): reads ``../results/single_device_results.json``,
``../results/f2f_results.json`` and ``../results/data/_f2f_data.hdf5``.
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import tidy3d as td

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "codes"))

import gc_fdtd as M                       # noqa: E402  (bandwidth helper)
import gc_fdtd_fiber_to_fiber as G        # noqa: E402
import gc_specs as S                      # noqa: E402

RESULTS_DIR = ROOT / "results"
OUT_PNG = HERE / "max_ce_comparison.png"
OUT_JSON = RESULTS_DIR / "max_ce_comparison.json"

# ---- single-device run (the committed baseline) ------------------------------
sdr = json.loads((RESULTS_DIR / "single_device_results.json").read_text())
lam_sd = 1e3 * np.asarray(sdr["lambda_um"])
ce_sd = np.asarray(sdr["ce_db"])

# ---- fiber-to-fiber replica: measurement-equivalent spectra -------------------
f2f = json.loads((RESULTS_DIR / "f2f_results.json").read_text())
sd = td.SimulationData.from_file(str(RESULTS_DIR / "data" / "_f2f_data.hdf5"))
f = np.asarray(sd["mode_in"].amps.f.values)
lam = td.C_0 / f
g = S.GCParams()
arrive = np.abs(np.asarray(sd["mode_arrive"].amps.sel(direction="-", mode_index=0))) ** 2
ce_in_raw = np.abs(np.asarray(sd["mode_in"].amps.sel(direction="-", mode_index=0))) ** 2
fa = sd["field_above_out"]
Ey = fa.Ey.squeeze()
Hx = fa.Hx.squeeze()
x = np.asarray(Ey.x.values)
dx = float(np.mean(np.diff(x)))
P2 = G._fiber_power(np.asarray(Ey.values), np.asarray(Hx.values), x, lam, dx,
                    f2f["x_fiber_out_used"], g.waist_radius, -g.theta_deg, g.n_fluid)
o = np.argsort(lam)
lam_f2f = 1e3 * lam[o]
pc_db = 10 * np.log10(np.maximum(np.sqrt(S.XI ** 2 * P2[o]), 1e-12))      # IL/2
ce_in_db = 10 * np.log10(np.maximum(S.XI * ce_in_raw[o], 1e-12))          # fiber->chip
ce_out_db = 10 * np.log10(np.maximum(
    S.XI * P2[o] / np.maximum(arrive[o], 1e-30), 1e-12))                  # chip->fiber


def _kpis(lam_nm, ce_db):
    """Peak / lambda_c / contiguous interpolated bandwidths of one dB-spectrum."""
    lam_um = np.asarray(lam_nm) / 1e3
    ce_db = np.asarray(ce_db)
    i_pk = int(np.argmax(ce_db))
    return {
        "ce_peak_db": float(ce_db[i_pk]),
        "lambda_c_nm": float(lam_nm[i_pk]),
        "bw_1db_nm": M._bandwidth_nm(lam_um, ce_db, i_pk, 1.0),
        "bw_3db_nm": M._bandwidth_nm(lam_um, ce_db, i_pk, 3.0),
    }


# ---- figure -------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(9.5, 5.6))
ax.plot(lam_f2f, pc_db, color="tab:blue", lw=1.6, alpha=0.85,
        label="fiber-to-fiber replica: per-coupler = IL/2  (paper's method)")
ax.plot(lam_f2f, ce_in_db, color="tab:cyan", lw=1.0, alpha=0.7,
        label="f2f decomposition: fiber→chip CE$_{in}$")
ax.plot(lam_f2f, ce_out_db, color="tab:green", lw=1.0, alpha=0.7,
        label="f2f decomposition: chip→fiber")
ax.plot(lam_sd, ce_sd, color="tab:orange", lw=2.4,
        label="single-device run (÷ measured launch power)")
ax.plot([S.PAPER_LAMBDA_C_NM], [S.PAPER_CE_DB], "k*", ms=16,
        label="paper: −1.6 dB @ 1530 nm (BW 44/80 nm)")
ax.axhline(S.PAPER_CE_DB, color="k", lw=0.6, alpha=0.4)
ax.set_xlabel("wavelength (nm)")
ax.set_ylabel("per-coupler efficiency (dB)")
ax.set_xlim(1500, 1700)
ax.set_ylim(-5, 0)
ax.set_title("Vermeulen 2010 GC twin — peak CE: single-device vs "
             "fiber-to-fiber replica (nominal 70 nm etch)")
ax.grid(alpha=0.3)
ax.legend(loc="lower center", fontsize=8)
fig.tight_layout()
fig.savefig(OUT_PNG, dpi=130)
print(f"wrote {OUT_PNG}")

# ---- scalar comparison --------------------------------------------------------
comparison = {
    "paper": {
        "ce_peak_db": S.PAPER_CE_DB,
        "lambda_c_nm": S.PAPER_LAMBDA_C_NM,
        "bw_1db_nm": S.PAPER_BW_1DB_NM,
        "bw_3db_nm": S.PAPER_BW_3DB_NM,
    },
    "single_device": {
        **_kpis(lam_sd, ce_sd),
        "p_launch_at_lc": sdr.get("p_launch_at_lc"),
        "budget_closure_at_lc": sdr.get("budget_closure_at_lc"),
        "x_center_used": sdr.get("x_center_used"),
    },
    "f2f_per_coupler_IL_over_2": _kpis(lam_f2f, pc_db),
    "f2f_fiber_to_chip_CE_in": _kpis(lam_f2f, ce_in_db),
    "f2f_chip_to_fiber": _kpis(lam_f2f, ce_out_db),
}
OUT_JSON.write_text(json.dumps(comparison, indent=2))
print(f"wrote {OUT_JSON}")
