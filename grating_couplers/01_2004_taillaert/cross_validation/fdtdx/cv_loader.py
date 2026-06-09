"""Importlib shim for the Taillaert-2004 twin.

This folder lives inside the twin (`…/01_2004_taillaert/cross_validation/`),
with `codes/` and `results/` as siblings. The twin's package folder name starts
with a digit, so `gc_specs.py` is not importable with a plain `import`; this
loader finds the twin root by walking up until it sees `codes/gc_specs.py` and
`results/`, then exposes the per-stage results JSON and (lazily) `gc_specs`.

`gc_specs` is loaded lazily via module ``__getattr__`` — it imports numpy, so
the replay-only ``cross_validate.py`` (which uses only ``twin_results``) stays
standard-library-only, while ``cv_fdtdx.py`` accesses ``cv_loader.gc_specs`` and
triggers the load.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType

HERE = Path(__file__).resolve().parent


def _find_twin_root(start: Path) -> Path:
    """Walk up from `start` to the twin root (has codes/gc_specs.py + results/).
    Robust to where cross_validation/ sits relative to the twin."""
    for d in (start, *start.parents):
        if (d / "codes" / "gc_specs.py").is_file() and (d / "results").is_dir():
            return d
    raise FileNotFoundError(
        f"twin root (codes/gc_specs.py + results/) not found above {start}")


TWIN_ROOT = _find_twin_root(HERE)
RESULTS_DIR = TWIN_ROOT / "results"

_gc_specs: ModuleType | None = None


def _load_module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {name} from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def __getattr__(name: str):
    """Lazily load gc_specs on first access (PEP 562)."""
    if name == "gc_specs":
        global _gc_specs
        if _gc_specs is None:
            _gc_specs = _load_module("gc_specs", TWIN_ROOT / "codes" / "gc_specs.py")
        return _gc_specs
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def twin_results(stage: str) -> dict:
    """Read the twin's cached results for a stage (e.g. 'stage_2_plain_soi')."""
    return json.loads((RESULTS_DIR / f"{stage}.json").read_text())
