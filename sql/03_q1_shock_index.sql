SELECT patient_id,
       icu_los_hour,
       hr, sbp,
       ROUND((hr / NULLIF(sbp, 0))::numeric, 3)                      AS shock_index,
       ROUND((AVG(hr / NULLIF(sbp, 0)) OVER w6)::numeric, 3)         AS shock_index_6h_avg,
       ROUND((MAX(hr / NULLIF(sbp, 0)) OVER w6)::numeric, 3)         AS shock_index_6h_max,
       COUNT(sbp) OVER w6                                            AS sbp_readings_6h,
       CASE WHEN AVG(hr / NULLIF(sbp, 0)) OVER w6 >= 1.0 THEN 'Shock index >= 1.0 (6 h)'
            WHEN AVG(hr / NULLIF(sbp, 0)) OVER w6 >= 0.9 THEN 'Shock index 0.9-1.0 (6 h)'
            ELSE 'Within range' END                                  AS shock_index_band
FROM clinical.hourly_vitals
WINDOW w6 AS (PARTITION BY patient_id
              ORDER BY icu_los_hour
              RANGE BETWEEN 5 PRECEDING AND CURRENT ROW)   -- current hour + 5 earlier hours
ORDER BY patient_id, icu_los_hour;

