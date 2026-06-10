"""common.py — shared runner + validation helpers for the per-stage scripts.

Used in: **all stages** (every ``stage_*/run_stage.py`` calls
:func:`run_stage_main`) and the top-level ``validate.py``. 

Validation model
----------------------------------------------------
Each stage's ``validation.json`` lists *checks*. A check pulls one number out of
``results/<stage>.json`` (via ``result_key``), optionally transforms it
(fraction -> percent), and compares it to the paper-reported value within a stated
tolerance — the **code-to-reality** comparison. A check with ``tolerance: null`` is
*informational*: its paper-vs-twin delta is still printed (so a known gap is
**reported**) but it never gates pass/fail. The companion ``verification.json``
holds the **source-to-code** inputs and a ``sim_params`` block the runner rebuilds
the simulation from.

Note: all reproduced outputs live under ``results/``, where ``results/<stage>.json``
for the per-stage KPIs and ``results/*.png`` for the figures. Every ``run_stage.py``
also (re)produces its stage figures via ``gc_figures.make_stage_figures`` after 
validating.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

# Set the twin root
CODES_DIR = Path(__file__).resolve().parent
PKG_ROOT = CODES_DIR.parent
RESULTS_DIR = PKG_ROOT / "results"


def load_dotenv(root: str | Path = PKG_ROOT) -> None:
    """Load ``.env`` then ``.env.secrets`` (KEY=VALUE lines) from the package root
    into ``os.environ`` (without overwriting). Zero-dependency, so the folder is
    self-contained; this is how ``TIDY3D_API_KEY`` reaches a ``--run``."""
    for fname in (".env", ".env.secrets"):
        p = Path(root) / fname
        if not p.exists():
            continue
        for line in p.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


def load_json(path: str | Path) -> dict:
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else {}


def _get(d: dict, dotted: str):
    """Fetch ``results[a][b]`` for a ``result_key`` of "a.b" (dotted path)."""
    cur = d
    for part in str(dotted).split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def _apply_transform(v, transform):
    if v is None or transform in (None, "", "none"):
        return v
    if transform == "pct":          # fraction -> percent
        return v * 100.0
    if transform == "abs":          # magnitude (e.g. signed flux)
        return abs(v)
    if transform == "abs_pct":      # |fraction| -> percent
        return abs(v) * 100.0
    raise ValueError(f"unknown transform {transform!r}")


def evaluate_check(results: dict, chk: dict) -> dict:
    """Compare one validation check against the stored results. Returns a row dict
    (twin/paper/delta/tol/pass) for tabular display."""
    twin = _apply_transform(_get(results, chk["result_key"]), chk.get("transform"))
    paper = chk.get("paper_value")
    tol = chk.get("tolerance")
    ttype = chk.get("tolerance_type", "abs")
    delta = (twin - paper) if (twin is not None and paper is not None) else None

    if tol is None:
        # Explicitly informational (non-gating): the delta is still reported.
        passed = None
    elif twin is None or paper is None:
        # Gating check but the KPI is missing — a failure (never let CI pass silently).
        passed = False
    elif ttype == "rel":
        passed = abs(delta) <= tol * abs(paper)
    elif ttype == "abs_or_rel":
        passed = (abs(delta) <= tol) or (abs(delta) <= 0.05 * abs(paper))
    else:  # "abs"
        passed = abs(delta) <= tol

    return {"check": chk["name"], "twin": twin, "paper": paper, "delta": delta,
            "tol": tol, "ttype": ttype, "unit": chk.get("unit", ""), "pass": passed,
            "source": chk.get("source", ""), "note": chk.get("note", "")}


def evaluate_validation(results: dict, validation: dict) -> list[dict]:
    return [evaluate_check(results, c) for c in validation.get("checks", [])]


def _fmt(v, nd=3):
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:.{nd}f}"
    return str(v)


def print_scorecard(rows: list[dict], title: str = "") -> bool:
    """Pretty-print a check table; return True iff every gating check passed."""
    if title:
        print(f"\n{title}")
        print("=" * len(title))
    width = max((len(r["check"]) for r in rows), default=10)
    hdr = f"  {'check'.ljust(width)}  {'twin':>9}  {'paper':>9}  {'Δ':>8}  {'tol':>7}  result"
    print(hdr)
    print("  " + "-" * (len(hdr) - 2))
    all_ok = True
    for r in rows:
        mark = "PASS" if r["pass"] else ("FAIL" if r["pass"] is False else "info")
        if r["pass"] is False:
            all_ok = False
        tol_s = "—" if r["tol"] is None else f"±{_fmt(r['tol'], 2)}"
        print(f"  {r['check'].ljust(width)}  {_fmt(r['twin']):>9}  "
              f"{_fmt(r['paper']):>9}  {_fmt(r['delta'], 2):>8}  {tol_s:>7}  "
              f"[{mark}] {r['unit']}")
    n_pass = sum(1 for r in rows if r["pass"] is True)
    n_gate = sum(1 for r in rows if r["pass"] is not None)
    print(f"\n  -> {n_pass}/{n_gate} gating checks passed"
          + ("" if all_ok else "  (one or more FAILED)"))
    return all_ok


def _make_figures(stage_name: str, results: dict) -> None:
    """(Re)produce this stage's figures into results/. Figure generation reads
    only cached arrays (results/*.json) + numpy/matplotlib, so it never needs
    tidy3d. Failures are reported but do not change the validation verdict."""
    try:
        sys.path.insert(0, str(CODES_DIR))
        import gc_figures
        made = gc_figures.make_stage_figures(stage_name, results, RESULTS_DIR)
        if made:
            print(f"    figures: {', '.join(Path(p).name for p in made)}")
    except Exception as e:  # noqa: BLE001 - figures are a deliverable, not a gate
        print(f"    !! figure generation failed: {type(e).__name__}: {str(e)[:120]}")


# ============================================================================
# Generic per-stage driver (used by every stage_*/run_stage.py)
# ============================================================================
def run_stage_main(stage_dir: str | Path, argv: list[str] | None = None) -> bool:
    """Load ``verification.json`` + ``validation.json`` from ``stage_dir``,
    replay/recompute ``results/<stage>.json``, validate against the paper, produce
    the stage figures, and print the scorecard. Returns the overall pass/fail.

    Default: **replay** the committed results (fast, no credentials, no cloud).
    ``--run`` rebuilds from ``verification.json["sim_params"]`` — locally for the
    ``modesolver`` builder (stage 0), on the tidy3d cloud otherwise (stages 1-3;
    needs ``TIDY3D_API_KEY``; costs FlexCredits). ``--out`` redirects the results."""
    here = Path(stage_dir).resolve()
    stage_name = here.name
    ap = argparse.ArgumentParser(description=f"Run / validate {stage_name}")
    ap.add_argument("--run", action="store_true",
                    help="re-execute (local mode-solve or cloud FDTD) instead of replaying")
    ap.add_argument("--out", default=None, help="results path (default: results/<stage>.json)")
    ap.add_argument("--no-figures", action="store_true", help="skip figure (re)generation")
    args = ap.parse_args(argv)

    vrf = load_json(here / "verification.json")
    val = load_json(here / "validation.json")
    if not val:
        print(f"!! no validation.json in {here}")
        return False
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    results_path = Path(args.out) if args.out else (RESULTS_DIR / f"{stage_name}.json")

    print(f"\n### {vrf.get('stage', stage_name)} — {vrf.get('title', '')}")
    print(f"    {vrf.get('reference', '')}")

    if args.run:
        load_dotenv()
        sys.path.insert(0, str(CODES_DIR))
        sp = vrf.get("sim_params", {})
        builder = sp.get("builder")
        # Each builder returns the COMPLETE stage results dict, so a re-run
        # replaces the cache outright — merging into the old file would let
        # stale keys (profile arrays, spectra) survive and disagree with the
        # freshly recomputed KPIs.
        if builder == "modesolver":
            mod = __import__(sp.get("module", "gc_specs"))
            print(f"    [--run] recomputing locally via {mod.__name__}.compute() …")
            results = mod.compute()
            results_path.write_text(json.dumps(results, indent=2))
            print(f"    wrote {results_path}")
        elif not builder:
            print("    [--run] no sim_params builder; replaying cache.")
            results = load_json(results_path)
        else:
            import gc_fdtd  # lazy: replay never needs tidy3d / credentials
            print(f"    [--run] rebuilding ({builder}) and submitting to cloud…")
            results = gc_fdtd.run_from_verification(
                vrf, data_path=RESULTS_DIR / "data" / f"{stage_name}.hdf5",
                task_name=f"taillaert_{stage_name}")
            results_path.write_text(json.dumps(results, indent=2))
            print(f"    wrote {results_path}")
    else:
        results = load_json(results_path)
        if not results:
            print(f"!! no cached results at {results_path}; run with --run to generate.")
            return False

    rows = evaluate_validation(results, val)
    ok = print_scorecard(rows, title=f"Validation — {vrf.get('stage', stage_name)}")
    if not args.no_figures:
        _make_figures(stage_name, results)
    return ok
