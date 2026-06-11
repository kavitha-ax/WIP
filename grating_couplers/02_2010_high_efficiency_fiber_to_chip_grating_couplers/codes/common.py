"""Shared helpers for the per-stage runners and the top-level validator.

Pure standard-library + a tiny bit of math; imports no simulation backend, so it
is safe to use from the replay path, ``validate.py``, and the notebook.

Validation model
----------------
A stage's ``validation.json`` lists *checks*. Each check pulls one number out of
that stage's ``results.json`` (via ``result_key``), optionally transforms it
(e.g. a stored power fraction -> percent), and compares it to the paper-reported
value within a stated tolerance. This is the **code-to-reality** comparison
(``Are we solving the right equations?``). The companion ``verification.json``
holds the **source-to-code** inputs (parameters/geometry from the paper) and is
consumed by the runner to (re)build the simulation.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

# Twin root = parent of this codes/ folder (where .env / stage_* / figures live).
CODES_DIR = Path(__file__).resolve().parent
PKG_ROOT = CODES_DIR.parent


def load_dotenv(root: str | Path = PKG_ROOT) -> None:
    """Load ``.env`` then ``.env.secrets`` (KEY=VALUE lines) from the package
    root into ``os.environ`` (without overwriting already-set vars). Zero
    dependencies, so the folder is self-contained without python-dotenv. This is
    how the tidy3d API key reaches a ``--run`` without relying on a conda env."""
    for fname in (".env", ".env.secrets"):
        p = Path(root) / fname
        if not p.exists():
            continue
        for line in p.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            key, val = key.strip(), val.strip().strip('"').strip("'")
            os.environ.setdefault(key, val)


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
    """Compare one validation check against the stored results.

    Returns a row dict with twin/paper/delta/tol/pass for tabular display.
    """
    twin = _apply_transform(_get(results, chk["result_key"]), chk.get("transform"))
    paper = chk.get("paper_value")
    tol = chk.get("tolerance")
    ttype = chk.get("tolerance_type", "abs")

    delta = (twin - paper) if (twin is not None and paper is not None) else None

    if tol is None:
        # Explicitly informational (non-gating) check — never gates pass/fail.
        passed = None
    elif twin is None or paper is None:
        # Gating check (tolerance set) but the KPI is missing from results.json
        # (or no paper_value to compare): this is a FAILURE, not informational —
        # a missing result must never let CI report success.
        passed = False
    elif ttype == "rel":
        passed = abs(delta) <= tol * abs(paper)
    elif ttype == "abs_or_rel":
        passed = (abs(delta) <= tol) or (abs(delta) <= 0.05 * abs(paper))
    else:  # "abs"
        passed = abs(delta) <= tol

    return {
        "check": chk["name"],
        "twin": twin,
        "paper": paper,
        "delta": delta,
        "tol": tol,
        "ttype": ttype,
        "unit": chk.get("unit", ""),
        "pass": passed,
        "source": chk.get("source", ""),
        "note": chk.get("note", ""),
    }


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


# ============================================================================
# Generic per-stage driver (used by every stage_*/run_stage.py)
# ============================================================================
def run_stage_main(stage_dir: str | Path, argv: list[str] | None = None) -> bool:
    """Load ``verification.json`` + ``validation.json`` from ``stage_dir``,
    produce/replay ``results.json``, validate against the paper, and print the
    scorecard. Returns the overall pass/fail (also reflected in the exit code).

    Default: **replay** the committed ``results.json``. ``--run`` rebuilds the
    simulation from ``verification.json["sim_params"]`` and re-runs it on the
    tidy3d cloud (needs ``TIDY3D_API_KEY``; costs FlexCredits), overwriting the
    cache. ``--out`` redirects the written results file (e.g. to a scratch path).
    """
    here = Path(stage_dir).resolve()
    ap = argparse.ArgumentParser(description=f"Run / validate {here.name}")
    ap.add_argument("--run", action="store_true",
                    help="re-execute the cloud FDTD instead of replaying the cache")
    ap.add_argument("--out", default=None, help="results path (default: results.json here)")
    args = ap.parse_args(argv)

    vrf = load_json(here / "verification.json")
    val = load_json(here / "validation.json")
    if not val:
        print(f"!! no validation.json in {here}")
        return False
    results_path = Path(args.out) if args.out else (here / "results.json")

    print(f"\n### {vrf.get('stage', here.name)} — {vrf.get('title', '')}")
    print(f"    {vrf.get('reference', '')}")

    if args.run:
        load_dotenv()  # make TIDY3D_API_KEY available from .env.secrets
        sys.path.insert(0, str(CODES_DIR))  # gc_fdtd / gc_specs live in codes/
        sp = vrf.get("sim_params", {})
        if sp.get("builder") == "modesolver":
            # Local mode-solve / analysis stage (no cloud). Import the named
            # module from this stage dir and call its compute().
            sys.path.insert(0, str(here))
            mod = __import__(sp.get("module", "nswg_methods"))
            print(f"    [--run] recomputing locally via {mod.__name__}.compute() …")
            results = {**load_json(results_path), **mod.compute()}
            results_path.write_text(json.dumps(results, indent=2))
            print(f"    wrote {results_path}")
        elif not sp:
            print("    [--run] no sim_params; replaying cache.")
            results = load_json(results_path)
        else:
            # Backend imported lazily: replay never needs tidy3d / credentials.
            import gc_fdtd  # noqa: E402
            print(f"    [--run] rebuilding ({sp.get('builder')}) and submitting to cloud…")
            data_path = here / "results" / "data" / "_fdtd_data.hdf5"
            data_path.parent.mkdir(parents=True, exist_ok=True)
            fresh = gc_fdtd.run_from_verification(
                vrf, data_path=data_path,
                task_name=f"dt_{here.name}")
            # Merge into any existing results so hand-curated context blocks
            # (e.g. stage-4's mirror-model comparison) survive a re-run.
            results = load_json(results_path)
            results.update(fresh)
            results_path.write_text(json.dumps(results, indent=2))
            print(f"    wrote {results_path}")
    else:
        results = load_json(results_path)
        if not results:
            print(f"!! no cached results at {results_path}; run with --run to generate.")
            return False

    rows = evaluate_validation(results, val)
    ok = print_scorecard(rows, title=f"Validation — {vrf.get('stage', here.name)}")
    return ok

