"""fdtdx scene builder + runner for Taillaert-2004 stages 2 & 3.

Plain importable module (no marimo) so it can be run/verified on CPU. The
marimo notebook ``taillaert_fdtdx.py`` imports ``build_scene`` / ``run_stage``
from here for presentation + JSON caching.

Coordinate convention (matches the reference `franks/benedikovic_2015_gc`
fdtdx notebook): **x = propagation along the grating, y = lateral (periodic,
true-2D), z = vertical (PML)**. The twin (tidy3d) uses y=vertical, z=propagation;
its `gc_specs.overlap_M(E, coord)` is polarization-label-agnostic — it overlaps
the lateral transverse-E sampled along the propagation axis with a tilted fiber
Gaussian. Here that lateral field is `Ey(x)`.

Geometry, materials and fiber are pulled verbatim from the twin via
``cv_loader.gc_specs`` (single source of truth): same n_Si/n_box/n_top, same
``grooves_from_params`` (5 nm quant, 30 nm min), same DBR quarter-wave stack.
"""

from __future__ import annotations

import os

# JAX picks its backend at first use; choose before importing jax. On a GPU pod
# set JAX_PLATFORMS=cuda,cpu. Default here keeps CPU so the module is runnable
# anywhere; callers can override the env var before import.
os.environ.setdefault("JAX_PLATFORMS", "cpu")

import jax
import jax.numpy as jnp
import numpy as np
import fdtdx

import cv_loader

gs = cv_loader.gc_specs
UM = 1e-6

# --- constants from the twin (single source of truth) ---
N_SI = float(gs.N_SI)
N_BOX = float(gs.N_BOX)
N_TOP = float(gs.N_TOP)
T_SI = float(gs.T_SI)        # 0.220 µm device layer
T_TOP = float(gs.T_TOP)      # 1.0 µm finite index-matching oxide on the grating
LAMBDA0 = float(gs.LAMBDA0)  # 1.55 µm
THETA_DEG = float(gs.THETA_DEG)
W0 = float(gs.W0)
XI = float(gs.XI)            # 0.97 lateral 3D->2D correction

# Superstrate above the finite 1 µm oxide — the medium the fiber sits in, made
# semi-infinite (it fills up into the top PML). The paper uses an index-matching
# layer (n_fib = 1.46), so N_SUPER = N_TOP (index-matched: no spurious oxide/super
# reflection, D_up ≈ paper's 0.65). Set N_SUPER = 1.0 for a bare-air measurement.
N_SUPER = N_TOP
MON_ABOVE_OX = 0.3   # up-monitor height (µm) above the oxide top, in the superstrate
SUPER_PAD = 0.8      # µm of superstrate above the monitor, running into the top PML


def _stage_params(stage: str) -> tuple[list[float], bool]:
    if stage == "stage_2_plain_soi":
        return list(gs.BEST_PLAIN), False
    if stage == "stage_3_dbr":
        return list(gs.BEST_DBR), True
    raise ValueError(f"unknown stage {stage!r}")


def commensurate_check(voxel_nm, etch_nm=100.0):
    """fdtdx is a pure staircased grid (no subpixel averaging), so pick a voxel
    that divides BOTH the Si device layer (220 nm) and the etch depth exactly,
    else the grating staircases and D_up/M scatter. GCD(220, 100) = 20, so
    20 / 10 / 5 nm keep both exact; 15 / 25 / 30 / 40 nm do not.

    Returns (ok, message) where ok means Si + etch render exactly.
    """
    si = 220.0 / voxel_nm
    et = float(etch_nm) / voxel_nm
    ok = abs(round(si) - si) < 1e-6 and abs(round(et) - et) < 1e-6
    box = 925.0 / voxel_nm
    msg = (f"voxel={voxel_nm}nm: Si={'exact' if abs(round(si)-si)<1e-6 else f'{si:.2f}c'}, "
           f"etch={'exact' if abs(round(et)-et)<1e-6 else f'{et:.2f}c'}, "
           f"BOX={'exact' if abs(round(box)-box)<1e-6 else f'{box:.2f}c'}")
    return ok, msg


def build_scene(stage, *, voxel_nm=20, sim_time_ps=2.0, lead_in_um=3.0,
                lead_out_um=3.0, lat_voxels=5, sub_thick_um=1.0, pml=10,
                n_super=N_SUPER):
    """Build the fdtdx scene for one stage. Returns a dict for ``run_stage``.

    Mirrors the twin's corrected geometry (bottom→top): semi-infinite Si substrate
    running into the bottom PML / BOX (real thickness) / [2-pair DBR for stage 3] /
    220 nm Si core with oxide-filled grooves / FINITE 1 µm index-matching oxide /
    index-matched superstrate (``n_super``) that fills up into the top PML — so the
    only oxide/superstrate interface is index-matched (no spurious reflection). The
    up flux + field monitors sit in the SUPERSTRATE, above the oxide (what the fiber
    captures); the down-flux monitor sits in the Si substrate.

    Defaults reproduce the publication run (20 nm, 2 ps). Pass a coarser
    ``voxel_nm`` / shorter ``sim_time_ps`` for a quick CPU smoke test; set
    ``n_super=1.0`` to model a bare-chip (air) measurement.
    """
    params, with_dbr = _stage_params(stage)
    t_box = float(params[5])
    etch = float(params[6])

    # fdtdx has no subpixel averaging — warn if the grid staircases the grating.
    ok, msg = commensurate_check(voxel_nm, etch_nm=etch * 1000)
    if not ok:
        import warnings
        warnings.warn(f"non-commensurate grid staircases the grating ({msg}); "
                      f"D_up/M will scatter. Use 20/10/5 nm (Si+etch exact).", stacklevel=2)

    centres_um, widths_um, L = gs.grooves_from_params(params)
    centres_um = np.asarray(centres_um, float)
    widths_um = np.asarray(widths_um, float)
    L = float(L)

    voxel = voxel_nm * 1e-9

    # --- vertical (z) stack heights, bottom -> top ---
    d_hi = LAMBDA0 / (4 * N_SI)    # DBR Si quarter-wave
    d_lo = LAMBDA0 / (4 * N_BOX)   # DBR SiO2 quarter-wave
    dbr_total = 2 * (d_hi + d_lo) if with_dbr else 0.0

    z_box0 = sub_thick_um + dbr_total
    z_si0 = z_box0 + t_box
    z_si_top = z_si0 + T_SI
    z_ox_top = z_si_top + T_TOP                 # top of the finite 1 µm oxide
    z_up = z_ox_top + MON_ABOVE_OX              # up monitor, in the superstrate
    domain_z = z_up + SUPER_PAD                 # superstrate runs up into the top PML

    domain_x = lead_in_um + L + lead_out_um
    domain_y = lat_voxels * voxel_nm * 1e-3

    # --- materials ---
    mat_si = fdtdx.Material(permittivity=N_SI ** 2)
    mat_box = fdtdx.Material(permittivity=N_BOX ** 2)
    mat_top = fdtdx.Material(permittivity=N_TOP ** 2)        # finite oxide + groove fill
    mat_super = fdtdx.Material(permittivity=float(n_super) ** 2)   # semi-infinite superstrate

    cfg = fdtdx.SimulationConfig(
        time=sim_time_ps * 1e-12, resolution=voxel,
        dtype=jnp.float32, courant_factor=0.99,
    )
    period_steps = round(fdtdx.constants.wavelength_to_period(LAMBDA0 * UM) / cfg.time_step_duration)
    last = list(range(cfg.time_steps_total))[-period_steps:]

    objects, constraints = [], []
    volume = fdtdx.SimulationVolume(partial_real_shape=(domain_x * UM, domain_y * UM, domain_z * UM))
    objects.append(volume)

    bcfg = fdtdx.BoundaryConfig.from_uniform_bound(
        thickness=pml, boundary_type="pml",
        override_types={"min_y": "periodic", "max_y": "periodic"},  # lateral y true-2D
    )
    bdict, bclist = fdtdx.boundary_objects_from_config(bcfg, volume)
    constraints.extend(bclist)
    objects.extend(bdict.values())

    def add_layer(thickness_um, material, z_bottom_um, x_a=0.0, x_b=None):
        """Full-y slab of given z-thickness, pinned with its min-z at z_bottom_um
        above the volume bottom, optionally restricted to x in [x_a, x_b]."""
        x_extent = None if x_b is None else (x_b - x_a) * UM
        o = fdtdx.UniformMaterialObject(
            partial_real_shape=(x_extent, None, thickness_um * UM), material=material)
        constraints.append(o.place_relative_to(
            volume, axes=(2,), own_positions=(-1,), other_positions=(-1,), margins=(z_bottom_um * UM,)))
        if x_b is not None:
            constraints.append(o.place_relative_to(
                volume, axes=(0,), own_positions=(-1,), other_positions=(-1,), margins=(x_a * UM,)))
        objects.append(o)
        return o

    # --- bottom-up vertical stack (full x unless noted) ---
    add_layer(sub_thick_um, mat_si, 0.0)                       # Si substrate (runs into bottom PML)
    if with_dbr:                                               # DBR: bottom oxide..top Si (just under BOX)
        z = sub_thick_um
        for _ in range(2):
            add_layer(d_lo, mat_box, z); z += d_lo
            add_layer(d_hi, mat_si, z); z += d_hi
    add_layer(t_box, mat_box, z_box0)                          # BOX (real thickness)
    # Top: superstrate fills z_si_top -> the top PML, then the FINITE 1 µm oxide
    # overrides its lower 1 µm. So the oxide sits on the grating and the only
    # oxide/superstrate interface is index-matched (no spurious reflection). Sharing
    # the z_si_top bottom keeps the fill flush with the volume top (no overshoot).
    add_layer(domain_z - z_si_top, mat_super, z_si_top)        # superstrate -> into top PML
    add_layer(T_TOP, mat_top, z_si_top)                        # finite 1 µm index-matching oxide

    # Device layer: full Si slab (access wg + grating + lead-out are all Si
    # waveguide), then stamp oxide-filled grooves on top. Later objects override
    # earlier ones where they overlap, so the grooves carve the upper `etch` of
    # the Si — matching the twin's partial-etch grating. Grooves narrower than
    # one voxel are skipped (a coarse-grid artifact; at 20 nm the 30 nm minimum
    # groove is ~1.5 cells and survives).
    add_layer(T_SI, mat_si, z_si0)                             # full Si device layer
    z_etch0 = z_si_top - etch
    min_w_um = voxel_nm * 1e-3
    n_skipped = 0
    for c, w in zip(centres_um, widths_um):
        if float(w) < min_w_um:
            n_skipped += 1
            continue
        ga = lead_in_um + float(c) - float(w) / 2
        gb = lead_in_um + float(c) + float(w) / 2
        add_layer(etch, mat_top, z_etch0, x_a=ga, x_b=gb)      # oxide groove (overrides Si)

    # --- source: TE0 slab mode in the access waveguide, +x ---
    z_si_mid = z_si0 + T_SI / 2
    src = fdtdx.ModePlaneSource(
        partial_grid_shape=(1, None, None), partial_real_shape=(None, None, 2.0 * UM),
        wave_character=fdtdx.WaveCharacter(wavelength=LAMBDA0 * UM), direction="+", filter_pol="te")
    constraints.append(src.place_relative_to(
        volume, axes=(0, 1, 2), own_positions=(-1, 0, 0), other_positions=(-1, 0, -1),
        margins=(0.5 * lead_in_um * UM, 0.0, z_si_mid * UM)))
    objects.append(src)

    gc_xmid = lead_in_um + L / 2
    span = L
    z_dn = max(0.2 + pml * voxel_nm * 1e-3, sub_thick_um - 0.3)   # 0.3 µm into the Si substrate

    def zflux(name, z_abs_um):
        d = fdtdx.PoyntingFluxDetector(
            name=name, partial_real_shape=(span * UM, None, None), partial_grid_shape=(None, None, 1),
            direction="+", switch=fdtdx.OnOffSwitch(fixed_on_time_steps=last))
        constraints.append(d.place_relative_to(
            volume, axes=(1, 2), own_positions=(0, -1), other_positions=(0, -1), margins=(0.0, z_abs_um * UM)))
        constraints.append(d.place_relative_to(
            volume, axes=(0,), own_positions=(0,), other_positions=(-1,), margins=(gc_xmid * UM,)))
        objects.append(d)
        return d

    zflux("flux_up", z_up)
    zflux("flux_dn", z_dn)

    # Upper field line (Ey along x) for the fiber overlap M.
    nf = fdtdx.PhasorDetector(
        name="up_field", partial_real_shape=(span * UM, None, None), partial_grid_shape=(None, 1, 1),
        wave_characters=[fdtdx.WaveCharacter(wavelength=LAMBDA0 * UM)], components=("Ey",),
        reduce_volume=False, switch=fdtdx.OnOffSwitch(fixed_on_time_steps=last))
    constraints.append(nf.place_relative_to(
        volume, axes=(1, 2), own_positions=(0, -1), other_positions=(0, -1), margins=(0.0, z_up * UM)))
    constraints.append(nf.place_relative_to(
        volume, axes=(0,), own_positions=(0,), other_positions=(-1,), margins=(gc_xmid * UM,)))
    objects.append(nf)

    return dict(stage=stage, with_dbr=with_dbr, params=params, L=L, voxel_nm=voxel_nm,
                lead_in_um=lead_in_um, n_grooves=len(centres_um), n_skipped=n_skipped,
                objects=objects, constraints=constraints, config=cfg)


def run_stage(scene):
    """place -> apply_params -> run_fdtd -> KPIs (M, D_up, eta_fiber)."""
    key = jax.random.PRNGKey(0)
    placed, arrays, params, cfg, _ = fdtdx.place_objects(
        object_list=scene["objects"], config=scene["config"],
        constraints=scene["constraints"], key=key)
    arrays, placed, _ = fdtdx.apply_params(arrays, placed, params, key)
    _, arrays = fdtdx.run_fdtd(arrays=arrays, objects=placed, config=cfg, key=key, show_progress=False)

    ds = arrays.detector_states
    P_up = float(np.asarray(ds["flux_up"]["poynting_flux"]).mean())
    P_dn = abs(float(np.asarray(ds["flux_dn"]["poynting_flux"]).mean()))
    D_up = P_up / (P_up + P_dn + 1e-30)

    # up_field phasor -> Ey(x); shape (1, n_wl, n_comp, nx, ny, nz)
    ph = np.asarray(ds["up_field"]["phasor"])
    Ey = ph[0, 0, 0].mean(axis=(1, 2)).squeeze()   # average lateral/vertical singleton -> along x
    # The line monitor spans the grating: x in [lead_in, lead_in + L] (grating
    # coordinates), not [0, L]. overlap_M is translation-invariant (the fiber
    # centre is scanned over the same coordinates), but keep the true abscissa
    # so the samples can be compared against absolute grating positions.
    x_um = scene["lead_in_um"] + np.arange(Ey.shape[0]) * (scene["voxel_nm"] * 1e-3)
    M = float(gs.overlap_M(Ey, x_um, w0=W0, theta_deg=THETA_DEG, n_top=N_TOP, lda=LAMBDA0))

    eta_fiber = float(XI * D_up * M)
    return dict(M=M, D_up=float(D_up), eta_fiber=eta_fiber, P_up=P_up, P_dn=P_dn,
                peak_wl_um=None, bw_1dB_nm=None, spectrum=None, best_params=list(scene["params"]))


def write_json(stages=("stage_2_plain_soi", "stage_3_dbr"), *, voxel_nm=20,
               sim_time_ps=2.0, lead_um=2.0, lat_voxels=3, json_path=None):
    """Run the stages at the publication grid and (re)write ``cross_validation.json``,
    preserving the existing ``tolerance`` block and method ``note``.

    Repo-resident, CPU-runnable equivalent of the marimo notebook's JSON-cache step
    (``taillaert_fdtdx.py``) — so the cached numbers can be regenerated with one
    command, no GPU/notebook required:

        python cv_fdtdx.py --write                         # 20 nm / 2 ps, both stages
        CV_VOXEL_NM=30 CV_TIME_PS=1.2 python cv_fdtdx.py --write   # quick coarse pass

    Default 20 nm is grating-commensurate (Si = 11 cells, etch = 5 cells exact), so
    no groove staircases or is skipped. Returns the JSON path written.
    """
    import json
    import time
    from pathlib import Path

    jp = Path(json_path) if json_path else Path(__file__).resolve().parent / "cross_validation.json"
    cv = json.loads(jp.read_text())
    cv["method"].update(solver="fdtdx",
                        voxel_nm=int(voxel_nm) if float(voxel_nm).is_integer() else voxel_nm,
                        sim_time_ps=sim_time_ps, domain="2D",
                        boundaries="PML xz, periodic y", wavelength_um=LAMBDA0,
                        lateral_voxels=lat_voxels)
    print(f"[cv_fdtdx --write] voxel={voxel_nm} nm  time={sim_time_ps} ps -> {jp.name}")
    for st in stages:
        t0 = time.time()
        scene = build_scene(st, voxel_nm=voxel_nm, sim_time_ps=sim_time_ps,
                            lead_in_um=lead_um, lead_out_um=lead_um, lat_voxels=lat_voxels)
        kpi = run_stage(scene)
        cv["stages"][st] = {
            "M": kpi["M"], "D_up": kpi["D_up"], "eta_fiber": kpi["eta_fiber"],
            "P_up": kpi["P_up"], "P_dn": kpi["P_dn"],
            "n_grooves": scene["n_grooves"], "n_skipped": scene["n_skipped"],
            "peak_wl_um": None, "bw_1dB_nm": None, "spectrum": None,
            "best_params": kpi["best_params"]}
        print(f"  {st}: M={kpi['M']:.4f} D_up={kpi['D_up']:.4f} eta={kpi['eta_fiber']:.4f} "
              f"skipped={scene['n_skipped']} [{time.time()-t0:.1f}s]")
    jp.write_text(json.dumps(cv, indent=2) + "\n")
    print(f"[cv_fdtdx --write] wrote {jp}")
    return jp


if __name__ == "__main__":
    import sys
    import time

    argv = sys.argv[1:]
    if "--write" in argv:
        # Regenerate cross_validation.json at the publication grid (20 nm / 2 ps),
        # overridable via CV_VOXEL_NM / CV_TIME_PS. ~4 min/stage on CPU at 20 nm.
        stages = [a for a in argv if a != "--write"] or ["stage_2_plain_soi", "stage_3_dbr"]
        write_json(tuple(stages),
                   voxel_nm=float(os.environ.get("CV_VOXEL_NM", 20)),
                   sim_time_ps=float(os.environ.get("CV_TIME_PS", 2.0)))
        raise SystemExit(0)

    # CPU verification smoke test (no JSON write): 30 nm / 1.2 ps resolves all 20
    # grooves and reproduces η within ~0.5 dB of the twin (~40 s/stage). Override
    # via env CV_VOXEL_NM / CV_TIME_PS — note voxels >~ groove width skip grooves
    # and depress M.
    vox = float(os.environ.get("CV_VOXEL_NM", 30))
    tps = float(os.environ.get("CV_TIME_PS", 1.2))
    stages = argv or ["stage_2_plain_soi"]
    print(f"[cv_fdtdx smoke] devices={jax.devices()}  voxel={vox} nm  time={tps} ps")
    for st in stages:
        t0 = time.time()
        scene = build_scene(st, voxel_nm=vox, sim_time_ps=tps,
                            lead_in_um=2.0, lead_out_um=2.0, lat_voxels=3)
        n_obj = len(scene["objects"])
        kpi = run_stage(scene)
        dt = time.time() - t0
        ok = (0 <= kpi["D_up"] <= 1) and (0 <= kpi["M"] <= 1.0001)
        print(f"  {st}: objs={n_obj} M={kpi['M']:.4f} D_up={kpi['D_up']:.4f} "
              f"eta={kpi['eta_fiber']:.4f} P_up={kpi['P_up']:.3e} P_dn={kpi['P_dn']:.3e} "
              f"[{dt:.1f}s] {'physical' if ok else 'OUT-OF-RANGE'}")
