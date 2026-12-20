TRUNCATE clinical.patients, clinical.icu_stays, clinical.hourly_vitals,
         clinical.hourly_labs, clinical.risk_predictions CASCADE;
 
INSERT INTO clinical.patients (patient_id, age, gender)
SELECT DISTINCT ON (patient_id) patient_id, age, gender
FROM staging.hourly_raw
ORDER BY patient_id, iculos;
 
INSERT INTO clinical.icu_stays (patient_id, icu_unit, hosp_adm_time_h, icu_los_hours,
                                sepsis_ever, first_label_hour, sepsis_onset_hour)
SELECT patient_id,
       CASE WHEN MAX(unit1) = 1 THEN 'MICU' WHEN MAX(unit2) = 1 THEN 'SICU' ELSE 'Unknown' END,
       MIN(hosp_adm_time),
       MAX(iculos),
       BOOL_OR(sepsis_label = 1),
       MIN(iculos) FILTER (WHERE sepsis_label = 1),
       MIN(iculos) FILTER (WHERE sepsis_label = 1) + 6
FROM staging.hourly_raw
GROUP BY patient_id;
 
INSERT INTO clinical.hourly_vitals
SELECT patient_id, iculos, hr, o2sat, temp, sbp, map, dbp, resp, etco2, sepsis_label
FROM staging.hourly_raw;
 
INSERT INTO clinical.hourly_labs
SELECT patient_id, iculos, base_excess, hco3, fio2, ph, paco2, sao2, ast, bun, alkalinephos,
       calcium, chloride, creatinine, bilirubin_direct, glucose, lactate, magnesium, phosphate,
       potassium, bilirubin_total, troponin_i, hct, hgb, ptt, wbc, fibrinogen, platelets
FROM staging.hourly_raw
WHERE num_nonnulls(base_excess, hco3, fio2, ph, paco2, sao2, ast, bun, alkalinephos, calcium,
                   chloride, creatinine, bilirubin_direct, glucose, lactate, magnesium,
                   phosphate, potassium, bilirubin_total, troponin_i, hct, hgb, ptt, wbc,
                   fibrinogen, platelets) > 0;
 
ANALYZE clinical.patients; ANALYZE clinical.icu_stays;
ANALYZE clinical.hourly_vitals; ANALYZE clinical.hourly_labs;
 
-- Reconciliation: must match the ETL log exactly
SELECT (SELECT COUNT(*) FROM clinical.patients)                     AS patients,
       (SELECT COUNT(*) FROM clinical.hourly_vitals)                AS patient_hours,
       (SELECT COUNT(*) FROM clinical.icu_stays WHERE sepsis_ever)  AS septic_patients,
       (SELECT SUM(sepsis_label) FROM clinical.hourly_vitals)       AS positive_hours;

