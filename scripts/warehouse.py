"""Run against a dedicated, stopped PG16 cluster using the standalone backend."""

import os, sys, subprocess, re
from pathlib import Path
import pandas as pd
from sepsis_ews.db.writer import to_snake

out = Path("reports/evidence").absolute()


def sql(n):
    return next(Path("sql").glob(f"{n:02}*")).read_text()


def run(q, name):
    q = " ".join(re.sub("--[^\n]*", "", q).split())
    r = subprocess.run(
        [
            os.environ["POSTGRES"],
            "--single",
            "-D",
            os.environ["PGDATA"],
            "-c",
            "work_mem=160MB",
            "postgres",
        ],
        input=q + "\n",
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    print(name, r.stdout[-850:], flush=True)
    if "ERROR:" in r.stdout or r.returncode:
        raise RuntimeError(r.stdout[:1200])
    (out / (name + ".txt")).write_text(r.stdout)


def export(q, n):
    return f"COPY ({q.strip().rstrip(';')}) TO '{out}/{n}.csv' CSV HEADER;"


def load(d, t):
    path = Path("data/interim/temp.csv").absolute()
    d.to_csv(path, index=False, header=False)
    run(f"COPY {t} ({','.join(d.columns)}) FROM '{path}' CSV;", "copy_" + t)
    path.unlink()


if sys.argv[1] == "base":
    d = pd.read_parquet("data/interim/clean.parquet").rename(columns=to_snake)
    for c in ["unit1", "unit2", "gender"]:
        d[c] = d[c].astype("Int16")
    run(sql(1), "schema")
    load(d, "staging.hourly_raw")
    run(sql(2), "reconcile")
    for i in [3, 4, 6, 7]:
        run(
            export(sql(i).strip().rstrip(";") + " LIMIT 20", f"Q{i - 2}"),
            "sample" + str(i),
        )
    for i in [3, 5]:
        q = sql(i).split(" AS\n", 1)[-1].split(";")[0] if i == 5 else sql(i)
        for flag in ["off", "on"]:
            run(
                f"SET enable_indexscan={flag}; SET enable_indexonlyscan={flag}; SET enable_bitmapscan={flag}; EXPLAIN (ANALYZE,BUFFERS) "
                + q
                + ";",
                f"plan{i - 2}_{flag}",
            )
    run(
        sql(5)
        + export(
            "select * from analytics.mv_patient_hour_flags order by 1,2 limit 20", "Q3"
        ),
        "flags",
    )
else:
    load(pd.read_parquet("data/processed/risk.parquet"), "clinical.risk_predictions")
    run(export(sql(8), "Q6"), "burden")
    run(sql(9), "views")
    run(
        export(
            "select * from analytics.mv_threshold_performance order by 1", "thresholds"
        )
        + export(
            "select * from analytics.mv_triage_board where icu_los_hour in (12,24) order by icu_los_hour,risk_probability desc",
            "board",
        ),
        "board",
    )
