WITH params AS (SELECT 0.05::real AS thr, 'lgbm_v1'::text AS model_version),
scored AS (
    SELECT r.patient_id, r.icu_los_hour, (r.risk_probability >= p.thr) AS alert,
           s.icu_unit, s.sepsis_ever, s.sepsis_onset_hour
    FROM clinical.risk_predictions r
    JOIN clinical.icu_stays s USING (patient_id)
    CROSS JOIN params p
    WHERE r.model_version = p.model_version
),
episodes AS (
    SELECT *,
           alert AND NOT COALESCE(LAG(alert) OVER (PARTITION BY patient_id
                                                   ORDER BY icu_los_hour), FALSE) AS new_episode
    FROM scored
),
per_patient AS (
    SELECT patient_id, icu_unit, sepsis_ever, sepsis_onset_hour,
           COUNT(*)                                   AS hours_observed,
           SUM(new_episode::int)                      AS alert_episodes,
           MIN(icu_los_hour) FILTER (WHERE alert)     AS first_alert_hour
    FROM episodes
    GROUP BY patient_id, icu_unit, sepsis_ever, sepsis_onset_hour
)
SELECT COALESCE(icu_unit, 'All units')                                         AS icu_unit,
       COUNT(*)                                                                AS patients,
       ROUND(SUM(alert_episodes) * 24.0 / SUM(hours_observed), 3)             AS alert_episodes_per_patient_day,
       ROUND(100.0 * SUM(alert_episodes) FILTER (WHERE NOT sepsis_ever)
                   / NULLIF(SUM(alert_episodes), 0), 1)                        AS pct_episodes_in_never_septic,
       ROUND(100.0 * AVG(COALESCE(first_alert_hour <= sepsis_onset_hour, FALSE)::int)
                     FILTER (WHERE sepsis_ever), 1)                            AS pct_septic_warned_by_onset,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY sepsis_onset_hour - first_alert_hour)
           FILTER (WHERE sepsis_ever AND first_alert_hour <= sepsis_onset_hour) AS median_lead_time_h
FROM per_patient
GROUP BY ROLLUP (icu_unit)
ORDER BY icu_unit;

