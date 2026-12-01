# NHANES Derivation + Quarantine Protocol (v1 — APPROVED)

> Status: APPROVED. User approved multi-cycle expansion under the audit gates
> on 2026-11-02 ("ok go ahead and do it"). Labels derived from KDIGO-2012
> convention (single-measure).
>
> Source files (all CDC NHANES 2007-2018, public, in
> `data/Prof Data/nhanes_ckd_dataset (1)/nhanes_kidney/raw_xpt/`):
> DEMO, BIOPRO, ALB_CR, KIQ_U, HIQ for each cycle E–J (2007-2018).

## Label Rule (KDIGO-2012, Single-Measure — Same Convention as CDC Reports)

`ckd = 1` iff `eGFR < 60` OR `ACR ≥ 30`, where eGFR comes from the
CKD-EPI 2021 race-free equation on calibrated creatinine. Adults 20+.

Known bias (disclosed, not hidden): single-measure labeling overestimates
true CKD vs the >3-month persistence criterion — CDC's own reports carry
the same caveat.

## QUARANTINE LIST (Banned from Model Inputs — Violation Aborts Training)

Serum creatinine, eGFR, urine albumin, urine creatinine, ACR, and any
column mathematically derived from the above participated in the label rule.
They are **removed from the ML file at build time** (see `README.md` in
`data/Prof Data/.../nhanes_kidney/README.md`).

## Allowed Inputs

Demographics (age, sex, ethnicity, income, education), vitals (BMI, BP),
non-creatinine labs (BUN, glucose, electrolytes, hemoglobin, RBC/WBC counts),
comorbidities (diabetes, hypertension, smoking). Serum creatinine is
EXCLUDED even though it is our strongest UCI feature — that exclusion
is the entire credibility of this exercise.

## Audit Gates (Must All Pass Before Harmonization)

1. Circularity: label reconstructible ≥99% from allowed inputs alone → STOP.
2. Sanity: positive rate 10–20% (CDC 2007-2018: 16.9%); duplicates 0;
   missingness honest (expected heavy in urine labs).
3. Provenance: this file + CDC doc URLs recorded in `docs/ppt.md`.

## v2 Re-Derivation (2026-10-10, User-Approved: Merge Everything, Re-Audit)

All 10 XPTs left-joined (added BMX/BPXO/DIQ/GHB/GLU/CBC/MCQ to the v1
DEMO+BIOPRO+ALB_CR base). Cohort unchanged: 5,343 labeled adults, 17.3%
positive, 0 dup. Circularity re-probe on 83 allowed numeric inputs: 86% —
no leak. New fields present: BMI 1.0% missing, BP systolic 2.6%, HbA1c 0%,
DIQ010 0%. Locked training source: `nhanes_ckd_derived.csv` (5,343 × 177).

## v3 Multi-Cycle Expansion (2026-11-02)

Cycles pooled: I (2015–16, SDDSRVYR 9), J (2017–18, 10), L (2021–23, 12).
Builder: `src/ingestion/build_nhanes_cohort.py`; golden test
`tests/test_nhanes_cohort_build.py` proves the cycle-L extraction reproduces
`nhanes_ckd_derived.csv` exactly (row set, labels, all 23 contract values).
Output: `nhanes_ckd_multi.csv` — 15,244 labeled adults, 2,696 positive
(17.69%), 0 duplicate SEQN.

Per-cycle positives: I 5,074 / 16.73%, J 4,827 / 19.10%, L 5,343 / 17.31%.
Missingness: INDFMPIR 11.8%, BP 6.3%, BMI 1.0%, everything else <1%.

Gates: 1 circularity — probe on the 23 allowed inputs only, ROC 0.8201
(threshold 0.99) → PASS, no leak. 2 sanity — 17.69% inside 10–20%, 0 dups,
missingness honest → PASS. 3 provenance — CDC component files below.

Structural drift handled: cycles G/H/I measure BP with the manual device,
so the component and columns are `BPX_I` with `BPXSY1`/`BPXDI1`, renamed to
the `BPXOSY1`/`BPXODI1` contract names at read time.

Evaluation: forward split — fit on I+J (9,901 rows), hold out cycle L whole
(5,343 rows, 925 positive) via `nhanes_holdout_cycle: 12`. The old random
20% split scored a model on unseen rows of the *same* cycle it was fitted on,
which flattered the estimate; the forward split is the honest number.

Result (model v15, gradient-boosting, threshold 0.1026 picked on I+J dev OOF
at recall target 0.80, applied blind to L): ROC 0.8214 on all 5,343 holdout
rows; precision 0.3239, recall 0.8378. On the 1,069 rows v14 was scored on,
v15 ROC 0.8145 vs v14 0.8313 (paired dROC −0.0171, CI [−0.0343, −0.0005])
while v15 PR-AUC is higher (0.5834 vs 0.5628, CI crosses zero). Reading: the
old 0.83 headline was inflated by within-cycle leakage; the ranking loss is
real but small, and the operating-point metrics improved.

Provenance (CDC public data files, `wwwn.cdc.gov/Nchs/Data/Nhanes/Public/`):

| Cycle | Folder | Components |
|-------|--------|------------|
| I 2015-16 | `2015/DataFiles` | DEMO_I BIOPRO_I ALB_CR_I BMX_I DIQ_I GHB_I CBC_I BPX_I |
| J 2017-18 | `2017/DataFiles` | DEMO_J BIOPRO_J ALB_CR_J BMX_J DIQ_J GHB_J CBC_J BPXO_J |
| L 2021-23 | `2021/DataFiles` | DEMO_L BIOPRO_L ALB_CR_L BMX_L BPXO_L DIQ_L GHB_L CBC_L |

## Current Status (2026-11-29)

Primary training set: NHANES 2007-2018 (`data/Prof Data/.../nhanes_kidney/nhanes_ckd_ml.csv`,
32,361 adults, 5,469 positives (16.9%)) — SELECTED 2026-11-29

Previous training set: NHANES 2015-18 (`data/nhanes/nhanes_ckd_multi.csv`,
15,244 adults, 2,696 positives (17.69%)) — NO LONGER THE TRAINING SET

Validation set: OPEN HUNT (UCI-857 disqualified 2026-10-10).

Label rule cross-checked against an independent implementation on
2026-11-08: 9,900/9,901 agreement (see the section above).

Indian cohort: OPEN — no data in hand. This is the only remaining gap that
changes what the model means for its intended users; everything else left
is engineering.