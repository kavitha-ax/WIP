"""gc_figures.py — twin figure generators (write reproduced PNGs into results/).

Used in: the **stage runners** (``common.run_stage_main`` calls
:func:`make_stage_figures` after validating, so every ``run_stage.py`` also
(re)produces its stage's figures) and the **notebook** (for ad-hoc redraws).

Reads the committed ``results/<stage>.json`` dicts and small cached arrays 
(``results/stage3_field.npz``). Figures are named by the paper figure they 
reproduce (fig2/fig3/fig4/fig5/fig6...).
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import gc_specs as S


def _save(fig, path):
    fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    return str(path)


def _load(results_dir, stage):
    p = Path(results_dir) / f"{stage}.json"
    return json.loads(p.read_text()) if p.exists() else {}


def _annotate_bw(ax, wl_nm, eta_pct, color="C3"):
    """Mark the 1 dB band (-1 dB crossings + shaded span + label) on a spectrum."""
    lo, hi, bw = S.bw_band(wl_nm, eta_pct)
    pk = float(np.max(eta_pct))
    thr = pk * 10 ** (-0.1)
    ax.axhspan(0, 0, 0, 0)  # no-op keeps axis limits stable
    ax.axvspan(lo, hi, color=color, alpha=0.08)
    for x in (lo, hi):
        ax.plot([x, x], [0, thr], color=color, ls=":", lw=1)
    ax.annotate(f"1 dB BW = {bw:.0f} nm", xy=((lo + hi) / 2, thr),
                xytext=(0, 6), textcoords="offset points", ha="center",
                fontsize=8, color=color)
    return bw


# ---------------------------------------------------------------- stage 0
def _fig_stage0(r, rd):
    out = []
    # (0-1) etched-slab n_eff vs etch depth: ModeSolver vs analytic dispersion
    if r.get("ed_grid"):
        ed = np.array(r["ed_grid"]) * 1e3
        ana = [S.slab_te_analytic(S.T_SI - e) for e in np.array(r["ed_grid"])]
        fig, ax = plt.subplots(figsize=(5, 3))
        ax.plot(ed, r["neff_etched"], "o", ms=3.5, color="C0", label="2-D mode solve (strip/slab)")
        ax.plot(ed, ana, "-", lw=1.6, color="C1", label="analytic dispersion")
        if r.get("neff_unetch"):
            ax.axhline(r["neff_unetch"], color="0.6", ls=":", lw=1,
                       label=f"unetched ({r['neff_unetch']:.3f})")
        ax.axhline(S.N_TOP, color="C3", ls=":", lw=1, label=f"cladding ({S.N_TOP})")
        ax.set_xlabel("etch depth (nm)"); 
        ax.set_ylabel(r"slab $n_\mathrm{eff}$ (TE$_0$)")
        ax.set_title("Slab effective index vs etch depth"); 
        ax.legend(fontsize=7);
        ax.grid(alpha=0.3)
        out.append(_save(fig, Path(rd) / "fig_neff.png"))
    # (0-2) Fig. 2 — 12-um strip TE mode (3D->2D reduction): 2-D map + marginal cuts
    _fp = Path(rd) / "stage0_strip_field.npz"
    if _fp.exists():
        from matplotlib.patches import Rectangle
        _d = np.load(_fp); x = _d["x"]; y = _d["y"]; Ex = _d["Ex"]
        fig = plt.figure(figsize=(6, 4))
        gs = fig.add_gridspec(2, 2, width_ratios=(2, 1), height_ratios=(1.5, 1), wspace=0.05, hspace=0.08)
        axm = fig.add_subplot(gs[0, 0]); axr = fig.add_subplot(gs[0, 1], sharey=axm)
        axb = fig.add_subplot(gs[1, 0], sharex=axm)
        vmax = float(np.percentile(np.abs(Ex), 99.5))
        axm.pcolormesh(x, y, Ex.T, cmap="RdBu_r", vmin=-vmax, vmax=vmax, shading="auto")
        axm.add_patch(Rectangle((-6, 0), 12, S.T_SI, fill=False, ec="k", lw=1.0))
        axm.text(0.6, 0.8, r"$E_x(x,y)$", transform=axm.transAxes, fontsize=9,
                 va="top", ha="left", color="k")
        axm.set_ylim(-0.8, 1); axm.set_ylabel("y (µm)"); axm.tick_params(labelbottom=False)
        axm.set_xlim(-7, 7)
        # axm.set_title("12-µm SOI strip TE$_0$ mode — Fig. 2")
        ix = int(np.argmin(np.abs(x))); iy = int(np.argmin(np.abs(y - S.T_SI / 2)))
        axr.plot(Ex[ix, :], y, "C3", lw=1.4); axr.axvline(0, color="0.7", lw=0.7)
        axr.set_xlabel("$E_x(y)$\nx=0", fontsize=8); axr.tick_params(labelleft=False, labelsize=7)
        axb.plot(x, Ex[:, iy], "C0", lw=1.4); axb.axhline(0, color="0.7", lw=0.7)
        axb.set_xlabel("x (µm)"); axb.set_ylabel("$E_x(x)$", fontsize=8); axb.tick_params(labelsize=7)
        out.append(_save(fig, Path(rd) / "fig2_strip_mode.png"))
    # (0-3) uniform-grating coupling ceiling: exp vs Gaussian shapes + the ceiling
    c = r.get("uniform_ceiling_curve")
    if c:
        aw = r.get("uniform_overlap_alpha_w", 0.69)
        w0 = S.W0
        alpha = aw / w0
        z = np.linspace(-2, 14, 400)
        fexp = np.where(z >= 0, np.sqrt(2 * alpha) * np.exp(-alpha * z), 0.0)
        # best Gaussian offset for this alpha (quick pure scan)
        AG = (2 / np.pi) ** 0.25 / np.sqrt(w0)
        z0s = np.linspace(0, 3 * w0, 120)
        ov = [(np.trapezoid(fexp * AG * np.exp(-((z - z0) ** 2) / w0 ** 2), z)) ** 2 for z0 in z0s]
        z0 = float(z0s[int(np.argmax(ov))])
        g = AG * np.exp(-((z - z0) ** 2) / w0 ** 2)
        mx = r.get("uniform_overlap_max", max(c["overlap"]))

        fig, (a1, a2) = plt.subplots(1, 2, figsize=(8, 3))
        a1.plot(z, fexp, lw=2, label=r"uniform grating $\sqrt{2\alpha}\,e^{-\alpha z}$")
        a1.plot(z, g, lw=2, label=f"fiber Gaussian ($w_0$={w0} µm)")
        a1.set_xlabel("z (µm)"); a1.set_ylabel("normalized field")
        a1.set_title(f"Best overlap = {mx*100:.1f}%"); a1.legend(fontsize=8); a1.grid(alpha=0.3)
        a2.plot(c["alpha_w"], np.array(c["overlap"]) * 100, lw=2)
        a2.plot([aw], [mx * 100], "k*", ms=12)
        a2.axhline(mx * 100, color="0.6", ls="--", lw=1)
        a2.annotate(f"{mx*100:.1f}%", (aw, mx * 100), textcoords="offset points", xytext=(8, -14))
        a2.set_xlabel(r"$\alpha\,w_0$"); 
        a2.set_ylabel(r"max overlap over $z_0$ (%)")
        a2.set_title("Uniform-grating ceiling (z only)"); 
        a2.set_ylim(0, 100); 
        a2.grid(alpha=0.3)
        fig.tight_layout()
        out.append(_save(fig, Path(rd) / "fig_uniform_ceiling.png"))
    return out


def _apod_profile(ax, z, G2, C, alpha, zr=None, gr=None, sim_label="simulated $G^2(z)$ (norm.)"):
    """Apodization plot: target G^2, captured int G^2, theory alpha(z),
    and the simulated as-radiated G^2 (norm.). Used before (stage 1) and after
    (stage 2) optimization."""
    ax.plot(z, G2 / G2.max(), "C0-.", lw=1.8, label=r"target $G^2(z)$ (norm.)")
    ax.plot(z, C, "C4--", lw=1.8, label=r"$\int_0^z G^2$")
    ax.plot(z, alpha, "k-", lw=2.2, label=r"$\alpha(z)$ (µm$^{-1}$)")
    ax.plot(z[np.argmax(alpha)], alpha.max(), "ko", ms=5)
    if zr is not None and gr is not None and np.max(gr) > 0:
        ax.plot(zr, gr / np.max(gr), "C2-", lw=1.8, label=sim_label)
    ax.set_xlim(0, z.max()); ax.set_ylim(0, 1.05)
    ax.set_xlabel("z (µm)"); ax.set_ylabel("normalized")
    ax.grid(alpha=0.3); ax.legend(fontsize=8, loc="upper left")


# ---------------------------------------------------------------- stage 1
def _fig_stage1(r, rd):
    from scipy.integrate import cumulative_trapezoid
    out = []
    # 1-2 apodization demo (reproduced from code): the sin^2 duty law, the required
    #     leakage factor alpha(z) = (1/2) G^2/(1-int G^2) (peak ~0.34)
    #     and the resulting duty f(z). alpha_max ~0.34 is the value the etch sets.
    _z = np.linspace(0, 12.4, 800)
    _ta, _G2, _C = S.required_alpha(_z, 6.09, 5.2)   # required_alpha returns 2*alpha
    _alpha = _ta / 2.0                               # physical leakage rate
    _amax = float(_alpha.max())                      # ~0.34 /um
    _f = S.f_of_alpha(_alpha, _amax)
    fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(13, 4))
    _ff = np.linspace(0, 1, 200)
    a1.plot(_ff, np.sin(np.pi * _ff) ** 2, lw=2); a1.axvline(0.5, color="k", ls="--", lw=1)
    a1.set_xlabel("duty factor f"); a1.set_ylabel(r"$\alpha/\alpha_{max}=\sin^2(\pi f)$")
    a1.set_title("(1) duty ↔ scattering"); a1.grid(alpha=0.3)
    a2.plot(_z, _alpha, "C3", lw=2, label=r"required $\alpha(z)=\frac{1}{2}G^2/(1-\!\int G^2)$")
    a2.axhline(_amax, color="C0", ls="--", lw=1.2, label=rf"$\alpha_{{max}}\approx{_amax:.2f}\,\mu m^{{-1}}$")
    a2.set_xlabel("z (µm)"); a2.set_ylabel(r"leakage $\alpha$ (µm$^{-1}$)")
    a2.set_title("(2) required leakage"); a2.legend(fontsize=8); a2.grid(alpha=0.3)
    a3.plot(_z, _f, "C0", lw=2); a3.axhline(0.5, color="k", ls=":", lw=0.8, label="f = 0.5 cap")
    a3.set_xlabel("z (µm)"); a3.set_ylabel("duty factor f(z)"); a3.set_ylim(0, 0.55)
    a3.set_title("(3) resulting duty"); a3.legend(fontsize=8); a3.grid(alpha=0.3)
    fig.tight_layout()
    out.append(_save(fig, Path(rd) / "apodization_demo.png"))

    # 1-3 apodization profile before optimization (analytic seed): 4 curves
    if r.get("z_um"):
        # alpha_z is stored as the physical leakage rate alpha(z) (Eq. 3's 2*alpha halved
        # at the source in gc_fdtd) — plot it as-is.
        z = np.array(r["z_um"]); G2 = np.array(r["G2_z"]); alpha = np.array(r["alpha_z"])
        C = cumulative_trapezoid(G2, z, initial=0.0)
        zr = np.array(r["radiated_z_um"]) if r.get("radiated_z_um") else None
        gr = np.clip(np.array(r["radiated_G2"]), 0, None) if r.get("radiated_G2") else None
        fig, ax = plt.subplots(figsize=(6.2, 4.0))
        _apod_profile(ax, z, G2, C, alpha, zr, gr, "simulated $G^2(z)$ (seed)")
        ax.set_title(f"Apodization profile — before optimization (seed M ~ {r.get('overlap_seed', 0)*100:.0f}%)")
        out.append(_save(fig, Path(rd) / "fig_apod_seed.png"))
    return out


# ---------------------------------------------------------------- stage 2
def _fig_stage2(r, rd):
    from scipy.integrate import cumulative_trapezoid
    out = []
    # Fig. 3 reproduction — AFTER optimization: optimized target Gaussian + captured
    # fraction + theory alpha(z) + the simulated as-radiated G^2(z) of the optimized design.
    if r.get("z_um") and r.get("radiated_z_um"):
        # alpha_z is stored as the physical leakage rate alpha(z) — same convention
        # as _fig_stage1.
        z = np.array(r["z_um"]); G2 = np.array(r["G2_z"]); alpha = np.array(r["alpha_z"])
        C = np.array(r["C_z"]) if r.get("C_z") else cumulative_trapezoid(G2, z, initial=0.0)
        zr = np.array(r["radiated_z_um"]); gr = np.clip(np.array(r["radiated_G2"]), 0, None)
        fig, ax = plt.subplots(figsize=(6, 5))
        _apod_profile(ax, z, G2, C, alpha, zr, gr, "simulated $G^2(z)$")
        # ax.set_title(f"Fig. 3 reproduction — after optimization (M ~ {r.get('M', 0)*100:.0f}%)")
        out.append(_save(fig, Path(rd) / "fig3_apodization.png"))
    # plain-SOI spectrum + 1 dB bandwidth
    if r.get("wls_um"):
        wl = np.array(r["wls_um"]) * 1e3
        eta = np.array(r["eta_spectrum"]) * 100
        fig, ax = plt.subplots(figsize=(5, 3))
        ax.plot(wl, eta, "C0-", lw=2, label="plain SOI (twin)")
        _annotate_bw(ax, wl, eta, "C0")
        ax.plot(wl[np.argmax(eta)], eta.max(), "C0o", ms=5)
        ax.axhline(S.PAPER["stage_2_plain_soi"]["eta_pct"], color="0.6", ls=":", lw=1, label="paper peak 61%")
        ax.set_xlabel("wavelength (nm)"); ax.set_ylabel("coupling efficiency (%)")
        # ax.set_title(f"Plain-SOI spectrum — peak {eta.max():.1f}% (Fig. 4 dashed)")
        ax.legend(fontsize=8); ax.grid(alpha=0.3); ax.set_ylim(30, 100)
        out.append(_save(fig, Path(rd) / "fig4_plain_spectrum.png"))
    return out


# ---------------------------------------------------------------- stage 3
def _fig_stage3(r, rd):
    out = []
    # (Fig. 4) DBR spectrum (+ plain dashed for context) + 1 dB annotation
    if r.get("wls_um"):
        wl = np.array(r["wls_um"]) * 1e3
        eta = np.array(r["eta_spectrum"]) * 100
        fig, ax = plt.subplots(figsize=(5, 3))
        plain = _load(rd, "stage_2_plain_soi")
        if plain.get("wls_um"):
            ax.plot(np.array(plain["wls_um"]) * 1e3, np.array(plain["eta_spectrum"]) * 100,
                    "C0--", lw=1.4, alpha=0.8, label="plain SOI (~61%)")
        ax.plot(wl, eta, "C3-", lw=2, label="SOI + 2-pair DBR (~92%)")
        _annotate_bw(ax, wl, eta, "C3")
        ax.plot(wl[np.argmax(eta)], eta.max(), "C3o", ms=5)
        ax.set_xlabel("wavelength (nm)"); ax.set_ylabel("fiber coupling η (%)")
        # ax.set_title(f"DBR spectrum — peak {eta.max():.1f}% (Fig. 4 solid)")
        ax.legend(fontsize=8); ax.grid(alpha=0.3); ax.set_ylim(30, 100)
        out.append(_save(fig, Path(rd) / "fig4_dbr_spectrum.png"))

    # (Fig. 5) E_x field map from the cached slice
    fp = Path(rd) / "stage3_field.npz"
    if fp.exists():
        d = np.load(fp)
        z, y, Ex = d["z"], d["y"], d["Ex"]
        vmax = float(np.percentile(np.abs(Ex), 99.5))
        fig, ax = plt.subplots(figsize=(6, 4))
        pc = ax.pcolormesh(z, y, Ex.T, cmap="RdBu_r", vmin=-vmax, vmax=vmax, shading="auto")
        ax.axhline(0, color="0.3", lw=0.6); ax.axhline(S.T_SI, color="0.3", lw=0.6)
        ax.set_xlabel("z — propagation (µm)"); ax.set_ylabel("y — vertical (µm)")
        # ax.set_title(r"$E_x$ field, SOI + DBR coupler — Fig. 5"); ax.set_aspect("equal")
        fig.colorbar(pc, ax=ax, orientation="horizontal", location="bottom",
                     fraction=0.046, pad=0.16, aspect=40, label=r"Re($E_x$)")
        out.append(_save(fig, Path(rd) / "fig5_field.png"))

    # (Fig. 6) etch-depth tolerance: peak ~constant, band shifts
    if r.get("etch_curves"):
        fig, ax = plt.subplots(figsize=(5, 3))
        wl = np.array(r["etch_wls_um"]) * 1e3
        for ed, c in zip(("90", "100", "110"), ("C0", "C1", "C2")):
            ax.plot(wl, np.array(r["etch_curves"][ed]) * 100, c, lw=1.8, label=f"etch {ed} nm")
        ax.set_xlabel("wavelength (nm)"); ax.set_ylabel("coupling efficiency (%)")
        # ax.set_title("Etch-depth tolerance — Fig. 6 (peak ~const, band shifts)")
        ax.legend(fontsize=8); ax.grid(alpha=0.3); ax.set_ylim(50, 100)
        out.append(_save(fig, Path(rd) / "fig6_etch_tolerance.png"))
    return out


_DISPATCH = {
    "stage_0_uniform": _fig_stage0,
    "stage_1_apodized": _fig_stage1,
    "stage_2_plain_soi": _fig_stage2,
    "stage_3_dbr": _fig_stage3,
}


def make_stage_figures(stage_name: str, results: dict, results_dir) -> list[str]:
    """(Re)produce the figures for ``stage_name`` from its results dict; write
    PNGs into ``results_dir`` and return their paths. Unknown stage -> []."""
    fn = _DISPATCH.get(stage_name)
    return fn(results, results_dir) if fn else []
