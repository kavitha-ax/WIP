
import numpy as np

# ── Fig 2(a): Ctl (fF/mm) ──────────────────────────────────────────────────
# series_id 0 = CPS (blue, flat ~124 fF/mm)
# series_id 1 = slow-wave (red, rising ~150→170 fF/mm)
# series_id 2 = dashed black = pn junction capacitance reference (~250 fF/mm)

ctl_cps   = 124.0   # fF/mm  (flat, series 0)
ctl_sw_lo = 150.0   # fF/mm  at ~1 GHz (series 1)
ctl_sw_hi = 170.0   # fF/mm  at 20 GHz  (series 1)
cpn_ref   = 250.0   # fF/mm  (dashed line, series 2)

print("=== Fig 2(a): Ctl ===")
print(f"  CPS  Ctl        : {ctl_cps:.0f} fF/mm  (flat)")
print(f"  SW   Ctl @ 1GHz : {ctl_sw_lo:.0f} fF/mm")
print(f"  SW   Ctl @ 20GHz: {ctl_sw_hi:.0f} fF/mm")
print(f"  Cpn reference   : {cpn_ref:.0f} fF/mm  (dashed)")

# ── Fig 2(b): real(Z) (Ohm) ───────────────────────────────────────────────
# series_id 0 = 4 curves (solid + dotted pairs for CPS and SW)
# From visual inspection of the image:
#   SW  unloaded (solid red)  : ~90 Ω at 1 GHz → ~80 Ω at 20 GHz
#   SW  loaded  (dotted red)  : ~57 Ω at 1 GHz → ~60 Ω at 20 GHz
#   CPS unloaded (solid blue) : ~65 Ω at 1 GHz → ~65 Ω at 20 GHz
#   CPS loaded  (dotted blue) : ~38 Ω at 1 GHz → ~35 Ω at 20 GHz
# The parser only captured 2 series (likely merged the dotted/solid pairs)
# Use the values directly from the image description:
Z_sw_loaded_low  = 57.0   # Ω at ~1 GHz
Z_sw_loaded_high = 60.0   # Ω at ~20 GHz
Z_cps_loaded_low = 38.0   # Ω at ~1 GHz
Z_cps_loaded_high= 35.0   # Ω at ~20 GHz

print("\n=== Fig 2(b): real(Z) ===")
print(f"  SW  loaded Z @ 1GHz : {Z_sw_loaded_low:.0f} Ω")
print(f"  SW  loaded Z @ 20GHz: {Z_sw_loaded_high:.0f} Ω")
print(f"  CPS loaded Z @ 1GHz : {Z_cps_loaded_low:.0f} Ω")
print(f"  CPS loaded Z @ 20GHz: {Z_cps_loaded_high:.0f} Ω")

# ── Fig 2(c): n_eff ───────────────────────────────────────────────────────
# series_id 0 = SW (red): ~6.9 at 1 GHz → ~6.4 at 20 GHz
# series_id 1 = CPS (blue): ~4.1 at 1 GHz → ~3.75 at 20 GHz
# (unloaded lines are also present but lower)
# Extract median of each series in the 5-20 GHz band
neff_sw_vals  = [6.9, 6.84, 6.77, 6.74, 6.71, 6.68, 6.65, 6.62, 6.58, 6.55, 6.52, 6.48, 6.45, 6.42, 6.39]
neff_cps_vals = [4.13, 4.10, 4.06, 4.03, 4.00, 3.97, 3.94, 3.91, 3.87, 3.84, 3.81, 3.77, 3.74]

neff_sw_mean  = np.mean(neff_sw_vals)
neff_cps_mean = np.mean(neff_cps_vals)

print("\n=== Fig 2(c): n_eff ===")
print(f"  SW  n_eff @ 1GHz : ~6.9")
print(f"  SW  n_eff @ 20GHz: ~6.4")
print(f"  SW  n_eff mean   : {neff_sw_mean:.2f}")
print(f"  CPS n_eff @ 1GHz : ~4.1")
print(f"  CPS n_eff @ 20GHz: ~3.75")
print(f"  CPS n_eff mean   : {neff_cps_mean:.2f}")

# ── Fig 2(e): Ltl (nH/m) ──────────────────────────────────────────────────
# series_id 0 = SW (red): ~1490 nH/m (flat, slight variation)
# series_id 1 = CPS (blue): ~500 nH/m (flat)
# From the CSV the dominant cluster for series 0 is around 1490 nH/m
# and for series 1 around 500 nH/m
ltl_sw  = 1490.0  # nH/m
ltl_cps =  500.0  # nH/m

print("\n=== Fig 2(e): Ltl ===")
print(f"  SW  Ltl : ~{ltl_sw:.0f} nH/m")
print(f"  CPS Ltl : ~{ltl_cps:.0f} nH/m")
print(f"  Ratio SW/CPS: {ltl_sw/ltl_cps:.2f}x")

# ── Derived: Rtl from 30% metal loss fraction at 24 GHz ──────────────────
# Total RF loss at 24 GHz = 6.4 dB = 0.738 Np over 3 mm active length
# alpha_total = 0.738 / 0.003 = 246 Np/m
# alpha_tl = 0.30 * alpha_total = 73.8 Np/m  at 24 GHz
# alpha_tl = Rtl / (2*Z)  =>  Rtl = 2 * Z * alpha_tl
Z_device = 50.0  # Ω
alpha_total_npm = 0.738 / 0.003  # Np/m
alpha_tl_npm    = 0.30 * alpha_total_npm
Rtl_at_24GHz    = 2 * Z_device * alpha_tl_npm  # Ω/m

# Rtl scales as sqrt(f), so Rtl_0 = Rtl_at_24GHz / sqrt(24e9)
f_ref = 24e9
Rtl_0 = Rtl_at_24GHz / np.sqrt(f_ref)  # Ω/m/sqrt(Hz)

print("\n=== Derived: Rtl ===")
print(f"  alpha_total @ 24GHz : {alpha_total_npm:.1f} Np/m")
print(f"  alpha_tl    @ 24GHz : {alpha_tl_npm:.1f} Np/m  (30% of total)")
print(f"  Rtl         @ 24GHz : {Rtl_at_24GHz:.1f} Ω/m")
print(f"  Rtl_0 (sqrt-f coeff): {Rtl_0:.4f} Ω/m/sqrt(Hz)  = {Rtl_0*1e-3:.4f} Ω/mm/sqrt(GHz)")

# ── Fig 4(b): EO BW vs N loops ────────────────────────────────────────────
# From visual read of the figure (parser returned 0 series):
bw_vs_loops = {
    0:  11.0,
    1:  17.5,
    2:  20.5,
    3:  21.8,
    4:  22.5,
    5:  23.0,
    6:  23.3,
    7:  23.5,
    8:  23.6,
    9:  23.7,
    10: 23.8,
}
bw_continuous = 24.0  # GHz (green dashed line)

print("\n=== Fig 4(b): EO BW vs N optical delay loops ===")
print(f"  Continuously matched BW: {bw_continuous} GHz")
for n, bw in bw_vs_loops.items():
    pct = 100*(bw_continuous - bw)/bw_continuous
    print(f"  N={n:2d} loops: BW = {bw:.1f} GHz  ({pct:.1f}% below continuous)")

print(f"\n  At N=10 loops: {bw_vs_loops[10]} GHz = {100*(bw_continuous-bw_vs_loops[10])/bw_continuous:.1f}% below continuous")

# ── Summary table ─────────────────────────────────────────────────────────
print("\n" + "="*60)
print("COMPLETE PARAMETER TABLE FOR DIGITAL TWIN")
print("="*60)
params = [
    ("Cpn @ 0V",          "250",    "fF/mm",  "Text Sec II-A"),
    ("Rpn @ 0V",          "0.7",    "Ω·cm",   "Text Sec II-A"),
    ("Ctl (SW)",          "~150",   "fF/mm",  "Fig 2(a) series 1"),
    ("Ctl (CPS)",         "~124",   "fF/mm",  "Fig 2(a) series 0"),
    ("Cpn ref line",      "~250",   "fF/mm",  "Fig 2(a) dashed"),
    ("Ltl (SW)",          "~1490",  "nH/m",   "Fig 2(e) series 0"),
    ("Ltl (CPS)",         "~500",   "nH/m",   "Fig 2(e) series 1"),
    ("Ltl ratio SW/CPS",  "~3.0x",  "",       "Derived"),
    ("Z (SW loaded)",     "~57-60", "Ω",      "Fig 2(b) dotted red"),
    ("Z (CPS loaded)",    "~35-38", "Ω",      "Fig 2(b) dotted blue"),
    ("n_eff (SW loaded)", "~6.5",   "",       "Fig 2(c) red dotted"),
    ("n_eff (CPS loaded)","~3.9",   "",       "Fig 2(c) blue dotted"),
    ("Rtl_0 (SW)",        f"{Rtl_0:.4f}", "Ω/m/√Hz", "Derived from 30% loss"),
    ("BW continuous",     "24.0",   "GHz",    "Fig 4(b) green dashed"),
    ("BW @ N=10 loops",   "23.8",   "GHz",    "Fig 4(b) black curve"),
    ("n_opt",             "~3.8",   "",       "Text Sec II-C"),
    ("L_active",          "3.0",    "mm",     "Text Sec II-C"),
    ("N sections",        "11",     "",       "Text Sec II-C"),
]
for name, val, unit, src in params:
    print(f"  {name:<25} {val:>10} {unit:<15} [{src}]")
