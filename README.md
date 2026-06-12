# Digital Twins (augmented paper artifacts)

## Important information

- Eval annotation instructions: [DT eval. Annotation Instructions](https://docs.google.com/document/d/1rmSDzkSO_CWdMFCICMYWfo-SQz6eEunmUZj--13KEhI/edit?tab=t.0#heading=h.2zeo6po0wv9)
- Paper folder: <https://drive.google.com/drive/folders/1JNMwZkgoNeh7TlJojS9iQ8TyuBcS7yEp>

## Validation and verification

We adopt the standard distinction from computational science, see e.g. Patrick J Roache. Verification and Validation in Computational Science and Engineering (1998). Roughly speaking  verification is primarily about source fidelity/faithfulness, while validations are primarily about output correctness.

### Verification

``Are we solving the equations right?'' Checking that the generated code faithfully implements what the paper states: correct equations, correct parameters, correct algorithmic structure. This is a **source-to-code** check.

### Validation

``Are we solving the right equations?'' Checking that the code produces outputs consistent with the paper's reported results and with domain-specific physical/mathematical constraints. This is a **code-to-reality** check.

These are routinely conflated but address fundamentally different failure modes. A code can be ***verified*** (faithfully implements the paper's equations) yet fail ***validation*** (the paper's model is wrong, our numerics diverge, missing information to fully validate the results). Conversely, a code can pass validation (produces the right numbers) while failing verification (it arrives there via a different, possibly incorrect, route --- compensating errors or missing information).

Our tools must do both. In particular, we want to understand failure modes of LLMs producing digital twins, so that we can have the proper tools for validation and verification guardrailing with respect to these mistakes. Also we want to identify common parts, tools, etc. in building digital twins depending on the specific domain, also with the goal of better automating digital twin building and understanding what works and what doesn't. The workflow below is organized accordingly:

## General workflow to follow:

1. 1st pass read and annotate the paper, see also guidelines in [DT eval. Annotation Instructions](https://docs.google.com/document/d/1rmSDzkSO_CWdMFCICMYWfo-SQz6eEunmUZj--13KEhI/edit?tab=t.0#heading=h.2zeo6po0wv9)
2. Use document + plot parser to extract the text, equations and figures
3. Create rubrics to be used for verification that contains all relevant information about inputs (e.g. parameters, geometry, constants) from the paper
4. Create rubrics to be used for validation from the paper (e.g. figures, equations, claims) that should be checked.
5. Generate simulation code using your tools of choice. Lemma might be useful for document and equation parsing. Tidy3d might be the best tool for FDTD simulations. This code doesn't have to be a marimo notebook.
6. (Optional) Often there will be several independent stages in a paper, e.g. figure 1 is produced for device specifications A, figure 2 is produced for device specifications B, but builds on top of device A. In this case, it makes sense to produce sub-validation and -verification rubrics for the individual tasks.
7. Create a marimo notebook for the digital twin containing (at least) the following information:
   - **Summary/overview tab**
     - main equations/physics + motivation for the paper.
     - flow of information, use of equations, and their outcomes.
   - **Verification summary** (geometry, ...)
   - **Validation summary** (comparison of the relevant outputs (figures, claims, ...) between the paper and the digital twin)
8. Update the table(s) below, so we can keep track of the digital twins.
9. Rinse and repeat

### Code submission
A typical PR code submission should then include:

1. A new folder for the digital twin, named as `category/number_year_title`, for instance:

   `grating_couplers/03_2015_Subwavelength_index_engineered_surface_grating_coupler_with_sub-decibel_efficiency_for_220-nm_silicon-on-insulator_waveguides`

2. A json file that contains the rubrics for verification `verification.json`
3. A json file that contains the rubrics for validation `validation.json`
4. Code files that run the simulation & check the outputs based on these specifications
5. A Marimo notebook `digital_twin.py`
6. An `extras` folder that contains the results from paper parsing (md text, figures, ...)
7. (Optionally) A markdown file with further explanations `README.md`
8. (Optionally) An additional substructure, e.g. `category/number_year_title/figure_1`
9. An update to this README

## Annotators and their github handle

- Frank Schaefer @frankschae
- Maosheng Yang @maosheng
- ...

## Digital twins tracker

| Domain | Count |
|--------|-------|
| [Grating couplers (GC)](#grating-couplers) | 3 |
| [Mach-Zehnder modulators (MZM)](#mach-zehnder-modulators) | 0 |

## Grating couplers

Sub-folder: <https://drive.google.com/drive/folders/1bJWdnTcO7tdsfcDJH5kblDAApiSJGTnk>

| # | Title | Owner | Status | Link Notebook/Rubric | Time Cost | Comments |
|---|-------|-------|--------|----------------------|-----------|----------|
| 1 | Compact efficient broadband grating coupler for SOI waveguides (Taillaert 2004) | @maosheng | ✅ Complete — 14/14 gating checks | [folder](grating_couplers/01_2004_taillaert/) · [notebook](grating_couplers/01_2004_taillaert/digital_twin.py) | Replay: instant (`validate.py`); full re-validation `validate.py --run` needs FlexCredits | Decoupled-2D method; stages 0–3 (uniform → apodization → plain SOI → 2-pair DBR); earlier D_up gap traced to an index-matching-layer/PML defect and fixed
| 2 | High-efficiency fiber-to-chip grating couplers realized using an advanced CMOS-compatible SOI platform (Vermeulen 2010) | @frankschae | ✅ Complete — 3/3 gating checks | [folder](grating_couplers/02_2010_high_efficiency_fiber_to_chip_grating_couplers/) · [notebook](grating_couplers/02_2010_high_efficiency_fiber_to_chip_grating_couplers/digital_twin.py) | Replay: instant; re-run requires FlexCredits (2-D cloud FDTD) | Uniform a-Si-overlay GC; single design + Fig. 4 (Λ×DC) sweep; etch-depth calibration explains the +67 nm λc offset |
| 3 | Subwavelength index engineered surface grating coupler with sub-decibel efficiency for 220-nm SOI waveguides (Benedikovic 2015) | @frankschae | ✅ Complete — 20/20 gating checks + independent fdtdx cross-validation | [folder](grating_couplers/03_2015_subwavelength_swg_grating_coupler/) · [notebook](grating_couplers/03_2015_subwavelength_swg_grating_coupler/digital_twin.py) | Replay: instant (`validate.py`); per-stage `run_stage.py --run` needs FlexCredits | Decoupled-2D method (SWG homogenized to n_SWG); stages 0–4 (n_SWG → uniform 10° → uniform 27° → apodized → backside Al mirror, −0.91 dB vs paper −0.67 dB); per-stage Δη ≤ 0.24 dB; fdtdx within ±0.35 dB of tidy3d on every stage |


## Mach-Zehnder modulators

Sub-folder: <https://drive.google.com/drive/folders/1IZK7Q47J4yfgvl5ngHmRVG_gZ-a3VYZz>

| # | Title | Owner | Status | Link Notebook/Rubric | Time Cost | Comments |
|---|-------|-------|--------|----------------------|-----------|----------|
