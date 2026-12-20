from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
import pandas as pd
from pathlib import Path

c = Canvas("reports/technical_report.pdf", pagesize=(600, 820))
N = "#12354C"
T = "#007B76"
G = "#466276"


def box(x, y, w, h, col):
    c.setFillColor(HexColor(col))
    c.rect(x, 820 - y - h, w, h, fill=1, stroke=0)


def txt(x, y, s, size=10, col=N, b=False):
    c.setFont("Helvetica-Bold" if b else "Helvetica", size)
    c.setFillColor(HexColor(col))
    c.drawString(x, 820 - y, str(s))


def start(i, topic, title):
    global y
    if i > 1:
        c.showPage()
    box(0, 0, 600, 7, T)
    txt(36, 38, "ICU EARLY WARNING     /     " + topic.upper(), 10, T, True)
    txt(36, 78, title, 23, N, True)
    box(36, 784, 528, 1, "#C4D6DF")
    txt(
        36,
        803,
        "Poonam Sunil Lonkar     /     Data Science Intern Capstone     /     20 December 2026",
        9,
        G,
    )
    txt(518, 803, f"{i:02}  /  10", 9, T, True)
    y = 110


def para(s, sz=11):
    global y
    for row in simpleSplit(s, "Helvetica", sz, 524):
        txt(36, y, row, sz, N)
        y += sz * 1.4
    y += 9


def head(s):
    global y
    txt(36, y, s, 14, T, True)
    y += 22


def table(rows, widths, ht=23, sz=10):
    global y
    for j, row in enumerate(rows):
        box(36, y - 13, 528, ht, N if not j else ("#EBF4F5" if j % 2 else "#F6F9FB"))
        x = 42
        for a, w in zip(row, widths):
            txt(x, y + 1, a, sz, "#FFFFFF" if not j else N, not j)
            x += w
        y += ht
    y += 15


def fig(k, h, cap):
    global y
    ks = k.split()
    w = 526 / len(ks)
    for j, n in enumerate(ks):
        c.drawImage(
            "reports/figures/F" + n + ".png",
            36 + j * w,
            820 - y - h + 8,
            w - 4,
            h,
            preserveAspectRatio=True,
        )
    y += h + 7
    para(cap, 9.4)


def end():
    print(y)
    assert y < 805


start(
    1,
    "GE HealthCare brief    /    clinical data science",
    "Six-hour sepsis warning in intensive care",
)
para(
    "This retrospective study asks how often an hourly model identifies deterioration before estimated sepsis onset. The outcome is the PhysioNet 2019 challenge label. Organ flags provide context and have no independently validated prediction endpoint."
)
head("What the locked test set shows")
table(
    [
        ["Measure", "Result", "Interpretation"],
        ["Patients with sepsis", "586 / 8,067", "7.26% of held-out stays"],
        ["Alert by estimated onset", "354 / 586", "60.4% with any alert by onset"],
        ["Alert exactly 6 h early", "199 / 586", "34.0% of all septic stays"],
        ["No alert by onset", "232 / 586", "39.6% were missed"],
        ["Alert burden", "0.210 / day", "63.9% of episodes in never-septic stays"],
    ],
    [180, 110, 238],
)
para(
    "At the 5% threshold, the model flagged 291 septic stays at least once in the final six hours before onset. The much longer median first-alert lead of 35 hours includes distant alerts that may have no connection to the later event. It cannot establish a reliable six-hour warning."
)
fig(
    "1",
    161,
    "F1. A minority of stays ever develop sepsis. The positive-hour fraction is even smaller because many hours precede the first positive label.",
)
head("Decision")
para(
    "Use this setting for retrospective comparisons only. LightGBM improved average precision and normalized utility over both baselines. Its limited sensitivity and dependence on charting patterns argue against deployment."
)
para(
    "This system is a research and education prototype built on de-identified public ICU data. It is not a medical device, has not been clinically validated or approved, and must not be used to make or delay decisions about real patients.",
    10,
)
end()
start(2, "Cohort", "Who contributed the hourly records?")
para(
    "The Kaggle copy of the PhysioNet 2019 training cohort contains 40,336 distinct identifiers, 1,552,210 hourly records and 27,916 positive hours. Of the 40,336 stays, 2,932 have at least one positive label. All four counts match the PostgreSQL reconciliation query."
)
head("Table 1   /   Cohort by recorded characteristics")
m = pd.read_csv("reports/evidence/Q4.csv")
table(
    [["Group", "Stays", "Septic", "Rate (%)", "Median LOS*", "Onset hour"]]
    + [
        [
            a.grp,
            f"{a.patients:,}",
            a.septic_patients,
            f"{a.sepsis_prevalence_pct:.2f}",
            a.median_icu_los_h,
            a.median_onset_icu_hour,
        ]
        for a in m.itertuples()
    ],
    [110, 78, 72, 72, 103, 93],
    20,
)
para(
    "* LOS here is the maximum recorded ICULOS, following the supplied SQL. Some records start after hour 1. Burden uses observed hours divided by 24. Each demographic dimension independently partitions the cohort.",
    9.5,
)
fig(
    "5",
    195,
    "F5. Onset estimates span a long tail. The heatmap compares positive-hour rates among patients still observed at each hour. Later hours contain a selected group of longer stays.",
)
para(
    "The unknown unit accounts for 15,617 patients. Dropping these records would discard more than one third of the cohort. Unit was retained for audit and excluded from model inputs."
)
end()
start(3, "Data engineering", "From source records to patient histories")
para(
    "Seven CSV chunks were loaded, sorted and checked for duplicate keys. A typical 250,000-row chunk shrank from 88.0 to 46.8 MB after downcasting. These are frame sizes, not process peak memory. The selected CSV supplies one contiguous sequence per patient."
)
fig(
    "6 4",
    209,
    "F6 and F4. Inconsistent blood pressure accounted for 7,940 flagged rows. Spearman correlations use available pairs, so the patients contributing to each cell differ. Rarely ordered labs deserve particular caution.",
)
head("Warehouse checks")
para(
    "PostgreSQL 16.2 loaded validated values through COPY. The patient and stay tables hold one row per identifier. A composite patient-hour key anchors vitals, sparse laboratory observations and versioned risks. The operating environment used a standalone server process with a dedicated cluster."
)
para(
    "For stay 1, the first recorded HR/SBP ratios are 97/98 and 89/122. Their mean rounds to 0.860 at hour 3. For stay 100013, lactate rose from 2.89 at hour 34 to 3.06 at hour 37. The three-hour velocity is 0.057 per hour. Both results match SQL."
)
head("Query performance")
para(
    "Disabling index access paths and then enabling them gave 4.76 versus 4.56 seconds for the shock query and 13.10 versus 10.32 seconds for the organ query. These are single runs with different cache states. This comparison does not isolate an index effect."
)
para(
    "The FiO2 check uses a REAL lower bound so a recorded 0.21 survives floating-point conversion. Thirty percentage entries were converted before validation. Inconsistent pressure rows lose all three pressure measurements."
)
end()
start(4, "Exploration", "Measurements carry two kinds of information")
fig(
    "2",
    238,
    "F2. Medians and interquartile bands use recorded values relative to estimated onset. The comparison line uses a random observed hour per never-septic stay. The dotted marker is six hours before onset.",
)
fig(
    "3",
    239,
    "F3. The final column uses all never-septic hours. The remaining columns show measurement frequency in the run-up to onset. A blank result signals uncertainty about physiology.",
)
para(
    "Lactate was recorded in 6.03% of hours from onset minus 12 through onset, compared with 2.33% in never-septic stays. FiO2 measurement rose from 7.26% to 16.73% across the same comparison. Ordering behaviour may change between institutions. Predictive value in this dataset may therefore reflect local practice."
)
end()
start(5, "Methods", "How the forecast avoids future information")
head("Time alignment")
para(
    "The challenge label is already shifted. The target at each observed hour is SepsisLabel as supplied. For evaluation, onset equals the first positive hour plus six. Labels, derived onset, future length of stay, unit identifiers and patient IDs never enter the feature matrix. Evaluation includes all labelled hours, including later positive hours."
)
para(
    "Within each stay, vital observations are carried forward at most four hours and laboratory observations at most 24. Indicators, counts and time since measurement are computed on original observations. The rolling window contains the current and five preceding hours. Deltas compare with one and six hours earlier."
)
head("Locked evaluation and model selection")
para(
    "StratifiedGroupKFold partitions one row per patient by ever-septic status. Fold zero contains 311,175 hours. The other 32,269 patients supply a stratified 15,000-patient tuning sample. Three internal folds compare eight Optuna grid trials. No patient crossed a validation boundary."
)
table(
    [
        ["Trial setting", "Leaves", "Rate", "Positive weight", "Mean AP"],
        ["Best weighted", 7, "0.09", 5, "0.1113"],
        ["Matched unweighted", 7, "0.09", 1, "0.1068"],
        ["Larger weighted", 12, "0.15", 5, "0.0968"],
    ],
    [158, 70, 74, 130, 96],
)
para(
    "Tuning used 40 trees for speed. Final fits used 80 trees with 160 minimum child observations and the selected settings. This fixed increase was not re-tuned. The boosted model used 77 selected columns from 202 cached features. Positive weighting was corrected by dividing the fitted odds by five."
)
para(
    "The logistic comparator used 26 current and derived inputs, fold-specific median imputation and standardization. NEWS2 proxy omits consciousness and uses FiO2 as an oxygen indicator. Its raw score divided by 20 is only a ranking scale. Neither comparator uses synthetic patient-hours."
)
head("Two prediction sets")
para(
    "Development validation excludes fold zero even from training. The dashboard uses five separate outer-fold predictions, each fitted without the scored patient. Its full-cohort statistics are descriptive. Only fold zero supports final performance claims."
)
end()
start(6, "Evaluation", "Ranking improves, but uncertainty remains")
fig(
    "7",
    198,
    "F7. The dashed line marks the 1.80% test prevalence. The boosted model retrieves more positive hours at a given precision across much of the recall range.",
)
table(
    [["Model", "AUROC (95% CI)", "Average precision", "Utility (95% CI)"]]
    + [
        [name]
        + [
            f"{r[v]:.3f} ({r[v + '_low']:.3f}-{r[v + '_high']:.3f})"
            for v in ["auc", "AP", "utility"]
        ]
        for name, (_, r) in zip(
            ["LightGBM", "Logistic", "NEWS2 proxy"],
            pd.read_csv("reports/metrics/results.csv", index_col=0).iterrows(),
        )
    ],
    [93, 144, 144, 147],
    22,
    9,
)
para(
    "Intervals use 1,000 patient-level bootstrap draws with replacement. All hours from each sampled stay travel together. Average precision is the stepwise precision-recall summary. The boosted model clears the proxy intervals on average precision and utility. Its utility interval overlaps logistic regression, so that advantage remains uncertain.",
    10,
)
fig(
    "8",
    170,
    "F8. Quantile bins compare forecasts and observed proportions. Some NEWS2 scores tie, reducing the number of distinct bins. Its rescaling explains the large departure from the diagonal.",
)
para(
    "LightGBM achieved a Brier score of 0.01705 and a calibration slope of 0.969. Logistic regression scored 0.01722. The official scorer omits zero thresholds and returns 0.6713 AUROC and 0.0343 AUPRC for the proxy. The table uses scikit-learn ranking metrics for all models and the official utility for each.",
    10,
)
end()
start(7, "Alert policy", "What does a 5% threshold buy?")
para(
    "On development predictions, 3.421% achieved 90% hourly specificity and the highest utility among tested LightGBM candidates (0.373). It produced 0.378 episodes per patient-day. At 5%, utility fell to 0.325 and burden to 0.225. The latter setting maximized utility on the prescribed 5-point slider grid."
)
fig(
    "9 10",
    182,
    "F9 and F10. The left panel shows the development trade-off. The right panel counts test stays by first-alert lead. The vertical line at 12 hours separates distant warnings from the immediate evaluation window.",
)
table(
    [
        [
            "Locked test",
            "Sens. at 90%",
            "Sens. at 95%",
            "Cutoff",
            "Specificity",
            "Episodes/day",
        ],
        ["LightGBM", "53.0%", "34.9%", "5.00%", "93.5%", "0.210"],
        ["Logistic", "43.8%", "30.4%", "3.19%", "89.7%", "0.547"],
        ["NEWS2 proxy", "19.4%", "11.1%", "7 points", "93.2%", "0.766"],
    ],
    [99, 90, 89, 71, 82, 97],
    22,
    9.5,
)
para(
    "The two sensitivity columns use test ROC operating points for description. Alert policy cutoffs came from development only. At 5%, hourly sensitivity was 41.3%. Consecutive above-threshold hours count as one episode. The never-septic share counts episodes in patients with no positive label anywhere."
)
head("Lead time depends on the definition")
para(
    "Among 586 septic stays, 345 crossed strictly before onset and nine first crossed at onset. Median lead among these 354 was 35 hours (IQR 9-84.75). Only 106 first crossed within 0-12 hours before onset. Including repeat alerts, 319 had some alert within that window and 238 had an alert 6-12 hours before onset."
)
para(
    "These counts use all septic stays as the denominator, including those with limited observable history. The original clinical event is approximate. A high score many hours before estimated onset may be unspecific."
)
end()
start(8, "Explainability", "Charting patterns dominate the largest effects")
fig(
    "11a 11b",
    284,
    "F11. Tree SHAP on a stratified sample of 20,000 test hours. The swarm shows direction and dispersion. Bars show mean absolute contributions in raw boosted log odds, before the constant weight adjustment.",
)
head("A possible shortcut")
para(
    "Time since FiO2 measurement had mean absolute contribution 0.246, followed by elapsed ICU time (0.227) and the hospital admission offset (0.202). These three exceeded BUN (0.132) and temperature (0.102). No causal interpretation follows from this ranking."
)
para(
    "The final-stay timestamp never enters the model. Current ICU hour still encodes survival in the cohort. The shift in FiO2 recording frequency on page 4 provides an independent reason to suspect that care processes influence the score. A hospital with scheduled measurements could change this relationship."
)
head("What to test next")
para(
    "Repeat training without clock, admission and measurement-pattern features. Compare utility and alert burden on new patients at another site. Review the top contributions separately for short stays, long stays and the unknown-unit stratum. The present evaluation cannot separate physiologic signal from local ordering behaviour."
)
para(
    "Batch Tree SHAP stored three signed drivers per patient-hour. Positive values raise model log odds and negative values lower them. Other inputs and the base value still contribute to the final score."
)
end()
start(9, "Case review", "Three outcomes at the same cutoff")
for n, title, s in [
    (
        "a",
        "Stay 101341   /   Early alert",
        "At hour 6 the score reached 5.76%, five hours before estimated onset. EtCO2 and FiO2 timing contributed +0.48 and +0.41. Temperature added +0.35. The lead is useful for evaluation, but two prominent drivers concern measurement timing.",
    ),
    (
        "b",
        "Stay 100   /   False alarm",
        "At hour 27 the score reached 5.02%. Temperature contributed +0.91 and the SIRS count +0.29. FiO2 timing offset part of the increase. This borderline crossing occurred in a stay with no positive label.",
    ),
    (
        "c",
        "Stay 100073   /   Missed onset",
        "At the estimated onset hour, 25, the score was just 1.04%. EtCO2 timing and the SIRS count raised the score, but the total stayed below the cutoff. The model had no alert by onset. A low score cannot exclude deterioration.",
    ),
]:
    head(title)
    c.drawImage(
        "reports/figures/F12" + n + ".png",
        32,
        820 - y - 166,
        267,
        180,
        preserveAspectRatio=True,
    )
    for j, row in enumerate(simpleSplit(s, "Helvetica", 11, 230)):
        txt(310, y + 12 + j * 15, row, 11)
    y += 193
para(
    "F12a-c. The waterfall starts at the model baseline. The final position is a raw score, not the displayed probability. For the missed stay the reference time is onset because no qualifying alert occurred.",
    9,
)
end()
start(10, "Audit and limitations", "Performance varies across patient groups")
fig(
    "13",
    209,
    "F13. Subgroup intervals use 300 patient bootstrap draws. Sensitivity describes positive hours detected at the fixed 5% threshold. Complete subgroup metrics accompany the report.",
)
para(
    "Hourly sensitivity ranged from 37.0% at age 80+ to 44.5% at ages 65-79. Female and male estimates were 40.0% and 42.3%. MICU produced 0.234 episodes per day against 0.148 in SICU. Differences in severity, recording practices and case mix remain possible explanations."
)
head("Use and limitations")
para(
    "These historical records cannot demonstrate patient benefit. The label timing is approximate. Missing observations may suppress score proxies. SQL flags use unlimited laboratory carry-forward, while predictive features expire. The monitor should show the draw time before any future clinical study. No external or prospective validation has taken place."
)
para(
    "Across all five folds the dashboard shows 0.227 episodes per day at 5%. At ICU hour 24 it flags 560 of 31,101 stays. At 10% it flags 47. Python and SQL agree at both settings. These synthetic census counts combine unrelated admission dates."
)
head("Sources and attribution")
for s in [
    "Reyna MA, Josef CS, Jeter R, et al. Early Prediction of Sepsis From Clinical Data: The PhysioNet/Computing in Cardiology Challenge 2019. Critical Care Medicine. 2020;48:210-217.",
    "Goldberger AL, Amaral LAN, Glass L, et al. PhysioBank, PhysioToolkit, and PhysioNet. Circulation. 2000;101:e215-e220. PhysioNet challenge-2019, CC BY 4.0. Derived outputs include validation, aggregation and model scores.",
    "Kaggle mirror: kaggle.com/datasets/salikhussaini49/prediction-of-sepsis. Official evaluation code: github.com/physionetchallenges/evaluation-2019. SQL and Python foundations adapted from the supplied capstone PRD.",
    "Lundberg and Lee, NeurIPS 2017 (SHAP). Ke et al., NeurIPS 2017 (LightGBM). Akiba et al., KDD 2019 (Optuna). Royal College of Physicians, NEWS2, 2017.",
]:
    para(s, 9)
end()
c.save()
