from assess import *

d = pd.read_parquet("data/processed/scores.parquet")
d.board = d.board.astype("float32")
rows = []
for t in range(5, 100, 5):
    r = stats(d, "board", t / 100)
    l = (
        (
            onset(d)
            - d.ICULOS.where(d.board >= t / 100).groupby(d.patient_id).transform("min")
        )
        .groupby(d.patient_id)
        .first()
    )
    r.update(lead=l[l >= 0].median(), warned=(l >= 0).sum() / 2932, threshold_pct=t)
    rows.append(r)
pd.DataFrame(rows).to_csv(M / "python_board.csv", index=False)
d = d[d.fold == 0]
h = onset(d) - d.ICULOS
for a, b in [(0, 12), (1, 6), (6, 12), (6, 500), (6, 6)]:
    print(a, b, d[(d.LGB >= 0.05) & h.between(a, b)].patient_id.nunique())
