from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve

from sepsis_ews.config import ID_COL, TARGET, TIME_COL


def sensitivity_at_specificity(
    y_true, y_prob, target_spec: float = 0.90
) -> tuple[float, float]:
    """Highest sensitivity achievable while specificity >= target. Returns (sensitivity, threshold)."""
    fpr, tpr, thr = roc_curve(y_true, y_prob)
    ok = (1 - fpr) >= target_spec
    idx = int(np.argmax(np.where(ok, tpr, -1)))
    return float(tpr[idx]), float(thr[idx])


def lead_times(df: pd.DataFrame, prob_col: str, threshold: float) -> pd.Series:
    """Hours between the first alert and clinical onset for septic patients warned by onset."""
    onset = df.loc[df[TARGET].eq(1)].groupby(ID_COL)[TIME_COL].min() + 6
    first_alert = df.loc[df[prob_col].ge(threshold)].groupby(ID_COL)[TIME_COL].min()
    lead = (onset - first_alert.reindex(onset.index)).dropna()
    return lead[lead >= 0]


def alert_burden(df: pd.DataFrame, prob_col: str, threshold: float) -> dict[str, float]:
    alert = df[prob_col].ge(threshold)
    prev = alert.groupby(df[ID_COL]).shift(fill_value=False)
    new_episode = alert & ~prev
    ever_septic = df.groupby(ID_COL)[TARGET].transform("max").eq(1)
    return {
        "alert_episodes_per_patient_day": float(new_episode.sum() * 24 / len(df)),
        "pct_episodes_never_septic": float(
            100 * new_episode[~ever_septic].sum() / max(new_episode.sum(), 1)
        ),
    }


def bootstrap_ci(
    df: pd.DataFrame,
    prob_col: str,
    metric=average_precision_score,
    n_boot: int = 1000,
    seed: int = 42,
) -> tuple[float, float, float]:
    """95% CI by resampling PATIENTS (not rows), respecting within-patient correlation."""
    rng = np.random.default_rng(seed)
    patients = df[ID_COL].unique()
    by_patient = {pid: g for pid, g in df.groupby(ID_COL)}
    stats = []
    for _ in range(n_boot):
        sample = pd.concat(
            [by_patient[p] for p in rng.choice(patients, size=len(patients))]
        )
        if sample[TARGET].nunique() == 2:
            stats.append(metric(sample[TARGET], sample[prob_col]))
    point = metric(df[TARGET], df[prob_col])
    return (
        float(point),
        float(np.percentile(stats, 2.5)),
        float(np.percentile(stats, 97.5)),
    )
