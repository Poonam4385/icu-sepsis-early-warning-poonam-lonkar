from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from sepsis_ews.exceptions import LeakageError


def patient_level_folds(
    y: pd.Series, groups: pd.Series, n_splits: int = 5, seed: int = 42
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Every hour of a patient lands in the same fold; folds keep a similar share
    of positive hours."""
    sgkf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    folds = list(sgkf.split(np.zeros(len(y)), y, groups))
    for train_idx, test_idx in folds:
        assert_no_patient_overlap(groups.iloc[train_idx], groups.iloc[test_idx])
    return folds


def assert_no_patient_overlap(train_groups: pd.Series, test_groups: pd.Series) -> None:
    overlap = set(train_groups) & set(test_groups)
    if overlap:
        raise LeakageError(f"{len(overlap)} patients appear in both train and test")
