WITH hours AS (
    SELECT v.patient_id, v.icu_los_hour, s.sepsis_ever, s.sepsis_onset_hour,
           CASE WHEN NOT s.sepsis_ever                             THEN 'Never septic'
                WHEN v.icu_los_hour BETWEEN s.sepsis_onset_hour - 12
                                        AND s.sepsis_onset_hour     THEN 'Septic: 12 h before onset'
                WHEN v.icu_los_hour < s.sepsis_onset_hour - 12      THEN 'Septic: earlier stay'
                ELSE 'Septic: after onset' END                    AS period,
           l.lactate, l.wbc, l.creatinine, l.platelets, l.bilirubin_total, l.ph, l.fio2
    FROM clinical.hourly_vitals v
    JOIN clinical.icu_stays s USING (patient_id)
    LEFT JOIN clinical.hourly_labs l USING (patient_id, icu_los_hour)
)
SELECT period,
       COUNT(*)                                                     AS patient_hours,
       ROUND(100.0 * COUNT(lactate)         / COUNT(*), 2)          AS lactate_measured_pct,
       ROUND(100.0 * COUNT(wbc)             / COUNT(*), 2)          AS wbc_measured_pct,
       ROUND(100.0 * COUNT(creatinine)      / COUNT(*), 2)          AS creatinine_measured_pct,
       ROUND(100.0 * COUNT(platelets)       / COUNT(*), 2)          AS platelets_measured_pct,
       ROUND(100.0 * COUNT(bilirubin_total) / COUNT(*), 2)          AS bilirubin_measured_pct,
       ROUND(100.0 * COUNT(ph)              / COUNT(*), 2)          AS ph_measured_pct,
       ROUND(100.0 * COUNT(fio2)            / COUNT(*), 2)          AS fio2_measured_pct
FROM hours
GROUP BY period
ORDER BY period;

