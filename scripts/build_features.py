import pandas as pd, numpy as np
from sepsis_ews.features.pipeline import build_feature_pipeline

d = pd.read_parquet("data/interim/clean.parquet")
d[
    ["patient_id", "ICULOS", "SepsisLabel", "Age", "Gender", "Unit1", "Unit2"]
].to_parquet("data/processed/index.parquet")
for i, ids in enumerate(np.array_split(d.patient_id.unique(), 12)):
    x = d[d.patient_id.isin(ids)]
    f = build_feature_pipeline()[1:].fit_transform(x).astype("float32")
    assert x.index.equals(f.index)
    print(i, f.shape, flush=True)
    f.to_parquet(f"data/processed/X{i:02}.parquet")
