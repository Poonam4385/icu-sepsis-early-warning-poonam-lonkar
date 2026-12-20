from sepsis_ews.models.train import *

_, x = inputs()
d = pd.read_parquet(P / "scores.parquet")
assert d.board.notna().all()
chunks = []
for i in range(5):
    m = lgb.Booster(model_file="models/m%d.txt" % (10 + i if i else 0))
    ids = np.where(d.fold == i)[0]
    for b in np.array_split(ids, 7):
        v = m.predict(x.iloc[b], pred_contrib=True, num_threads=5)
        if not i:
            np.save(P / f"shap{b[0]}.npy", np.c_[b, v])
        z = np.argsort(-np.abs(v[:, :-1]), axis=1)[:, :3]
        a = d.iloc[b][["patient_id", "ICULOS", "fold", "board"]].copy()
        a.columns = ["patient_id", "icu_los_hour", "cv_fold", "risk_probability"]
        a["model_version"] = "lgbm_v1"
        for j in range(3):
            a[f"driver_{j + 1}"] = np.array(F)[z[:, j]]
            a[f"driver_{j + 1}_shap"] = v[np.arange(len(b)), z[:, j]]
        chunks.append(a)
    print(i, flush=True)
pd.concat(chunks).sort_index().to_parquet(P / "risk.parquet")
