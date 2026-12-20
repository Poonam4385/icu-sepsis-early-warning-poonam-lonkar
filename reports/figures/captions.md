# Figures and case notes

F1. A minority of stays ever develop sepsis. The positive-hour fraction is even smaller because many hours precede the first positive label. 

F5. Onset estimates span a long tail. The heatmap compares positive-hour rates among patients still observed at each hour. Later hours contain a selected group of longer stays. 

F6 and F4. Inconsistent blood pressure accounted for 7,940 flagged rows. Spearman correlations use available pairs, so the patients contributing to each cell differ. Rarely ordered labs deserve particular caution. 

F2. Medians and interquartile bands use recorded values relative to estimated onset. The comparison line uses a random observed hour per never-septic stay. The dotted marker is six hours before onset. 

F3. The final column uses all never-septic hours. The remaining columns show measurement frequency in the run-up to onset. A blank result signals uncertainty about physiology. 

F7. The dashed line marks the 1.80% test prevalence. The boosted model retrieves more positive hours at a given precision across much of the recall range. 

F8. Quantile bins compare forecasts and observed proportions. Some NEWS2 scores tie, reducing the number of distinct bins. Its rescaling explains the large departure from the diagonal. 

F9 and F10. The left panel shows the development trade-off. The right panel counts test stays by first-alert lead. The vertical line at 12 hours separates distant warnings from the immediate evaluation window. 

F11. Tree SHAP on a stratified sample of 20,000 test hours. The swarm shows direction and dispersion. Bars show mean absolute contributions in raw boosted log odds, before the constant weight adjustment. 

ICU EARLY WARNING     /     CASE REVIEW 

Three outcomes at the same cutoff 

Poonam Sunil Lonkar     /     Data Science Intern Capstone     /     20 December 2026 09  /  10 

Stay 101341   /   Early alert 

At hour 6 the score reached 5.76%, five hours before estimated onset. EtCO2 and FiO2 timing contributed +0.48 and +0.41. Temperature added +0.35. The lead is useful for evaluation, but two prominent drivers concern measurement timing. 

Stay 100   /   False alarm 

At hour 27 the score reached 5.02%. Temperature contributed +0.91 and the SIRS count +0.29. FiO2 timing offset part of the increase. This borderline crossing occurred in a stay with no positive label. 

Stay 100073   /   Missed onset 

At the estimated onset hour, 25, the score was just 1.04%. EtCO2 timing and the SIRS count raised the score, but the total stayed below the cutoff. The model had no alert by onset. A low score cannot exclude deterioration. 

F12a-c. The waterfall starts at the model baseline. The final position is a raw score, not the displayed probability. For the missed stay the reference time is onset because no qualifying alert occurred. 

F13. Subgroup intervals use 300 patient bootstrap draws. Sensitivity describes positive hours detected at the fixed 5% threshold. Complete subgroup metrics accompany the report. 