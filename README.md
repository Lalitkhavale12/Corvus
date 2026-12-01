# Corvus

An end-to-end MLOps platform for automated training, deployment, and monitoring
of disease-prediction models, with Chronic Kidney Disease (CKD) as the pilot use
case: raw NHANES survey data -> leakage-audited cohort build -> tracked training
runs -> a versioned model registry -> a prediction API -> a React clinical
console -> Prometheus/Grafana monitoring -> drift-triggered retraining.

Every number below was read off the running stack. Where something is not
proven, it says so.

## Status

- [x] Phase 1 - Data pipeline and quality gates
- [x] Phase 2 - Experiment tracking and model training (MLflow)
- [x] Phase 3 - Prediction API and containers
- [x] Phase 4 - CI/CD and monitoring (GitHub Actions, Prometheus, Grafana, Alertmanager)
- [x] Phase 5 - Drift detection and retraining DAG (Airflow standalone; triggers wired, no production signal consumed yet)
- [x] Phase 6 - Visualization (React console, 11 pages) and Grafana dashboard
- [x] Phase 7 - NHANES 2007-2018 retrain (v21, the served model)
- [x] Phase 8 - Web platform with JWT auth and per-user prediction history
- [x] Phase 9 - Stabilisation: browser E2E suite, docs reconciled with the served model

## Quickstart

Requirements: Docker Desktop (with Compose v2), and ~6 GB of free disk.

```bash
git clone https://github.com/Lalitkhavale12/Corvus.git
cd Corvus
cp .env.example .env          # Windows: Copy-Item .env.example .env
docker compose -f docker/docker-compose.yml up -d --build
```

The API refuses to start without `SECRET_KEY`, which is why `.env` is a required
step. First build takes a few minutes; afterwards the stack comes up in under a
minute. Every service is `restart: unless-stopped`, so after a reboot the stack
returns on its own once Docker Desktop is running - a container that dies is
also restarted, which matters on stage.

| Service | URL | Notes |
|---|---|---|
| Clinical console | http://localhost:3000 | React + Vite, served by nginx |
| API docs | http://localhost:8000/docs | Swagger UI |
| MLflow | http://localhost:5000 | 21 registered versions |
| Prometheus | http://localhost:9090 | 3 scrape targets, 7 alert rules |
| Grafana | http://localhost:3001 | `admin` / `corvus-grafana`, dashboard `corvus-api` |
| Alertmanager | http://localhost:9093 | |
| Airflow | http://localhost:8080 | standalone; drift + retrain DAG |

Register an account in the console (or `POST /auth/register`) to sign in and
submit an assessment. Emails must be real-format domains such as
`example.com`; the schema rejects `.local` and other reserved names.

## What is being served

`/v2/*` serves the NHANES 2007-2018 model (LightGBM, version 21). `/model_info` and `/health` pin the
version at startup, so the served identity cannot change under a live process.

| Property | Value |
|---|---|
| Registered model | `corvus-ckd` **version 21** |
| Run | `c35851fb285849309b4cd2a39c9c2726` |
| Algorithm | LightGBM (`lr=0.1`, `n_estimators=300`, `random_state=42`) |
| Inputs | 37 features (all numeric, one-hot encoded: female, insured, race_eth_*, education_*) |
| Training cohort | 32,361 adults (NHANES 2007-2018), 16.9% positive, temporal split 2007-2014 / 2015-2018 |
| Split | train = 2007-2014 cycles (21,989 rows, 3,667 positives); test = 2015-2018 cycles (10,372 rows, 1,802 positives) |
| Holdout ROC-AUC | **0.8138** |
| Holdout PR-AUC | **0.5906** (primary metric; 83.1% accuracy is the majority-class baseline, so accuracy is never the headline) |
| Precision / recall | 0.4032 / 0.7064 at the tuned threshold 0.2099 |
| F1 score | 0.5134 |
| Brier score | 0.1074 |
| Decision threshold | 0.2099 |

A second, legacy slot stays live for backward compatibility: `/predict` and
`/model_info` serve the original UCI-trained v9 model on its 24-field contract,
and `/health` reports both pins (`model_version` = v9, `model_version_v2` = 21).
The console uses `/v2` exclusively.

The label is derived, not copied: CKD-EPI 2021 race-free eGFR < 60 **or** urine
ACR >= 30. All label-source columns are removed from the training file at build
time (see `data/Prof Data/.../nhanes_ckd_dataset (1)/nhanes_kidney/README.md`).

## Verify it yourself

```bash
curl http://localhost:8000/health
curl http://localhost:8000/v2/model_info
curl http://localhost:8000/metrics | findstr corvus_predictions_total   # Windows
curl http://localhost:8000/metrics | grep corvus_predictions_total      # Unix
```

`/v2/predict` and `/v2/batch_predict` require a bearer token, so an
unauthenticated call returns 401 by design. A fuller end-to-end check (the
values below are a real profile and return `prediction: 1`):

```bash
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@example.com","password":"Demo1234!","full_name":"Demo","role":"patient"}'

curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@example.com","password":"Demo1234!"}'
# -> {"access_token": "...", "token_type": "bearer"}
```

Save this as `payload.json` (all 37 features; any key may be `null` to
mean "not measured", but the key itself must be present):

```json
{
  "age": 58, "income_poverty_ratio": 2.4, "bun_mgdl": 18, "uric_acid_mgdl": 5.5,
  "glucose_mgdl": 106, "albumin_gdl": 4.1, "total_protein_gdl": 7.2,
  "globulin_gdl": 3.1, "potassium_mmolL": 4.1, "sodium_mmolL": 140,
  "chloride_mmolL": 104, "bicarbonate_mmolL": 24, "calcium_mgdl": 9.3,
  "phosphorus_mgdl": 3.6, "osmolality_mmolkg": 278, "cholesterol_mgdl": 195,
  "triglycerides_mgdl": 150, "alt_UL": 25, "ast_UL": 22, "alp_UL": 68,
  "ggt_UL": 22, "ldh_UL": 180, "bilirubin_mgdl": 0.6, "iron_ugdl": 85,
  "ck_UL": 120, "female": 0, "insured": 1,
  "race_eth_Mexican_American": 0, "race_eth_Non_Hispanic_Black": 0,
  "race_eth_Non_Hispanic_White": 1, "race_eth_Other_Hispanic": 0,
  "race_eth_Other_Multiracial": 0,
  "education_lt_9th_grade": 0, "education_9_11th_grade": 0,
  "education_High_school_GED": 1, "education_Some_college": 0,
  "education_College_graduate": 0
}
```

```bash
curl -X POST http://localhost:8000/v2/predict \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d @payload.json
```

The response carries `prediction`, `probability`, and `model_version`, and the
row is persisted to `predictions_v2` so it shows up in the console history and
in `GET /auth/predictions`.

## Testing

```bash
python -m pytest tests -q                    # 154 passed, 2 skipped (~2.5 min)
cd website && npm install && npm run e2e     # 5 browser tests, stack must be up
cd website && npm run build                  # production build
cd website && npm run lint                   # oxlint
```

The Playwright suite drives the real console against the running compose stack
(no fixture server, no mocked API), covering both login portals, bad
credentials, registration, an end-to-end prediction landing in history, and the
models page reporting the served version.

CI (`.github/workflows/ci.yml`) runs the API suite on every push and is green on
`main`.

## Repository layout

```
Corvus/
  api/                FastAPI app: routes, schemas, DB models, auth, metrics
  src/                ingestion, preprocessing, feature engineering, training,
                      evaluation, prediction, monitoring, deployment, auth
  website/            React 19 console (11 pages) + Playwright E2E suite
  docker/             compose stack, Dockerfiles, nginx, Prometheus rules,
                      Grafana provisioning, .mlruns.container (tracked registry mirror)
  airflow/dags/       drift detection -> retrain -> compare -> promote DAG
  config/             config.yaml (dataset, splits, thresholds, monitoring)
  data/               NHANES protocol + committed training cohort CSV
  tests/              pytest suite
  scripts/            promotion and registry helpers
  docs/               report, slide deck, guides, screenshots
  reports/, logs/     generated artifacts
```

## Datasets

- **Served model**: NHANES 2007-2018 (`nhanes_ckd_ml.csv`, 32,361 rows, 37 leakage-free features)
  committed in `data/Prof Data/nhanes_ckd_dataset (1)/nhanes_kidney/nhanes_ckd_ml.csv`,
  so training is reproducible without downloading raw XPT files.
  `data/Prof Data/.../nhanes_kidney/README.md` records how it was built.
- **Legacy/eval only**: the UCI CKD cohort (~400 rows, 24 features) backs the v1
  slot and the backward-compatibility tests.

## Known limitations

- **A screening aid, not a diagnosis.** Recall is deliberately high and
  precision low: the model flags candidates for a clinician, it does not rule
  disease in or out.
- **Data ceiling.** The cohort caps out around ROC-AUC 0.81. Improving on that
  needs Indian population data, which is the next external input, not more
  tuning; model deltas under 0.02 AUC are noise at this sample size.
- **Drift retraining is wired but unproven.** The five trigger types and the
  Airflow DAG exist and run, but no production traffic has produced a real
  drift signal yet.
- **Dev-grade secrets and credentials.** `.env` values, the Grafana password,
  and the Postgres password are local-demo defaults and must be replaced before
  anything is exposed publicly.
- **Not load-tested.** Throughput and concurrency behaviour are unmeasured.

## Documentation

- `docs/ppt.md` - presentation dossier: architecture, results, decisions,
  limitations, viva Q&A (start here)
- `docs/report.md` - project report and current status
- `docs/general.md` - phase log and design notes
- `docs/CORVUS_FINAL_GUIDE.md` - the original Phase-1 plan (historical; banner
  explains what was built instead)
- `docs/dataset_requirements.md` - dataset selection, label derivation, and the
  independent cross-check
- `docs/screenshots/` - console and dashboard captures