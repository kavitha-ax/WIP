"""
Han et al. 2023 — Parameter inventory
Extract implicit values from figures and back-derive unreported parameters.
"""
import numpy as np
import pandas as pd
import warnings
warnings.filterwarnings('ignore')

print("="*72)
print("IMPLICIT / DERIVED PARAMETER EXTRACTION")
print("="*72)

c = 2.998e8  # m/s

# ─── Length from design parameters ───────────────────────────────────────────
Nr, Np, a = 10, 20, 300e-9
L = 2 * Nr * Np * a
print(f"\n[Geometry] L = 2*Nr*Np*a = 2*{Nr}*{Np}*{a*1e9:.0f}nm = {L*1e6:.1f} um")
print(f"  (fabricated device stated as 124 um; ~4 um from tapers/phase-shifter)")

# ─── Q from optical bandwidth ────────────────────────────────────────────────
lam0 = 1550e-9
BW_O = 140e9
Q_tot = c / (lam0 * BW_O)
print(f"\n[Optical] BW_O = 140 GHz -> Q_total = c/(lam0*BW_O) = {Q_tot:.0f}")
Q_prop = 5000.0
Q_load = 1.0/(1.0/Q_tot - 1.0/Q_prop)
print(f"  Q_propagating ~ 5000 (stated) -> Q_loading = {Q_load:.0f} (implicit)")
tau = 1.0/(2*np.pi*BW_O)
print(f"  photon lifetime tau = 1/(2*pi*BW_O) = {tau*1e12:.2f} ps (implicit)")

# ─── R_j*C_j from electrical bandwidth ───────────────────────────────────────
BW_E = 200e9
RC = 1.0/(2*np.pi*BW_E)
print(f"\n[Electrical] BW_E = 200 GHz -> R_j*C_j = 1/(2*pi*BW_E) = {RC*1e12:.3f} ps (implicit)")

# ─── BW_EO consistency ───────────────────────────────────────────────────────
BW_EO = 1.0/np.sqrt(1.0/BW_E**2 + 1.0/BW_O**2)
print(f"\n[Combined] 1/BW_EO^2 = 1/BW_E^2 + 1/BW_O^2 -> BW_EO = {BW_EO/1e9:.1f} GHz")
print(f"  (measured 110 GHz; design 140/200 gives {BW_EO/1e9:.1f} GHz, probe loss accounts for rest)")
# back-calc BW_O from measured 110 and BW_E=200
BW_O_back = 1.0/np.sqrt(1.0/110e9**2 - 1.0/200e9**2)
print(f"  Back-calc: BW_EO=110, BW_E=200 -> implied BW_O = {BW_O_back/1e9:.1f} GHz")

# ─── V_pi from efficiency factor ─────────────────────────────────────────────
eff = 0.013  # pi/V (single arm efficiency factor phi/(pi*V))
Vpi = 1.0/eff
print(f"\n[Modulation] efficiency factor = 0.013 pi/V -> Vpi = 1/0.013 = {Vpi:.1f} V (implicit, single arm)")

# ─── Coupling coefficient from passband width ────────────────────────────────
dlam = 8e-9   # measured passband
dlam_design = 11e-9  # designed mid-gap window
kappa_meas = dlam/(2*lam0)
kappa_des = dlam_design/(2*lam0)
print(f"\n[Coupling] Delta_lambda ~ 2*kappa*lambda0")
print(f"  measured 8 nm  -> kappa ~ {kappa_meas:.4f} (implicit)")
print(f"  designed 11 nm -> kappa ~ {kappa_des:.4f} (implicit)")

# ─── ng from kappa relation ──────────────────────────────────────────────────
# ng = lam0/(4*pi*kappa*Np*a)
ng_from_kappa = lam0/(4*np.pi*kappa_des*Np*a)
print(f"\n[Group index] ng = lambda0/(4*pi*kappa*Np*a)")
print(f"  using kappa(11nm)={kappa_des:.4f}: ng = {ng_from_kappa:.2f} (cross-check vs stated 6.1)")

# ─── Coupling loss / efficiency ──────────────────────────────────────────────
gc_loss = 5.0  # dB each
gc_eff = 10**(-gc_loss/10)
print(f"\n[Coupling loss] grating coupler 5 dB/each -> efficiency = {gc_eff*100:.1f}% (paper states 31.6%)")
ps_loss_per_cm = 5.4 / (124e-6) / 100  # dB/cm
print(f"\n[Loss/length] phase-shifter 5.4 dB / 124 um = {ps_loss_per_cm:.0f} dB/cm (implicit)")

# ─── Net rate after SD-FEC ───────────────────────────────────────────────────
net = 112 * (1 - 0.20)  # ~20% SD-FEC overhead
print(f"\n[Net rate] 112 Gbps with SD-FEC overhead -> ~{net:.0f} Gbps net (paper states ~93 Gbps)")
# implied overhead for 93 net
oh = (112-93)/112*100
print(f"  implied SD-FEC overhead = {oh:.1f}% (implicit)")

# ─── Read implicit values from parsed figures ────────────────────────────────
print("\n" + "="*72)
print("VALUES READ FROM PARSED FIGURES (implicit)")
print("="*72)

try:
    df6 = pd.read_csv('07_Slow-light silicon modulator with 110-GHz bandwidth - Han et al_img-6_plot_data.csv')
    df6p = df6[(df6['wavelength']>1545)&(df6['wavelength']<1556)&(df6['group_index_ng']>4)&(df6['group_index_ng']<10)]
    print(f"\nFig 1F: ng (passband) = {df6p['group_index_ng'].mean():.2f} (figure) vs 6.1 (stated)")
except Exception as e:
    print("Fig 1F not available:", e)

try:
    df11 = pd.read_csv('07_Slow-light silicon modulator with 110-GHz bandwidth - Han et al_img-11_plot_data.csv')
    d = df11[(df11['series_id']==0)&(df11['voltage_V']>3.8)&(df11['voltage_V']<4.2)]
    print(f"Fig 2E: efficiency @4V low-doping = {d['efficiency_factor'].mean():.4f} pi/V (figure) vs 0.013 (stated)")
except Exception as e:
    print("Fig 2E not available:", e)

try:
    df12 = pd.read_csv('07_Slow-light silicon modulator with 110-GHz bandwidth - Han et al_img-12_plot_data.csv')
    d = df12[(df12['series_id']==0)&(df12['voltage_V']>3.8)&(df12['voltage_V']<4.2)&(df12['electrical_bandwidth_BW_E']<310)]
    print(f"Fig 2F: BW_E @4V low-doping = {d['electrical_bandwidth_BW_E'].mean():.0f} GHz (figure) vs 200 (stated target)")
except Exception as e:
    print("Fig 2F not available:", e)

print("\nDone.")
