from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

from sepsis_ews.config import PHYSIO_RANGES
from sepsis_ews.logging_config import get_logger

log = get_logger(__name__)


class PhysiologicalRangeValidator(BaseEstimator, TransformerMixin):
    """Replaces values outside plausible physiological ranges with NaN and fixes
    known unit problems. Stateless: learns nothing from the data, so it cannot leak."""

    def __init__(self, ranges: dict[str, tuple[float, float]] | None = None) -> None:
        self.ranges = ranges

    def fit(
        self, X: pd.DataFrame, y: pd.Series | None = None
    ) -> "PhysiologicalRangeValidator":
        self.ranges_ = self.ranges or PHYSIO_RANGES
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        X = X.copy()
        pct = X["FiO2"] > 1.0  # charted as % instead of fraction
        X.loc[pct, "FiO2"] = X.loc[pct, "FiO2"] / 100.0
        counts: dict[str, int] = {"FiO2_percent_fixed": int(pct.sum())}

        for col, (low, high) in self.ranges_.items():
            bad = X[col].notna() & ~X[col].between(low, high)
            counts[col] = int(bad.sum())
            X.loc[bad, col] = np.nan

        # Internally inconsistent blood pressure: SBP must exceed DBP, MAP must sit between
        bp_bad = (X["SBP"] <= X["DBP"]) | (X["MAP"] > X["SBP"]) | (X["MAP"] < X["DBP"])
        counts["BP_inconsistent"] = int(bp_bad.sum())
        X.loc[bp_bad, ["SBP", "MAP", "DBP"]] = np.nan

        self.counts_ = counts
        log.info("Artefacts set to NaN: %s", {k: v for k, v in counts.items() if v})
        return X
