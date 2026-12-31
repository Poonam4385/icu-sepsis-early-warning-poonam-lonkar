# ICU sepsis early warning | Poonam Sunil Lonkar

This project replays de-identified ICU stays from the PhysioNet 2019 challenge.  
The target is the supplied label, already shifted six hours earlier than estimated onset.  
LightGBM is compared with a NEWS2 proxy and logistic regression on patients excluded from training.  
A 5% research setting balances alert burden and detection on the permitted dashboard grid.  
The monitor displays out-of-fold risk, organ flags and local explanations for retrospective review.

[10-page report](reports/technical_report.pdf) · [Monitor PDF](dashboard/ICU_Triage_Monitor.pdf) · [10-minute silent visuals](ICU_Visuals.mp4) · [Timed narration notes](reports/Narration.pdf) · [Model card](reports/model_card.md) · [Audit](reports/bias_audit.md)

## Quick review

[Monitor validation steps](dashboard/Validation.md)

Download the repository and open dashboard/ICU_Monitor.html locally in current desktop Chrome or Edge. Allow time for the embedded data to decompress. Change census hour and threshold, then select a row. Filters change the census and flag counts. The burden and timing panel always uses all stays. Laboratory values in history are observed, while the ward shows last lactate. Scores use capped fill and may differ from SQL flags. Use the PDF for the plotted bedside trajectory.

The supplementary [Tableau package](dashboard/ICU_Triage.twbx) contains two risk worksheets and a CSV through hour 72. Show the Census Hour, Alert Threshold and Stay parameters if hidden. Use 106855 at hour 24. XML and archive integrity were checked. Rendering in Tableau Desktop was unavailable. The PDF was rendered independently from the same out-of-fold data. Its pages and the images below are generated views, not Tableau screenshots.

![Ward](dashboard/view1.png)
![Bedside](dashboard/view2.png)
![Hour 12 and threshold 10](dashboard/view3.png)

## Results and evidence

Source and PostgreSQL agreed on 40,336 stays, 1,552,210 hours, 2,932 septic stays and 27,916 positive hours. See reports/evidence for the load, test log, sample SQL results, plans, parameter history, interaction checks and cross-tool reconciliation. Query 1 gives (97/98 + 89/122)/2 = 0.860 rounded for stay 1 at hour 3. Query 2 gives (3.06 - 2.89)/3 = 0.057 per hour for 100013 at hour 37.

|Locked fold|AUROC, 95% CI|Average precision, 95% CI|Official utility, 95% CI|
|---|---|---|---|
|LightGBM|.840 (.828-.853)|.103 (.092-.118)|.322 (.290-.352)|
|Logistic|.766 (.749-.784)|.081 (.072-.092)|.294 (.261-.325)|
|NEWS2 proxy|.677 (.661-.693)|.035 (.032-.040)|.088 (.065-.109)|

The 5% setting produced 0.210 episodes per patient-day on fold zero. 354 of 586 septic patients had a warning by onset. Median lead was 35 hours (IQR 9-84.75). Only 199 had a positive score at the exact six-hour horizon. Early alerts may be unrelated. The official scorer handles zero scores differently on the proxy. Raw PSV outputs are in reports/metrics. See report pages 6-7.

## Results and evidence
Source and PostgreSQL agreed on 40,336 stays, 1,552,210 hours, 2,932 septic stays and 27,916 positive hours. See reports/evidence for the load, test log, sample SQL results, plans, parameter history, interaction checks and cross-tool reconciliation. Query 1 gives (97/98 + 89/122)/2 = 0.860 rounded for stay 1 at hour 3. Query 2 gives (3.06 - 2.89)/3 = 0.057 per hour for 100013 at hour 37.

Locked fold	AUROC, 95% CI	Average precision, 95% CI	Official utility, 95% CI
LightGBM
	.840 (.828-.853)	.103 (.092-.118)	.322 (.290-.352)
Logistic
	.766 (.749-.784)	.081 (.072-.092)	.294 (.261-.325)
NEWS2 proxy
	.677 (.661-.693)	.035 (.032-.040)	.088 (.065-.109)

Results and evidenceExport to Sheets
Key takeaway: While LightGBM achieves a strong held-out AUROC (.840), severe class imbalance keeps average precision low (.103) and produces substantial false-positive alert burden (63.9% of alert episodes occur in non-septic patients). Relying on AUROC alone masks operational alert fatigue and early-warning timing errors, underscoring the need for calibration and threshold-level evaluation.
The 5% setting produced 0.210 episodes per patient-day on fold zero. 354 of 586 septic patients had a warning by onset. Median lead was 35 hours (IQR 9-84.75). Only 199 had a positive score at the exact six-hour horizon. Early alerts may be unrelated. The official scorer handles zero scores differently on the proxy. Raw PSV outputs are in reports/metrics. See report pages 6-7.

## Reproduction

Use Python 3.12 and a fresh, **dedicated** PostgreSQL 16 cluster on Linux. Run as its unprivileged owner. The standalone loader requires an offline cluster and local file access. Never target an existing database. Use a new folder on each complete run. FFmpeg, Node 22 and PostgreSQL binaries are required for media, interaction checks and SQL respectively. Allow 12 GB free disk and about 10 GB RAM. Run from repository root.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
mkdir -p data/raw data/interim data/processed models logs reports/{metrics,evidence,figures}
curl -fL https://api.kaggle.com/v1/datasets/download/salikhussaini49/prediction-of-sepsis -o data/raw/download.zip
unzip -p data/raw/download.zip Dataset.csv > data/raw/Dataset.csv
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
export POSTGRES="$(pg_config --bindir)/postgres"
export PGDATA="$(mktemp -d)/cluster"
"$(pg_config --bindir)/initdb" -D "$PGDATA"
python -m pytest -q
python scripts/run_etl.py
python scripts/warehouse.py base
python scripts/build_features.py
python scripts/eda.py
python scripts/tune.py
python scripts/train_and_score.py
python scripts/assess.py
python scripts/explain.py
python scripts/warehouse.py risk
python scripts/plots.py
python scripts/bias_audit.py
python scripts/check.py
python scripts/monitor_data.py
python scripts/reconcile.py
python scripts/offline.py
node --max-old-space-size=5000 scripts/test_dashboard.js
python scripts/tableau.py
python scripts/dashboard.py
python scripts/report.py
python scripts/video.py
```

If the download requires authentication, extract Dataset.csv from the linked Kaggle archive into data/raw. The main launcher uses standalone COPY, while db/writer.py supports ordinary network PostgreSQL. scripts/tune.py calls the compact grid in models/train.py. The longer PRD example is available separately in models/tuning.py. Raw inputs, the validated Parquet, X00-X11, aligned index, predictions, SHAP arrays and model binaries are regenerated under data/ and models/. The reports, annotations and video describe this particular run. Refresh the written findings if you change data or parameters.

## Provenance and limitations

Data from [PhysioNet](https://physionet.org/content/challenge-2019/) via [Kaggle](https://www.kaggle.com/datasets/salikhussaini49/prediction-of-sepsis), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Data were cleaned, transformed and scored. Reyna et al., Critical Care Medicine 2020, 48:210-217. Goldberger et al., Circulation 2000, 101:e215-e220. [Official scorer](https://github.com/physionetchallenges/evaluation-2019). SQL and package foundations adapted from the supplied brief. AI assistance was used for implementation, analysis, reporting and preparation of narration notes. No multiweek history is represented. No GE HealthCare endorsement is implied.

This system is a research and education prototype built on de-identified public ICU data. It is not a medical device, has not been clinically validated or approved, and must not be used to make or delay decisions about real patients.

## Windows and VS Code

Open the folder containing pyproject.toml. In the PowerShell terminal run `py verify_project.py` to check the submitted files and saved comparison results. It uses only standard Python. To run the nine package tests in a separate environment, use Python 3.12 and the following commands.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m pytest -q
```

[Chromium test evidence](reports/evidence/browser/) includes four live browser views and a bedside drill-down. All four census combinations matched SQL. The MICU filter was also checked. Desktop Tableau rendering remains unverified. The file check and package tests do not run the full training and PostgreSQL pipeline.

