"""mode_solve_neff.py — stage-0 effective-index solver + local compute().

Used in: **stage 0** (the local-compute stage). It is the module that
``verification.json`` points ``sim_params.builder = "modesolver"`` at, exposing a
``compute()`` that returns the full stage-0 results dict. It provides:
  (1) the analytic 3-layer asymmetric-slab TE0 dispersion (re-exported from
      ``gc_specs``; pure scipy), and
  (2) tidy3d's vectorial ModeSolver for the same slab and the 12-um SOI *strip* —
      the 3-D -> 2-D reduction check (paper Fig. 2): strip n_eff ~ slab n_eff
      justifies psi(x,y) ~= psi1(x) psi2(y).
The ~80% uniform-grating Gaussian-overlap ceiling (pure numpy) comes from
``gc_specs.uniform_overlap_ceiling`` and is bundled here by ``compute()``.

The ModeSolver runs **locally** (``ms.solve()``; no cloud, no FlexCredits) but
imports tidy3d, so this module is imported only under
``stage_0_uniform/run_stage.py --run``. The replay path reads the cached
``results/stage_0_uniform.json`` and never imports it.

Referenced by ``cross_validation/README.md`` (method-vs-method: analytic
dispersion vs ModeSolver).
"""

from __future__ import annotations

import numpy as np

import gc_specs as S
from gc_specs import slab_te_analytic, implied_n_si  # pure-scipy analytic dispersion

import tidy3d as td
from tidy3d.plugins.mode import ModeSolver

td.config.logging_level = "ERROR"

INF = 1.0e3
mat_si = td.Medium(permittivity=S.N_SI ** 2)
mat_oxt = td.Medium(permittivity=S.N_TOP ** 2)
mat_oxb = td.Medium(permittivity=S.N_BOX ** 2)
MSPW = 80  # fine grid: staircased Si interfaces need this to reproduce analytic ~1e-3


# ---------------------------------------------------------------------------
# tidy3d local ModeSolver — slab and 12-um strip
# ---------------------------------------------------------------------------
def slab_neff_modesolve(d, lda=S.LAMBDA0):
    """TE0 index of the slab (top oxide / Si core thickness d / semi-infinite BOX)
    via the local 2-D (x-invariant) ModeSolver. Returns Re(n_eff)."""
    freq = td.C_0 / lda
    y_hi, y_lo = d + S.T_TOP, -2.0
    yc, Ly = 0.5 * (y_hi + y_lo), y_hi - y_lo
    structs = [
        td.Structure(geometry=td.Box.from_bounds((-INF, 0, -INF), (INF, y_hi, INF)), medium=mat_oxt),
        td.Structure(geometry=td.Box.from_bounds((-INF, y_lo, -INF), (INF, 0, INF)), medium=mat_oxb),
        td.Structure(geometry=td.Box.from_bounds((-INF, 0, -INF), (INF, d, INF)), medium=mat_si),
    ]
    sim = td.Simulation(
        center=(0, yc, 0), size=(0, Ly, 2.0),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=MSPW, wavelength=lda),
        structures=structs, sources=[], run_time=1e-13,
        boundary_spec=td.BoundarySpec(x=td.Boundary.periodic(), y=td.Boundary.pml(), z=td.Boundary.pml()),
    )
    ms = ModeSolver(simulation=sim, plane=td.Box(center=(0, yc, 0), size=(td.inf, Ly - 0.4, 0)),
                    mode_spec=td.ModeSpec(num_modes=2, target_neff=S.N_SI), freqs=[freq])
    data = ms.solve()
    nes = [complex(data.n_eff.isel(mode_index=i).values.ravel()[0]) for i in range(2)]
    tes = [float(np.asarray(data.TE_fraction.isel(mode_index=i).values).ravel()[0]) for i in range(2)]
    te0 = [i for i in range(2) if tes[i] > 0.5] or [int(np.argmax(tes))]
    return float(max(nes[i].real for i in te0))


def strip_neff(w_strip=12.0, t_box=S.T_BOX, num_modes=6, mspw=22):
    """Fully-vectorial 2-D ModeSolver quasi-TE0 index of a ``w_strip``-um SOI strip
    (top oxide / 220 nm Si core / BOX / semi-infinite oxide below — no substrate,
    matching the analytic slab). Returns (neff_real, TE_fraction, core_confinement)."""
    freq0 = td.C_0 / S.LAMBDA0
    x_pad = 4.0
    Lx = w_strip + 2 * x_pad
    y_hi, y_lo = S.T_SI + S.T_TOP, -(t_box + 0.6)
    structs = [
        td.Structure(geometry=td.Box.from_bounds((-INF, 0, -INF), (INF, y_hi, INF)), medium=mat_oxt),
        td.Structure(geometry=td.Box.from_bounds((-INF, -INF, -INF), (INF, 0, INF)), medium=mat_oxb),
        td.Structure(geometry=td.Box(center=(0, S.T_SI / 2, 0), size=(w_strip, S.T_SI, td.inf)), medium=mat_si),
    ]
    sim = td.Simulation(
        center=(0, (y_lo + y_hi) / 2, 0), size=(Lx, y_hi - y_lo, 2.0),
        grid_spec=td.GridSpec.auto(min_steps_per_wvl=mspw, wavelength=S.LAMBDA0),
        structures=structs, sources=[], run_time=1e-13,
        boundary_spec=td.BoundarySpec(x=td.Boundary.pml(), y=td.Boundary.pml(), z=td.Boundary.periodic()),
    )
    plane = td.Box(center=(0, (y_lo + y_hi) / 2, 0), size=(Lx - 0.5, (y_hi - y_lo) - 0.2, 0))
    ms = ModeSolver(simulation=sim, plane=plane,
                    mode_spec=td.ModeSpec(num_modes=num_modes, target_neff=2.84), freqs=[freq0])
    data = ms.solve()
    E2 = (np.abs(data.Ex) ** 2 + np.abs(data.Ey) ** 2 + np.abs(data.Ez) ** 2).sel(f=freq0)
    xc, yc = E2.x.values, E2.y.values
    core_mask = (np.abs(xc)[:, None] < w_strip / 2 + 0.1) & (yc[None, :] >= -0.02) & (yc[None, :] <= S.T_SI + 0.02)
    confs, nes = [], []
    for i in range(num_modes):
        e2 = np.real(E2.isel(mode_index=i).sum(dim="z").transpose("x", "y").values)
        confs.append(float(e2[core_mask].sum() / e2.sum()))
        nes.append(complex(data.n_eff.isel(mode_index=i).values.ravel()[0]))
    core = [i for i, c in enumerate(confs) if c > 0.5] or [int(np.argmax(confs))]
    j = core[0]
    Ex = data.Ex.isel(mode_index=j).sel(f=freq0).squeeze()
    field = {"x": Ex.x.values.tolist(), "y": Ex.y.values.tolist(),
             "Ex": np.real(Ex.transpose("x", "y").values).tolist(),
             "w_strip": w_strip, "neff": float(nes[j].real)}
    return float(nes[j].real), field, float(confs[j])


# ---------------------------------------------------------------------------
# Local compute() for the stage-0 runner (builder = "modesolver")
# ---------------------------------------------------------------------------
def compute_neff(etch_grid=None):
    """Stage-0 effective-index block: analytic vs ModeSolver slab n_eff (unetched
    + etched sweep) and the 12-um strip n_eff (3D->2D reduction). Local; no cloud."""
    if etch_grid is None:
        etch_grid = np.round(np.linspace(0.0, 0.16, 33), 4)
    neff_unetch = slab_neff_modesolve(S.T_SI)
    neff_etched = [slab_neff_modesolve(S.T_SI - ed) for ed in etch_grid]
    neff_etched_analytic = [slab_te_analytic(S.T_SI - ed) for ed in etch_grid]
    neff_slab_analytic = slab_te_analytic(S.T_SI)
    neff_strip, strip_field, conf = strip_neff(12.0)
    return {
        "_strip_field": strip_field,  # popped by compute() -> saved as npz (Fig. 2)
        "neff_unetch": round(neff_unetch, 4),
        "neff_slab_analytic": round(neff_slab_analytic, 4),
        "neff_strip": round(neff_strip, 4),
        "strip_core_confinement": round(conf, 3),
        "dneff_strip_slab": round(abs(neff_strip - neff_slab_analytic), 4),
        "implied_n_si_paper": round(implied_n_si(), 4),
        "ed_grid": [float(x) for x in etch_grid],
        "neff_etched": [round(x, 4) for x in neff_etched],
        "neff_etched_analytic": [round(x, 4) for x in neff_etched_analytic],
    }


def compute() -> dict:
    """Full stage-0 results: the effective-index block (compute_neff) plus the
    ~80% uniform-grating Gaussian-overlap ceiling (gc_specs, pure numpy). This is
    what ``common.run_stage_main`` calls for the ``modesolver`` builder under --run.
    The 12-um strip mode field (Fig. 2) is cached to results/stage0_strip_field.npz."""
    from pathlib import Path

    d = compute_neff()
    sf = d.pop("_strip_field", None)
    if sf:
        out = Path(__file__).resolve().parent.parent / "results" / "stage0_strip_field.npz"
        np.savez(out, x=np.array(sf["x"]), y=np.array(sf["y"]), Ex=np.array(sf["Ex"]))
    mx, pars, curve = S.uniform_overlap_ceiling()
    d["uniform_overlap_max"] = round(mx, 4)
    d["uniform_overlap_alpha_w"] = round(pars["alpha_w"], 3)
    d["uniform_ceiling_curve"] = curve
    return d
