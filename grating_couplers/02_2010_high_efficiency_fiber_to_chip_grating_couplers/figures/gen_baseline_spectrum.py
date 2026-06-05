"""Baseline coupling-efficiency spectrum CE(lambda) of the best design.

Replay-only: reads the committed ``../results.json`` (the best-design baseline
at the nominal 70 nm etch) and, if present, the calibrated etch=100 nm spectrum
from ``../cross_validation/calibration.json``. No cloud — the baseline is owned
by ``run_stage.py``; this script only plots it against the paper's reported peak
(-1.6 dB at lambda_c = 1530 nm).

    python figures/gen_baseline_spectrum.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "codes"))
import common  # noqa: E402
import gc_specs as S  # noqa: E402

common.load_dotenv()
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def _load(p):
    p = Path(p)
    return json.loads(p.read_text()) if p.exists() else {}


def _calibrated_spectrum() -> dict:
    cal = _load(ROOT / "cross_validation" / "calibration.json")
    for row in cal.get("cases", []):
        if row.get("tag", "").startswith("E") and "ce_db" in row:
            return row
    return {}


def main() -> None:
    k = _load(ROOT / "results.json")
    if not k:
        raise SystemExit("no ../results.json — run `python run_stage.py --run` first.")

    fig, ax = plt.subplots(figsize=(7, 4.4))
    lam = 1e3 * np.asarray(k["lambda_um"])
    ax.plot(lam, k["ce_db"], lw=2, color="tab:blue",
            label=f"twin, etch=70 nm  (pk {k['ce_peak_db']:.2f} dB @ {k['lambda_c_nm']:.0f} nm)")

    cal = _calibrated_spectrum()
    if cal:
        lam2 = 1e3 * np.asarray(cal["lambda_um"])
        ax.plot(lam2, cal["ce_db"], lw=1.8, ls="--", color="tab:green",
                label=f"twin, etch=100 nm (calibrated)  (pk {cal['ce_peak_db']:.2f} dB @ {cal['lambda_c_nm']:.0f} nm)")

    ax.axhline(S.PAPER_CE_DB, ls=":", color="red", lw=1.2,
               label=f"paper peak ({S.PAPER_CE_DB:.1f} dB)")
    ax.axvline(S.PAPER_LAMBDA_C_NM, ls=":", color="red", lw=1.2,
               label=f"paper λc ({S.PAPER_LAMBDA_C_NM:.0f} nm)")
    ax.set_xlabel("wavelength (nm)")
    ax.set_ylabel("coupling efficiency (dB)")
    ax.set_title(f"Vermeulen 2010 GC — best design (Λ={S.PERIOD*1e3:.0f} nm, DC={S.DUTY_CYCLE*100:.0f}%)")
    ax.set_ylim(-12, 0)
    ax.set_xlim(lam.min(), lam.max())
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="lower center")
    fig.tight_layout()
    out = HERE / "baseline_spectrum.png"
    fig.savefig(out, dpi=140)
    plt.close(fig)
    print(f"saved {out}")


if __name__ == "__main__":
    main()
