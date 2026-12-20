WITH cohort AS (
    SELECT s.patient_id, s.icu_unit, s.icu_los_hours, s.sepsis_ever, s.sepsis_onset_hour,
           p.age_band,
           CASE p.gender WHEN 1 THEN 'Male' WHEN 0 THEN 'Female' ELSE 'Unknown' END AS gender
    FROM clinical.icu_stays s
    JOIN clinical.patients p USING (patient_id)
)
SELECT CASE WHEN GROUPING(icu_unit) = 0   THEN 'ICU unit'
            WHEN GROUPING(age_band) = 0   THEN 'Age band'
            WHEN GROUPING(gender) = 0     THEN 'Gender'
            ELSE 'All patients' END                                      AS dimension,
       COALESCE(icu_unit, age_band, gender, 'All')           AS grp,
       COUNT(*)                                                          AS patients,
       SUM(sepsis_ever::int)                                             AS septic_patients,
       ROUND(100.0 * AVG(sepsis_ever::int), 2)                           AS sepsis_prevalence_pct,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY icu_los_hours)        AS median_icu_los_h,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY sepsis_onset_hour)
           FILTER (WHERE sepsis_ever)                                    AS median_onset_icu_hour
FROM cohort
GROUP BY GROUPING SETS ((icu_unit), (age_band), (gender), ())
ORDER BY dimension, grp;

