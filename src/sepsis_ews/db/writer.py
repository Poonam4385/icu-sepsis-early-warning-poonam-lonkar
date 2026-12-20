from __future__ import annotations

import io
import re
from pathlib import Path

import pandas as pd
import psycopg

from sepsis_ews.logging_config import get_logger

log = get_logger(__name__)


def to_snake(name: str) -> str:
    special = {
        "O2Sat": "o2sat",
        "EtCO2": "etco2",
        "HCO3": "hco3",
        "FiO2": "fio2",
        "pH": "ph",
        "PaCO2": "paco2",
        "SaO2": "sao2",
        "TroponinI": "troponin_i",
        "ICULOS": "iculos",
        "HospAdmTime": "hosp_adm_time",
        "SepsisLabel": "sepsis_label",
    }
    if name in special:
        return special[name]
    if name.isupper():  # HR, SBP, MAP, BUN, WBC ...
        return name.lower()
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()  # BaseExcess -> base_excess


class PostgresWriter:
    def __init__(self, conninfo: str) -> None:
        self.conninfo = conninfo.replace("postgresql+psycopg://", "postgresql://")

    def copy_dataframe(
        self, df: pd.DataFrame, table: str, truncate: bool = True
    ) -> None:
        frame = df.rename(columns=to_snake)
        buffer = io.StringIO()
        frame.to_csv(buffer, index=False, header=False, na_rep="")
        buffer.seek(0)
        cols = ", ".join(frame.columns)
        with psycopg.connect(self.conninfo) as conn, conn.cursor() as cur:
            if truncate:
                cur.execute(f"TRUNCATE {table}")
            with cur.copy(
                f"COPY {table} ({cols}) FROM STDIN WITH (FORMAT csv, NULL '')"
            ) as cp:
                while data := buffer.read(1 << 20):
                    cp.write(data)
        log.info("Copied %s rows into %s", f"{len(frame):,}", table)

    def run_sql_file(self, path: Path) -> None:
        with psycopg.connect(self.conninfo, autocommit=True) as conn:
            conn.execute(path.read_text())
        log.info("Executed %s", path.name)
