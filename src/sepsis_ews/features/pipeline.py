from sklearn.pipeline import Pipeline

from sepsis_ews.cleaning.validator import PhysiologicalRangeValidator
from sepsis_ews.config import ID_COL, LABS, TARGET, VITALS
from sepsis_ews.features.transformers import (
    ClinicalScoreTransformer,
    ColumnDropper,
    PatientForwardFillImputer,
    RollingWindowTransformer,
)

ROLLING_COLS = [
    "HR",
    "O2Sat",
    "Temp",
    "SBP",
    "MAP",
    "Resp",
    "ShockIndex",
    "SF_Ratio",
    "NEWS2_proxy",
]


def build_feature_pipeline(window_h: int = 6) -> Pipeline:
    return Pipeline(
        [
            ("validate", PhysiologicalRangeValidator()),
            ("ffill_vitals", PatientForwardFillImputer(VITALS, limit_h=4)),
            ("ffill_labs", PatientForwardFillImputer(LABS, limit_h=24)),
            ("clinical_scores", ClinicalScoreTransformer()),
            ("rolling", RollingWindowTransformer(ROLLING_COLS, window_h=window_h)),
            ("drop_ids", ColumnDropper([ID_COL, "Unit1", "Unit2", TARGET])),
        ]
    )
