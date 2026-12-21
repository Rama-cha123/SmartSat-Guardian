# SmartSat Guardian — Project Aurora

> AI-powered satellite health monitoring and predictive maintenance platform featuring real-time synthetic telemetry simulation, LSTM anomaly detection, Transformer forecasting, explainable AI, heuristic fault localization, and an interactive mission-control dashboard.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=0B1220)
![TypeScript](https://img.shields.io/badge/TypeScript-5.9-3178C6?logo=typescript&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.141-009688?logo=fastapi&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-2.16_CPU-EE4C2C?logo=pytorch&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.8-F7931E?logo=scikitlearn&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-psycopg_3-4169E1?logo=postgresql&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-WAL_Default-003B57?logo=sqlite&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-CI-2088FF?logo=githubactions&logoColor=white)

> **Important scope notice:** All telemetry, missions, faults, and evaluation figures in Project Aurora are **synthetic** and designed for engineering demonstration and research. The application **cannot command real spacecraft**, is **not flight-certified**, and should not be used for operational space missions.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Problem Statement](#problem-statement)
3. [Proposed Solution](#proposed-solution)
4. [Key Features](#key-features)
5. [Dashboard Screenshots](#dashboard-screenshots)
6. [System Architecture](#system-architecture)
7. [Data Pipeline](#data-pipeline)
8. [Machine Learning Architecture](#machine-learning-architecture)
9. [Supported Satellite Subsystems](#supported-satellite-subsystems)
10. [Simulation Scenarios](#simulation-scenarios)
11. [Explainable AI Methodology](#explainable-ai-methodology)
12. [Model Performance](#model-performance)
13. [Repository Structure](#repository-structure)
14. [Installation Instructions](#installation-instructions)
15. [Windows Installation](#windows-installation)
16. [Linux Installation](#linux-installation)
17. [Docker Installation](#docker-installation)
18. [API Documentation](#api-documentation)
19. [Model Training Instructions](#model-training-instructions)
20. [Testing Instructions](#testing-instructions)
21. [Demonstration Workflow](#demonstration-workflow)
22. [Technical Limitations](#technical-limitations)
23. [Future Improvements](#future-improvements)
24. [Project Author](#project-author)
25. [License Information](#license-information)

---

## Project Overview

**SmartSat Guardian — Project Aurora** is a full-stack mission-control workbench for investigating spacecraft telemetry health, evaluating anomaly detectors, inspecting model attributions, and managing alert lifecycles on CPU-only hardware.

Three fictional low-Earth-orbit missions feed a 14-page React + TypeScript + ECharts dashboard backed by FastAPI, SQLAlchemy, Alembic migrations, and PyTorch/scikit-learn inference:

| ID | Name | Mission Role | Nominal Altitude |
| :--- | :--- | :--- | ---: |
| `AU-01` | **Aster** | Earth imaging | 540 km |
| `AU-02` | **Lyra** | Climate research | 602 km |
| `AU-03` | **Vega** | Data relay | 710 km |

Deep-dive documentation:
- [Five-minute demonstration guide](docs/demo.md)
- [System architecture and API reference](docs/architecture.md)
- [Measured evaluation results](docs/evaluation.md)
- [Deployment and operations guide](docs/deployment.md)

---

## Problem Statement

Modern small-satellite constellations stream dozens of coupled engineering channels across power, thermal, communications, attitude, computing, and payload subsystems. Investigating abnormal behavior manually across raw time-series tables is slow, error-prone, and difficult to audit because:

- Faults propagate across subsystems (e.g., payload duty or processor overload affecting thermal load and power balance).
- Threshold breaches alone miss subtle multivariate deviations, while black-box neural scores lack actionable evidence for operators.
- Demonstrating, reproducing, and comparing statistical baselines against deep-learning models requires strict chronological evaluation without label leakage.

---

## Proposed Solution

Project Aurora pairs a seeded 32-channel telemetry simulator and wide-table engineering data importer (`CSV`, `JSON`, `Parquet`) with an auditable CPU inference pipeline:

- **Multi-detector comparison:** Runs a standardized statistical baseline, an LSTM Autoencoder, and an Isolation Forest side by side without feeding scenario labels or satellite IDs into the models.
- **Direct multi-step forecasting:** Uses a 4-head Transformer encoder (plus an optional monotone trend continuation variant and persistence baseline) with empirical 90th-percentile uncertainty bounds.
- **Transparent diagnostics:** Combines per-sensor reconstruction residuals, global TreeSHAP attributions for the forest, limit-breach checks, and a subsystem dependency graph.
- **Closed-loop investigation workflow:** Persists telemetry, health snapshots, alerts, incident status changes, investigation notes, audit logs, and PDF/CSV/JSON exports in SQLite or PostgreSQL.

---

## Key Features

- **14 interactive mission-control views** covering fleet status, live telemetry, subsystem diagnostics, anomaly detection, predictive analytics, root-cause analysis, explainable AI, alerts/incidents, simulation controls, dataset ingestion, model performance, reports, and settings.
- **Selectable 2D spacecraft schematic** with dark and light themes and responsive desktop/mobile layouts.
- **Real-time Server-Sent Events (SSE)** notification stream with snapshot refresh (and authenticated polling in protected mode).
- **Controlled fault injection** across 10 scenarios with configurable severity, duration, speed, and deterministic random seeds.
- **Dataset management** with schema validation, column mapping, unit checks, duplicate resolution, right-closed resampling, preview-before-commit, and private raw file retention.
- **Explainable AI & honest metrics** displaying observed vs. reconstructed channels, global TreeSHAP feature importances, drift indicators, and unmodified held-out evaluation results.
- **Incident management** with cooldown grouping, escalation reopening, status transitions, chronological investigation notes, and audit logging.
- **Reporting** with one-click `PDF`, `CSV`, and `JSON` report generation.
- **Optional protected mode** with Argon2 password hashing, signed bearer tokens, and `Administrator`, `Engineer`, and `Observer` roles.

---

## Dashboard Screenshots

All screenshots below are captured directly from the live application via `scripts/capture_screenshots.py` against a disposable database with an active simulated `Processing overload` scenario on `AU-01` (Aster).

### Mission Overview & Fault Investigation

| Mission Overview | Anomaly Detection |
| :---: | :---: |
| ![Mission Overview](docs/screenshots/01-mission-overview.png) | ![Anomaly Detection](docs/screenshots/05-anomaly-detection.png) |

| Explainable AI | Root Cause Analysis |
| :---: | :---: |
| ![Explainable AI](docs/screenshots/08-explainable-ai.png) | ![Root Cause Analysis](docs/screenshots/07-root-cause-analysis.png) |

| Predictive Analytics | Model Performance |
| :---: | :---: |
| ![Predictive Analytics](docs/screenshots/06-predictive-analytics.png) | ![Model Performance](docs/screenshots/12-model-performance.png) |

| Alerts and Incidents | Fault Detection Workflow |
| :---: | :---: |
| ![Alerts and Incidents](docs/screenshots/09-alerts-incidents.png) | ![Fault Detection Workflow](docs/screenshots/16-fault-detection-workflow.png) |

<details>
<summary><strong>View all remaining pages (Fleet, Telemetry, Diagnostics, Lab, Datasets, Reports, Settings, Mobile)</strong></summary>

| Satellite Fleet | Live Telemetry |
| :---: | :---: |
| ![Satellite Fleet](docs/screenshots/02-satellite-fleet.png) | ![Live Telemetry](docs/screenshots/03-live-telemetry.png) |

| Subsystem Diagnostics | Simulation Laboratory |
| :---: | :---: |
| ![Subsystem Diagnostics](docs/screenshots/04-subsystem-diagnostics.png) | ![Simulation Laboratory](docs/screenshots/10-simulation-laboratory.png) |

| Dataset Management | Reports |
| :---: | :---: |
| ![Dataset Management](docs/screenshots/11-dataset-management.png) | ![Reports](docs/screenshots/13-reports.png) |

| Settings | Mobile Dashboard (390×844) |
| :---: | :---: |
| ![Settings](docs/screenshots/14-settings.png) | ![Mobile Dashboard](docs/screenshots/15-mobile-dashboard.png) |

</details>

---

## System Architecture

```mermaid
flowchart TD
    A["Seeded Orbital Simulator (simulator/engine.py)"] --> C["UTC 5-min Telemetry Samples"]
    B["Engineering Uploads (CSV / JSON / Parquet)"] --> D["Schema Validation & Mapping (backend/app/ingest.py)"]
    D --> C
    D --> E["Private Raw File Store (RAW_DIR)"]
    C --> F["Rolling 12-Step Window"]
    F --> G["Anomaly Detectors (Statistical / LSTM / Isolation Forest)"]
    F --> H["Forecasting (Transformer / Trend / Persistence)"]
    G --> I["Residuals, Evidence & Health Scoring"]
    H --> I
    I --> J["Cooldown & Escalation Incident Rules"]
    I --> K[("SQLite / PostgreSQL (SQLAlchemy Core)")]
    J --> K
    K --> L["FastAPI REST API + SSE Stream"]
    L --> M["React + TypeScript + ECharts Dashboard"]
    M --> N["Notes, Status Updates & PDF/CSV/JSON Reports"]
    N --> K
```

---

## Data Pipeline

```mermaid
flowchart LR
    S1["Input Source\n(Simulator or File)"] --> S2["Parse & Validate\n(Finite, Domain, Units)"]
    S2 --> S3["Deduplicate & Resample\n(1–5 min pre-bin -> 5 min)"]
    S3 --> S4["Standardize Channels\n(Train Mean/Std, Floor 0.15)"]
    S4 --> S5["Windowing\n(W=12 past, H=12 future)"]
    S5 --> S6["Inference & Health\n(No Labels or Sat IDs)"]
    S6 --> S7["Persist & Stream\n(SQL + SSE)"]
```

- **Sampling cadence:** 5-minute steps with a 95-minute sinusoidal irradiance cycle.
- **Windowing:** `W = 12` input steps (60 minutes history) and `H = 12` forecast steps (60 minutes horizon) constructed *after* chronological splitting so training, validation, development, and test segments never overlap across splits.
- **Missing data handling:** Missing measurements map to the training mean for neural inputs while remaining visible in data-quality and availability scoring.
- **Label isolation:** Ground-truth scenario names and binary labels never enter model inference inputs.
- **Database retention:** Rolling telemetry cleanup targets 2,000 observations per satellite at 100-step checkpoints; the dashboard displays up to 288 samples and the 100 latest alerts.

---

## Machine Learning Architecture

```mermaid
flowchart TD
    IN["12 × 32 Standardized Window"] --> AE["LSTM Autoencoder\n(2-layer Enc width=32 -> Dec -> Linear 32)"]
    IN --> TR["Transformer Forecaster\n(Linear + Learned Pos -> 4-head Encoder -> 12×32)"]
    IN --> ST["Statistical Baseline\n(Max |z-score| at latest step)"]
    IN --> IF["Isolation Forest\n(48 trees, negative score_samples)"]

    AE --> AE_S["Last-Step Reconstruction MSE\n+ Per-Channel Residuals"]
    TR --> TR_P["Physical Clipping / Rounding\n+ Optional 4-Step Trend Variant"]
    ST --> AGG["Detection Thresholds\n(99th pct on clean val windows)"]
    IF --> AGG
    AE_S --> AGG
    AGG --> H["Subsystem Health (0–100)\n& Heuristic Hypotheses"]
    TR_P --> H
```

- **Model version:** `aurora-4` (saved in `ml/artifacts/` totaling ~1.06 MB; tracked directly in Git without LFS).
- **Artifacts included for zero-retraining startup:**
  - `ml/artifacts/Autoencoder.pt` (108.2 KB) — PyTorch LSTM Autoencoder checkpoint
  - `ml/artifacts/Transformer.pt` (94.7 KB) — PyTorch Transformer encoder checkpoint
  - `ml/artifacts/forest.joblib` (839.1 KB) — scikit-learn Isolation Forest
  - `ml/artifacts/scale.npz` (7.5 KB) — channel scaling arrays and validation bounds
  - `ml/artifacts/metrics.json` (13.1 KB) — measured held-out evaluation metrics and global TreeSHAP importances
- **Graceful fallback:** If fewer than 12 readings are available, window coverage drops below 75%, or artifacts are missing, inference falls back to operating limits and persistence forecasting.
- **Artifact trust note:** Only load serialized artifacts (`forest.joblib`, `.pt`) produced by this trusted project.

---

## Supported Satellite Subsystems

Six subsystems encompass 32 sensor channels defined in [`datasets/schema.json`](datasets/schema.json):

| Subsystem | Channels | Key Signals & Units |
| :--- | ---: | :--- |
| **Power** | 7 | `voltage` (V), `current` (A), `charge` (%), `panel_voltage` (V), `panel_current` (A), `generation` (W), `consumption` (W) |
| **Thermal** | 4 | `internal` (C), `battery_temp` (C), `panel_temp` (C), `cooling` (%) |
| **Communications** | 5 | `signal` (dBm), `snr` (dB), `loss` (%), `transmission` (Mbps), `link` (bool) |
| **Attitude** | 6 | `roll` (deg), `pitch` (deg), `yaw` (deg), `angular_rate` (deg/s), `pointing_error` (deg), `wheel` (rpm) |
| **Computing** | 5 | `cpu` (%), `memory` (%), `storage` (%), `latency` (ms), `errors` (count) |
| **Payload** | 5 | `active` (bool), `payload_power` (W), `payload_temp` (C), `production` (Mbps), `sensor_ready` (bool) |

Subsystem limits can be overridden per satellite by copying [`limits.example.json`](limits.example.json) to `limits.json`.

---

## Simulation Scenarios

Ten seeded scenarios are implemented in [`simulator/engine.py`](simulator/engine.py):

| ID | Scenario | Primary Target Subsystem |
| ---: | :--- | :--- |
| 0 | Normal | — |
| 1 | Battery degradation | Power |
| 2 | Temperature rise | Thermal |
| 3 | Communication loss | Communications |
| 4 | Attitude deviation | Attitude |
| 5 | Processing overload | Computing |
| 6 | Sensor drift | Thermal |
| 7 | Missing telemetry | Payload |
| 8 | Solar degradation | Power |
| 9 | Multiple faults | Power (multi-subsystem) |

---

## Explainable AI Methodology

- **LSTM local explanations:** Per-channel squared standardized reconstruction residuals at the latest step identify which sensors deviate most from learned nominal dynamics.
- **Isolation Forest global explanations:** Mean absolute **TreeSHAP** contributions (`forest_mean_abs_SHAP` in `metrics.json`) computed on every eighth test window summarize which features drive forest path length globally. Note that local reconstruction residuals do *not* explain individual forest decisions.
- **Fault localization heuristic:** Ranks subsystems using log residual strength, prior flagged duration, limit breaches, flagged dependents on a dependency graph, and association signals. This heuristic has **no validated causal identification** (the graph contains feedback loops).
- **Incident lifecycle:**

```mermaid
stateDiagram-v2
    [*] --> Open : Alert triggered (flag or risk)
    Open --> Open : Cooldown update / Escalation
    Open --> Acknowledged : Operator acknowledges
    Acknowledged --> Investigating : Add note & investigate
    Investigating --> Resolved : Issue mitigated
    Investigating --> Dismissed : False alarm / closed
    Resolved --> Open : Higher-severity escalation
    Dismissed --> Open : Higher-severity escalation
```

---

## Model Performance

All metrics below come directly from [`ml/artifacts/metrics.json`](ml/artifacts/metrics.json) (version **`aurora-4`**, source **`Aurora synthetic v1`**, seed `41` training / seed `44` final test). See [`docs/evaluation.md`](docs/evaluation.md) and [`docs/training.log`](docs/training.log) for the full protocol.

- **Held-out test window:** `2026-01-16T15:55:00Z` to `2026-01-22T04:55:00Z`
- **Eligible windows:** `1,597` (`687` anomalous, `910` normal, `42` contiguous events)

### Anomaly Detection (Chronological Test Set)

| Detector | Precision | Recall | F1 Score | Accuracy | False Alarm Rate | Average Precision | Events Hit | Mean Delay (hits) | Threshold |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Statistical** | 98.12% | 83.41% | **0.902** | **92.17%** | 1.21% | 0.934 | 40 / 42 | 4.25 min | 1.828 |
| **LSTM Autoencoder** | 81.32% | **89.37%** | 0.852 | 86.60% | 15.49% | **0.940** | **42 / 42** | **4.17 min** | 0.126 |
| **Isolation Forest** | **98.47%** | 46.87% | 0.635 | 76.83% | **0.55%** | 0.889 | 34 / 42 | 17.50 min | 0.548 |

Confusion matrices (`[[TN, FP], [FN, TP]]`):
- Statistical: `[[899, 11], [114, 573]]`
- LSTM Autoencoder: `[[769, 141], [73, 614]]`
- Isolation Forest: `[[905, 5], [365, 322]]`

**Key takeaway:** The statistical baseline achieved the highest point F1 (`0.902`) and accuracy (`92.17%`). The LSTM caught all `42/42` contiguous events with higher recall and average precision (`0.940`), but with a substantially higher false alarm rate (`15.49%`) caused partly by contaminated rolling windows after a fault ends.

### Residual Subsystem Localization

On `575` LSTM true-positive, non-missing samples, ranking subsystems by maximum sensor reconstruction error placed the designated initiating subsystem:
- **Top-1:** `86.43%`
- **Top-2:** `88.70%`

### Multi-Step Forecasting (`1,331` observed sensor-window crossings)

| Method | Scaled MAE | Scaled RMSE | Predicted Crossings | Exact Matches | Matched Windows | Conditional Mean Lead |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Transformer** | **0.869** | 5.035 | 610 | 0 | 0 | — |
| **Transformer + trend** | 1.095 | 5.141 | 2,886 | 76 | 61 | 10.49 min* |
| **Persistence** | 1.406 | **4.565** | 0 | 0 | 0 | — |

*\*Conditional timing statistic on the 61 windows that achieved an exact crossing match—not a general early-warning time. Only 5.71% of observed crossings and 2.63% of hybrid predictions matched exactly. Forecasting remains experimental.*

### Validation Checkpoints

- Autoencoder clean validation MSE: `0.02466`
- Transformer clean validation MSE: `0.02881`

---

## Repository Structure

```text
SmartSat-Guardian/
├── .github/
│   └── workflows/
│       └── check.yml             # CI pipeline (Python, Node, Alembic, pytest, Vitest, Playwright)
├── backend/
│   ├── app/
│   │   ├── create_user.py        # CLI account creation for protected mode
│   │   ├── db.py                 # SQLAlchemy Core schema & SQLite/PostgreSQL setup
│   │   ├── export.py             # PDF, CSV, and JSON report exporters
│   │   ├── ingest.py             # CSV, JSON, and Parquet validation/resampling
│   │   ├── main.py               # FastAPI routes, SSE stream, auth, static serving
│   │   └── monitor.py            # Background simulation loop & incident rules
│   ├── migrations/               # Alembic migration environment & initial revision
│   └── tests/
│       ├── browser.py            # Playwright end-to-end verification
│       └── test_core.py          # Pytest backend, ML, ingestion, auth, and SSE tests
├── datasets/
│   ├── sample/
│   │   └── thermal.csv           # Generated 80-row sample thermal fault dataset
│   └── schema.json               # 32-channel subsystem, unit, and limit schema
├── docs/
│   ├── screenshots/              # 16 real desktop and mobile screenshots
│   ├── architecture.md           # Architecture notes, persistence, and API guide
│   ├── demo.md                   # Five-minute walkthrough script
│   ├── deployment.md             # Protected mode, hosting, and troubleshooting
│   ├── evaluation.md             # Full synthetic benchmark protocol and caveats
│   └── training.log              # Saved epoch-by-epoch training log for aurora-4
├── frontend/
│   ├── src/                      # React 19, TypeScript, ECharts, Tailwind dashboard
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   ├── tsconfig.json
│   └── vite.config.ts
├── ml/
│   ├── artifacts/                # Pretrained aurora-4 checkpoints, forest, scaler, metrics
│   ├── infer.py                  # Inference, health scoring, XAI, and hypothesis logic
│   ├── network.py                # LSTM Autoencoder, Transformer, windowing, postprocessing
│   └── train.py                  # Offline training, evaluation, and TreeSHAP script
├── scripts/
│   └── capture_screenshots.py    # Automated Playwright screenshot capture utility
├── simulator/
│   └── engine.py                 # Seeded 32-channel orbital telemetry simulator
├── .dockerignore
├── .env.example
├── .gitignore
├── alembic.ini
├── docker-compose.yml
├── Dockerfile
├── LICENSE
├── limits.example.json
├── README.md
├── requirements.in
├── requirements.txt
└── Start-Aurora.ps1
```

---

## Installation Instructions

Prerequisites:
- **Python 3.12** (recommended to match pinned `requirements.txt`; note that `networkx==3.7` and `shap==0.54.1` require Python ≥ 3.12)
- **Node.js 24** (to build the frontend when cloning from Git)
- **Git**

Clone the repository:

```bash
git clone https://github.com/Rama-cha123/SmartSat-Guardian.git
cd SmartSat-Guardian
```

---

## Windows Installation

**Option A — PowerShell launcher (requires Python 3.12 `py` launcher and Node/npm):**

```powershell
.\Start-Aurora.ps1
```

**Option B — Manual PowerShell setup:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install torch==2.16.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
python -m alembic upgrade head
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Open:
- Dashboard: `http://127.0.0.1:8000`
- Interactive API docs: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/api/v1/health`

*Note:* Local demo mode (`DEMO=1`) grants Administrator access on loopback only.

---

## Linux Installation

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install torch==2.16.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
python -m alembic upgrade head
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

For frontend hot reload during development, run Vite in a second terminal:

```bash
npm --prefix frontend run dev
```

Browse `http://localhost:5173` (Vite proxies `/api` to port `8000`).

---

## Docker Installation

Build and launch locally with Docker Compose (uses a persistent named volume and defaults to `DEMO=1` on loopback port `8000`):

```bash
docker compose up --build
```

Stop the container (keeping data):

```bash
docker compose down
```

For **protected mode** (`DEMO=0`), supply a strong `SESSION_SECRET` (at least 32 random characters), exact `CORS` origins, and create user accounts via CLI:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
docker compose exec aurora python -m backend.app.create_user operator Administrator
```

See [`docs/deployment.md`](docs/deployment.md) for PostgreSQL configuration and security guidance.

---

## API Documentation

All endpoints are prefixed with `/api/v1`. Full OpenAPI schemas are available at `/docs` and `/openapi.json`.

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/health`, `/config`, `/fleet` | Service status, active model version, fleet list |
| `GET` | `/fleet/{sat}` | Current snapshot, history, imports, and alerts |
| `GET` | `/fleet/{sat}/telemetry` | Paginated telemetry records from the database |
| `GET` | `/fleet/{sat}/results/{section}` | `systems`, `health`, `scores`, `evidence`, `forecast`, `hypotheses`, or `features` |
| `GET` | `/stream/{sat}` | Server-Sent Events stream for run updates |
| `POST` | `/simulation/{sat}` | `Start`, `Pause`, `Resume`, `Stop`, or `Reset` simulation |
| `GET` | `/alerts/{sat}`, `/incident/{id}` | Alert filtering and incident history |
| `POST` | `/incident/{id}` | Update incident status and attach investigation note |
| `GET` | `/sample`, `/report/{sat}/{fmt}` | Download sample CSV or export `pdf`, `json`, `csv` reports |
| `POST` | `/import/{sat}?commit=false` | Validate or commit `CSV`, `JSON`, or `Parquet` uploads |
| `POST` | `/login`, `/preferences`, `/settings/{sat}` | Authentication, UI preferences, monitoring policy |
| `GET` | `/audit` | Latest administrator audit entries |

---

## Model Training Instructions

To regenerate the sample dataset and retrain all models offline (back up `ml/artifacts/` and stop the server first):

```bash
python -m simulator.engine
python -m ml.train --seed 41 --width 32 --batch 64 --epochs 24 --version aurora-4
```

Training details:
- **Seed & hyperparameters:** `--seed 41`, `--width 32`, `--batch 64`, `--epochs 24`, Adam LR `0.004`, 4-epoch early-stopping patience.
- **Safety gate:** A candidate with worse clean validation MSE on either network is rejected unless `--replace` is passed explicitly.
- **Output:** Writes checkpoints (`Autoencoder.pt`, `Transformer.pt`), `forest.joblib`, `scale.npz`, and `metrics.json` to `ml/artifacts/`.
- **Re-capturing screenshots:** `python scripts/capture_screenshots.py` regenerates `docs/screenshots/`.

---

## Testing Instructions

Run the same checks enforced by GitHub Actions:

```bash
# Database migration smoke test (temporary DB)
DATABASE_URL="sqlite:///tmp_test.db" python -m alembic upgrade head

# Backend unit & API tests
python -m pytest -q

# Frontend type-check, production build, and Vitest suite
npm --prefix frontend ci
npm --prefix frontend run build
npm --prefix frontend test

# Browser end-to-end integration test
python -m playwright install chromium
python backend/tests/browser.py
```

---

## Demonstration Workflow

Follow [`docs/demo.md`](docs/demo.md) for a five-minute guided walkthrough covering:
1. Exploring `AU-01` (Aster) on **Mission Overview** and inspecting the solar array.
2. Injecting a `Processing overload` fault (severity `0.9`, 24 samples, seed `42`) in **Simulation Laboratory**.
3. Comparing detectors in **Anomaly Detection** and residuals in **Explainable AI**.
4. Inspecting hypotheses in **Root Cause Analysis** and bounds in **Predictive Analytics**.
5. Searching, annotating, and acknowledging the incident in **Alerts and Incidents**, then exporting a PDF under **Reports**.
6. Validating and committing `datasets/sample/thermal.csv` in **Dataset Management**.
7. Reviewing honest model metrics in **Model Performance** and resetting the simulation.

---

## Technical Limitations

- **Synthetic data only:** No flight telemetry, real orbital physics, or validated spacecraft battery models were used.
- **High LSTM false alarm rate:** `15.49%` FAR on the held-out test set; the simple statistical baseline achieved the best point F1 (`0.902`).
- **Experimental forecasting:** The plain Transformer matched `0` exact first crossings on the held-out test set; the trend-corrected variant matched `76 / 1,331` (`5.71%`) while generating `2,886` predicted crossings. Persistence achieved the best scaled RMSE (`4.565`).
- **No validated causal inference or RUL:** Fault localization hypotheses are heuristic rankings over a feedback graph; no probability of failure or remaining useful life is provided.
- **Single-worker architecture:** Designed for one Uvicorn worker with SQLite or PostgreSQL; concurrent writers and large batch imports share the writer lock.
- **No external security audit:** Demo mode grants admin access on loopback; review authentication, TLS, rate limiting, and upload sandboxing before any public hosting.

---

## Future Improvements

- Benchmark detection and forecasting on public flight-derived telemetry datasets with mission-specific limits and reliable fault labels.
- Calibrate anomaly thresholds and post-fault cooldown windows prospectively to reduce LSTM false alarms.
- Replace direct forecasting heuristics with probabilistic/calibrated multi-horizon architectures and evaluate event-level warning lead times rigorously.
- Move ingestion and inference jobs into a dedicated asynchronous task queue and load-test PostgreSQL.
- Add per-user token revocation, password reset flows, and multi-tenant isolation for enterprise deployments.

---

## Project Author

**B. Rama Chandra**
AI/ML Engineer | Data Science | Software Development

- GitHub: [https://github.com/Rama-cha123](https://github.com/Rama-cha123)
- LinkedIn: [https://www.linkedin.com/in/b-rama-chandra-646a1b293/](https://www.linkedin.com/in/b-rama-chandra-646a1b293/)

---

## License Information

See [`LICENSE`](LICENSE):

> Copyright (c) 2026 Project Aurora contributors. All rights reserved. No open-source license has been selected by the project owner. Third-party dependencies remain subject to their respective licenses.
