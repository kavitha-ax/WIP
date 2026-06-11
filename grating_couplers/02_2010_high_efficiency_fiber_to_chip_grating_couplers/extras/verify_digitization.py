import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# =====================================================================
# Digitized Fig. 4 — Vermeulen et al., Opt. Express 18, 18278 (2010)
# Marker values read directly from the published figures (discrete data
# with markers at well-defined grid points). This is more faithful than
# the auto-traced point cloud, which mixes markers with connecting lines.
# =====================================================================

# ---- Panel (a): Central Wavelength (nm) vs Grating Period (nm) ----
# Curves = duty cycle. Markers at periods 650,660,670,680,690 nm.
# (Some curves do not span the full range, matching the figure.)
periods = [650, 660, 670, 680, 690]
panel_a = {
    0.30: [None, 1471, 1488, 1505, 1520],
    0.35: [1468, 1483, 1501, 1514, 1530],
    0.40: [1477, 1499, 1511, 1528, 1546],
    0.45: [1494, 1511, 1526, 1541, 1559],
    0.50: [1511, 1532, 1546, 1563, None],
    0.55: [1528, 1548, 1565, None, None],
}

# ---- Panel (b): Coupling Efficiency (dB) vs Duty Cycle ----
# Curves = grating period. Markers at duty cycles 0.30..0.55.
duty = [0.30, 0.35, 0.40, 0.45, 0.50, 0.55]
panel_b = {
    650: [-1.87, -1.87, -1.84, -1.89, -2.23, -2.34],
    660: [-1.86, -1.74, -1.75, -1.78, -2.01, -2.30],
    670: [-1.80, -1.70, -1.76, -1.82, -2.02, -2.31],
    680: [-1.72, -1.69, -1.73, -1.81, -2.02, -2.30],
    690: [-1.72, -1.63, -1.68, -1.79, -2.01, -2.30],
}

# --- Build tidy dataframes ---
rows_a = []
for dc, ys in panel_a.items():
    for p, y in zip(periods, ys):
        if y is not None:
            rows_a.append({'duty_cycle': dc, 'grating_period_nm': p, 'central_wavelength_nm': y})
df_a = pd.DataFrame(rows_a)

rows_b = []
for per, ys in panel_b.items():
    for dc, y in zip(duty, ys):
        if y is not None:
            rows_b.append({'grating_period_nm': per, 'duty_cycle': dc, 'coupling_efficiency_dB': y})
df_b = pd.DataFrame(rows_b)

df_a.to_csv('fig4a_central_wavelength_vs_period.csv', index=False)
df_b.to_csv('fig4b_coupling_efficiency_vs_duty.csv', index=False)

# --- Plot reproductions ---
fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))

ax = axes[0]
markers = ['D','s','^','x','*','o']
for (dc, ys), mk in zip(panel_a.items(), markers):
    xs = [p for p,y in zip(periods,ys) if y is not None]
    yy = [y for y in ys if y is not None]
    ax.plot(xs, yy, marker=mk, label=f'{dc}')
ax.set_xlabel('Grating Period (nm)')
ax.set_ylabel(r'Central Wavelength $\lambda_c$ (nm)')
ax.set_title('Fig 4(a) — digitized')
ax.set_xlim(640,700); ax.set_ylim(1460,1580)
ax.legend(title='Duty cycle', fontsize=8)
ax.grid(alpha=0.3)

ax = axes[1]
markers_b = ['D','s','^','x','*']
for (per, ys), mk in zip(panel_b.items(), markers_b):
    ax.plot(duty, ys, marker=mk, label=f'{per}nm')
ax.set_xlabel('Duty Cycle (silicon)')
ax.set_ylabel('Coupling Efficiency (dB)')
ax.set_title('Fig 4(b) — digitized')
ax.set_xlim(0.25,0.65); ax.set_ylim(-2.4,-1.6)
ax.legend(title='Grating period', fontsize=8)
ax.grid(alpha=0.3)

plt.tight_layout(); plt.show()

print("Panel (a):", len(df_a), "points,", df_a['duty_cycle'].nunique(), "curves")
print(df_a.head())
print("\nPanel (b):", len(df_b), "points,", df_b['grating_period_nm'].nunique(), "curves")
print(df_b.head())
print("\nBest efficiency in (b):", df_b['coupling_efficiency_dB'].max(), "dB at",
      df_b.loc[df_b['coupling_efficiency_dB'].idxmax()].to_dict())
