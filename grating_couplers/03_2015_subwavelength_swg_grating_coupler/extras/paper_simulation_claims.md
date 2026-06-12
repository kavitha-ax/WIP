# Benedikovic 2015 SWG Grating Coupler: Simulation-Relevant Claims

Concise source notes for Tidy3D setup. Lengths below are in micrometers unless explicitly marked otherwise.

## Common Conditions

- Device: surface grating coupler on standard SOI, single full-etch process down to BOX.
- Layer stack: air superstrate / Si device layer / BOX / Si substrate, with optional backside Al mirror below the BOX.
- Materials at design wavelength: $n_{\mathrm{Si}} = 3.476$, $n_{\mathrm{SiO}_2} = 1.444$, $n_{\mathrm{air}} = 1.0$.
- Thicknesses: $t_{\mathrm{Si}} = 0.220$, $t_{\mathrm{BOX}} = 3.000$.
- Polarization and wavelength: TE, centered near $\lambda_0 = 1.550$.
- Fiber target: standard single-mode fiber, mode-field diameter $\mathrm{MFD} = 10.4$ at $\lambda = 1.550$.
- Lateral SWG pitch: $\Lambda_{\mathrm{SWG}} = 0.450$, constant.
- Longitudinal duty cycle: $\mathrm{DC}_z = 55\%$. For the repo/Tidy3D geometry convention, use Si-tooth length $0.55\Lambda_z$ and SWG-trench length $0.45\Lambda_z$.
- Uniform SWG trench synthesis: hole width $G = 0.171$ gives homogenized trench index $n_{\mathrm{SWG}} = 2.40$.
- Minimum feature target: $>0.100$ for DUV lithography compatibility.
- Main modeling method in paper: decoupled 2-D models; lateral SWG synthesis gives effective $n_{\mathrm{SWG}}$, then longitudinal FDTD uses homogenized SWG trenches.

## Stage Claims

### 1. Uniform Reference, No Mirror

- Geometry: $N_P = 25$, $\Lambda_z = 0.718$, $\mathrm{DC}_z = 55\%$, $n_{\mathrm{SWG}} = 2.40$, $G = 0.171$.
- Coupling angle: $\theta = 10^\circ$.
- Reported field overlap with fiber mode: $74\%$.
- Reported diffracted power: $P_{\mathrm{up}} = 39\%$, $P_{\mathrm{down}} = 51\%$.
- Reported coupling efficiency: $-5.3\ \mathrm{dB}$ ($29.5\%$).
- Claim: poor efficiency is dominated by out-of-phase interference from the BOX-substrate reflection.

### 2. Uniform Angle-Optimized, No Mirror

- Geometry: $N_P = 25$, $\Lambda_z = 0.810$, $\mathrm{DC}_z = 55\%$, $n_{\mathrm{SWG}} = 2.40$, $G = 0.171$.
- Coupling angle: $\theta = 27^\circ$.
- BOX condition: $t_{\mathrm{BOX}} = 3.000$ gives constructive interference at this angle.
- Reported diffracted power: $P_{\mathrm{up}} = 69\%$, $P_{\mathrm{down}} = 27\%$.
- Reported coupling efficiency: $-2.6\ \mathrm{dB}$ ($55\%$).
- Claim: changing the angle from $10^\circ$ to $27^\circ$ more than doubles coupling efficiency without changing BOX thickness.

### 3. Apodized, No Mirror

- Geometry: 25 total periods: first 10 apodized periods plus 15 uniform-tail periods.
- Apodized periods 1-10: $\Lambda_{z,i}$ chirps linearly from $0.751$ to $0.847$ to keep $\theta = 27^\circ$.
- Apodized periods 1-10: $G_i$ chirps linearly from $0.104$ to $0.194$.
- Apodized periods 1-10: $n_{\mathrm{SWG},i}$ decreases from $2.80$ to $2.20$.
- Uniform tail periods 11-25: $\Lambda_z = 0.810$, $G = 0.171$, $n_{\mathrm{SWG}} = 2.40$.
- Reported mode-field overlap: $93\%$.
- Reported coupling efficiency: $-1.92\ \mathrm{dB}$ ($64.3\%$).
- Claim: SWG index apodization improves fiber mode matching without compromising the $27^\circ$ directionality.

### 4. Apodized with Backside Al Mirror

- Geometry: same apodized grating as Stage 3.
- Mirror: Al layer below the BOX after backside substrate etch; paper nominal thickness is $10\ \mathrm{nm}$ ($0.010$).
- Reported upward power with mirror: $P_{\mathrm{up}} = 94\%$.
- Reported FDTD coupling efficiency at $\lambda = 1.550$: $-0.67\ \mathrm{dB}$ ($85.7\%$).
- Reported back-reflection: approximately $6\%$.
- Measured peak coupling efficiency: $-0.69\ \mathrm{dB}$ ($85.3\%$) at $\lambda = 1.535$.
- Measured 3-dB bandwidth: approximately $60\ \mathrm{nm}$.
- Measured ripple near peak: approximately $0.3\ \mathrm{dB}$, giving average peak-region efficiency $-0.85\ \mathrm{dB}$ ($82.2\%$).
- Claim: backside mirror plus SWG apodization gives sub-decibel fiber-chip coupling in a standard $220\ \mathrm{nm}$ SOI platform.

## Explicit Per-Period Arrays for the Apodized Design

Use these arrays for the Stage 3 and Stage 4 grating. Periods are ordered along the propagation direction.

- $\Lambda_z$: `[0.751, 0.761667, 0.772333, 0.783, 0.793667, 0.804333, 0.815, 0.825667, 0.836333, 0.847, 0.810, 0.810, 0.810, 0.810, 0.810, 0.810, 0.810, 0.810, 0.810, 0.810, 0.810, 0.810, 0.810, 0.810, 0.810]`
- $G$: `[0.104, 0.114, 0.124, 0.134, 0.144, 0.154, 0.164, 0.174, 0.184, 0.194, 0.171, 0.171, 0.171, 0.171, 0.171, 0.171, 0.171, 0.171, 0.171, 0.171, 0.171, 0.171, 0.171, 0.171, 0.171]`
- $n_{\mathrm{SWG}}$: `[2.8000, 2.7333, 2.6667, 2.6000, 2.5333, 2.4667, 2.4000, 2.3333, 2.2667, 2.2000, 2.4000, 2.4000, 2.4000, 2.4000, 2.4000, 2.4000, 2.4000, 2.4000, 2.4000, 2.4000, 2.4000, 2.4000, 2.4000, 2.4000, 2.4000]`

Derived dimensions:

- Si-tooth length per period: $0.55\Lambda_z$.
- SWG-trench length per period: $0.45\Lambda_z$.
- Lateral Si pillar width per period: $\Lambda_{\mathrm{SWG}} - G$.
