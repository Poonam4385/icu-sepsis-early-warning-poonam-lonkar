# Bias audit | fixed 5% threshold

Fold zero contains 8,067 patients. Each row below is a marginal group. Prevalence is the positive-hour fraction. Burden counts rising edges per observed patient-day. The slope fits observed labels against logit scores. F13 uses 300 bootstrap samples of stays within each group. Full precision is in metrics/audit.csv.

|Group|n|septic|prevalence|auc|AP|sens|spec|episodes|brier|slope|
|---|---|---|---|---|---|---|---|---|---|---|
|18-44|1231.0|83.0|0.0176|0.8528|0.1186|0.4255|0.9299|0.2681|0.0165|1.018|
|45-64|3013.0|205.0|0.017|0.8281|0.0853|0.3937|0.9329|0.1945|0.0164|0.9072|
|65-79|2748.0|211.0|0.0185|0.845|0.1195|0.445|0.9372|0.2045|0.0173|1.0111|
|80+|1075.0|87.0|0.0198|0.8449|0.1043|0.3702|0.9431|0.2042|0.0188|0.9843|
|Female|3560.0|243.0|0.017|0.8405|0.0977|0.4001|0.9382|0.2028|0.0162|0.991|
|Male|4507.0|343.0|0.0188|0.8398|0.1074|0.4225|0.9331|0.2156|0.0177|0.9451|
|MICU|2485.0|195.0|0.0193|0.8311|0.1023|0.3715|0.9402|0.2339|0.0183|0.9665|
|SICU|2451.0|131.0|0.0135|0.8435|0.0971|0.4098|0.9542|0.1477|0.0129|0.9969|
|Unknown|3131.0|260.0|0.0205|0.8395|0.1087|0.4456|0.9169|0.2391|0.0193|0.9537|

Sensitivity was 37.0% at age 80+ versus 44.5% at 65-79. Only 87 septic patients were in the oldest group. Female and male estimates differed by 2.2 points. Binary gender fields cannot characterize other identities. Unit was unavailable for 3,131 test patients. This group had the largest estimated burden and excluding it would obscure an operational risk.

These descriptive differences cannot establish a causal mechanism or parity. Before changing thresholds, stratify errors by observation density and duration. Repeat the audit across hospitals and assess whether measurement-dependent features magnify gaps. No subgroup thresholds were tuned on test patients.
