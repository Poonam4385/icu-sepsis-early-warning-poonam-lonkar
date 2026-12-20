from __future__ import annotations

from pathlib import Path

import pandas as pd

from sepsis_ews.config import DEMOGRAPHICS, ID_COL, LABS, TARGET, TIME_COL, VITALS
from sepsis_ews.exceptions import DataIngestionError, SchemaValidationError
from sepsis_ews.logging_config import get_logger

log = get_logger(__name__)
EXPECTED_COLUMNS = VITALS + LABS + DEMOGRAPHICS + [TARGET]


def downcast(df: pd.DataFrame) -> pd.DataFrame:
    """float64 -> float32 and small integers -> int8/int16 (roughly halves memory)."""
    float_cols = df.select_dtypes("float64").columns
    df[float_cols] = df[float_cols].astype("float32")
    for col in (TIME_COL, TARGET):
        df[col] = pd.to_numeric(df[col], downcast="integer")
    return df


class PatientDataLoader:
    """Loads the Kaggle 'Prediction of Sepsis' CSV in chunks with dtype downcasting."""

    def __init__(
        self,
        raw_dir: Path,
        file_name: str,
        id_column: str = "Patient_ID",
        chunksize: int = 250_000,
    ) -> None:
        self.path = raw_dir / file_name  # use the exact CSV name you downloaded
        self.id_column = id_column  # check the header on Day 1
        self.chunksize = chunksize

    def load(self) -> pd.DataFrame:
        if not self.path.exists():
            raise DataIngestionError(
                f"{self.path} not found - download it from Kaggle first"
            )
        chunks: list[pd.DataFrame] = []
        for i, chunk in enumerate(
            pd.read_csv(self.path, chunksize=self.chunksize), start=1
        ):
            before = chunk.memory_usage(deep=True).sum()
            chunks.append(downcast(chunk))
            log.info(
                "Chunk bytes %d -> %d", before, chunk.memory_usage(deep=True).sum()
            )
            log.info("Chunk %d loaded (%s rows)", i, f"{len(chunk):,}")
        df = pd.concat(chunks, ignore_index=True)
        if self.id_column not in df.columns:
            raise SchemaValidationError(
                f"Patient id column '{self.id_column}' not in file header"
            )
        df = df.rename(columns={self.id_column: ID_COL})
        df[ID_COL] = df[ID_COL].astype(str)
        return self._validate(df)

    def _validate(self, df: pd.DataFrame) -> pd.DataFrame:
        missing = sorted(set(EXPECTED_COLUMNS) - set(df.columns))
        if missing:
            raise SchemaValidationError(f"Missing expected columns: {missing}")
        dupes = int(df.duplicated([ID_COL, TIME_COL]).sum())
        if dupes:
            log.warning("Dropping %d duplicate (patient, hour) rows", dupes)
            df = df.drop_duplicates([ID_COL, TIME_COL])
        df = df[[ID_COL, *EXPECTED_COLUMNS]]  # drop index or extra columns in the file
        df = df.sort_values([ID_COL, TIME_COL], kind="stable").reset_index(drop=True)
        log.info(
            "Loaded %s rows | %s patients | positive-hour rate %.4f | %.0f MB",
            f"{len(df):,}",
            f"{df[ID_COL].nunique():,}",
            df[TARGET].mean(),
            df.memory_usage(deep=True).sum() / 1e6,
        )
        return df
