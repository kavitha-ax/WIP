"""3a-style validation: digitized 2D maps (Fig 2B/2C/2D) vs originals."""
from pathlib import Path
import pandas as pd, numpy as np
import matplotlib.pyplot as plt
import matplotlib.image as mpimg

ROOT = Path(__file__).parent
BASE = "07_Slow-light silicon modulator with 110-GHz bandwidth - Han et al"

CFGS = [
    ("8",  f"{BASE}_img-8_plot_data_FIXED.csv",  "Fig 2B η_eff (π/V)",  "viridis", (0, 0.35),  [0.008, 0.023, 0.044, 0.080, 0.130, 0.188, 0.260]),
    ("9",  f"{BASE}_img-9_plot_data_FIXED.csv",  "Fig 2C Q factor",      "viridis", (240, 4200), [486, 733, 1143, 1718, 2374, 3195]),
    ("10", f"{BASE}_img-10_plot_data_FIXED.csv", "Fig 2D BW_O (GHz)",    "RdBu_r",  (40, 800),  [61, 92, 137, 213, 320, 411, 685]),
]

fig, axes = plt.subplots(3, 2, figsize=(12, 13))
for row, (img_id, csv, label, cmap, vrange, contours) in enumerate(CFGS):
    a_orig, a_grid = axes[row]
    a_orig.imshow(mpimg.imread(ROOT / f"{BASE}_img-{img_id}.png"))
    a_orig.set_title(f"Original ({label})", fontsize=10)
    a_orig.axis("off")
    df = pd.read_csv(ROOT / csv)
    grid_n = int(np.sqrt(len(df)))
    Z = df["value"].values.reshape(grid_n, grid_n)
    Nps = sorted(df.N_p.unique())
    Nrs = sorted(df.N_r.unique())
    im = a_grid.imshow(Z, origin="lower", extent=[Nps[0], Nps[-1], Nrs[0], Nrs[-1]],
                       cmap=cmap, vmin=vrange[0], vmax=vrange[1], aspect="auto")
    cs = a_grid.contour(Nps, Nrs, Z, levels=contours, colors="k", linewidths=0.6)
    a_grid.clabel(cs, fontsize=7, fmt="%.3g" if max(contours) < 1 else "%.0f")
    a_grid.scatter([20], [10], marker="*", s=200, color="red", zorder=5,
                   edgecolor="white", linewidth=1)
    a_grid.set_xlabel("N_p"); a_grid.set_ylabel("N_r")
    a_grid.set_title(f"Digitized ({grid_n}×{grid_n} grid) — star at (20, 10)", fontsize=10)
    plt.colorbar(im, ax=a_grid, shrink=0.85)
fig.tight_layout()
out = ROOT / "replot_3a_fig2bcd.png"
fig.savefig(out, dpi=120, bbox_inches="tight")
plt.close(fig)
print(f"wrote {out.name}")
