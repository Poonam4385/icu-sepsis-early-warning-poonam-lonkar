CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS clinical;
CREATE SCHEMA IF NOT EXISTS analytics;
 
-- ---------- STAGING: one row per patient-hour, as loaded ----------
DROP TABLE IF EXISTS staging.hourly_raw;
CREATE TABLE staging.hourly_raw (
    patient_id TEXT NOT NULL, iculos SMALLINT NOT NULL,
    hr REAL, o2sat REAL, temp REAL, sbp REAL, map REAL, dbp REAL, resp REAL, etco2 REAL,
    base_excess REAL, hco3 REAL, fio2 REAL, ph REAL, paco2 REAL, sao2 REAL, ast REAL,
    bun REAL, alkalinephos REAL, calcium REAL, chloride REAL, creatinine REAL,
    bilirubin_direct REAL, glucose REAL, lactate REAL, magnesium REAL, phosphate REAL,
    potassium REAL, bilirubin_total REAL, troponin_i REAL, hct REAL, hgb REAL, ptt REAL,
    wbc REAL, fibrinogen REAL, platelets REAL,
    age REAL, gender SMALLINT, unit1 SMALLINT, unit2 SMALLINT, hosp_adm_time REAL,
    sepsis_label SMALLINT NOT NULL
);
 
-- ---------- CLINICAL: normalised ----------
CREATE TABLE clinical.patients (
    patient_id  TEXT PRIMARY KEY,
    age         REAL CHECK (age BETWEEN 0 AND 120),
    gender      SMALLINT CHECK (gender IN (0, 1)),
    age_band    TEXT GENERATED ALWAYS AS (
                  CASE WHEN age < 45 THEN '18-44' WHEN age < 65 THEN '45-64'
                       WHEN age < 80 THEN '65-79' ELSE '80+' END) STORED
);
 
CREATE TABLE clinical.icu_stays (
    stay_id            BIGSERIAL PRIMARY KEY,
    patient_id         TEXT NOT NULL UNIQUE REFERENCES clinical.patients (patient_id),
    icu_unit           TEXT NOT NULL CHECK (icu_unit IN ('MICU', 'SICU', 'Unknown')),
    hosp_adm_time_h    REAL,
    icu_los_hours      SMALLINT NOT NULL,
    sepsis_ever        BOOLEAN NOT NULL,
    first_label_hour   SMALLINT,                 -- first hour with SepsisLabel = 1
    sepsis_onset_hour  SMALLINT                  -- first_label_hour + 6 (clinical onset)
);
 
-- Dense hourly grid: one row for EVERY ICU hour; also carries the label
CREATE TABLE clinical.hourly_vitals (
    patient_id    TEXT NOT NULL REFERENCES clinical.icu_stays (patient_id) ON DELETE CASCADE,
    icu_los_hour  SMALLINT NOT NULL CHECK (icu_los_hour >= 1),
    hr REAL, o2sat REAL, temp REAL, sbp REAL, map REAL, dbp REAL, resp REAL, etco2 REAL,
    sepsis_label  SMALLINT NOT NULL CHECK (sepsis_label IN (0, 1)),
    PRIMARY KEY (patient_id, icu_los_hour)      -- composite B-Tree index
);
 
-- Sparse: a row only when at least one lab was resulted that hour
CREATE TABLE clinical.hourly_labs (
    patient_id    TEXT NOT NULL,
    icu_los_hour  SMALLINT NOT NULL,
    base_excess REAL, hco3 REAL, fio2 REAL CHECK (fio2 BETWEEN 0.21::real AND 1.0::real), ph REAL,
    paco2 REAL, sao2 REAL, ast REAL, bun REAL, alkalinephos REAL, calcium REAL,
    chloride REAL, creatinine REAL, bilirubin_direct REAL, glucose REAL, lactate REAL,
    magnesium REAL, phosphate REAL, potassium REAL, bilirubin_total REAL, troponin_i REAL,
    hct REAL, hgb REAL, ptt REAL, wbc REAL, fibrinogen REAL, platelets REAL,
    PRIMARY KEY (patient_id, icu_los_hour),
    FOREIGN KEY (patient_id, icu_los_hour)
        REFERENCES clinical.hourly_vitals (patient_id, icu_los_hour) ON DELETE CASCADE
);
 
CREATE TABLE clinical.risk_predictions (
    patient_id        TEXT NOT NULL,
    icu_los_hour      SMALLINT NOT NULL,
    model_version     TEXT NOT NULL,
    cv_fold           SMALLINT NOT NULL,          -- fold in which this patient was held out
    risk_probability  REAL NOT NULL CHECK (risk_probability BETWEEN 0 AND 1),
    driver_1 TEXT, driver_1_shap REAL,
    driver_2 TEXT, driver_2_shap REAL,
    driver_3 TEXT, driver_3_shap REAL,
    scored_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (patient_id, icu_los_hour, model_version),
    FOREIGN KEY (patient_id, icu_los_hour)
        REFERENCES clinical.hourly_vitals (patient_id, icu_los_hour) ON DELETE CASCADE
);
 
-- ---------- Supporting B-Tree indexes ----------
CREATE INDEX idx_stays_unit        ON clinical.icu_stays (icu_unit, sepsis_ever);
CREATE INDEX idx_labs_lactate      ON clinical.hourly_labs (patient_id, icu_los_hour)
                                   INCLUDE (lactate) WHERE lactate IS NOT NULL;
CREATE INDEX idx_risk_model_prob   ON clinical.risk_predictions (model_version, risk_probability DESC);


