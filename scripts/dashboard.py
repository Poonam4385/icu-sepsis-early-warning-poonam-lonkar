from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from pathlib import Path
import pandas as pd, numpy as np, fitz
from textwrap import wrap

d = pd.read_parquet("data/processed/monitor.parquet")
m = pd.read_csv("reports/metrics/python_board.csv")
file = "dashboard/ICU_Triage_Monitor.pdf"
c = Canvas(file, pagesize=(1080, 675))
navy = "#13334B"
teal = "#007A75"
red = "#AC333B"
gray = "#537080"


def box(x, y, w, h, col):
    c.setFillColor(HexColor(col))
    c.rect(x, 675 - y - h, w, h, stroke=0, fill=1)


def txt(x, y, s, size=13, col=navy, b=True):
    c.setFont("Helvetica-Bold" if b else "Helvetica", size)
    c.setFillColor(HexColor(col))
    c.drawString(x, 675 - y, str(s))


def header(s, h, t):
    box(0, 0, 1080, 675, "#F0F5F7")
    box(0, 0, 1080, 78, navy)
    txt(
        27,
        27,
        "PHYSIONET 2019    /    ICU TRIAGE MONITOR                                      POO NAM SUNIL LONKAR".replace(
            "POO NAM", "POONAM"
        ),
        11,
        "#85DED0",
    )
    txt(27, 60, s, 23, "#FFFFFF")
    txt(744, 50, f"ICU HOUR   {h}      /      THRESHOLD   {t}%", 15, "#FFFFFF")
    for i, u in enumerate(
        wrap(
            "This system is a research and education prototype built on de-identified public ICU data. It is not a medical device, has not been clinically validated or approved, and must not be used to make or delay decisions about real patients.",
            185,
        )
    ):
        txt(27, 650 + i * 13, u, 10, gray, False)


def card(i, label, v, col=navy):
    x = 26 + 207 * i
    box(x, 93, 198, 74, "#FFFFFF")
    txt(x + 12, 115, label, 11, gray)
    txt(x + 12, 151, v, 24, col)


for h, t in [(24, 5), (12, 10), (12, 5), (24, 10)]:
    z = d[d.ICULOS == h].sort_values("risk", ascending=False)
    k = m[m.threshold_pct == t].iloc[0]
    header("Ward overview   /   All units", h, t)
    for i, (l, v) in enumerate(
        [
            ("Stays at this hour", f"{len(z):,}"),
            ("Alerting now", f"{(z.risk >= t / 100).sum():,}"),
            ("Median lead*", f"{k.lead:.0f} h"),
            ("Episodes / patient-day*", f"{k.episodes:.3f}"),
            ("Never-septic episodes*", f"{k.false_share:.1%}"),
        ]
    ):
        card(i, l, v, red if i == 1 else navy)
    box(26, 181, 683, 299, "#FFFFFF")
    txt(39, 207, "Highest scores at this hour", 16)
    for j, vals in enumerate(
        [
            [
                "Stay",
                "Unit",
                "Age",
                "Risk",
                "6 h change",
                "Shock",
                "Lactate",
                "Top driver",
            ]
        ]
        + [
            [
                a.patient_id,
                a.unit,
                int(a.Age),
                f"{a.risk:.1%}",
                f"{a.change * 100:+.1f} pp" if pd.notna(a.change) else "-",
                f"{a.shock:.2f}",
                f"{a['last']:.2f}",
                a.driver_1,
            ]
            for _, a in z.head(8).iterrows()
        ]
    ):
        if j % 2:
            box(36, 217 + 28 * j, 665, 26, "#F1F7F8")
        for i, (x, v) in enumerate(zip([40, 108, 181, 226, 290, 387, 448, 520], vals)):
            txt(
                x,
                235 + 28 * j,
                str(v).replace("nan", "-"),
                11,
                red if i == 3 and j and z.risk.iloc[j - 1] >= t / 100 else navy,
                j == 0 or i == 3,
            )
    box(721, 181, 333, 299, "#FFFFFF")
    txt(735, 207, "Organ flags at census", 16)
    for i, l in enumerate(
        [
            "Cardiovascular",
            "Respiratory",
            "Renal",
            "Coagulation",
            "Hepatic",
            "Hypoperfusion",
        ]
    ):
        n = ((z["flags"] & (1 << i)) > 0).sum()
        txt(735, 242 + 38 * i, l, 12)
        box(847, 231 + 38 * i, 145, 12, "#E2EFF1")
        box(847, 231 + 38 * i, 145 * n / len(z), 12, teal)
        txt(1001, 242 + 38 * i, n, 11)
    box(26, 491, 1028, 111, "#FFFFFF")
    txt(40, 517, "Threshold comparison*", 15)
    for j, l in enumerate(
        ["Threshold", "Hourly sensitivity", "Episodes / patient-day"]
    ):
        txt(40, 540 + 22 * j, l, 11, gray)
    for i, a in m.iloc[:10].iterrows():
        for j, v in enumerate(
            [f"{a.threshold_pct:.0f}%", f"{a.sens:.1%}", f"{a.episodes:.3f}"]
        ):
            txt(
                214 + 83 * i,
                540 + 22 * j,
                v,
                12,
                teal if a.threshold_pct == t else navy,
                a.threshold_pct == t,
            )
    txt(
        27,
        624,
        "* All 40,336 out-of-fold stays. Census aligns ICU hours across stays. Lactate is carried forward. A dash means unavailable. Change is in percentage points.",
        11,
        gray,
        False,
    )
    c.showPage()
    if h != 24 or t != 5:
        continue
    a = z.iloc[0]
    s = d[(d.patient_id == a.patient_id) & (d.ICULOS <= h)]
    header("Bedside review   /   Stay " + a.patient_id, h, t)
    for i, (l, v) in enumerate(
        [
            ("Risk · alert", f"{a.risk:.1%}"),
            ("Age / sex", "48 / Female"),
            ("Unit", a.unit),
            ("Shock index", f"{a.shock:.2f}"),
            ("SpO2 / FiO2", f"{a.sf:.1f}"),
        ]
    ):
        card(i, l, v, red if not i else navy)
    box(26, 180, 664, 421, "#FFFFFF")
    txt(40, 207, "Observed trajectory   /   ICU hours 1 to 24", 16)
    for j, (col, label) in enumerate(
        zip(
            ["HR", "MAP", "Resp", "O2Sat", "risk"],
            ["HR · bpm", "MAP · mmHg", "Resp / min", "SpO2 · %", "Risk · %"],
        )
    ):
        u = s[col].values * (100 if j == 4 else 1)
        lo, hi = (0, 20) if j == 4 else (np.nanmin(u) - 1, np.nanmax(u) + 1)
        y = 273 + 68 * j
        txt(40, y - 23, label, 11)
        txt(130, y - 40, f"{hi:.0f}", 9, gray)
        txt(130, y, f"{lo:.0f}", 9, gray)
        box(162, y, 496, 1, "#DBE6EC")
        if j == 4:
            box(162, y - 11, 496, 1, red)
        prev = None
        for r, v in enumerate(u):
            if np.isnan(v):
                prev = None
                continue
            X = 163 + 21.5 * r
            Y = 675 - y + 44 * (v - lo) / (hi - lo)
            color = red if j == 4 and v >= 5 else teal
            c.setFillColor(HexColor(color))
            c.setStrokeColor(HexColor(color))
            c.circle(X, Y, 2, fill=1)
            if prev:
                c.line(*prev, X, Y)
            prev = X, Y
    for r in [1, 6, 12, 18, 24]:
        txt(159 + 21.5 * (r - 1), 574, r, 11)
    box(704, 180, 350, 421, "#FFFFFF")
    txt(720, 207, "Top SHAP contributions", 16)
    txt(720, 227, "Raw model log odds", 11, gray)
    for j in range(1, 4):
        txt(720, 234 + 26 * j, a[f"driver_{j}"], 13)
        txt(973, 234 + 26 * j, f"{a[f'driver_{j}_shap']:+.3f}", 13, teal)
    txt(720, 355, "Last observed labs", 16)
    for j, col in enumerate(["Lactate", "Creatinine", "Platelets"]):
        q = s.dropna(subset=[col])
        txt(720, 384 + 26 * j, col, 12)
        txt(
            842,
            384 + 26 * j,
            "No result"
            if q.empty
            else f"{q.iloc[-1][col]:.2f} at h {q.ICULOS.iloc[-1]}",
            12,
            gray,
        )
    txt(720, 486, "Score proxies", 16)
    txt(720, 515, "NEWS2   8      /      qSOFA   1      /      SIRS   3", 13, teal)
    txt(720, 554, "Measurement timing drives this alert.", 12)
    txt(720, 575, "It may reflect local charting practice.", 12, gray)
    txt(
        27,
        624,
        "Red risk points mark alerts at or above 5%. Missing vital signs break the lines. No future values appear in the selected history.",
        11,
        gray,
        False,
    )
    c.showPage()
c.save()
for i, p in enumerate(fitz.open(file)):
    p.get_pixmap().save(f"dashboard/view{i + 1}.png")
