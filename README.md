<div align="center">

# China Infectious Disease Forecast Hub

**English** | [中文](README.zh.md)

</div>

Collaborative forecasting hub built on the [Hubverse](https://hubverse.io/) framework. Collects, validates, and archives probabilistic forecasts of the SARS-CoV-2 positivity rate among influenza-like illness (ILI) cases from China CDC sentinel surveillance, the national influenza laboratory positivity rate of ILI specimens from the China National Influenza Center (CNIC) weekly influenza surveillance report, and monthly reported dengue cases from national notifiable disease surveillance.

**Dashboard:** [dailypartita.github.io/China-Infectious-Disease-Forecast-Dashboard](https://dailypartita.github.io/China-Infectious-Disease-Forecast-Dashboard/)

**Target data:** [cn_cdc_dashboard](https://github.com/dailypartita/cn_cdc_dashboard) · **Observed coverage:** see `target-data/time-series.csv` (updated weekly by automated sync) · **Configured submission rounds:** weekly Mondays from 2009-09-07 through 2027-10-25; monthly dengue from 2024-01-01 through 2027-10-01

## Features

### Forecast Targets

Round IDs are `reference_date`. Weekly targets and a dengue task share round 0, whose dates are Mondays. Dengue month-starts that are not Mondays are round 1, with a longer submission window.

**Weekly respiratory targets**

- **Targets:**
  - `wk inc covid prop ili` — weekly SARS-CoV-2 nucleic-acid positivity rate among outpatient ILI cases, from China CDC's National Sentinel Surveillance of Acute Respiratory Infectious Diseases
  - `wk inc flu prop ili` — weekly national laboratory positivity rate of ILI specimens in the national influenza surveillance network, from the China National Influenza Center (CNIC) weekly influenza surveillance report ([source](https://ivdc.chinacdc.cn/cnic/zyzx/lgzb/))
- **Location:** `CN` (national)
- **Output:** 23-quantile probabilistic forecasts (horizons -5 to 6 weeks; -1 to 6 is the forecast range, and reference dates are Mondays from 2009-09-07; teams may submit any subset — the forecast range is recommended for comparability, but not all horizons are required for validation)
- **Units:** Percentage points (e.g., `13.5` = 13.5%), not proportions

**Monthly dengue target**

- **Target:** `mo inc dengue cases` — monthly reported dengue cases from notifiable disease surveillance
- **Location:** `CN` (national)
- **Output:** 23-quantile probabilistic forecasts (horizons -5 to 3 months; -1 to 3 is the forecast range; reference dates are the 1st of each month from 2024-01-01)
- **Units:** Case counts (integers)

### Submission

- Register model metadata in `model-metadata/`
- Submit weekly forecast CSV files via pull request to `model-output/`
- File naming: `<reference_date>-<team_abbr>-<model_abbr>.csv`

### Validation

All pull requests are validated automatically via [GitHub Actions](.github/workflows/validate-submission.yaml) using [hubValidations](https://github.com/hubverse-org/hubValidations).

## Active Models

| Team | Models |
|------|--------|
| GZNL | NextWave, VincentAvg |
| XMU_CTModelling | FNN, LSTM, XGBoost, GRU, TCN |
| MUST | SEIRS |

See the [Dashboard Evaluation page](https://dailypartita.github.io/China-Infectious-Disease-Forecast-Dashboard/eval.html) for latest rankings.

## Data Updates

| Step | Schedule |
|------|----------|
| CDC sentinel report (COVID) | Weekly (typically Wednesday) |
| CNIC influenza surveillance report | Weekly |
| Target data sync | From [cn_cdc_dashboard](https://github.com/dailypartita/cn_cdc_dashboard) via `target-data/update_from_cncdc.py` (automated: `sync-target-data.yaml`) |
| Weekly forecast deadline | Wednesday 23:59 Beijing time |
| Dengue forecast deadline | 4th of the month, 23:59 Beijing time. The window opens 14 days before the 1st. A 1st that is a Monday uses the weekly deadline. |
| Dashboard data refresh | Thursday 17:33 UTC (automated) |

Target data: COVID from [China CDC sentinel surveillance](https://www.chinacdc.cn/jksj/jksj04_14275/) (weekly outpatient ILI nucleic-acid positivity), influenza from the [China National Influenza Center weekly influenza surveillance report](https://ivdc.chinacdc.cn/cnic/zyzx/lgzb/) (national laboratory positivity of ILI specimens), and dengue from [China CDC notifiable disease reports](https://www.chinacdc.cn/jksj/jksj01/). Structured data source: [cn_cdc_dashboard](https://github.com/dailypartita/cn_cdc_dashboard).

## Repository Structure

```
China-Infectious-Disease-Forecast-Hub/
├── hub-config/          # Hub configuration (admin, tasks, schemas)
├── model-metadata/      # Model registration (one YAML per model)
├── model-output/        # Forecast submissions (one folder per model)
├── ensemble/            # Weights and build script for the hub ensemble
├── target-data/         # Ground truth and oracle data
│   ├── time-series.csv
│   ├── oracle-output.csv
│   └── update_from_cncdc.py
└── .github/workflows/   # Automated PR validation + target-data sync
```

## Architecture

| Component | Description |
|-----------|-------------|
| Framework | [Hubverse](https://hubverse.io/) |
| Schema | Hubverse v6.0.0 |
| Validation | hubValidations + GitHub Actions |
| Target data | [cn_cdc_dashboard](https://github.com/dailypartita/cn_cdc_dashboard) |
| Dashboard | [China Infectious Disease Forecast Dashboard](https://dailypartita.github.io/China-Infectious-Disease-Forecast-Dashboard/) |

### Configuration

- [`hub-config/admin.json`](hub-config/admin.json) — hub settings
- [`hub-config/tasks.json`](hub-config/tasks.json) — modeling tasks and quantile requirements
- [`hub-config/target-data.json`](hub-config/target-data.json) — target data standard settings
- [`hub-config/model-metadata-schema.json`](hub-config/model-metadata-schema.json) — metadata schema

### Workflows

- **Hub Submission Validation (R)** (`validate-submission.yaml`) — validates forecast and metadata PRs via the official [hubverse-actions](https://github.com/hubverse-org/hubverse-actions); `validate-submission-comment.yaml` posts the result back on the PR
- **Hub Config Validation (R)** (`validate-config.yaml`) — validates `hub-config/` changes against the hubverse schema
- **Hub Target Data Validation (R)** (`validate-target-data.yaml`) — validates `target-data/` changes in pull requests
- **Sync target data from cn_cdc_dashboard** (`sync-target-data.yaml`) — scheduled/manual refresh of `target-data/` and `tasks.json` dates; runs a structural validation gate before committing, and commits only when something changes

## Contributing

### Register a model

1. Create a YAML metadata file in [`model-metadata/`](model-metadata/)
2. Open a pull request following the [model metadata guide](model-metadata/README.md)

### Submit forecasts

1. Place CSV files in `model-output/<team_abbr>-<model_abbr>/`
2. Follow the [model output guide](model-output/README.md) for format and quantile requirements
3. Merge the pull request inside the submission window. For a Monday `reference_date`, that is **the previous Friday 00:00 through Wednesday 23:59** Beijing time. For a dengue month-start that is not a Monday, it is **14 days before the 1st through the 4th 23:59**. Thursday files for a weekly round are rejected, because the previous surveillance week is published then.
4. Ensure the PR branch is up to date with `main` before validation runs

### Update target data

Automated on a schedule (Fri/Sun 08:00 UTC) and via Actions → **Sync target data from cn_cdc_dashboard**. Manual local run:

```bash
python3 target-data/update_from_cncdc.py --from-github
```

This refreshes `time-series.csv`, `oracle-output.csv`, and `hub-config/tasks.json` from the latest [cn_cdc_dashboard](https://github.com/dailypartita/cn_cdc_dashboard) release.

## Data Access

| Dataset | Path | Description |
|---------|------|-------------|
| Target time series | `target-data/time-series.csv` | Weekly observed positivity rates + monthly dengue cases |
| Oracle output | `target-data/oracle-output.csv` | Ground truth for evaluation and dashboard |
| Model forecasts | `model-output/<model_id>/` | Submitted probabilistic forecasts |
| Hub config | `hub-config/` | Task definitions and admin settings |

Browse data interactively on the [Dashboard data page](https://dailypartita.github.io/China-Infectious-Disease-Forecast-Dashboard/data.html).

## Links

- [Forecast Dashboard](https://dailypartita.github.io/China-Infectious-Disease-Forecast-Dashboard/)
- [cn_cdc_dashboard](https://github.com/dailypartita/cn_cdc_dashboard)
- [Hub Issues](https://github.com/dailypartita/China-Infectious-Disease-Forecast-Hub/issues)
- [Hubverse docs](https://docs.hubverse.io/)

## Contact

- **Technical issues:** [GitHub Issues](https://github.com/dailypartita/China-Infectious-Disease-Forecast-Hub/issues)
- **General inquiries:** yang_kaixin@gzlab.ac.cn

## License

See [LICENSE](LICENSE).
