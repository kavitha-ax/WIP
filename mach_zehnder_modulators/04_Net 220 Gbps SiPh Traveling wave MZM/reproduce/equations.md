# Step 4b — Equations written out

Paper: Alam et al., JLT 39(13), 2021. In-scope: Sec. II only (device DC + RF).

Each equation is followed by: (i) symbol meaning, (ii) source in the paper, (iii) role in the reproduction (input / used to compute output).

---

## DC physics (Fig. 3, Table I row "DC Vπ")

### Eq. 1 — Per-arm optical phase shift
$$\Delta\varphi = \dfrac{2\pi \, \Delta n_\text{eff}(V) \, L_\text{PS}}{\lambda}$$
- $\Delta n_\text{eff}(V)$: effective-index change of the optical mode in one PN-junction-loaded arm (real part of plasma-dispersion effect, integrated over mode-carrier overlap).
- $L_\text{PS}$: phase-shifter length (1.5 mm or 2.5 mm — Fig. 1c, Table I).
- $\lambda$: operating wavelength (1302.8 nm O-band / 1550 nm C-band).
- **Source:** paper §II, paragraph before Table I.
- **Role:** ties Vπ to the device-physics input $\Delta n_\text{eff}(V_\text{arm})$. We use this to *back-solve* $\Delta n_\text{eff}(\pm V_\text{arm,π/2})$ from the measured Vπ, not to forward-predict Vπ from TCAD.

### Eq. 2 — MZI normalized intensity transfer (series push-pull)
$$\frac{P_\text{out}}{P_\text{in}} = \frac{1}{2}\bigl(1 + \cos\Delta\varphi_\text{tot}\bigr), \qquad \Delta\varphi_\text{tot} = \Delta\varphi_1 - \Delta\varphi_2$$
- In differential SPP drive, $V_\text{arm1} = -V_\text{arm2}$, so $\Delta\varphi_1$ and $\Delta\varphi_2$ shift in opposite signs; the total phase difference is $2 \times \Delta\varphi(V_\text{arm1})$.
- **Source:** standard MZI transfer; paper assumes it implicitly.
- **Role:** the closed-form predictor for the DC TF in `device_dc.py`. Used to *check shape* of digitized Fig. 3.

### Eq. 3 — Vπ (paper-specific differential SPP definition)
$$V_\pi = V_{TF,\max} - V_{TF,\min}, \qquad V_{TF} \equiv V_\text{arm1} - V_\text{arm2} = 2\,V_\text{arm1}$$
- $V_{TF,\max}$: differential voltage where $P_\text{out}$ is maximum (constructive).
- $V_{TF,\min}$: differential voltage where $P_\text{out}$ is minimum (destructive).
- **Source:** paper §II, paragraph below Fig. 3 — explicit verbatim definition.
- **Numerical example from paper:** O-band L at -2 V bias, $V_\text{arm1}|_{P_\max} = +1.35$ V, $V_\text{arm1}|_{P_\min} = -1.35$ V → $V_{TF,\max} = +2.7$ V, $V_{TF,\min} = -2.7$ V → $V_\pi = 5.4$ V. **Note the factor of 2** vs single-ended definitions.
- **Role:** Step 7 `device_dc.extract_Vpi()` uses this rule on the digitized TF.

---

## RF model (Fig. 2, Table I rows "3-dB BW" and "BW/Vπ")

The 50 Ω-source / 35 Ω-OCT-terminated traveling-wave electrode is treated as a uniform RLGC line of length $L_\text{RF} = L_\text{PS}$, loaded by the PN-junction $C_j(V)$ and $R_j(V)$ in series.

### Eq. 4 — Distributed-line propagation
$$\gamma(f) = \sqrt{(R + j\omega L)(G + j\omega C)}, \qquad Z_c(f) = \sqrt{\dfrac{R + j\omega L}{G + j\omega C}}$$
where $R(f), L(f), G(f), C(f)$ are per-unit-length parameters (loaded line).
- **Source:** standard transmission-line theory; paper doesn't restate.
- **Role:** parameter set $(R, L, G, C)$ is **fitted** to the measured $S_{11}(f)$ (no solver, no geometry).

### Eq. 5 — Input impedance of a terminated line
$$Z_\text{in}(f) = Z_c \, \dfrac{Z_\text{OCT} + Z_c \tanh(\gamma L_\text{RF})}{Z_c + Z_\text{OCT} \tanh(\gamma L_\text{RF})}$$
- $Z_\text{OCT} = 35\,\Omega$ (Fig. 1, Table I context).
- **Role:** intermediate quantity for Eq. 6.

### Eq. 6 — Reflection coefficient (E-E S11)
$$S_{11}(f) = \dfrac{Z_\text{in}(f) - Z_0}{Z_\text{in}(f) + Z_0}, \qquad Z_0 = 50\,\Omega$$
- **Source:** standard microwave network theory.
- **Role:** the *fit target*. RLGC parameters in Eq. 4 are tuned so this matches the digitized S11 (with the deep null near 17/19 GHz coming from the velocity / impedance mismatch with the OCT).

### Eq. 7 — EO S21 closed-form (loss + velocity mismatch + reflections)
The unweighted (zero-reflection) form (Ghione 1991):
$$\bigl|m(f)\bigr|^2 = \dfrac{1}{(\alpha_m L_\text{RF})^2 + (\Delta\beta\, L_\text{RF})^2} \cdot \bigl\lvert\, 1 - e^{-(\alpha_m + j\Delta\beta) L_\text{RF}} \,\bigr\rvert^2$$
where:
- $\alpha_m(f) = \text{Re}(\gamma(f))$ — microwave attenuation per unit length.
- $\Delta\beta(f) = \text{Im}(\gamma(f)) - n_o \omega / c$ — phase-velocity mismatch between the microwave on the electrode and the optical mode in the waveguide.
- $n_o$ — group index of the optical mode (waveguide-design parameter).

With reflection correction for $Z_0 \ne Z_\text{OCT}$, multiply by the appropriate transmission/reflection factors (Chung 2010 form). For the paper's 50/35 Ω configuration the reflection produces the **low-frequency peaking around 12 GHz** that the paper explicitly identifies as pre-emphasis.

- **Source:** Ghione, *IEEE J. Quantum Electron.* 26(10), 1990; Chung et al., *JLT* 28(20), 2010. Paper cites [23] for the OCT-mismatch pre-emphasis technique.
- **Role:** main predictor for $|S_{21}|(f)$ in `device_rf.py`. Fitted parameters: same RLGC as above + $n_o$.

### Eq. 8 — 3-dB E-O bandwidth
$$f_{3\text{dB}} = \min\bigl\{ f > f_\text{ref} : 20\log_{10}|m(f)/m(f_\text{ref})| = -3\text{ dB,\ sustained} \bigr\}$$
where $f_\text{ref} = 1.5$ GHz (paper's normalization point, Fig. 2 caption).
- **Source:** standard 3-dB definition; **normalization choice is paper-specific** — must be preserved.
- **Role:** extracted scalar to compare against Table I (47/46 GHz at -3 V bias).

### Eq. 9 — Bandwidth-over-Vπ figure of merit
$$\text{FOM} = \dfrac{f_{3\text{dB}}}{V_\pi}$$
- **Source:** Table I header.
- **Role:** derived metric. Cross-checks via independent measurements of Eqs. 3 and 8.

---

## What is *not* an equation but is a load-bearing convention

1. **Reverse-bias sign convention.** Paper writes "-3 V" to mean a 3 V reverse bias. All voltages with a leading minus in the paper carry this meaning.
2. **DC TF y-axis.** Normalized to the maximum at *-3 V reverse bias* (the highest-bias curve hits y=1; the other two curves saturate lower). Reflects the bias-dependent optical loss.
3. **S21 normalization** to 1.5 GHz (Eq. 8).
4. **Single-segment design** — the paper deliberately uses a single segment (not segmented-electrode) so the entire RLGC + Eq. 7 closed form applies with one length, not as a cascade.

---

## What we are *not* modeling (Step 9 — `followup_unmodeled.md`)

Two relationships that the paper invokes but we accept as inputs without modeling:

- **$\Delta n_\text{eff}(V)$ from device physics** (plasma dispersion × carrier overlap with the optical mode). Would require TCAD for carrier profile + a mode-overlap integral. We back-solve from measured Vπ instead.
- **Per-unit-length R, L, G, C from electrode geometry.** Would require a 2D quasi-static EM solve on the CPW cross-section + the loaded junction equivalent circuit. We fit RLGC to S11 measurement instead (Eq. 6).
- **Optical propagation loss vs. bias** (the bias-dependent normalization noted in convention #2). Caused by free-carrier absorption in the depleted region; depends on the same junction profile as $\Delta n_\text{eff}$. Treated as a per-bias scalar input read off Fig. 3, not modeled.
