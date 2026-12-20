from sepsis_ews.viz.eda import *

m = pd.read_csv("reports/metrics/audit.csv", index_col=0)
f, ax = plt.subplots(1, 2, figsize=(9, 4), sharey=True)
for a, c in zip(ax, ["auc", "sens"]):
    a.errorbar(
        m[c],
        m.index,
        xerr=[m[c] - m[c + "_low"], m[c + "_high"] - m[c]],
        fmt="o",
        capsize=3,
    )
    a.set_title("AUROC" if c == "auc" else "Sensitivity at 5%")
    a.grid(axis="x", alpha=0.2)
save(13)
