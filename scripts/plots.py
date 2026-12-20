from sepsis_ews.viz.eda import *
from sepsis_ews.models.train import inputs, F, P
from sklearn.metrics import roc_curve, precision_recall_curve
from sklearn.calibration import calibration_curve
from sklearn.model_selection import train_test_split
from assess import onset, M
import shap

d = pd.read_parquet(P / "scores.parquet").query("fold==0")
y = d.SepsisLabel
f, ax = plt.subplots(1, 2, figsize=(10, 4))
for c in ["LGB", "LR", "NEWS"]:
    a, b, _ = roc_curve(y, d[c])
    ax[0].plot(a, b, label=c)
    a, b, _ = precision_recall_curve(y, d[c])
    ax[1].plot(b, a, label=c)
ax[1].axhline(y.mean(), ls=":", color="gray", label="Prevalence")
ax[0].set(xlabel="False positive rate", ylabel="Sensitivity")
ax[1].set(xlabel="Recall", ylabel="Precision")
for a in ax:
    a.legend()
save(7)
for c in ["LGB", "LR", "NEWS"]:
    a, b = calibration_curve(y, d[c], n_bins=10, strategy="quantile")
    plt.plot(b, a, "o-", label=f"{c}   Brier {np.mean((y - d[c]) ** 2):.4f}")
plt.plot([0, 0.6], [0, 0.6], ":", color="gray")
plt.legend()
plt.xlabel("Mean forecast")
plt.ylabel("Observed positive fraction")
save(8)
m = pd.read_csv(M / "LGB_trade.csv")
plt.plot(m.threshold, m.sens, "o-", label="Sensitivity")
plt.plot(m.threshold, m.episodes, "o-", label="Episodes / patient-day")
plt.axvline(0.05, color="gray", ls="--")
plt.legend()
plt.xlabel("Development threshold")
save(9)
on = onset(d)
lead = on - d.ICULOS.where(d.LGB >= 0.05).groupby(d.patient_id).transform("min")
l = lead[lead >= 0].groupby(d.patient_id).first()
plt.hist(l, bins=np.arange(-0.5, l.max() + 1.5), color="#007d79")
plt.axvline(12, color="#bf6615", ls="--")
plt.xlabel("First alert to estimated onset (hours)")
plt.ylabel("Stays")
save(10)
_, x = inputs()
v = np.vstack([np.load(i) for i in P.glob("shap*.npy")])
v = pd.DataFrame(v[:, 1:], index=v[:, 0].astype(int)).loc[d.index]
ids = train_test_split(d.index, train_size=20000, random_state=42, stratify=y)[0]


def explain(ix):
    return shap.Explanation(
        values=v.loc[ix].values[:, :-1],
        base_values=v.loc[ix].values[:, -1],
        data=x.loc[ix].values,
        feature_names=F,
    )


e = explain(ids)
np.random.seed(42)
shap.plots.beeswarm(e, max_display=20, show=False)
save("11a")
shap.plots.bar(e, max_display=20, show=False)
save("11b")
top = pd.Series(abs(e.values).mean(axis=0), index=F).nlargest(15)
top.to_csv(M / "drivers.csv")
cases = []
for i, b in enumerate(
    [
        lead.between(4, 8) & (d.LGB >= 0.05) & (on - d.ICULOS == lead),
        on.isna() & (d.LGB >= 0.05),
        lead.fillna(-1).lt(0) & (on == d.ICULOS),
    ]
):
    j = d[b].index[0]
    a = explain([j])[0]
    shap.plots.waterfall(a, max_display=9, show=False)
    save("12" + "abc"[i])
    cases.append(
        [
            d.patient_id[j],
            d.ICULOS[j],
            on[j],
            d.LGB[j],
            *[f"{F[k]} {a.values[k]:+.2f}" for k in np.argsort(-abs(a.values))[:3]],
        ]
    )
pd.DataFrame(cases, columns="id hour onset risk first second third".split()).to_csv(
    M / "cases.csv", index=False
)
