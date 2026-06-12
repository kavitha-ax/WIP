"""Device-only reproduction of Alam et al., JLT 39(13), 2021 — Sec. II.

Modules
-------
params      Loader for params.yaml (single source of truth).
device_dc   DC physics: MZI transfer, Vpi extraction.
device_rf   RF distributed line: RLGC fit to S11, rigorous Chung-form EO S21.
verify      Pass/fail gate with 5 % rel-tol and digitization-floor awareness.
replot      Plot helpers (consumed by the marimo notebook).
"""
