from pathlib import Path
from functools import lru_cache
import numpy as np, pandas as pd, sys, subprocess, tempfile
from sklearn.metrics import roc_auc_score, average_precision_score, roc_curve
from sklearn.linear_model import LogisticRegression
from evaluate_sepsis_score import compute_prediction_utility
from numba import njit

M = Path("reports/metrics")


@lru_cache(200000)
def utility(y, a):
    return compute_prediction_utility(
        np.frombuffer(y, "u1"), np.frombuffer(a, "u1"), check_errors=False
    )


def arrays(d):
    g = d.patient_id.factorize()[0]
    s = np.where(np.r_[True, np.diff(g) != 0])[0]
    y = d.SepsisLabel.to_numpy("u1")
    return g, s, y


def util(d, a):
    g, s, y = arrays(d)
    return np.array(
        [
            utility(r.tobytes(), t.tobytes())
            for r, t in zip(np.split(y, s[1:]), np.split(a.astype("u1"), s[1:]))
        ]
    )


def onset(d):
    return d.ICULOS.where(d.SepsisLabel == 1).groupby(d.patient_id).transform("min") + 6


def bounds(d):
    h = d.ICULOS - onset(d)
    return util(d, np.zeros(len(d))), util(d, h.between(-12, 3).values)


def stats(d, c, t):
    g, s, y = arrays(d)
    a = d[c].to_numpy() >= t
    e = a & np.r_[True, (~a[:-1]) | (np.diff(g) != 0)]
    return dict(
        threshold=t,
        sens=a[y == 1].mean(),
        spec=1 - a[y == 0].mean(),
        episodes=e.sum() * 24 / len(d),
        false_share=np.sum(np.maximum.reduceat(y, s)[g[e]] == 0) / max(e.sum(), 1),
    )


@njit
def boot(g, y, p, u, v, b):
    np.random.seed(42)
    n = len(u)
    out = np.empty((b, 4))
    for j in range(b):
        w = np.bincount(np.random.randint(0, n, n), minlength=n)
        tp = fp = ar = ap = hit = dt = df = 0.0
        for k in range(len(g)):
            z = w[g[k]]
            if y[k]:
                dt += z
                if p[k] >= 0:
                    hit += z
            else:
                df += z
            if k == len(g) - 1 or p[k] != p[k + 1]:
                ar += df * (tp + dt * 0.5)
                tp += dt
                fp += df
                if tp + fp:
                    ap += dt * tp / (tp + fp)
                dt = df = 0.0
        out[j, 0] = ar / (tp * fp)
        out[j, 1] = ap / tp
        out[j, 2] = (w * u).sum() / max((w * v).sum(), 1.0)
        out[j, 3] = hit / tp
    return out


def metrics(d, c, t, full=True):
    r = stats(d, c, t)
    g, s, y = arrays(d)
    p = d[c].values.astype(float)
    f, h, _ = roc_curve(y, p)
    a = p >= t
    on = onset(d)
    first = d.ICULOS.where(a).groupby(d.patient_id).min()
    l = (on.groupby(d.patient_id).first() - first).dropna()
    l = l[l >= 0]
    r.update(
        n=len(s),
        hours=len(y),
        septic=int(on.iloc[s].count()),
        prevalence=y.mean(),
        auc=roc_auc_score(y, p),
        AP=average_precision_score(y, p),
        sens90=h[f <= 0.1].max(),
        sens95=h[f <= 0.05].max(),
        brier=np.mean((p - y) ** 2),
        warned=len(l),
        lead=l.median(),
        q1=l.quantile(0.25),
        q3=l.quantile(0.75),
        strict=int((l > 0).sum()),
        window=int(l.between(0, 12).sum()),
    )
    if r["auc"] > 0.95:
        raise ValueError("Audit required")
    z = np.log(np.clip(p, 1e-7, 1) / np.clip(1 - p, 1e-7, 1))
    r["slope"] = LogisticRegression(C=1e6).fit(z[:, None], y).coef_[0, 0]
    u = v = np.ones(len(s))
    if full:
        zero, best = bounds(d)
        u = util(d, a) - zero
        v = best - zero
        r["utility"] = u.sum() / v.sum()
        if c == "LGB":
            l.to_csv(M / "leads.csv")
        with tempfile.TemporaryDirectory() as tmp:
            for folder in ["labels", "pred"]:
                (Path(tmp) / folder).mkdir()
            for i, (yy, pp, aa) in enumerate(
                zip(np.split(y, s[1:]), np.split(p, s[1:]), np.split(a, s[1:]))
            ):
                (Path(tmp) / "labels" / f"{i}.psv").write_text(
                    "SepsisLabel\n" + "\n".join(map(str, yy)) + "\n"
                )
                (Path(tmp) / "pred" / f"{i}.psv").write_text(
                    "PredictedProbability|PredictedLabel\n"
                    + "".join(f"{q}|{int(k)}\n" for q, k in zip(pp, aa))
                )
            dst = M / (c + "_official.psv")
            subprocess.run(
                [
                    sys.executable,
                    "scripts/evaluate_sepsis_score.py",
                    tmp + "/labels",
                    tmp + "/pred",
                    str(dst),
                ],
                check=True,
            )
            assert np.isclose(float(dst.read_text().split("|")[-1]), r["utility"])
    k = np.argsort(-p)
    ci = np.percentile(
        boot(g[k], y[k], p[k] - t, u, v, 1000 if full else 300), [2.5, 97.5], axis=0
    )
    for j, name in enumerate(["auc", "AP", "utility", "sens"]):
        if full or j != 2:
            r[name + "_low"], r[name + "_high"] = ci[:, j]
    return r


if __name__ == "__main__":
    d = pd.read_parquet("data/processed/scores.parquet")
    dev = d[d.fold != 0]
    test = d[d.fold == 0].copy()
    zero, best = bounds(dev)
    rec = {}
    for c in ["LGB", "LR", "NEWS"]:
        f, h, t = roc_curve(dev.SepsisLabel, dev[c])
        cap = t[f <= 0.1][-1]
        rows = []
        for a in sorted(set([cap] + [i / 100 for i in range(5, 96, 5)])):
            r = stats(dev, c, a)
            r["utility"] = (util(dev, dev[c].values >= a) - zero).sum() / (
                best - zero
            ).sum()
            rows.append(r)
        tab = pd.DataFrame(rows)
        tab.to_csv(M / (c + "_trade.csv"), index=False)
        if c == "LGB":
            tab = tab[tab.threshold != cap]
        rec[c] = tab[tab.spec >= 0.90].sort_values("utility").iloc[-1].threshold
        print(c, cap, rec[c], flush=True)
    pd.Series(rec).to_json(M / "cutoffs.json", double_precision=15)
    res = {}
    for c, t in rec.items():
        res[c] = metrics(test, c, t)
        print(c, res[c], flush=True)
        pd.DataFrame(res).T.to_csv(M / "results.csv")
    pd.DataFrame(res).T.to_json(M / "metrics.json", orient="index", indent=2)
    test["AgeGroup"] = pd.cut(
        test.Age,
        [0, 45, 65, 80, 200],
        right=False,
        labels=["18-44", "45-64", "65-79", "80+"],
    )
    test["Unit"] = np.select(
        [test.Unit1 == 1, test.Unit2 == 1], ["MICU", "SICU"], "Unknown"
    )
    test["Sex"] = test.Gender.map({1: "Male", 0: "Female"})
    pd.DataFrame(
        {
            k: metrics(z, "LGB", rec["LGB"], False)
            for c in ["AgeGroup", "Sex", "Unit"]
            for k, z in test.groupby(c, observed=True)
        }
    ).T.to_csv(M / "audit.csv")
