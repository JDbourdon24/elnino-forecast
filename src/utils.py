"""Shared helper functions for the El Niño forecasting project.

Everyone on the team should use these functions, so that every model is built
from the same features and scored in exactly the same way.

Golden rule: a feature at month t may only use information available at month t.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

# ---------------------------------------------------------------------------
# Paths and constants
# ---------------------------------------------------------------------------
DATA_DIR = Path(__file__).resolve().parents[1] / "data"
ERA5_FILE = "era5_sst_msl_monthly_1940_2026.nc"
MSLP_FILE = "mslp_coarse.nc"
SST_GLOBAL_FILE = "sst.mnmean.nc"

# Niño 3.4 box: 5°S-5°N, 170°W-120°W  (= 190°E-240°E)
NINO34 = dict(lat0=-5, lat1=5, lon0=190, lon1=240)

# Station positions for the Southern Oscillation Index
TAHITI = dict(lat=-17.5, lon=360 - 149.4)
DARWIN = dict(lat=-12.4, lon=130.9)

# Super El Niño events used as case studies
EVENTS = {
    "1997-98": ("1997-01", "1998-06"),
    "2015-16": ("2015-01", "2016-06"),
    "2023-24": ("2023-01", "2024-06"),
    "2026": ("2026-01", "2026-08"),
}


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------
def load_era5(data_dir=DATA_DIR):
    """ERA5 SST (converted to °C) and MSL (Pa) over the Niño 3.4 box, 1940-2026."""
    ds = xr.open_dataset(Path(data_dir) / ERA5_FILE)
    if "number" in ds.coords:
        ds = ds.drop_vars("number")
    ds["sst"] = ds["sst"] - 273.15
    ds["sst"].attrs["units"] = "degC"
    return ds


def load_mslp_global(data_dir=DATA_DIR):
    """Global ERA5 sea-level pressure, 1°, 1979-01 to 2023-03."""
    return xr.open_dataset(Path(data_dir) / MSLP_FILE)["msl"]


# ---------------------------------------------------------------------------
# Indices
# ---------------------------------------------------------------------------
def area_weighted_mean(da, lat0, lat1, lon0, lon1):
    """Cosine-latitude weighted mean over a lon/lat box (works whatever the latitude order)."""
    lat_slice = slice(lat0, lat1) if da.latitude[0] < da.latitude[-1] else slice(lat1, lat0)
    sub = da.sel(latitude=lat_slice, longitude=slice(lon0, lon1))
    w = np.cos(np.deg2rad(sub.latitude))
    return sub.weighted(w).mean(("latitude", "longitude"))


def monthly_anomaly(ts, base):
    """Anomaly relative to the monthly climatology of the base period.

    base: (start, end) strings, e.g. ("1940", "1990").
    To avoid leakage, the base must lie inside the TRAINING period.
    """
    clim = ts.sel(time=slice(*base)).groupby("time.month").mean("time")
    return (ts.groupby("time.month") - clim).drop_vars("month")


def monthly_standardized(ts, base):
    """(x - monthly mean) / monthly std, both computed over the base period."""
    ref = ts.sel(time=slice(*base)).groupby("time.month")
    mean, std = ref.mean("time"), ref.std("time")
    out = (ts.groupby("time.month") - mean).groupby("time.month") / std
    return out.drop_vars("month")


def oni_from_anomaly(n34_anom):
    """ONI = centred 3-month running mean of the Niño 3.4 anomaly.

    Uses months t-1, t, t+1: fine as a TARGET, never as a feature.
    """
    return n34_anom.rolling(time=3, center=True).mean().rename("ONI")


def enso_phase(oni):
    """Label each month: 'El Nino' (>= +0.5), 'La Nina' (<= -0.5), 'Neutral' otherwise."""
    phase = np.where(oni >= 0.5, "El Nino", np.where(oni <= -0.5, "La Nina", "Neutral"))
    phase = np.where(np.isnan(oni), None, phase)
    return pd.Series(phase, index=pd.DatetimeIndex(oni.time.values), name="phase")


def soi_from_global(msl_global, base=("1979", "2023")):
    """Station-style SOI (Tahiti - Darwin), from the GLOBAL pressure file.

    Note: the project notebook computed it from the box-only ERA5 file, which silently
    picked two points inside the Niño 3.4 box. Use this function instead.
    Available 1979-01 to 2023-03 only.
    """
    t = msl_global.sel(latitude=TAHITI["lat"], longitude=TAHITI["lon"], method="nearest")
    d = msl_global.sel(latitude=DARWIN["lat"], longitude=DARWIN["lon"], method="nearest")
    soi = monthly_standardized(t, base) - monthly_standardized(d, base)
    return (soi / soi.sel(time=slice(*base)).std()).rename("SOI")


def prepare_indices(ds, base):
    """All monthly indices used in the project, with anomalies relative to `base`.

    Returns a dict with:
      n34_anom : raw Niño 3.4 SST anomaly (°C)         -> features
      oni      : centred 3-month mean of n34_anom (°C) -> target only
      msl_box  : box-mean pressure anomaly (hPa)
      msl_grad : west-half minus east-half pressure anomaly (hPa)
    """
    n34 = area_weighted_mean(ds["sst"], **NINO34)
    n34_anom = monthly_anomaly(n34, base)
    msl_hpa = ds["msl"] / 100
    msl_box = monthly_anomaly(area_weighted_mean(msl_hpa, -5, 5, 190, 240), base)
    west = area_weighted_mean(msl_hpa, -5, 5, 190, 215)
    east = area_weighted_mean(msl_hpa, -5, 5, 215, 240)
    msl_grad = monthly_anomaly(west - east, base)
    return {"n34_anom": n34_anom, "oni": oni_from_anomaly(n34_anom),
            "msl_box": msl_box, "msl_grad": msl_grad}


# ---------------------------------------------------------------------------
# EOFs / PCA (Tutorial 08)
# ---------------------------------------------------------------------------
def compute_eofs(field, base, train_end, n_modes=3, coarsen=4, prefix="pc"):
    """EOFs of a (time, latitude, longitude) field, fitted on the TRAINING period only.

    Same method as Tutorial 08: monthly anomalies, sqrt(cos(lat)) weights,
    stack the grid, covariance matrix with np.cov, eigenvectors with np.linalg.eigh.
    The 0.25° field is first averaged to 1° (coarsen=4) to keep the covariance
    matrix small (about 500 x 500).

    Returns
      pcs  : DataFrame (time x n_modes), all months projected on the training EOFs,
             scaled to unit variance over the training period
      eofs : DataArray (mode, latitude, longitude), the spatial patterns
      frac : explained variance fraction of every mode (training period)
    """
    anom = monthly_anomaly(field, base)
    if coarsen > 1:
        anom = anom.coarsen(latitude=coarsen, longitude=coarsen, boundary="trim").mean()
    w = np.sqrt(np.cos(np.deg2rad(anom.latitude)))
    X = (anom * w).stack(space=("latitude", "longitude")).transpose("time", "space")
    X_train = X.sel(time=slice(None, train_end)).values

    lam, V = np.linalg.eigh(np.cov(X_train.T))
    order = np.argsort(lam)[::-1]
    lam, V = lam[order], V[:, order]

    # Sign convention: positive mode = positive mean anomaly over the box
    signs = np.sign(V[:, :n_modes].mean(axis=0))
    signs[signs == 0] = 1
    V = V[:, :n_modes] * signs

    pcs = X.values @ V / np.sqrt(lam[:n_modes])
    cols = [f"{prefix}{k + 1}" for k in range(n_modes)]
    pcs = pd.DataFrame(pcs, index=pd.DatetimeIndex(X.time.values), columns=cols)

    eofs = xr.DataArray(V.T, dims=("mode", "space"),
                        coords={"mode": np.arange(1, n_modes + 1), "space": X.space})
    eofs = eofs.unstack("space") / w
    return pcs, eofs, lam / lam.sum()


# ---------------------------------------------------------------------------
# Supervised dataset
# ---------------------------------------------------------------------------
def make_features(n34_anom, msl_box_anom=None, msl_grad_anom=None):
    """Features known at month t (one row per month).

    - n34_t, n34_tm1, n34_tm2 : raw Niño 3.4 anomaly now and 1-2 months ago
    - n34_tend3              : n34(t) - n34(t-3), the warming/cooling tendency
    - msl_box, msl_grad      : optional pressure features (box mean, west-minus-east)
    - month_sin, month_cos   : month of the year, so models can learn seasonality
    """
    s = n34_anom.to_series()
    X = pd.DataFrame(index=s.index)
    X["n34_t"] = s
    X["n34_tm1"] = s.shift(1)
    X["n34_tm2"] = s.shift(2)
    X["n34_tend3"] = s - s.shift(3)
    if msl_box_anom is not None:
        X["msl_box"] = msl_box_anom.to_series().reindex(X.index)
    if msl_grad_anom is not None:
        X["msl_grad"] = msl_grad_anom.to_series().reindex(X.index)
    m = X.index.month
    X["month_sin"] = np.sin(2 * np.pi * m / 12)
    X["month_cos"] = np.cos(2 * np.pi * m / 12)
    return X


def add_season_interactions(X, cols=("n34_t", "n34_tend3")):
    """Products feature x sin/cos(month).

    Lets LINEAR models use a different weight for each season of the year
    (needed to represent the spring predictability barrier). Trees do not need them.
    """
    X = X.copy()
    for c in cols:
        X[f"{c}_x_sin"] = X[c] * X["month_sin"]
        X[f"{c}_x_cos"] = X[c] * X["month_cos"]
    return X


def make_target(oni, lead):
    """Target y(t) = ONI(t + lead). Index stays at the ISSUE month t."""
    return oni.to_series().shift(-lead).rename(f"ONI_t+{lead}")


def make_dataset(X, oni, lead):
    """Align features and target for one lead time, dropping rows with missing values."""
    y = make_target(oni, lead)
    df = X.join(y, how="inner").dropna()
    return df[X.columns], df[y.name]


def time_split(X, y, train_end, test_start=None, test_end=None):
    """Chronological split. Never shuffle: consecutive months are correlated."""
    test_start = test_start or (pd.Timestamp(train_end) + pd.offsets.MonthBegin(1))
    tr = X.index <= pd.Timestamp(train_end)
    te = X.index >= pd.Timestamp(test_start)
    if test_end is not None:
        te &= X.index <= pd.Timestamp(test_end)
    return X[tr], X[te], y[tr], y[te]


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------
def persistence_forecast(X):
    """Baseline 1: the anomaly stays what it is now."""
    return X["n34_t"].values


def climatology_forecast(X):
    """Baseline 2: always normal (anomaly = 0)."""
    return np.zeros(len(X))


def evaluate(y_true, y_pred, name=""):
    """RMSE, correlation and skill score (1 - RMSE / RMSE of the climatology forecast)."""
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    rmse = float(np.sqrt(np.mean((y_true - y_pred) ** 2)))
    rmse_clim = float(np.sqrt(np.mean(y_true ** 2)))
    corr = float(np.corrcoef(y_true, y_pred)[0, 1]) if np.std(y_pred) > 0 else np.nan
    return {"model": name, "RMSE": rmse, "corr": corr, "skill": 1 - rmse / rmse_clim}
