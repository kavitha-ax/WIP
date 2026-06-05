"""Annotated matplotlib schematic of the Vermeulen-2010 a-Si-overlay grating
coupler, drawn in the *simulated* coordinate order (x = propagation,
z = vertical; z = 0 at the BOX top), so the picture matches what the FDTD
engine builds in ``gc_fdtd.build_structures``.

Pure numpy / matplotlib — no tidy3d, no cloud. Imported by the notebook.
"""

from __future__ import annotations

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

import gc_specs as S

# Layer colors (consistent across the twin's figures).
C_SUB = "#c8c8c8"     # c-Si substrate
C_BOX = "#cfe8ff"     # buried oxide
C_CSI = "#f4a259"     # crystalline Si
C_ASI = "#8a4b2a"     # amorphous-Si overlay
C_FLUID = "#eaf7ee"   # index-matching fluid


def fig_device(p: S.GCParams | None = None, n_show: int = 6):
    """Cross-section of the device: substrate / BOX / 220-nm c-Si slab with the
    150-nm etched trenches and the (220 c-Si + 160 a-Si) teeth, fluid above, and
    the tilted fiber. Only the first ``n_show`` periods are drawn (the grating is
    uniform)."""
    if p is None:
        p = S.GCParams()
    n_show = min(n_show, p.n_periods)

    z_box_bot = -p.t_box
    z_slab_top = p.t_si_slab
    z_trench_top = p.t_si_trench
    z_overlay_top = p.t_tooth_total
    x0 = -2.0
    x_grating_end = n_show * p.period
    x1 = x_grating_end + 2.0
    # Tilted fiber geometry (drawn into the fluid region; sets the top of frame).
    th = np.radians(p.theta_deg)
    fib_len = 1.7
    fib_dx, fib_dz = np.sin(th) * fib_len, np.cos(th) * fib_len
    z_fib_base = z_overlay_top + 0.25
    z_fluid_top = z_fib_base + fib_dz + 0.25

    fig, ax = plt.subplots(figsize=(9, 5.2))

    def box(x_lo, x_hi, z_lo, z_hi, color, **kw):
        kw.setdefault("edgecolor", "k")
        kw.setdefault("lw", 0.4)
        ax.add_patch(mpatches.Rectangle((x_lo, z_lo), x_hi - x_lo, z_hi - z_lo,
                                        facecolor=color, **kw))

    # Fluid background (above the BOX top), then the solid layers on top.
    box(x0, x1, z_box_bot, z_fluid_top, C_FLUID, lw=0)
    box(x0, x1, z_box_bot - 0.8, z_box_bot, C_SUB)          # c-Si substrate
    box(x0, x1, z_box_bot, 0.0, C_BOX)                       # buried oxide (2 um)
    # Access waveguide (full 220 nm c-Si) before the grating.
    box(x0, 0.0, 0.0, z_slab_top, C_CSI)
    # Across the grating: bottom 150 nm c-Si everywhere (etch leaves it).
    box(0.0, x_grating_end, 0.0, z_trench_top, C_CSI)
    # Teeth: top 70 nm c-Si + 160 nm a-Si overlay.
    tooth_w = p.duty_cycle * p.period
    for i in range(n_show):
        xa = i * p.period
        box(xa, xa + tooth_w, z_trench_top, z_slab_top, C_CSI)      # top c-Si
        box(xa, xa + tooth_w, z_slab_top, z_overlay_top, C_ASI)     # a-Si overlay
    # Trailing slab (full 220 nm) after the shown grating.
    box(x_grating_end, x1, 0.0, z_slab_top, C_CSI)

    # Tilted fiber (13 deg from the surface normal = z-axis).
    xc = 0.5 * x_grating_end
    dx, dz, z_base = fib_dx, fib_dz, z_fib_base
    half = 0.9  # half the visual fiber radius (cosmetic)
    for s in (-half, half):
        ax.plot([xc + s + dx, xc + s], [z_base + dz, z_base], color="#3a6ea5", lw=1.4)
    ax.annotate("", xy=(xc + dx * 0.55, z_base + dz * 0.55),
                xytext=(xc, z_base),
                arrowprops=dict(arrowstyle="-|>", color="#1b4d7a", lw=2))
    ax.text(xc + dx + 0.25, z_base + dz * 0.7,
            f"fiber\nθ = {p.theta_deg:.0f}°  (TE)", color="#1b4d7a", fontsize=9, va="center")

    # Dimension annotations.
    ax.annotate(f"{p.t_overlay*1e3:.0f} nm a-Si overlay (o)", xy=(tooth_w * 0.5, z_overlay_top),
                xytext=(x_grating_end + 0.4, z_overlay_top + 0.15), fontsize=8,
                arrowprops=dict(arrowstyle="->", lw=0.6))
    ax.annotate(f"220 nm c-Si (h)", xy=(-1.0, z_slab_top * 0.5),
                xytext=(-1.9, z_slab_top + 0.35), fontsize=8,
                arrowprops=dict(arrowstyle="->", lw=0.6))
    ax.annotate(f"etch e={p.t_etch_csi*1e3:.0f} nm → {p.t_si_trench*1e3:.0f} nm c-Si in trench",
                xy=(tooth_w + 0.5 * (p.period - tooth_w) + 0.0, z_trench_top * 0.5),
                xytext=(x_grating_end + 0.4, z_trench_top - 0.1), fontsize=8,
                arrowprops=dict(arrowstyle="->", lw=0.6))
    ax.text(0.5 * x_grating_end, z_box_bot * 0.5, f"{p.t_box:.0f} µm buried oxide",
            ha="center", va="center", fontsize=8)
    # Period bracket.
    ax.annotate("", xy=(0, z_overlay_top + 0.55), xytext=(p.period, z_overlay_top + 0.55),
                arrowprops=dict(arrowstyle="<->", lw=1.0))
    ax.text(0.5 * p.period, z_overlay_top + 0.62, f"Λ = {p.period*1e3:.0f} nm",
            ha="center", fontsize=8)
    ax.text(0.5 * tooth_w, z_overlay_top + 0.15, f"DC={p.duty_cycle*100:.0f}%",
            ha="center", fontsize=7)

    # Legend.
    handles = [mpatches.Patch(facecolor=c, edgecolor="k", lw=0.4, label=l)
               for c, l in [(C_CSI, "c-Si"), (C_ASI, "a-Si overlay"),
                            (C_BOX, "SiO₂ (BOX)"), (C_SUB, "c-Si substrate"),
                            (C_FLUID, "index fluid n=1.46")]]
    ax.legend(handles=handles, loc="lower left", fontsize=7, ncol=2, framealpha=0.9)

    ax.set_xlim(x0, x1)
    ax.set_ylim(z_box_bot - 0.8, z_fluid_top)
    ax.set_xlabel("x — propagation (µm)")
    ax.set_ylabel("z — vertical (µm)")
    ax.set_title(f"Vermeulen 2010 GC — uniform a-Si-overlay grating "
                 f"(first {n_show} of {p.n_periods} periods shown)")
    ax.set_aspect("equal")
    fig.tight_layout()
    return fig


if __name__ == "__main__":
    fig_device()
    plt.savefig("/tmp/vermeulen_device.png", dpi=130)
    print("saved /tmp/vermeulen_device.png")
