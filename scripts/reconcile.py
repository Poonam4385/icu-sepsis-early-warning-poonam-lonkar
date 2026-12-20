import pandas as pd, numpy as np
from pathlib import Path

e = Path("reports/evidence")
b = pd.read_csv(e / "board.csv")
k = pd.read_csv(e / "thresholds.csv")
m = pd.read_csv("reports/metrics/python_board.csv")
d = pd.read_parquet("data/processed/monitor.parquet")
for c, col, n, scale in [
    ("sens", "hourly_sensitivity", 4, 1),
    ("spec", "hourly_specificity", 4, 1),
    ("episodes", "alert_episodes_per_patient_day", 3, 1),
    ("false_share", "false_alarm_episode_pct", 1, 100),
    ("warned", "septic_warned_pct", 1, 100),
    ("lead", "median_lead_time_h", 1, 1),
]:
    assert np.allclose(
        m.loc[k[col].notna(), c] * scale, k[col].dropna(), atol=0.501 * 10 ** (-n)
    )
rows = []
for h, t in [(24, 5), (12, 10), (12, 5), (24, 10)]:
    a = b[b.icu_los_hour == h]
    s = d[d.ICULOS == h]
    assert (
        len(a) == len(s)
        and (a.risk_probability >= t / 100).sum() == (s.risk >= t / 100).sum()
    )
    rows.append(
        [
            h,
            t,
            len(a),
            len(s),
            (a.risk_probability >= t / 100).sum(),
            (s.risk >= t / 100).sum(),
        ]
    )
pd.DataFrame(
    rows, columns=["hour", "percent", "SQL_n", "Python_n", "SQL_alert", "Python_alert"]
).to_csv(e / "comparison.csv", index=False)
m.merge(k).to_csv(e / "reconciliation.csv", index=False)
