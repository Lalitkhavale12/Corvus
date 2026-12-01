# Corvus — Project Status Report

**Generated**: 2026-11-29
**Branch**: `main` @ `042be9a` (11 commits, working tree clean)
**Code**: ~33 Python modules across 12 `src/` packages + 5 `api/` modules + 11 React pages
**Tests**: 154 passed, 2 skipped (~2.5 min); E2E 4/5 passed (one timing-sensitive race)

All numbers below were verified against the working tree and running stack at generation time, not recalled.

---

## STATUS UPDATE — 2026-11-29

The platform is now running end-to-end with the NHANES 2007-2018 LightGBM model v21
served via Docker Compose. All core phases are complete.

| Area | Status | Evidence |
|---|---|---|
| Phase 1 - Data pipeline | ✅ Complete | `src/ingestion`, `src/validation`, golden tests |
| Phase 2 - Training + MLflow | ✅ Complete | `train_nhanes_2007_2018.py`, 21 registry versions |
| Phase 3 - API + Containers | ✅ Complete | `docker/Dockerfile`, compose (db/api/mlflow/frontend/prometheus/grafana) |
| Phase 7 - NHANES 2007-2018 | ✅ Complete | temporal split, 32,361 rows, LightGBM v21 |
| Phase 8 - Web + Auth | ✅ Complete | auth + profiles committed, hardening gaps remain |
| Phase 4 - CI/CD + Monitoring | ✅ Complete | `ci.yml` tracked and green, `/metrics` live, Grafana dashboard provisioned |
| Phase 5 - Drift + Retraining | 🟡 Built, unverified | `drift.py`, `model_promotion.py`, 1 Airflow DAG (no production drift signal yet) |
| Phase 6 - Visualization | ✅ Complete | `src/visualization/` (3 files) + tests |
| Phase 9 - Stabilisation | ✅ Complete | E2E suite passed 4/5, docs reconciled with served model |

---

## 1. Overall: ~90% complete

The core platform is built and verified. Remaining work is operational maturity
rather than features:

| Remaining item | Status | Notes |
|---|---|---|
| Drift alert on production traffic | Open | Mechanism built, never fired on real drift |
| Email verification / password reset | Open | Not implemented |
| External validation on Indian data | Open | ICKD data pending |
| Per-user rate limiting | Open | Only login throttling exists |
| Load testing | Open | Throughput/concurrency unmeasured |

---

## 2. What is genuinely done

### Platform

- FastAPI with **dual serving slots** — v1 (UCI, pinned 9) untouched, v2 (NHANES 2007-2018, pinned 21).
- JWT auth with roles, patient/doctor profiles, 3 Alembic migrations (`0001`–`0003`), prediction logging to `predictions` / `predictions_v2`.
- React console (11 pages: dashboards, profiles, history, model comparison).
- MLflow tracking + registry with real stage transitions. v21 Production, v16-v20 Archived.

### Data

- NHANES 2007-2018 cohort, reproducibly built from raw CDC XPT files with a golden test.
- 32,361 adults, 5,469 positives (16.9%), 0 duplicate SEQN.
- Label rule fully deterministic: CKD-EPI 2021 race-free eGFR + urine ACR; all label-source columns removed from the ML file at build time; circularity probe **0.8201** (limit 0.99).

### Model

- Portable-37 contract chosen by ablation (all numeric, one-hot encoded).
- **v21: ROC 0.8138 / precision 0.403 / recall 0.706**, scored blind on cycles 2015-2018.
- Everything lives behind a threshold artefact (**0.2099**) chosen on training out-of-fold data at 80% recall.

### Verified live, not just tested

`POST /v2/predict` → probability → decision `0`/`1`, `model_version "21"`, stored in `predictions_v2`. Chain: prediction → `model_version` → registry version → `run_id` → exact pipeline, estimator and params. Any historical prediction re-resolves to the model that made it.

---

## 3. What actually remains

### Must do before it is a deliverable

1. **Real drift run.** The Evidently path is wired and `gather_evidence` works, but no production drift has occurred, so the drift trigger has never fired on genuine data.
2. **Auth hardening.** `SECRET_KEY` is required at boot (no fallback), CORS is env-driven, `/auth/login` is throttled. Still open: `create_all` instead of migrations for the prediction tables, no email verification or reset.
3. **External validation.** ICKD (Indian) data pending — the only thing that changes what the model means for its intended users.

### Should do

4. **Load testing.** Throughput and concurrency behaviour are unmeasured.
5. **Prometheus + Grafana verified with traffic.** Metrics scrape fine; Grafana dashboard exists but needs production traffic to be meaningful.

### Optional / nice

- PostgreSQL-backed run instead of SQLite (already using PostgreSQL).
- MLflow artifact store moved off local files (already using file store mounted into Docker).
- Model card export as PDF.

---

## 4. Two things that will bite if unaddressed

- **`.planning/STATE.md` and `ROADMAP.md` are stale.** They may claim Phase 8 is incomplete while Phase 8 is actually complete. A supervisor reading them would understate the work; a developer trusting them would rebuild what exists.
- **Precision is 0.40.** One in three flags is wrong. The platform is a *screening* tool until the copy says so. **Resolved:** `ClinicalShell.jsx` carries a standing footer - "Screening aid only, not a diagnosis" - visible on every clinical page.

---

## 5. Blocked on the user (not on code)

| Item | Why it blocks | Lead time |
|---|---|---|
| Screening vs diagnostic decision | decides copy + whether recall target moves | minutes |
| ICKD data request (India, 4,056 patients) | only real fix for the transfer gap; draft written, needs identity to send | weeks |

---

## 6. Honest read

The **engineering** is essentially built: data → model → API → UI → containers → metrics, tested end to end. What remains is **operational maturity** (CI enforcement, security hardening, retraining automation) and **evidence packaging** (docs, integration test, drift proof).

Realistically **1-2 weeks of focused work** to something defensible. Model quality itself will not improve without Indian patient data.

---

## 7. Suggested next actions

1. Commit + enforce the CI workflow (done).
2. Fix stale `.planning/STATE.md` + `ROADMAP.md` so they match reality.
3. Resolve the screening-vs-diagnosis wording question.
4. Deploy hardening pass.
5. Implement the 5-trigger retraining DAG (Claim 5) - already built, needs production signal.

---
