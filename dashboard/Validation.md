# Monitor acceptance checks

Open ICU_Triage.twbx in Tableau Desktop. In the Data pane, right-click each parameter and select Show Parameter. Set Alert Threshold to 5, Census Hour to 24 and Stay to 106855. Save a local copy if Tableau requests an upgrade.

1. Open Ward risk percent. Verify stay 106855 has a value of approximately 16.22. Set Alert Threshold to 20. Its category should change from Alert to Below while the numerical score stays the same.
2. Open Bedside risk percent. Select stay 106855. At census hour 24, the hour 24 score should be 16.22%. At census hour 12, hour 12 should read 14.18% with no later nonblank values. Return to hour 24 and threshold 5.
3. If the data source is missing, make a copy of the TWBX, rename the copy to ZIP and extract Data/monitor.csv. Use Edit Connection in Tableau to select that CSV. A workbook parsing error is a separate issue. Capture the exact error if it occurs.
4. Open ICU_Monitor.html locally in a desktop browser. Leave unit, age and sex unfiltered. Check the results below and select stay 106855 at hour 24 to inspect the bedside history. Save the four views if separate screenshots are required.

|Hour|Threshold|Census|Alerting|
|---|---|---|---|
|24|5%|31,101|560|
|24|10%|31,101|47|
|12|5%|39,386|1,120|
|12|10%|39,386|131|

The full census cards and organ flags are in HTML and PDF. The Tableau package contains two risk worksheets. The packaged CSV and SQL agree on the four counts above. This data check is independent of Tableau Desktop rendering. See reports/evidence/tableau_data_check.txt.

## Section 11 threshold check

At hour 72 the browser showed 1,055 observed stays. Raising the threshold from 30% to 50% reduced alerting stays from 39 to 1. The all-stay burden fell from 0.013 to 0.001 episodes per patient-day, median lead fell from 28 to 26.5 hours and the share warned by onset dropped from 10.0% to 1.0%. The drop in detection argues against selecting a threshold on burden alone. Evidence is in reports/evidence/browser/ward72_30.png and ward72_50.png. Threshold metrics match the PostgreSQL output in reports/evidence/thresholds.csv. These checks cover the HTML dashboard only.
