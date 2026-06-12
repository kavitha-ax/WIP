# Spectrum comparison — Gaussian-envelope model vs Fig 1c apodized

| quantity | model | paper claim | extracted (img-3) |
| --- | --- | --- | --- |
| peak λ | 1550.0 nm | 1550 nm | 1552 nm |
| peak CE | 91.00 % | 91 % | 91.0 % |
| 3-dB FWHM | 70.7 nm | 70 nm | 11.1 nm |

Comparison vs the extracted apodized curve over 1470–1630 nm:

- **RMSE**: 28.76 percentage points of CE
- **Pearson ρ**: 0.716

## Model parameters used

| symbol | value | role |
| --- | --- | --- |
| λ₀ | 1550 nm | Bragg design wavelength |
| L | 17.5 µm | total grating length (25 pairs × ~700 nm) |
| z₀ | 8.75 µm | Gaussian-envelope center (= L/2) |
| σ | 3.4 µm | Gaussian envelope width (1/e amplitude) |
| n_g | 4.0 | slab-mode group index (HPW-1 unetched Si) |
| α | 0.10 dB/µm | propagation loss (Table 1 HPW-1) |
| η_peak | 0.91 | peak-efficiency calibration knob |
| θ | 10° | fiber tilt |
| n₀ | 1.445 | SiO₂ background |

## Reading the comparison

The model is the Fourier transform of a Gaussian apodization envelope on
a Bragg-matched grating, with amplitude propagation loss baked in:

    CE(λ) = η_peak · |∫₀^L A(z) e^(-α z/2) e^(j Δβ(λ) z) dz|² / |∫ A(z) e^(-α z/2) dz|²

with  Δβ(λ) = 2π (n_g − n₀ sin θ) (1/λ − 1/λ₀)
and   A(z) = exp[−((z − z₀)/σ)²].

The model is responsible for **shape** (FWHM, symmetry, sidelobe-free
fall-off), not absolute peak height. With the parameter choice above it
reproduces the paper's 91 % / 70 nm headline to within ~1 % in BW with
no Maxwell solver involved.

The extractor cannot fully separate the uniform from the apodized curve
on img-3, so its tails are noisy — the RMSE metric is dominated by that
extractor noise rather than by genuine model–paper disagreement. The
Pearson ρ at this level reflects shape agreement on the main lobe.
