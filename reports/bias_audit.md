# Bias audit | fixed 5% alert-rate threshold

Fold zero contains 8,067 patients. Each row below is a marginal group. Subgroup confidence intervals in the technical report use 300 bootstrap samples of stays within each group. Full precision is saved in `metrics/audit.csv`.

| Group | Patients (n) | Septic stays | Prevalence | AUROC | AP | Sensitivity | Specificity | Episodes / day | Brier | Calibration slope |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 18-44 | 1,231 | 83 | 0.0176 | 0.8528 | 0.1186 | 0.4255 | 0.9299 | 0.2681 | 0.0165 | 1.0180 |
| 45-64 | 3,013 | 205 | 0.0170 | 0.8281 | 0.0853 | 0.3937 | 0.9329 | 0.1945 | 0.0164 | 0.9072 |
| 65-79 | 2,748 | 211 | 0.0185 | 0.8450 | 0.1195 | 0.4450 | 0.9372 | 0.2045 | 0.0173 | 1.0111 |
| 80+ | 1,075 | 87 | 0.0198 | 0.8449 | 0.1043 | 0.3702 | 0.9431 | 0.2042 | 0.0188 | 0.9843 |
| Female | 3,560 | 243 | 0.0170 | 0.8405 | 0.0977 | 0.4001 | 0.9382 | 0.2028 | 0.0162 | 0.9910 |
| Male | 4,507 | 343 | 0.0188 | 0.8398 | 0.1074 | 0.4225 | 0.9331 | 0.2156 | 0.0177 | 0.9451 |
| MICU | 2,485 | 195 | 0.0193 | 0.8311 | 0.1023 | 0.3715 | 0.9402 | 0.2339 | 0.0183 | 0.9665 |
| SICU | 2,451 | 131 | 0.0135 | 0.8435 | 0.0971 | 0.4098 | 0.9542 | 0.1477 | 0.0129 | 0.9969 |
| Unknown | 3,131 | 260 | 0.0205 | 0.8395 | 0.1087 | 0.4456 | 0.9169 | 0.2391 | 0.0193 | 0.9537 |

*Metric definitions: **Prevalence** is the positive-hour fraction; **AP** is average precision; **Sensitivity** and **Specificity** are hour-level classification rates; **Episodes / day** counts rising-edge alerts per observed patient-day; **Calibration slope** fits observed labels against logit scores.*

Sensitivity was 37.0% at age 80+ versus 44.5% at 65–79 (with only 87 septic patients in the oldest group). Female and male sensitivity estimates differed by 2.2 percentage points, and binary gender fields cannot characterize other identities. ICU unit was unavailable for 3,131 test patients; this group had the largest estimated alert burden (0.2391 episodes/day), so excluding it would obscure an operational risk.

These descriptive differences cannot establish a causal mechanism or parity. Before changing thresholds, stratify errors by observation density and stay duration, repeat the audit across hospitals, and assess whether measurement-dependent features magnify gaps. No subgroup thresholds were tuned on test patients.

