from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

VITALS: list[str] = ["HR", "O2Sat", "Temp", "SBP", "MAP", "DBP", "Resp", "EtCO2"]
LABS: list[str] = [
    "BaseExcess",
    "HCO3",
    "FiO2",
    "pH",
    "PaCO2",
    "SaO2",
    "AST",
    "BUN",
    "Alkalinephos",
    "Calcium",
    "Chloride",
    "Creatinine",
    "Bilirubin_direct",
    "Glucose",
    "Lactate",
    "Magnesium",
    "Phosphate",
    "Potassium",
    "Bilirubin_total",
    "TroponinI",
    "Hct",
    "Hgb",
    "PTT",
    "WBC",
    "Fibrinogen",
    "Platelets",
]
DEMOGRAPHICS: list[str] = ["Age", "Gender", "Unit1", "Unit2", "HospAdmTime", "ICULOS"]
TARGET, ID_COL, TIME_COL = "SepsisLabel", "patient_id", "ICULOS"

# Plausible adult ICU ranges. Values outside are treated as sensor or entry artefacts.
PHYSIO_RANGES: dict[str, tuple[float, float]] = {
    "HR": (20, 300),
    "O2Sat": (50, 100),
    "Temp": (25, 45),
    "SBP": (40, 300),
    "MAP": (20, 250),
    "DBP": (10, 200),
    "Resp": (4, 80),
    "EtCO2": (5, 100),
    "FiO2": (0.21, 1.0),
    "pH": (6.5, 8.0),
    "PaCO2": (10, 150),
    "SaO2": (30, 100),
    "Lactate": (0.1, 30),
    "Creatinine": (0.1, 25),
    "Platelets": (1, 2000),
    "WBC": (0.1, 300),
    "Bilirubin_total": (0.1, 60),
    "Glucose": (10, 2000),
}


@dataclass(frozen=True)
class Settings:
    raw_dir: Path = Path("data/raw")
    interim_dir: Path = Path("data/interim")
    processed_dir: Path = Path("data/processed")
    db_url: str = field(default_factory=lambda: os.environ["ICU_DB_URL"])
    random_state: int = 42
    tuning_cohort_patients: int = 18_000
    rolling_window_h: int = 6
    vital_ffill_limit_h: int = 4
    lab_ffill_limit_h: int = 24
