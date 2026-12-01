# Dataset Analysis — All Available Datasets

## Current Training Dataset

| File | Rows | Cols | Target | Source |
|---|---|---|---|---|
| `data/Prof Data/nhanes_ckd_dataset (1)/nhanes_kidney/nhanes_ckd_ml.csv` | 32,361 | 46 | `ckd` | CDC NHANES 2007-2018 (cycles E-J) |
| `data/nhanes/nhanes_ckd_multi.csv` | 15,244 | 28 | `ckd` | CDC NHANES 2015-2023 (cycles I, J, L) |
| `data/nhanes/nhanes_ckd_derived.csv` | 5,343 | 177 | `ckd` | CDC NHANES 2021-2023 (cycle L only) |

### Active Training Set

**`nhanes_ckd_ml.csv`** is the active training dataset for model v21.
- **Source:** CDC NHANES 2007-2018, public domain
- **License:** Free to use and publish (US government data, no credentialing)
- **Label rule:** KDIGO — CKD-EPI 2021 race-free eGFR < 60 OR urine ACR >= 30
- **Positive rate:** 16.9% (5,469 positives out of 32,361)
- **Features:** 37 leakage-free features (creatinine/eGFR/ACR removed at build time)
- **Temporal split:** train 2007-2014 (21,989 rows), test 2015-2018 (10,372 rows)
- **Missing values:** CK 35% (not measured 2007-2010), income ratio 9.5%, all others <1%

## Previously Audited Datasets

### UCI CKD (`data/raw/kidney_disease.csv`)
- **Size:** 400 rows, 250 CKD / 150 notCKD
- **Status:** Retired — too small for meaningful training, kept only as legacy v1 slot
- **Reason rejected:** 400-row curated set overfits; metrics (1.000) are not representative

### `ckd-dataset-v2.csv` (UCI-857)
- **Size:** 202 rows, 128 CKD / 72 notCKD
- **Status:** Rejected — pre-binned numerics; ten 0/1 indicators with P(CKD\|1)=1.0 (target-derived)

### `CKD_Risk_Progression_Dataset_2026.csv`
- **Size:** 200,000 rows, 82 columns
- **Status:** Rejected — synthetic, leaky target (mean eGFR 85.3 for CKD=0 vs 50.0 for CKD=1, minimum exactly at 60.0 — the clinical eGFR<60 threshold). Model would just learn to threshold one feature.

### `kidney_disease_dataset.csv`
- **Size:** 20,000 rows, 43 columns
- **Status:** Rejected — synthetic, zero missing values across 43 fields including rare labs (IL-6, PTH, Cystatin C) that real clinical data essentially never has fully populated

### `updated_ckd_dataset_with_stages.csv`
- **Size:** 4,000 rows
- **Status:** Rejected — contains `ckd_pred` (model-predicted labels — 3,875 CKD / 125 No CKD, ~97% positive) and `cluster` (output of unsupervised clustering). Training on `ckd_pred` means training on another model's predictions, not real diagnoses. Circular.

### `25.8K KDIGO file`
- **Size:** 25,800 rows
- **Status:** Rejected — target is deterministic in (GFR × Albuminuria): 7 combinations, 0 mixed. Label is a direct function of input features.

## One Open Decision: Abu Dhabi EHR File

`ChronicKidneyDisease_EHRs_from_AbuDhabi.csv` (491 patients) is genuinely new data:
- **Format:** Survival/time-to-event (`EventCKD35` + `TimeToEventMonths`), not snapshot classification
- **Event rate:** ~11.4% (progression to CKD stage 3–5 over up to ~9 years)
- **Issue:** Answers a different question than Corvus currently asks — progression vs. snapshot classification. Folding it in would mean adding Cox proportional hazards / time-to-event alongside the existing binary classification pipeline. Worth deciding explicitly: note it for later ("Phase 11" stretch) or continue with UCI-336/857 as-is.

## Independent Cross-Check (2026-11-08)

An externally supplied NHANES derivation (`nhanes_kidney/`, kept outside the repo) was scored against these dataset requirements blocks. NHANES 2007-2018, 6 cycles, 32,361 adults x 46 features, 16.9% positive, same label rule (CKD-EPI 2021 race-free eGFR < 60 OR ACR >= 30).

- **Implementation agreement.** 9,901 shared SEQN (dev cycles, SDDSRVYR 9 and 10 = 2015-16 and 2017-18); 9,900/9,901 labels agree (99.99%).
- **The one disagreement** is SEQN 98699: our label computed from unrounded ACR 29.996 (negative), their file rounds to 30.0 (positive). eGFR max abs diff 0.05, ACR max abs diff 0.01 — agreement to rounding, not a rule difference. Independent evidence that label derivation does what it claims.
- **New rows.** 21,989 rows from 2007-2014, prevalence 16.68% vs 17.37% in 2015-18 — stable. Covariate shift modest (age median 47→49, age 65+ 21.9%→23.4%, BUN median 12→14 mg/dL).
- **Feature gap.** Biochemistry only: no blood pressure, BMI, HbA1c or diabetes history, so it cannot fill the portable-37 contract.
- **Verdict: not a swap and not external validation.** Same source, same population, same label method as training set, so it fails Block 6; it is US data, so it says nothing about Indian patients. Accepted uses: (a) implementation check above, recorded for the report; (b) optional reproduction of its 2007-14 → 2015-18 benchmark; (c) optional harvest of 2007-2014, which would need 16 extra XPTs (`BPX_E–H`, `BMX_E–H`, `DIQ_E–H`, `GHB_E–H`) and would grow dev from 9,901 to roughly 19k rows.