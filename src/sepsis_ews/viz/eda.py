import numpy as np, pandas as pd, matplotlib.pyplot as plt, json
from sepsis_ews.config import VITALS, LABS
from pathlib import Path

plt.rcParams.update(
    {
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.prop_cycle": plt.cycler(color=["#007d79", "#5268ac", "#c25d20"]),
        "font.size": 10,
        "text.color": "#15354a",
        "axes.edgecolor": "#b9c8d1",
    }
)
O = Path("reports/figures")


def save(n):
    plt.tight_layout()
    plt.savefig(O / f"F{n}.png", dpi=155, bbox_inches="tight")
    plt.close()


def eda():
    d = pd.read_parquet("data/interim/clean.parquet")
    pid = d.patient_id
    y = d.SepsisLabel
    h = d.ICULOS
    onset = h[y == 1].groupby(pid).min() + 6
    f, ax = plt.subplots(1, 2, figsize=(9, 3))
    for a, s, title in zip(
        ax, [y.groupby(pid).max(), y], ["ICU stays", "Patient-hours · log scale"]
    ):
        b = a.bar(
            ["Negative", "Positive"], s.value_counts(), color=["#496683", "#007d79"]
        )
        if a == ax[1]:
            a.set_yscale("log")
        a.bar_label(b, labels=[f"{v:,}  ({v / len(s):.2%})" for v in s.value_counts()])
        a.set_title(title, pad=16)
    save(1)
    t = h - pid.map(onset)
    ref = (
        d[t.isna()]
        .groupby("patient_id")
        .sample(1, random_state=42)
        .set_index("patient_id")
        .ICULOS
    )
    u = h - pid.map(ref)
    f, ax = plt.subplots(2, 3, figsize=(10, 5))
    for a, c in zip(ax.flat, ["HR", "MAP", "Resp", "Temp", "O2Sat", "Lactate"]):
        for i, r in enumerate([t, u]):
            b = r.between(-12, 0)
            m = d.loc[b, c].groupby(r[b]).quantile([0.25, 0.5, 0.75]).unstack()
            a.plot(m.index, m[0.5], label=["Septic", "Reference"][i])
            if not i:
                a.fill_between(m.index, m[0.25], m[0.75], alpha=0.15)
        a.axvline(-6, ls=":", color="gray")
        a.set_title(c)
    ax[0, 0].legend(fontsize=8)
    save(2)
    b = t.between(-24, 0)
    m = d.loc[b, LABS].notna().groupby(t[b]).mean().T
    m.columns = m.columns.astype(int)
    m["Never"] = d.loc[t.isna(), LABS].notna().mean()
    plt.figure(figsize=(9, 6))
    plt.imshow(m * 100, cmap="GnBu", aspect="auto")
    plt.yticks(range(26), LABS, fontsize=8)
    plt.xticks(range(26), m.columns, rotation=90, fontsize=8)
    plt.colorbar(label="% measured")
    save(3)
    m = d[
        VITALS + ["Lactate", "Creatinine", "Platelets", "WBC", "Glucose", "BUN"]
    ].corr(method="spearman")
    plt.figure(figsize=(7, 5))
    plt.imshow(
        m.mask(np.triu(np.ones(m.shape), 1).astype(bool)),
        cmap="RdBu_r",
        vmin=-1,
        vmax=1,
    )
    plt.xticks(range(len(m)), m.columns, rotation=90)
    plt.yticks(range(len(m)), m.columns)
    plt.colorbar()
    save(4)
    f, ax = plt.subplots(2, 1, figsize=(9, 4))
    ax[0].hist(onset, bins=60)
    ax[0].set_title("Estimated onset by ICU hour · stays")
    b = h <= 72
    m = (
        y[b]
        .groupby(
            [
                np.select(
                    [d.Unit1[b] == 1, d.Unit2[b] == 1], ["MICU", "SICU"], "Unknown"
                ),
                h[b],
            ]
        )
        .mean()
        .unstack()
    )
    a = ax[1]
    im = a.imshow(m * 100, aspect="auto", extent=[0.5, 72.5, 2.5, -0.5], cmap="GnBu")
    a.set_yticks(range(3), m.index)
    f.colorbar(im, ax=a, label="% positive")
    a.set_xlabel("ICU hour")
    save(5)
    m = (
        pd.Series(json.load(open("reports/metrics/artefacts.json")))
        .drop("FiO2_percent_fixed")
        .sort_values()
    )
    a = m.plot.barh(figsize=(8, 5), logx=True, color="#007d79")
    a.bar_label(a.containers[0], padding=4)
    a.set_xlim(0.5, 20000)
    a.set_xlabel("Flagged observations · log scale")
    save(6)
