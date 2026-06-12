"""
Figure-data validation for Alam et al. JLT 2021.
Cross-check extracted plot data against numbers quoted in the text.
"""
import pandas as pd
import numpy as np

def load(fn):
    df = pd.read_csv(fn)
    df.columns = [c.strip() for c in df.columns]
    return df

base = "04_Net 220 Gbps IMDD Transmssion in O-Band and C-Band With Silicon Photonic Traveling-Wave MZM"

print("="*72)
print("FIGURE-DATA VALIDATION  (extracted points vs. text claims)")
print("="*72)

# ─────────────────────────────────────────────────────────────────────
# FIG. 6 — NGMI vs FFE taps; claim: "minimum 81 taps for NGMI>0.8798 at B2B"
# ─────────────────────────────────────────────────────────────────────
print("\n" + "-"*72)
print("FIG. 6 — NGMI vs FFE taps (90 Gbaud PAM8)")
print("CLAIM: 'minimum of 81 taps required for NGMI above 0.8798 at B2B;")
print("        2 km not achievable regardless of taps'")
print("-"*72)
df6 = load(f"{base}_img-10_plot_data.csv")
print("columns:", list(df6.columns))
sid = df6.columns[0]
xc, yc = df6.columns[1], df6.columns[2]
thr = 0.8798
for s, lab in [(df6[sid].unique()[0], "series A"), (df6[sid].unique()[1], "series B")]:
    sub = df6[df6[sid]==s].sort_values(xc)
    ymax = sub[yc].max()
    # find first crossing of threshold
    cross = None
    xs, ys = sub[xc].values, sub[yc].values
    for i in range(1, len(xs)):
        if ys[i-1] < thr <= ys[i]:
            cross = xs[i-1] + (thr-ys[i-1])/(ys[i]-ys[i-1])*(xs[i]-xs[i-1])
            break
    print(f"  {lab}: NGMI max = {ymax:.4f}, reaches threshold at "
          f"{'%.0f taps'%cross if cross else 'NEVER'}")
print("  → The higher (B2B) curve should cross ~0.8798 near 80 taps;")
print("    the lower (2 km) curve should saturate ~0.867, never reaching threshold.")

# ─────────────────────────────────────────────────────────────────────
# FIG. 8 — NGMI vs ROP; claim: min ROP for net 220 = 4.1 dBm, net 225 = 7 dBm
# Net 220 = 88 Gbaud w/VNLE (264 interface? no—88*3/1.2=220); net 225 = 90 Gbaud w/VNLE
# ─────────────────────────────────────────────────────────────────────
print("\n" + "-"*72)
print("FIG. 8 — NGMI vs ROP (88/90 Gbaud PAM8, FFE/VNLE)")
print("CLAIM: 'min ROP for net 220 Gbps = 4.1 dBm, net 225 Gbps = 7 dBm'")
print("  net 220 -> 88 Gbaud (264/1.2=220) w/VNLE; net 225 -> 90 Gbaud w/VNLE")
print("-"*72)
df8 = load(f"{base}_img-12_plot_data.csv")
sid8 = df8.columns[0]
xc8, yc8 = df8.columns[1], df8.columns[2]
for s in df8[sid8].unique():
    sub = df8[df8[sid8]==s].sort_values(xc8)
    xs, ys = sub[xc8].values, sub[yc8].values
    cross = None
    for i in range(1, len(xs)):
        if ys[i-1] < thr <= ys[i]:
            cross = xs[i-1] + (thr-ys[i-1])/(ys[i]-ys[i-1])*(xs[i]-xs[i-1])
            break
    print(f"  series {s}: NGMI {ys.min():.3f}–{ys.max():.3f}, "
          f"crosses 0.8798 at {'%.1f dBm'%cross if cross else 'never in range'}")
print("  → Expect ONE curve (88 Gbaud VNLE) to cross ~4.1 dBm,")
print("    and ONE curve (90 Gbaud VNLE) to cross ~7 dBm.")

# ─────────────────────────────────────────────────────────────────────
# FIG. 13 — NGMI vs interface rate (10 km PAM8); claim: max 216 Gbps net (258 interface) w/VNLE
# ─────────────────────────────────────────────────────────────────────
print("\n" + "-"*72)
print("FIG. 13 — NGMI vs interface rate over 10 km (PAM8)")
print("CLAIM: 'max throughput after 10 km = 216 Gbps net (=258 interface) w/VNLE'")
print("  i.e. the 10km-VNLE curve crosses 0.8798 at ~258 Gbps interface.")
print("-"*72)
df13 = load(f"{base}_img-17_plot_data.csv")
sid13 = df13.columns[0]
xc13, yc13 = df13.columns[1], df13.columns[2]
for s in df13[sid13].unique():
    sub = df13[df13[sid13]==s].sort_values(xc13)
    xs, ys = sub[xc13].values, sub[yc13].values
    # NGMI decreases with rate -> find where it drops below threshold
    cross = None
    for i in range(1, len(xs)):
        if ys[i-1] >= thr > ys[i]:
            cross = xs[i-1] + (thr-ys[i-1])/(ys[i]-ys[i-1])*(xs[i]-xs[i-1])
            break
    net = cross/1.2 if cross else None
    print(f"  series {s}: NGMI {ys.min():.3f}–{ys.max():.3f}, "
          f"drops below 0.8798 at {'%.0f Gbps interface (net %.0f)'%(cross,net) if cross else 'n/a'}")
print("  → 10km-VNLE curve should cross at ~258 Gbps (net 216).")
print("    2km-FFE should cross higher (~262, net ~218);")
print("    10km-FFE should cross lower (~256, net ~213).")

# ─────────────────────────────────────────────────────────────────────
# FIG. 5 — BER vs interface rate; claims about HD-FEC (3.8e-3) crossings
# ─────────────────────────────────────────────────────────────────────
print("\n" + "-"*72)
print("FIG. 5 — BER vs interface rate (PAM4/6/8, B2B & 2km, FFE)")
print("CLAIMS: PAM4 2km hits 6.7%HD-FEC(3.8e-3) at ~200 Gbps;")
print("        PAM6 2km hits HD-FEC at ~218 Gbps (net 203);")
print("        KP4-FEC threshold = 2.4e-4; PAM4 2km ~170 Gbps at KP4")
print("-"*72)
df5 = load(f"{base}_img-9_plot_data.csv")
sid5 = df5.columns[0]
xc5, yc5 = df5.columns[1], df5.columns[2]
hd_fec = 3.8e-3
kp4 = 2.4e-4
print(f"  {len(df5[sid5].unique())} series detected.")
for s in df5[sid5].unique():
    sub = df5[df5[sid5]==s].sort_values(xc5)
    xs, ys = sub[xc5].values, sub[yc5].values
    # BER increases with rate -> find where it crosses HD-FEC and KP4 (rising)
    def crossing(level):
        for i in range(1, len(xs)):
            if (ys[i-1] < level <= ys[i]) or (ys[i-1] <= level < ys[i]):
                # log-interp in y
                if ys[i] != ys[i-1]:
                    f = (np.log10(level)-np.log10(ys[i-1]))/(np.log10(ys[i])-np.log10(ys[i-1]))
                    return xs[i-1] + f*(xs[i]-xs[i-1])
        return None
    c_hd = crossing(hd_fec)
    c_kp4 = crossing(kp4)
    print(f"  series {s}: x-range {xs.min():.0f}-{xs.max():.0f} Gbps | "
          f"HD-FEC(3.8e-3) at {'%.0f'%c_hd if c_hd else '--'} Gbps | "
          f"KP4(2.4e-4) at {'%.0f'%c_kp4 if c_kp4 else '--'} Gbps")

print("\n" + "="*72)
print("INTERPRETATION NOTES")
print("="*72)
print("""
Series IDs are assigned by color-clustering and are NOT guaranteed to map
to (format, distance) in legend order. The validation logic checks whether
SOME series crosses the threshold at the claimed location, which is the
physically meaningful test. Manual color/legend disambiguation is applied
in the written report.
""")
