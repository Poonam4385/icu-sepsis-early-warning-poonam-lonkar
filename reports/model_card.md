# LightGBM v1 | ICU early warning

This system is a research and education prototype built on de-identified public ICU data. It is not a medical device, has not been clinically validated or approved, and must not be used to make or delay decisions about real patients.

## Intended users and output

Students and retrospective reviewers can inspect hourly predictions for the PhysioNet 2019 challenge label. The label begins six hours before approximate onset and stays positive. This differs from estimating the probability of new onset exclusively within the next six hours. Organ flags are rule-based context.

## Development

The Kaggle mirror of PhysioNet 2019 sets A and B provided 40,336 stays. Patient-stratified fold zero was locked. Development used the remaining 32,269 patients, with 15,000 sampled for tuning. Inputs include 77 selected current observations, scores, measurement patterns and trailing summaries. The fitted ensemble uses 80 trees, seven leaves, rate 0.09 and positive weight five. Probabilities undo nominal class weighting. Top SHAP contributions are on the original additive scale.

## Operating point and safety

At 5%, fold zero produced AUROC 0.8402, AP 0.1027, utility 0.3216 and Brier 0.01705. Sensitivity was 41.3% of positive hours. There were 232 septic stays without a qualifying warning by onset. Among alert episodes, 63.9% occurred in never-septic patients. Never infer clinical safety from a low score. Measurement frequency can encode concern, elapsed stay can encode selection, and missing mental status limits the score proxies. See bias_audit.md.

Independent time and site validation, recalibration, a review of false negatives, shadow testing, clinician governance and monitoring for changes in lab recording are prerequisites to further study. Do not re-identify or link patients. No treatment advice or live use.

## Evaluation record, 20 December 2026

LightGBM v1 held-out AUROC 0.840 (95% CI 0.828–0.853), average precision 0.103 (0.092–0.118), utility 0.322 (0.290–0.352). Patient bootstrap, 1,000 draws. Among 354 of 586 septic stays warned by onset the median first-alert lead was 35 h (IQR 9–84.75). Only 199 were above threshold at exactly six hours prior. The earliest alert may be unrelated. At 5%, 0.210 episodes per patient-day occurred. Age 80+ sensitivity was 37.0% versus 44.5% at 65–79.

### Table 1. Full cohort

|dimension|grp|patients|septic_patients|sepsis_prevalence_pct|median_icu_los_h|median_onset_icu_hour|
|---|---|---|---|---|---|---|
|Age band|18-44|6388|455|7.12|38|31|
|Age band|45-64|15024|1063|7.08|39|34|
|Age band|65-79|13557|1029|7.59|40|41|
|Age band|80+|5367|385|7.17|40|32|
|All patients|All|40336|2932|7.27|39|35|
|Gender|Female|17770|1193|6.71|39|34|
|Gender|Male|22566|1739|7.71|39|36|
|ICU unit|MICU|12267|966|7.87|39|24|
|ICU unit|SICU|12452|650|5.22|39|43|
|ICU unit|Unknown|15617|1316|8.43|39|41|
