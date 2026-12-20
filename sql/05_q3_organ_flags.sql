CREATE MATERIALIZED VIEW analytics.mv_patient_hour_flags AS
WITH grid AS (
    SELECT v.patient_id, v.icu_los_hour, v.hr, v.sbp, v.map, v.resp, v.temp, v.o2sat,
           v.sepsis_label, l.creatinine, l.platelets, l.bilirubin_total, l.lactate,
           l.wbc, l.paco2, l.fio2
    FROM clinical.hourly_vitals v
    LEFT JOIN clinical.hourly_labs l USING (patient_id, icu_los_hour)
),
islands AS (
    SELECT g.*,
           COUNT(creatinine)      OVER w AS cr_grp,
           COUNT(platelets)       OVER w AS plt_grp,
           COUNT(bilirubin_total) OVER w AS bili_grp,
           COUNT(lactate)         OVER w AS lac_grp,
           COUNT(wbc)             OVER w AS wbc_grp,
           COUNT(fio2)            OVER w AS fio2_grp
    FROM grid g
    WINDOW w AS (PARTITION BY patient_id ORDER BY icu_los_hour)
),
locf AS (
    SELECT patient_id, icu_los_hour, hr, sbp, map, resp, temp, o2sat, paco2, sepsis_label,
           MAX(creatinine)      OVER (PARTITION BY patient_id, cr_grp)   AS creatinine_locf,
           MAX(platelets)       OVER (PARTITION BY patient_id, plt_grp)  AS platelets_locf,
           MAX(bilirubin_total) OVER (PARTITION BY patient_id, bili_grp) AS bilirubin_locf,
           MAX(lactate)         OVER (PARTITION BY patient_id, lac_grp)  AS lactate_locf,
           MAX(wbc)             OVER (PARTITION BY patient_id, wbc_grp)  AS wbc_locf,
           MAX(fio2)            OVER (PARTITION BY patient_id, fio2_grp) AS fio2_locf
    FROM islands
)
SELECT patient_id, icu_los_hour, sepsis_label,
       hr / NULLIF(sbp, 0)                                       AS shock_index,
       o2sat / NULLIF(COALESCE(fio2_locf, 0.21), 0)              AS sf_ratio,
       creatinine_locf, platelets_locf, bilirubin_locf, lactate_locf, wbc_locf,
       -- qSOFA proxy (no mental-status data): RR >= 22, SBP <= 100
       COALESCE((resp >= 22)::int, 0) + COALESCE((sbp <= 100)::int, 0)          AS qsofa_proxy,
       -- SIRS count
       COALESCE((temp > 38 OR temp < 36)::int, 0)
     + COALESCE((hr > 90)::int, 0)
     + COALESCE((resp > 20 OR paco2 < 32)::int, 0)
     + COALESCE((wbc_locf > 12 OR wbc_locf < 4)::int, 0)                         AS sirs_count,
       -- Organ-system dysfunction flags
       COALESCE(map < 70, FALSE)                                                 AS cardiovascular_flag,
       COALESCE(o2sat / NULLIF(COALESCE(fio2_locf, 0.21), 0) < 315, FALSE)       AS respiratory_flag,
       COALESCE(creatinine_locf >= 2.0, FALSE)                                   AS renal_flag,
       COALESCE(platelets_locf < 100, FALSE)                                     AS coagulation_flag,
       COALESCE(bilirubin_locf >= 2.0, FALSE)                                    AS hepatic_flag,
       COALESCE(lactate_locf >= 2.0, FALSE)                                      AS hypoperfusion_flag
FROM locf;
 
CREATE UNIQUE INDEX ON analytics.mv_patient_hour_flags (patient_id, icu_los_hour);


