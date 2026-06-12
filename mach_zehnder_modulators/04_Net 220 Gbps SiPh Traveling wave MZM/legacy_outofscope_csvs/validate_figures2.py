"""Remaining figure-data validation for Alam et al. JLT 2021."""
import pandas as pd
import numpy as np

def load(fn):
    df = pd.read_csv(fn)
    df.columns = [c.strip() for c in df.columns]
    return df

base = "04_Net 220 Gbps IMDD Transmssion in O-Band and C-Band With Silicon Photonic Traveling-Wave MZM"
thr = 0.8798

def cross_down(xs, ys, level):
    """First x where a (generally decreasing) curve drops through level."""
    for i in range(1, len(xs)):
        if ys[i-1] >= level > ys[i]:
            return xs[i-1] + (level-ys[i-1])/(ys[i]-ys[i-1])*(xs[i]-xs[i-1])
    return None

def cross_up_log(xs, ys, level):
    """First x where a rising BER curve crosses level (log interp)."""
    for i in range(1, len(xs)):
        if ys[i-1] < level <= ys[i] or ys[i-1] <= level < ys[i]:
            if ys[i] != ys[i-1]:
                f = (np.log10(level)-np.log10(ys[i-1]))/(np.log10(ys[i])-np.log10(ys[i-1]))
                return xs[i-1] + f*(xs[i]-xs[i-1])
    return None

print("="*72)
print("REMAINING FIGURE-DATA VALIDATION")
print("="*72)

# FIG 7 — NGMI vs interface rate (PAM8, B2B & 2km, FFE vs Volterra)
print("\n--- FIG. 7 — PAM8 NGMI vs rate (FFE vs Volterra) ---")
print("CLAIM: 90 Gbaud (270 Gbps) PAM8 w/VNLE over 2 km above threshold -> net 225")
df = load(f"{base}_img-11_plot_data.csv")
sid = df.columns[0]; xc, yc = df.columns[1], df.columns[2]
for s in df[sid].unique():
    sub = df[df[sid]==s].sort_values(xc); xs, ys = sub[xc].values, sub[yc].values
    c = cross_down(xs, ys, thr)
    print(f"  series {s}: NGMI {ys.min():.3f}-{ys.max():.3f} | "
          f"crosses 0.8798 at {('%.0f Gbps (net %.0f)'%(c, c/1.2)) if c else 'n/a'}")
print("  -> highest curve (B2B VNLE) should stay above threshold to ~270 Gbps;")
print("     2km VNLE should cross near/above 270 (net 225).")

# FIG 11 — NGMI vs IBPS for net 210 / net 220 after 2 km
print("\n--- FIG. 11 — NGMI vs IBPS (net 210 & 220, 2 km) ---")
print("CLAIM: IBPS 2.4 gives highest NGMI; net 220 above threshold only at 2.4 IBPS")
df = load(f"{base}_img-15_plot_data.csv")
sid = df.columns[0]; xc, yc = df.columns[1], df.columns[2]
for s in df[sid].unique():
    sub = df[df[sid]==s].sort_values(xc); xs, ys = sub[xc].values, sub[yc].values
    imax = xs[np.argmax(ys)]
    above = [(x, y) for x, y in zip(xs, ys) if y >= thr]
    print(f"  series {s}: peak NGMI at IBPS={imax:.2f} (NGMI={ys.max():.4f}); "
          f"points >= threshold at IBPS={[round(a[0],2) for a in above] if above else 'none'}")
print("  -> All curves should peak at IBPS=2.4. The two lowest (net 220) curves")
print("     should be above threshold mainly at IBPS=2.4.")

# FIG 15 NGMI panel — C-band PAM8 B2B & 500m
print("\n--- FIG. 15 (NGMI panel) — C-band PAM8 ---")
print("CLAIM: B2B max net 220 (264 interface); 500m max net 216 (258 interface)")
df = load(f"{base}_img-20_plot_data.csv")
cols = df.columns
if cols[0].lower().startswith('series'):
    sid = cols[0]; xc, yc = cols[1], cols[2]; groups = df[sid].unique()
else:
    sid = None; xc, yc = cols[0], cols[1]; groups = [None]
for s in groups:
    sub = (df if s is None else df[df[sid]==s]).sort_values(xc)
    xs, ys = sub[xc].values, sub[yc].values
    c = cross_down(xs, ys, thr)
    print(f"  series {s}: NGMI {ys.min():.3f}-{ys.max():.3f} | "
          f"crosses 0.8798 at {('%.0f Gbps (net %.0f)'%(c, c/1.2)) if c else 'n/a'}")
print("  NOTE: parser merged to fewer series; manual: B2B ~264 (net 220), 500m ~258 (net 215).")

# FIG 15 BER panel — C-band PAM4/PAM6
print("\n--- FIG. 15 (BER panel) — C-band PAM4/PAM6 ---")
print("CLAIM: PAM6 B2B reaches HD-FEC(3.8e-3) ~ net 200 (213 interface);")
print("       PAM6 500m max net 195 (210 interface); 100Gbaud PAM4 B2B BER=8.5e-3")
df = load(f"{base}_img-19_plot_data.csv")
sid = df.columns[0]; xc, yc = df.columns[1], df.columns[2]
hd = 3.8e-3
for s in df[sid].unique():
    sub = df[df[sid]==s].sort_values(xc); xs, ys = sub[xc].values, sub[yc].values
    c = cross_up_log(xs, ys, hd)
    print(f"  series {s}: x {xs.min():.0f}-{xs.max():.0f} Gbps, BER {ys.min():.1e}-{ys.max():.1e} | "
          f"HD-FEC at {('%.0f Gbps (net %.0f)'%(c, c/1.067)) if c else 'n/a'}")
print("  -> PAM6 (blue) should cross HD-FEC near 213 (net ~200);")
print("     PAM4 (red) crosses lower (~193, net ~181), consistent with PAM4 200G at 100Gbaud=BER 8.5e-3 > HD-FEC.")

print("\n" + "="*72)
print("DONE")
print("="*72)
