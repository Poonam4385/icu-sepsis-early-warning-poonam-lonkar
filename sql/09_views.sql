CREATE MATERIALIZED VIEW analytics.mv_triage_board AS
SELECT v.patient_id, v.icu_los_hour, s.icu_unit, p.age, p.age_band, p.gender,
       s.sepsis_ever, s.sepsis_onset_hour, s.icu_los_hours,
       v.hr, v.sbp, v.map, v.resp, v.temp, v.o2sat, v.sepsis_label,
       f.shock_index, f.sf_ratio, f.lactate_locf, f.qsofa_proxy, f.sirs_count,
       f.cardiovascular_flag, f.respiratory_flag, f.renal_flag, f.coagulation_flag,
       f.hepatic_flag, f.hypoperfusion_flag,
       r.model_version, r.risk_probability, r.driver_1, r.driver_2, r.driver_3
FROM clinical.hourly_vitals v
JOIN clinical.icu_stays s USING (patient_id)
JOIN clinical.patients  p USING (patient_id)
JOIN analytics.mv_patient_hour_flags f USING (patient_id, icu_los_hour)
LEFT JOIN clinical.risk_predictions r
       ON r.patient_id = v.patient_id AND r.icu_los_hour = v.icu_los_hour
      AND r.model_version = 'lgbm_v1';
CREATE UNIQUE INDEX ON analytics.mv_triage_board (patient_id, icu_los_hour);
 
CREATE MATERIALIZED VIEW analytics.mv_organ_flags_long AS
SELECT f.patient_id, f.icu_los_hour, o.organ_system, o.flag
FROM analytics.mv_patient_hour_flags f
CROSS JOIN LATERAL (VALUES
    ('Cardiovascular', f.cardiovascular_flag), ('Respiratory', f.respiratory_flag),
    ('Renal', f.renal_flag), ('Coagulation', f.coagulation_flag),
    ('Hepatic', f.hepatic_flag), ('Hypoperfusion (lactate)', f.hypoperfusion_flag)
) AS o (organ_system, flag)
WHERE o.flag;
CREATE UNIQUE INDEX ON analytics.mv_organ_flags_long (patient_id, icu_los_hour, organ_system);
 
CREATE MATERIALIZED VIEW analytics.mv_threshold_performance AS
WITH thr AS (SELECT generate_series(5, 95, 5) AS threshold_pct),
hourly AS (
    SELECT t.threshold_pct, r.patient_id, r.icu_los_hour, v.sepsis_label,
           (r.risk_probability * 100 >= t.threshold_pct) AS alert
    FROM clinical.risk_predictions r
    JOIN clinical.hourly_vitals v USING (patient_id, icu_los_hour)
    CROSS JOIN thr t
    WHERE r.model_version = 'lgbm_v1'
),
ep AS (
    SELECT *, alert AND NOT COALESCE(LAG(alert) OVER (PARTITION BY threshold_pct, patient_id
                                     ORDER BY icu_los_hour), FALSE) AS new_episode
    FROM hourly
),
pp AS (
    SELECT e.threshold_pct, e.patient_id, s.sepsis_ever, s.sepsis_onset_hour,
           COUNT(*) AS hours, SUM(e.new_episode::int) AS episodes,
           SUM((e.alert AND e.sepsis_label = 1)::int)  AS tp_h,
           SUM((e.alert AND e.sepsis_label = 0)::int)  AS fp_h,
           SUM((NOT e.alert AND e.sepsis_label = 1)::int) AS fn_h,
           SUM((NOT e.alert AND e.sepsis_label = 0)::int) AS tn_h,
           MIN(e.icu_los_hour) FILTER (WHERE e.alert) AS first_alert_hour
    FROM ep e JOIN clinical.icu_stays s USING (patient_id)
    GROUP BY e.threshold_pct, e.patient_id, s.sepsis_ever, s.sepsis_onset_hour
)
SELECT threshold_pct,
       ROUND(SUM(tp_h)::numeric / NULLIF(SUM(tp_h + fn_h), 0), 4)        AS hourly_sensitivity,
       ROUND(SUM(tn_h)::numeric / NULLIF(SUM(tn_h + fp_h), 0), 4)        AS hourly_specificity,
       ROUND(SUM(episodes) * 24.0 / SUM(hours), 3)                       AS alert_episodes_per_patient_day,
       ROUND(100.0 * SUM(episodes) FILTER (WHERE NOT sepsis_ever)
                   / NULLIF(SUM(episodes), 0), 1)                         AS false_alarm_episode_pct,
       ROUND(100.0 * AVG(COALESCE(first_alert_hour <= sepsis_onset_hour, FALSE)::int)
                     FILTER (WHERE sepsis_ever), 1)                       AS septic_warned_pct,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY sepsis_onset_hour - first_alert_hour)
           FILTER (WHERE sepsis_ever AND first_alert_hour <= sepsis_onset_hour) AS median_lead_time_h
FROM pp
GROUP BY threshold_pct;
CREATE UNIQUE INDEX ON analytics.mv_threshold_performance (threshold_pct);
 
-- After each new model run:
-- REFRESH MATERIALIZED VIEW CONCURRENTLY analytics.mv_patient_hour_flags;  (and the others)

