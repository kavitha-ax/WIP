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
6. (Optionally) A markdown file with further explanations `README.md`
7. (Optionally) An additional substructure, e.g. `category/number_year_title/figure_1`
8. An update to this README

## Annotators and their github handle

- Frank Schaefer @frankschae
- ...

## Digital twins tracker

| Domain | Count |
|--------|-------|
| [Grating couplers (GC)](#grating-couplers) | 10 |
| [Mach-Zehnder modulators (MZM)](#mach-zehnder-modulators) | 10 |

## Grating couplers

Sub-folder: <https://drive.google.com/drive/folders/1bJWdnTcO7tdsfcDJH5kblDAApiSJGTnk>

| # | Title | Owner | Status | Link Notebook/Rubric | Time Cost | Comments |
|---|-------|-------|--------|----------------------|-----------|----------|
| 1 | [Design Principles of Apodized Grating Couplers](link) | @Frank Schaefer | Completed - Tin Duck | GitHubNotebook | | Tin Duck |
| 2 | [01_2004_Compact_efficient_broadband_grating_coupler_for_silicon-on-insulator_waveguides](link) | | | | | |
| 3 | [02_2010_High-efficiency_fiber-to-chip_grating_couplers_realized_using_an_advanced_CMOS-compatible_Silicon-On-Insulator_platform](link) | @Frank Schaefer | Complete notebook / Rubric needs to be done | GitHub Notebook | | |
| 4 | [03_2015_Subwavelength_index_engineered_surface_grating_coupler_with_sub-decibel_efficiency_for_220-nm_silicon-on-insulator_waveguides](link) | @Frank Schaefer | Complete | GitHubNotebook, [Rubric (Overleaf)](https://www.overleaf.com/1327891758jmgkmtpfkwqk#72f12e) | | |
| 5 | [04_2017_High-efficiency_grating-couplers-demonstration_of_a_new_design_strategy](link) | | | GitHubNotebook | | |
| 6 | [05_2020_Grating_Couplers_on_Silicon_Photonics_Design_Principles,_Emerging_Trends_and_Practical_Issues](link) | | | GitHubNotebook | | |
| 7 | [06_2022_High-efficiency_broadband_grating_couplers_for_silicon_hybrid_plasmonic_waveguide](link) | | | GitHubNotebook | | |
| 8 | [07_2024_High-Efficiency_Metamaterial-Engineered_Grating_Couplers_for_Silicon_Nitride_Photonics](link) | | | GitHubNotebook | | |
| 9 | [10_2024_Inverse_Designed_Grating_Coupler_With_Low_Loss_and_High_Bandwidth_on_LNOI_Platform.pdf](link) | | | GitHubNotebook | | |
| 10 | [11_2024_Low-loss_grating_coupler_with_a_gradient_index-matching_subwavelength_structure](link) | | | GitHubNotebook | | |

## Mach-Zehnder modulators

Sub-folder: <https://drive.google.com/drive/folders/1IZK7Q47J4yfgvl5ngHmRVG_gZ-a3VYZz>

| # | Title | Owner | Status | Link Notebook/Rubric | Time Cost | Comments |
|---|-------|-------|--------|----------------------|-----------|----------|
| 1 | [00_Analysis of Segmented Traveling-Wave Optical Modulators - Li et al. - 2004.pdf](link) | | | [Drive folder](https://drive.google.com/drive/folders/1IZK7Q47J4yfgvl5ngHmRVG_gZ-a3VYZz) | | |
| 2 | [00.1_High-speed Traveling-Wave Electroabsorption Modulators - Chiu.pdf](link) | | | GitHubNotebook | | |
| 3 | [01_High-Speed_Silicon_Modulator_With_Slow-Wave_Electrodes_and_Fully_Independent_Differential_Drive.pdf](link) | | | GitHubNotebook | | |
| 4 | [02_Design and characterization of a 30-GHz bandwidth low-power silicon TWMZI.pdf](link) | | | GitHubNotebook | | |
| 5 | [03_Design of transmission line driven slot waveguide - Witzens.pdf; Alam et al. - 2021 - Net 220 Gbps/λ IMDD Transmission in O-Band and C-Band With Silicon Photonic Traveling-Wave MZM.pdf](link) | | | GitHubNotebook | | |
| 6 | [Bruynsteen et al. - 110 GHz GeSi Electroabsorption Modulator on a 300mm SiPh Platform Enabling High-Density 400G/lane IM.pdf](link) | | | GitHubNotebook | | |
| 7 | [Ding et al. - 2012 - Ultra-low-power carrier-depletion Mach-Zehnder silicon optical modulator.pdf](link) | | | GitHubNotebook | | |
| 8 | [Han et al. - 2023 - Slow-light silicon modulator with 110-GHz bandwidth.pdf](link) | | | GitHubNotebook | | |
| 9 | | | | GitHubNotebook | | |
| 10 | | | | GitHubNotebook | | |
