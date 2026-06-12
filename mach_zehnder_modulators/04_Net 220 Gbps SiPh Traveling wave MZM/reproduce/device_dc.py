"""DC physics: MZI transfer + Vpi extraction (Eqs. 1–3 of equations.md)."""
import numpy as np
import pandas as pd
from pathlib import Path

HERE = Path(__file__).parent
EXTRACTED = HERE.parent / "extracted"


def mzi_normalized_power(V_arm1, V_pi, V_offset=0.0, P_max=1.0):
    """Eq. 2: P_out/P_in = (1/2)(1 + cos(Δφ_tot)) for SPP push-pull.

    V_arm1 is half the differential drive (V_arm1 = -V_arm2).
    Phase per arm Δφ_arm = π·(V_arm1 - V_offset)/(V_pi/2); differential phase = 2·Δφ_arm.
    """
    delta_phi_tot = 2.0 * np.pi * (V_arm1 - V_offset) / V_pi
    return P_max * 0.5 * (1.0 + np.cos(delta_phi_tot))


def extract_Vpi(V_arm1, P_norm):
    """Eq. 3 (paper definition): Vπ = V_TF,max - V_TF,min where V_TF = 2·V_arm1.

    Parameters
    ----------
    V_arm1 : array-like
        Differential half-drive voltage [V].
    P_norm : array-like
        Normalized power.

    Returns
    -------
    dict with V_arm1_at_Pmax, V_arm1_at_Pmin, V_pi (paper definition).
    """
    V = np.asarray(V_arm1, dtype=float)
    P = np.asarray(P_norm, dtype=float)
    idx_max = np.argmax(P)
    idx_min = np.argmin(P)
    V_TF_max = 2.0 * V[idx_max]
    V_TF_min = 2.0 * V[idx_min]
    return {
        "V_arm1_at_Pmax": float(V[idx_max]),
        "V_arm1_at_Pmin": float(V[idx_min]),
        "V_TF_max": float(V_TF_max),
        "V_TF_min": float(V_TF_min),
        # Vπ is a positive magnitude. The paper's text example uses opposite sign
        # convention vs the digitized figure (Fig. 3 shows P_max at negative V_arm1
        # while paper text says positive). |·| matches the paper's intent.
        "V_pi": float(abs(V_TF_max - V_TF_min)),
    }


def load_TF_csv(band, variant="L"):
    """Read the digitized DC TF CSV for {O,C}-band, L variant.

    Returns a DataFrame with columns [bias_V, x, y, kind]. x = V_arm1, y = norm. power.
    """
    fn = {"O": "img-6_O-band_DC_TF.csv", "C": "img-7_C-band_DC_TF.csv"}[band]
    return pd.read_csv(EXTRACTED / fn)


def verify_Vpi_for_bias(band, target_bias=-2.0):
    """Run Vπ extraction on the digitized -target_bias curve, return extracted value."""
    df = load_TF_csv(band)
    s = df[np.isclose(df.bias_V, target_bias)].sort_values("x")
    return extract_Vpi(s.x.values, s.y.values)
