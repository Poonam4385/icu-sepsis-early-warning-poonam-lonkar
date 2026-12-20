from pathlib import Path
from sepsis_ews.io.loader import PatientDataLoader
from sepsis_ews.cleaning.validator import PhysiologicalRangeValidator
import json

d = PatientDataLoader(Path("data/raw"), "Dataset.csv").load()
print(
    d.groupby("patient_id").ICULOS.diff().value_counts(),
    d.groupby("patient_id").ICULOS.min().value_counts(),
)
print(
    "1 CSV",
    len(d),
    d.patient_id.nunique(),
    d.groupby("patient_id").SepsisLabel.max().sum(),
    d.SepsisLabel.sum(),
    d.ICULOS.max(),
)
v = PhysiologicalRangeValidator()
x = v.fit_transform(d)
Path("reports/metrics/artefacts.json").write_text(json.dumps(v.counts_, indent=2))
x.to_parquet("data/interim/clean.parquet")
