# Could the 2026 super El Niño have been predicted?

Course project for **Machine Learning for Climate and Energy**, following the project brief *Forecasting El Niño: could the super El Niño have been predicted?* (`project_super_elnino.ipynb`, E. Provenzano, LOCEAN-IPSL). The brief is our only reference.

We predict the **Oceanic Niño Index (ONI)**, the 3-month mean sea-surface-temperature anomaly in the Niño 3.4 box (5°S–5°N, 170°W–120°W), 3, 6, 9 and 12 months ahead. Then we check whether our models would have seen the 2026 super El Niño coming from early-2026 data. We also test them on the past super events of 1997–98, 2015–16 and 2023–24.

> **📌 The notebook to hand in is [`final.ipynb`](final.ipynb).** It is self-contained (it only needs the `data/` folder) and covers the data, method, models, results for the five guiding questions, and conclusions. The notebooks in `notebooks/` are our working notebooks.

The full step-by-step plan, task tracker and open decisions are in [`docs/ElNino_project_work_plan.docx`](docs/ElNino_project_work_plan.docx).

## Getting started

New to Git or GitHub? Read [`HOW_TO_USE_THIS.md`](HOW_TO_USE_THIS.md) first.

```bash
git clone https://github.com/JDbourdon24/elnino-forecast.git
cd elnino-forecast
pip install -r requirements.txt
```

### Data (included in `data/`, about 137 MB)

The data files are in the repository, so cloning gives you everything (the first clone takes a little longer). Source: Zenodo, [doi.org/10.5281/zenodo.23882032](https://doi.org/10.5281/zenodo.23882032) (CC BY 4.0, B. Deremble and E. Provenzano). Please don't modify these files: write any derived data to a new file.

| File | Content | Period |
|---|---|---|
| `era5_sst_msl_monthly_1940_2026.nc` | ERA5 SST and sea-level pressure, Niño 3.4 box only, 0.25° | 1940-01 → 2026-08 |
| `mslp_coarse.nc` | ERA5 sea-level pressure, global, 1° | 1979-01 → 2023-03 |
| `sst.mnmean.nc` | NOAA OISST v2 SST, global, 1° | 1981-12 → 2021-06 |

Only the ERA5 box file reaches 2023 and 2026.

## Repository layout

```
data/        the .nc files and their readme (from Zenodo)
docs/        work plan (Word)
notebooks/   one notebook per stage of the project
src/utils.py shared functions: loading, anomalies, ONI, features, splits, evaluation
```

| Notebook | Content | Status |
|---|---|---|
| **`final.ipynb`** (repo root) | **Submission: everything in one notebook, including phase classification (Q4)** | ✅ done |
| `01_data_and_target.ipynb` | Load data, ONI and phases, leak-free features, train/test split, baselines (steps 1–8) | ✅ done |
| `02_regression_models.ipynb` | OLS, Ridge/Lasso, EOF/PCA features, k-NN analogue, random forest, gradient boosting, MLP | ✅ done |
| `03_classification.ipynb` | Phase prediction (now covered in `final.ipynb`, Section 7) | ➖ not needed |
| `04_case_studies.ipynb` | Retrospective forecasts for 1997/2015/2023/2026, when the signal appears, pressure/SOI, spring barrier | ✅ done |

## Rules we follow

1. **No leakage.** A feature at month *t* only uses information available at *t*. The climatology is computed on training years only. The centred ONI is a target, never a feature.
2. **No shuffling.** Splits are chronological. For cross-validation, use `KFold(shuffle=False)`, which gives contiguous blocks of years.
3. **Same tools for everyone.** Build features with `utils.make_features` and score with `utils.evaluate`, so all results are comparable.
4. **Always compare with the baselines** (persistence and climatology) from notebook 01.

## Current baseline scores (test 1991–2026)

| Lead τ (months) | 3 | 6 | 9 | 12 |
|---|---|---|---|---|
| Persistence RMSE (°C) | 0.63 | 1.01 | 1.23 | 1.29 |
| Climatology RMSE (°C) | 0.89 | 0.89 | 0.89 | 0.88 |
| Persistence skill | 0.29 | −0.14 | −0.38 | −0.46 |

Persistence is already worse than "always normal" at 6 months. Our models need to close that gap.

## Regression results (notebook 02, test 1991–2026)

Skill = 1 − RMSE / RMSE(climatology). Higher is better, and 0 means no better than "always normal".

| Model | τ = 3 | τ = 6 | τ = 9 | τ = 12 |
|---|---|---|---|---|
| OLS | **0.51** | **0.29** | **0.10** | **0.05** |
| Ridge | **0.51** | 0.28 | 0.06 | 0.01 |
| Lasso | **0.51** | 0.23 | 0.06 | 0.00 |
| k-NN analogue | 0.41 | 0.21 | 0.08 | **0.05** |
| MLP | 0.46 | 0.21 | 0.04 | −0.01 |
| Gradient boosting | 0.46 | 0.19 | 0.04 | −0.02 |
| Random forest | 0.44 | 0.20 | 0.02 | −0.03 |
| Persistence | 0.29 | −0.14 | −0.38 | −0.46 |

Main points: there is real skill up to about 6 months and almost none beyond. Simple linear models beat the non-linear ones, given only about 600 training months. Forecasts underestimate the peaks of super events. Box pressure adds almost nothing. With models trained up to 1990, the 2026 onset is not predicted 6 months ahead; notebook 04 tests this properly with training up to the issue date.

## Main answer (notebook 04)

The models are retrained at every issue date, using only what was known at that date.

**From January 2026, the super El Niño could not have been predicted.** OLS forecast a November 2026 ONI of 0.0 °C, and the k-NN analogue 0.3 °C. From March 2026 there is a weak warm signal (0.5–0.8 °C). The models first call a "super" event (≥ 2.0 °C) in June–July 2026.

The three past super events follow the same pattern. January forecasts are neutral, El Niño shows up in February–May, and "super" only in June–September. The cause is the **spring predictability barrier**:

| Lead time | 3 months | 6 months | 9 months |
|---|---|---|---|
| Skill, forecasts crossing April–May | 0.19 | 0.05 | ≈ 0 |
| Skill, forecasts not crossing spring | 0.57 | 0.40 | 0.26 |

Other findings:
- **Hardest events:** 1997–98 and 2015–16. **Easiest:** 2023–24.
- **Box pressure:** does not help.
- **Real SOI:** helps a little for 1997–98 only. It can't be tested later because the global pressure file stops in 2023.

## Known data issues

- The SOI code in the brief reads Tahiti and Darwin from the box-only file, so it used two points *inside* the box. The real SOI (`utils.soi_from_global`) correlates at −0.75 with the ONI, compared with −0.59 for the box version, but it only exists until March 2023.
- The climatology base period shifts peak ONI values by about 0.1–0.2 °C. With a 1991–2020 base, 2023–24 peaks at 1.89 and is not "super" (threshold +2.0).
- Land points in `sst.mnmean.nc` hold filled values, not NaN, so mask or crop before using it.
