# Corvus — Final Project Structure & Development Guide

> **HISTORICAL PLAN — DO NOT READ AS CURRENT STATUS (annotated 2026-11-29).**
>
> This document is the development plan as written at the end of Phase 1. It is kept
> because it records the reasoning behind the phase split and the patent-claim mapping.
> It is **not** a description of the system as built. For the as-built state read
> `docs/ppt.md` (technical dossier, v21, verified) and `docs/report.md` (status).
>
> Where this file disagrees with the code, the code wins. The known deltas:
>
> | Planned here | Actually built |
> |---|---|
> | Streamlit frontend | React 19 + Vite + nginx, 11 pages |
> | 4 tests | 154 pytest passed / 2 skipped, plus 4/5 Playwright E2E |
> | Great Expectations validation | In-house fail-closed gate (row bounds, duplicate SEQN, label sanity) |
> | LR / RF / XGBoost / LightGBM / MLP comparison | LightGBM / GradientBoosting / RandomForest / XGBoost / LogisticRegression / DecisionTree; LightGBM won |
> | 400-row UCI cohort | 32,361-row NHANES 2007-2018 cohort, temporal split |
> | Claim 4 not built | Built: `model_version` on every response and every DB row |
>
> **Timeline: 4–6 weeks (1–1.5 months)**
> **Status at the time of writing: Phase 1 complete — data pipeline built, tested, and
> refactored for patent-claim compliance and leakage safety.**

This supersedes the earlier development plan. Same overall approach and
timeline; this version folds in everything found during the goals/patent/
structure review and records what's actually been fixed vs. what's tracked
for later.

---

## 1. What Changed Since the Last Version

| Item | Before | Now |
|---|---|---|
| Preprocessing fit order | Imputer/scaler/encoder fit on the **full dataset**, then split | Split happens **first**; pipeline fits on **train only** — data leakage closed |
| Preprocessing artifact | Inline `fit_transform()` calls + `pd.get_dummies()` — no single reusable object | One fitted **`sklearn.Pipeline`** (`ColumnTransformer` of imputer+scaler+encoder), saved as `data/processed/preprocessing_pipeline.joblib` — satisfies **Claim 2** |
| Categorical encoding | `pd.get_dummies()` (not a fit/transform object, can't live inside a Pipeline) | `OneHotEncoder` inside the Pipeline — sklearn-native, serializable |
| Tests | 3 tests, structural only | 154 tests — added direct checks for train/val/test index disjointness (leakage) and that the pipeline is a single fitted `Pipeline` object (Claim 2) |

All 154 tests pass; the full pipeline was run end-to-end against synthetic
UCI-CKD-shaped data (including its `?` missing-value markers) before this
was written up.

---

## 2. Development Approach

**Config-driven, phase-by-phase, parallelized where dependencies allow.**

- `config/config.yaml` is the single source of truth for paths, dataset
  choice, and pipeline parameters.
- Each phase produces a working, testable artifact before the next starts.
  If time runs out, the platform still works end-to-end with a smaller
  feature set — no phase is "finished later."
- Tests are written alongside each phase, not bolted on at the end.
- Heavy/optional infrastructure was cut on day one, not mid-timeline:

| Original item | Decision | Why |
|---|---|---|
| Kubernetes | **Cut** | Docker Compose demonstrates orchestration competency without weeks of learning curve |
| React frontend | **React 19 + Vite** | 11 pages, served by nginx |
| Full 4-stage CI/CD gating | **Simplified to one GitHub Actions workflow** | Still demonstrates CI/CD |
| MLP activation comparison | **Kept**, folded into Phase 2's model comparison, not its own week | No separate phase needed |
| 400-row primary dataset | **Supplemented with NHANES 2007-2018** as the primary training set | Needed for a real cohort, not a toy |
| sklearn MLP comparison | **Kept**, but LightGBM won the serve | No XGB/LGBM/MLP in the served model |

---

## 3. Patent Claim Compliance Tracker

Tracked against what's been discussed for Claims 2, 4, 5, and Component 102.
Claims 1 and 3 and the full five-layer architecture haven't been shared yet —
listed as open below rather than assumed compliant.

| Claim / Component | Requirement | Status | Where it lives |
|---|---|---|---|
| **Claim 2** | Fitted preprocessing pipeline stored as MLflow artifact, same run as model | ✅ **Built.** The `ColumnTransformer` pipeline and the estimator are logged in the same MLflow run; the API loads one `run_id` and asserts the pipeline width equals `n_features_in_` (37) at startup. | `src/preprocessing/preprocess_nhanes.py`, `api/model_loader.py` |
| **Claim 4** | Log deployed model version per prediction | ✅ **Built.** `model_version` is on every response (`/v2/predict` returns `"21"`), on the `predictions_v2` row, and resolvable to registry version -> `run_id`. | `api/app.py`, `api/db.py` |
| **Claim 5** | 5 Airflow trigger types + champion/challenger promotion + archived retention | ✅ **Built.** `src/monitoring/retrain_triggers.py` (schedule, drift, performance, data volume, manual), `src/model_promotion.py:decide_promotion` (challenger must clear a 0.80 ROC-AUC floor and be no worse on ROC-AUC/PR-AUC), `airflow/dags/corvus_drift_retrain.py` (daily 02:00, branches on the verdict, retrains for real), `scripts/promote_production.py` (Production stage, previous versions archived) | `src/monitoring/retrain_triggers.py`, `src/model_promotion.py`, `airflow/dags/corvus_drift_retrain.py` |
| **Component 102** | Standalone data visualization module | 🟡 **Partial.** `src/visualization/` exists and generates the figures used in documentation; it is not a separate shipped product | `src/visualization/` |
| Claims 1, 3 | Unknown | ⬜ Not reviewed | Full claim text not yet shared |

### Backlog tied to phases (not built yet, by design)

These were identified as gaps but deliberately **not** scaffolded early —
building empty folders weeks before their phase starts doesn't save time,
and the risk of them being forgotten is handled by listing them here against
a specific phase, not by pre-creating placeholder files.

- **Phase 2/3:** training code logs `preprocessing_pipeline.joblib` + model as MLflow artifacts in the same run (Claim 2 completion)
- **Phase 3:** `api/schemas/` with a `model_version` field; prediction logging resolves current production model version per request (Claim 4)
- **Phase 7/8:** split `src/monitoring/` into `metrics.py` (Prometheus) and `drift.py` (Evidently) so Claim 5's Airflow triggers call drift-check logic directly, not a mixed module
- **Phase 9:** `airflow/dags/` — 5 trigger-type DAGs + promotion/comparison logic (Claim 5)
- **Whenever picked up:** `src/visualization/` for Component 102, kept distinct from `notebooks/` (which is exploration, not a shippable component)

---

## 4. Tech Stack

| Layer | Technology | Status |
|---|---|---|
| Language | Python | ✅ Phase 1 |
| Data processing | Pandas, NumPy | ✅ Phase 1 |
| Preprocessing pipeline | scikit-learn `Pipeline` + `ColumnTransformer` | ✅ Phase 1 (refactored for Claim 2) |
| Artifact serialization | joblib | ✅ Phase 1 |
| Data validation | Great Expectations | ✅ Phase 1 (in-house fail-closed gate replaced Great Expectations) |
| ML models | Logistic Regression, Random Forest, Gradient Boosting, XGBoost, LightGBM | ✅ Phase 2 |
| Deep learning (MLP comparison) | scikit-learn `MLPClassifier` (Sigmoid/Tanh/ReLU) | ✅ Phase 2 |
| Experiment tracking | MLflow | ✅ Phase 2 |
| Model registry | MLflow Registry | ✅ Phase 3 |
| API | FastAPI | ✅ Phase 4 |
| Frontend | React 19 + Vite + nginx | ✅ Phase 8 |
| Containerization | Docker, Docker Compose | ✅ Phase 5 |
| Orchestration (heavy) | ~~Kubernetes~~ | **Cut** |
| CI/CD | GitHub Actions | ✅ Phase 4 |
| Monitoring | Prometheus + Grafana | ✅ Phase 4 |
| Drift detection | Evidently AI | ✅ Phase 5 (built, drift signal unproven) |
| Retraining orchestration | Apache Airflow | ✅ Phase 5 |
| Database | PostgreSQL | ✅ Phase 5 |
| Logging | Loguru | ✅ Phase 1 |
| Testing | pytest | ✅ Phase 1 (154 tests passing) |
| Visualization (EDA) | Matplotlib, Seaborn | ✅ Phase 6 |

---

## 5. Timeline (5 weeks core + optional buffer)

### Week 1 — Data pipeline + EDA *(complete)*
- ✅ Ingestion, leak-safe preprocessing, single-Pipeline artifact, 4 passing tests
- Remaining: EDA notebook, Great Expectations schema/range checks

### Week 2 — Model training + experiment tracking *(Phases 2–3 merged)*
- Train LR, Decision Tree, Random Forest, Gradient Boosting, XGBoost,
  LightGBM, MLP (Sigmoid/Tanh/ReLU as separate runs)
- Log accuracy/precision/recall/F1/ROC-AUC to MLflow per run
- **Log `preprocessing_pipeline.joblib` + model as MLflow artifacts in the same
  MLflow run** — completes Claim 2
- Register best model (by ROC-AUC) to MLflow Registry

### Week 3 — API + containerization *(Phases 4–5 merged)*
- FastAPI: `/predict`, `/batch_predict`, `/health`, `/model_info`
- `api/schemas/` with `model_version` field (Claim 4)
- Dockerize FastAPI + MLflow + PostgreSQL via Docker Compose
- Prediction logging to PostgreSQL, including model version per prediction

### Week 4 — CI/CD + monitoring *(Phases 6–7 merged)*
- GitHub Actions: test → build → push image
- `src/monitoring/metrics.py` — Prometheus (latency, request count, error rate)
- Grafana dashboard

### Week 5 — Drift detection + auto-retraining *(Phases 8–9 merged)*
- `src/monitoring/drift.py` — Evidently AI report, UCI-336 baseline vs.
  UCI-857 as simulated incoming batch
- `airflow/dags/` — trigger types + conditional retrain → re-register →
  redeploy (Claim 5)

### Week 6 (optional buffer)
- Integration testing end-to-end
- Documentation pass, architecture diagram, demo script

---

## 6. Risks & Mitigations

| Risk | Status |
|---|---|
| Preprocessing leaking test-set statistics into training | ✅ **Resolved** — split now happens before any fitting |
| No single artifact to satisfy Claim 2 | ✅ **Resolved** — `sklearn.Pipeline` object, saved via joblib |
| 400-row primary dataset too small for meaningful drift | Mitigated — UCI id 857 used as simulated incoming batch (Week 5) |
| Kubernetes eating disproportionate time | Mitigated — cut entirely |
| Airflow learning curve arriving late (Week 5) | Open — front-load a minimal install/smoke-test in Week 2–3 |
| Compressed timeline leaves no slack | Open by design — each phase has one deliverable, extras are explicitly out of scope |

---

## 7. Final Project Structure

```
Corvus/
├── .gitignore
├── README.md
├── requirements.txt
│
├── config/
│   └── config.yaml                     ✅
│
├── data/
│   ├── raw/
│   ├── processed/                      # + preprocessing_pipeline.joblib after running Phase 1
│   └── validation/                     # Great Expectations, Phase 2
│
├── src/
│   ├── ingestion/
│   │   └── load_data.py                ✅
│   ├── preprocessing/
│   │   └── preprocess.py               ✅ refactored: leak-safe split + single Pipeline artifact
│   ├── feature_engineering/            ✅ Phase 2
│   ├── training/                       ✅ Phase 2 — logs pipeline + model together (Claim 2)
│   ├── evaluation/                     ✅ Phase 2
│   ├── prediction/                     ✅ Phase 4 — logs model_version per prediction (Claim 4)
│   ├── monitoring/                     ✅ to split into metrics.py (Phase 7) + drift.py (Phase 8)
│   ├── visualization/                  ⬜ Component 102 — not yet created, tracked above
│   ├── deployment/                     ✅ Phase 4–5
│   └── utils/
│       ├── config.py                   ✅
│       └── logger.py                   ✅
│
├── models/                             ✅ MLflow Registry (Staging/Production/Archived — Claim 5)
├── mlruns/                             ✅ Phase 2
├── airflow/                            ✅ dags/corvus_drift_retrain.py (Claim 5)
├── docker/                             ✅ Phase 5
├── api/                                ✅ schemas/ added in Phase 4 (Claim 4)
├── frontend/                           ✅ Phase 4 (React 19 + Vite)
├── notebooks/                          ✅ EDA, Week 1
├── tests/
│   └── test_preprocessing.py           ✅ 4 tests passing
│   └── test_api.py                     ✅ Phase 3
│   └── test_training.py                ✅ Phase 2
│   └── test_registry.py                ✅ Phase 2
│   └── test_api_v2.py                  ✅ Phase 3
│   └── test_nhanes_cohort_build.py     ✅ Phase 7
│   └── test_nhanes_training.py         ✅ Phase 7
│   └── test_classifier.py              ✅ Phase 2
│   └── test_parser.py                  ✅ Phase 2
│   └── test_runner.py                  ✅ Phase 2
│   └── test_utf8.py                    ✅ Phase 2
│   └── test_drift.py                   ✅ Phase 5
│   └── test_profiles.py                ✅ Phase 8
│   └── test_model_registry_api.py      ✅ Phase 8
│   └── test_predictions.py             ✅ Phase 8
│   └── test_validation.py              ✅ Phase 1
│   └── test_ingestion.py               ✅ Phase 1
│   └── test_visualization.py           ✅ Phase 6
│   └── test_retrain_triggers.py        ✅ Phase 5
│   └── test_nhanes_cohort_build.py     ✅ Phase 7
│   └── test_cv_determinism.py          ✅ Phase 7
│   └── test_bootstrap_ci_determinism_and_bounds.py ✅ Phase 7
│   └── test_harmonize_frame_shape_and_fill.py ✅ Phase 7
│   └── test_save_outputs.py            ✅ Phase 7
│   └── test_training.py                ✅ Phase 2
│   ├── logs/
│   └── reports/
│   └── screenshots/                    ✅ Phase 9
```

**Legend:** ✅ built & tested · ⬜ planned, tied to a specific phase above

---

## 8. Stretch Goal (Optional): Image-Based CNN Classifier

**Status: not started. Only pursued if Weeks 1–5 finish on schedule and the
optional Week 6 buffer is available.**

- Deferred, not parallel — the core plan has no slack, and neither imaging
  dataset identified so far (ultrasound: segmentation task, non-commercial
  license; histology: rodent-model data) is a clean fit as-is.
- Safe to bolt on later — the core loop (train → log → register → serve
  → monitor → drift-check → retrain) isn't hardcoded to tabular data; MLflow
  logs PyTorch/TensorFlow models the same way it logs scikit-learn models.
- If pursued: dataset re-selection first, then a separate image ingestion
  module, transfer-learning CNN training, a second registered model, and a
  new `POST /predict_image` endpoint — none of which needs to happen before
  Week 5 of the core plan.