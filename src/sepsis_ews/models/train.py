from pathlib import Path
import pandas as pd, numpy as np, lightgbm as lgb, optuna, joblib
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.metrics import average_precision_score
from .splitting import patient_level_folds

P = Path("data/processed")
F = "ICULOS Age Gender HospAdmTime HR O2Sat Temp SBP MAP DBP Resp FiO2 Lactate WBC Creatinine Platelets Glucose BUN Hgb Potassium pH ShockIndex SF_Ratio NEWS2_proxy SIRS_count qSOFA_proxy".split()
F += [
    c + "_" + s
    for c in "HR Temp Resp MAP O2Sat SBP ShockIndex NEWS2_proxy".split()
    for s in ["mean_6h", "std_6h", "delta_6h"]
]
F += [
    c + "_" + s
    for c in "Temp HR Lactate WBC Platelets FiO2 Glucose Creatinine EtCO2".split()
    for s in ["hrs_since", "n_meas", "measured"]
]


def inputs():
    d = pd.read_parquet(P / "index.parquet")
    X = pd.concat([pd.read_parquet(f, columns=F) for f in sorted(P.glob("X*.parquet"))])
    assert X.index.equals(d.index)
    return d, X


def folds(d, n=5):
    a = d.groupby("patient_id", sort=False).SepsisLabel.max().reset_index()
    for i, (tr, va) in enumerate(patient_level_folds(a.SepsisLabel, a.patient_id, n)):
        print(i, len(tr), len(va), "overlap=0", flush=True)
        yield np.where(d.patient_id.isin(a.patient_id.iloc[va]))[0]


def model(**kw):
    return lgb.LGBMClassifier(
        **kw,
        random_state=42,
        n_jobs=5,
        max_bin=63,
        verbosity=-1,
        force_col_wise=True,
        min_child_samples=160,
    )


def tune():
    d, X = inputs()
    for i, b in enumerate(folds(d)):
        d.loc[b, "fold"] = i
    d.fold = d.fold.astype(int)
    d.to_parquet(P / "folds.parquet")
    a = d[d.fold != 0].groupby("patient_id").SepsisLabel.max()
    ids = train_test_split(a.index, train_size=15000, stratify=a, random_state=42)[0]
    t = d[d.patient_id.isin(ids)]
    x = X.loc[t.index]
    y = t.SepsisLabel
    splits = list(folds(t, 3))

    def objective(trial):
        params = dict(
            num_leaves=trial.suggest_categorical("num_leaves", [7, 12]),
            learning_rate=trial.suggest_categorical("learning_rate", [0.09, 0.15]),
            scale_pos_weight=trial.suggest_categorical("scale_pos_weight", [1, 5]),
            n_estimators=40,
        )
        scores = []
        for b in splits:
            a = np.setdiff1d(np.arange(len(t)), b)
            m = model(**params).fit(x.iloc[a], y.iloc[a])
            scores.append(
                average_precision_score(y.iloc[b], m.predict_proba(x.iloc[b])[:, 1])
            )
        return np.mean(scores)

    s = optuna.create_study(
        direction="maximize",
        sampler=optuna.samplers.GridSampler(
            dict(
                num_leaves=[7, 12], learning_rate=[0.09, 0.15], scale_pos_weight=[1, 5]
            ),
            seed=42,
        ),
    )
    s.optimize(objective, n_trials=8)
    s.trials_dataframe().to_csv("reports/metrics/tuning.csv")
    joblib.dump(s, "models/study.pkl")
    for name, func in [
        ("history", optuna.visualization.plot_optimization_history),
        ("importance", optuna.visualization.plot_param_importances),
    ]:
        func(s).write_html("reports/evidence/" + name + ".html", include_plotlyjs="cdn")


def train():
    _, x = inputs()
    d = pd.read_parquet(P / "folds.parquet")
    params = joblib.load("models/study.pkl").best_params
    d["NEWS"] = x.NEWS2_proxy / 20
    y = d.SepsisLabel
    for i in [1, 2, 3, 4, 0, 11, 12, 13, 14]:
        # Internal validation excludes locked patients. Separate models serve dashboard.
        a = (d.fold != i % 10) & ((d.fold != 0) | (i >= 10))
        b = d.fold == i % 10
        print("fit", i, a.sum(), b.sum(), flush=True)
        m = model(**params, n_estimators=80).fit(x[a], y[a])
        m.booster_.save_model("models/m%d.txt" % i)
        p = m.predict_proba(x[b])[:, 1]
        w = params["scale_pos_weight"]
        d.loc[b, "LGB" if i < 10 else "board"] = p / (w - (w - 1) * p)
        if i == 0:
            d.loc[b, "board"] = p / (w - (w - 1) * p)
        if i < 10:
            lr = make_pipeline(
                SimpleImputer(strategy="median"),
                StandardScaler(),
                LogisticRegression(max_iter=130, tol=0.0002),
            )
            lr.fit(x.loc[a, F[:26]], y[a])
            d.loc[b, "LR"] = lr.predict_proba(x.loc[b, F[:26]])[:, 1]
            if i == 0:
                joblib.dump(lr, "models/lr.pkl")
        d.to_parquet(P / "scores.parquet")
