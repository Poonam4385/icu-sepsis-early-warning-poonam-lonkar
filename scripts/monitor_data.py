from sepsis_ews.models.train import *

d = pd.read_parquet("data/interim/clean.parquet")
r = pd.read_parquet(P / "risk.parquet")
assert d.patient_id.equals(r.patient_id)
d["unit"] = np.select([d.Unit1 == 1, d.Unit2 == 1], ["MICU", "SICU"], "Unknown")
d["risk"] = r.risk_probability.astype("float32")
d["shock"] = d.HR / d.SBP
labs = ["Lactate", "Creatinine", "Platelets", "FiO2", "Bilirubin_total"]
a = d.groupby("patient_id")[labs].ffill()
d["sf"] = d.O2Sat / a.FiO2.fillna(0.21)
d["last"] = a.Lactate
d["flags"] = sum(
    (2**j) * s.astype(int)
    for j, s in enumerate(
        [
            d.MAP < 70,
            d.sf < 315,
            a.Creatinine >= 2,
            a.Platelets < 100,
            a.Bilirubin_total >= 2,
            a.Lactate >= 2,
        ]
    )
)
z = pd.concat(
    [
        pd.read_parquet(f, columns=["NEWS2_proxy", "SIRS_count", "qSOFA_proxy"])
        for f in sorted(P.glob("X*.parquet"))
    ]
)
d["scores"] = z.NEWS2_proxy * 100 + z.SIRS_count * 10 + z.qSOFA_proxy
d["change"] = d.groupby("patient_id").risk.diff(6)
cols = "patient_id ICULOS unit Age Gender HR MAP O2Sat Resp Lactate Creatinine Platelets shock sf last flags risk change scores".split()
m = d[cols].join(r.filter(regex="^driver"))
m.to_parquet(P / "monitor.parquet")
m[m.ICULOS <= 72].to_csv(P / "monitor.csv", index=False, float_format="%.6g")
