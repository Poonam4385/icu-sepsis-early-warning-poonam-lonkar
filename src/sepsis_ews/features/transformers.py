from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

from sepsis_ews.config import ID_COL, TIME_COL
from sepsis_ews.exceptions import SchemaValidationError


def _assert_sorted(X: pd.DataFrame) -> None:
    """Row order must be (patient, hour). Group operations rely on it and the labels y
    are aligned to it, so we never re-sort inside a transformer."""
    same_patient = X[ID_COL].eq(X[ID_COL].shift())
    if (same_patient & X[TIME_COL].diff().le(0)).any():
        raise SchemaValidationError("Rows must be sorted by patient_id, ICULOS")


class PatientForwardFillImputer(BaseEstimator, TransformerMixin):
    """Forward-fills within each patient's stay (never backward, never across patients),
    up to limit_h hours, and adds informative-missingness features."""

    def __init__(
        self, columns: list[str], limit_h: int = 24, add_indicators: bool = True
    ) -> None:
        self.columns = columns
        self.limit_h = limit_h
        self.add_indicators = add_indicators

    def fit(
        self, X: pd.DataFrame, y: pd.Series | None = None
    ) -> "PatientForwardFillImputer":
        return self  # stateless

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        _assert_sorted(X)
        X = X.copy()
        pid = X[ID_COL]
        extra: dict[str, pd.Series] = {}
        if self.add_indicators:
            for col in self.columns:
                measured = X[col].notna()
                last_hour = X[TIME_COL].where(measured).groupby(pid).ffill()
                extra[f"{col}_measured"] = measured.astype("int8")
                extra[f"{col}_hrs_since"] = (X[TIME_COL] - last_hour).astype(
                    "float32"
                )  # NaN = never
                extra[f"{col}_n_meas"] = measured.groupby(pid).cumsum().astype("int16")
        X[self.columns] = X.groupby(ID_COL, sort=False)[self.columns].ffill(
            limit=self.limit_h
        )
        return pd.concat([X, pd.DataFrame(extra, index=X.index)], axis=1)


def _news2_proxy(X: pd.DataFrame) -> pd.Series:
    """NEWS2 without the consciousness component (not available in this dataset)."""

    def band(s: pd.Series, conds: list, scores: list) -> np.ndarray:
        return np.select([c(s) for c in conds], scores, default=0)

    resp = band(
        X["Resp"],
        [
            lambda s: s <= 8,
            lambda s: s <= 11,
            lambda s: s <= 20,
            lambda s: s <= 24,
            lambda s: s >= 25,
        ],
        [3, 1, 0, 2, 3],
    )
    spo2 = band(
        X["O2Sat"], [lambda s: s <= 91, lambda s: s <= 93, lambda s: s <= 95], [3, 2, 1]
    )
    oxygen = np.where(X["FiO2"] > 0.21, 2, 0)
    sbp = band(
        X["SBP"],
        [
            lambda s: s <= 90,
            lambda s: s <= 100,
            lambda s: s <= 110,
            lambda s: s <= 219,
            lambda s: s >= 220,
        ],
        [3, 2, 1, 0, 3],
    )
    hr = band(
        X["HR"],
        [
            lambda s: s <= 40,
            lambda s: s <= 50,
            lambda s: s <= 90,
            lambda s: s <= 110,
            lambda s: s <= 130,
            lambda s: s >= 131,
        ],
        [3, 1, 0, 1, 2, 3],
    )
    temp = band(
        X["Temp"],
        [
            lambda s: s <= 35.0,
            lambda s: s <= 36.0,
            lambda s: s <= 38.0,
            lambda s: s <= 39.0,
            lambda s: s >= 39.1,
        ],
        [3, 1, 0, 1, 2],
    )
    return pd.Series(
        resp + spo2 + oxygen + sbp + hr + temp, index=X.index, dtype="int16"
    )


class ClinicalScoreTransformer(BaseEstimator, TransformerMixin):
    """Vectorised physiological ratios and bedside score proxies (row-wise, stateless)."""

    def fit(
        self, X: pd.DataFrame, y: pd.Series | None = None
    ) -> "ClinicalScoreTransformer":
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        X = X.copy()
        X["ShockIndex"] = X["HR"] / X["SBP"].replace(0, np.nan)
        X["PulsePressure"] = X["SBP"] - X["DBP"]
        X["SF_Ratio"] = X["O2Sat"] / X["FiO2"].fillna(
            0.21
        )  # SpO2/FiO2 (no PaO2 in data)
        X["SaO2_FiO2"] = X["SaO2"] / X["FiO2"].fillna(0.21)
        X["BUN_Creatinine"] = X["BUN"] / X["Creatinine"]
        X["qSOFA_proxy"] = X["Resp"].ge(22).astype("int8") + X["SBP"].le(100).astype(
            "int8"
        )
        X["SIRS_count"] = (
            ((X["Temp"] > 38) | (X["Temp"] < 36)).astype("int8")
            + (X["HR"] > 90).astype("int8")
            + ((X["Resp"] > 20) | (X["PaCO2"] < 32)).astype("int8")
            + ((X["WBC"] > 12) | (X["WBC"] < 4)).astype("int8")
        )
        X["NEWS2_proxy"] = _news2_proxy(X)
        return X


class RollingWindowTransformer(BaseEstimator, TransformerMixin):
    """Trailing within-patient window statistics and deltas. Uses the current and
    previous hours only, so no future information can enter a feature."""

    def __init__(self, columns: list[str], window_h: int = 6) -> None:
        self.columns = columns
        self.window_h = window_h

    def fit(
        self, X: pd.DataFrame, y: pd.Series | None = None
    ) -> "RollingWindowTransformer":
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        _assert_sorted(X)
        g = X.groupby(ID_COL, sort=False)[self.columns]
        w = self.window_h
        roll = g.rolling(w, min_periods=1).agg(["mean", "std", "min", "max"])
        roll.columns = [f"{c}_{stat}_{w}h" for c, stat in roll.columns]
        roll = roll.reset_index(level=0, drop=True).loc[X.index].astype("float32")
        delta_1h = (X[self.columns] - g.shift(1)).add_suffix("_delta_1h")
        delta_wh = (X[self.columns] - g.shift(w)).add_suffix(f"_delta_{w}h")
        return pd.concat([X, roll, delta_1h, delta_wh], axis=1)


class ColumnDropper(BaseEstimator, TransformerMixin):
    def __init__(self, columns: list[str]) -> None:
        self.columns = columns

    def fit(self, X: pd.DataFrame, y: pd.Series | None = None) -> "ColumnDropper":
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        return X.drop(columns=[c for c in self.columns if c in X.columns])
