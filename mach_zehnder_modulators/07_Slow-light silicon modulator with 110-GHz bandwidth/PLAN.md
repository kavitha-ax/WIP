# Reproduction plan — Han et al. 2023

**Paper:** *Slow-light silicon modulator with 110-GHz bandwidth*, Han et al., Sci. Adv. 9, eadi5339 (2023).

## Ground rules

- **No Maxwell solver** (FDTD, FEM, eigenmode). Allowed: algebra, loops, finite differences, quadrature.
- **Mode-derived quantities** (`n_eff(f,λ)`, `n_eff,etched`, `A_eff`, `α`, `n_g(λ)`, mode profiles) are **inputs, not outputs**. Sourcing priority:
  1. paper text/tables
  2. read off a paper figure
  3. cited/similar reference (record citation)
  4. declare *solver input* with nominal value + range, flagged for the later marimo sweep
- Anything not doable without a solver goes into the **follow-up register**.
- **Make-or-break input:** `n_g(λ)` in the slow-light passband. It dominates Vπ·L, RF/optical walk-off, and the optical bandwidth. Treat its range as the primary axis of the Step-10 marimo sweep, not a point estimate.

---

## Step 0 — Conventions (new)

Write `CONVENTIONS.md` before any inventory work. Pin down at minimum:

- Wavelength vs. frequency axes (which is the working independent variable).
- Phase sign convention; `Δn_eff` sign (paper uses positive for depletion).
- Bandwidth: EE vs. EO, electrical vs. optical −3 dB, S21 vs. |S21|², small-signal.
- Vπ definition: single-arm vs. push-pull, DC vs. RF, with/without bias.
- η definition (paper: `η = η₀(√(V+V_bi) − √V_bi)`).
- Loss units: dB/cm vs. dB/length; per-arm vs. total.

Re-open CONVENTIONS.md whenever Step 8 disposition (c) (paper-internal inconsistency) arises.

---

## Step 1 — Figure inventory (no extraction yet)

Classify each of `img-1` … `img-23` as: `schematic` | `mode-profile-image` | `1D-trace` | `multi-trace` | `field-snapshot` | `table-like-plot`. Capture in-plot annotations (legends, callouts, axes, units). Output: `inventory_figures.md`.

## Step 2 — Reuse existing extractions; digitize the rest

Existing CSVs already cover figures **2, 5, 6, 8, 11, 12, 13, 18, 22, 23**. Audit them (axes, units, units of legend traces) before reuse — do not treat as authoritative without a spot-check against the figure. Digitize the remaining `1D-trace` / `multi-trace` figures only. Treat the audited set as authoritative for Step 7.

## Step 4 — Inventory tables  *(moved before Step 3)*

You cannot meaningfully replot or compute without the parameter inventory in hand. Sub-tables:

- **4a Figures** — id, type (from Step 1), independent/dependent axes, source CSV (if any).
- **4b Equations** — paper equation number, LHS symbol, RHS, dimensional check, status (used / not-used by reproduce.py), reference for derivation.
- **4c Parameters & variables** — name, symbol, value, unit, **source** ∈ {`explicit`, `implicit-from-figure`, `implicit-from-text`, `from-reference`, `solver-input`}, range (if `solver-input` or `implicit-*`), citation/figure id, tolerance for verification.

The existing `han2023_parameter_inventory.py` is a starting draft for 4c; fold its outputs in but rewrite as a CSV/JSON table, not a print script.

## Step 3 — Side-by-side replots  *(split into 3a and 3b)*

- **3a (after Step 2):** original figure vs. **digitized** trace. Detects extraction errors.
- **3b (after Step 7):** original figure vs. **re-computed** trace. The actual reproduction comparison.

Keep 3a and 3b as separate notebook cells / output files so a 3a failure doesn't masquerade as a 3b failure.

## Step 5 — Outputs vs. inputs

Mark every row from 4c as `OUTPUT` (paper claim) or `INPUT` (assumed/required). Mode-derived quantities are always `INPUT` under the ground rules.

## Step 6 — Reproducibility decision gate  *(three-way, not binary)*

For each `OUTPUT`, assign one of:

1. **Reproducible** — closed-form from algebra + paper `INPUT`s.
2. **Reproducible-with-solver-input** — algebra is fine, but requires one or more `solver-input` parameters whose value/range comes from a paper figure or a follow-up solver run. Reported in the marimo sweep, not in the follow-up register.
3. **Not-reproducible** — fundamentally requires a Maxwell/mode solver (e.g., raw mode profile, κ₀ from first principles). Goes to the follow-up register.

Record a one-line reason for each entry. Outputs in (2) carry the list of solver-input parameters they depend on.

## Step 7 — `reproduce.py`

One script that loads the 4c parameter table (CSV/JSON, not hardcoded) and implements each Step-6 (1) and (2) output as a pure function. Solver-input parameters exposed as top-level constants with assigned ranges for the marimo sweep. No hidden globals.

## Step 8 — Verification: code vs. paper  *(extended dispositions and checks)*

For every output produced by `reproduce.py`, compare against the paper's value. Also run, as part of the same gate:

- **Dimensional check** on each equation used (free; catches half of (a)-bugs).
- **Limiting-case checks** where they exist (e.g., `n_g → n_eff` ⇒ standard MZM Vπ; zero loss ⇒ ideal transfer; long-line ⇒ lumped RC).

Disposition for each FAIL:

- **(a)** bug in `reproduce.py` → fix and re-run.
- **(b)** input value wrong/ambiguous → revise 4c entry, re-run.
- **(c)** paper-internal inconsistency → record in `verification_report.md`, do not silently massage. No fudge factors.
- **(d)** *(new)* paper's "model" is itself an empirical fit / measured curve (e.g., measured S21, fitted `n_g(λ)`). Decide once, at top of Step 8, whether such curves count as `INPUT` (treat as ground truth and reproduce downstream predictions from them) or `OUTPUT` (mark not-reproducible). Apply the choice consistently.

The existing `han2023_full_validation_report.md` covers equation-level verification — fold its results into Step 8 instead of re-doing them.

## Step 9 — Follow-up register

`followup_fdtd_modes.md` listing each Step-6 **(3)** not-reproducible output, with the input parameters and target outputs each would unlock, plus the solver-input parameter ranges from 4c. Step-6 **(2)** outputs do **not** go here — they live in the marimo sweep.

## Step 10 — Marimo notebook

Tabs:

- **Summary** — paper, scope, what was reproduced, what was not, headline numbers.
- **Verification** — `reproduce.py` outputs vs. paper, with the Step-8 pass/fail gate visible.
- **Consistency** — replace the originally-proposed "Validation" tab. Limiting-case checks, dimensional checks, internal cross-checks between figures (e.g., BW_O from Fig X vs. BW_O implied by Q from Fig Y). Reproduction is not validation in the experimental sense; do not pretend otherwise.
- **Per-figure tabs** — only for figures whose computed reproduction is non-trivial. Each shows original-vs-computed side-by-side (Step 3b).
- **Sweeps** — Step-6 (2) outputs, parameterized over their solver-input ranges. `n_g(λ)` first.
- **Follow-up** — render `followup_fdtd_modes.md`, with the list of not-reproducible items and what each would need.

## Deliverables

- `CONVENTIONS.md`
- `inventory_figures.md`  *(Step 1)*
- `parameters.csv` (or `.json`)  *(Step 4c)*
- `equations.md`  *(Step 4b)*
- `reproduce.py`  *(Step 7)*
- `verification_report.md`  *(Step 8 — extend the existing one, do not start from scratch)*
- `followup_fdtd_modes.md`  *(Step 9)*
- `notebook.py` (marimo)  *(Step 10 — supersedes the existing `marimo_han2023_equation_check.py`)*
