WITH lactate_obs AS (
    SELECT patient_id,
           icu_los_hour,
           lactate,
           LAG(lactate)      OVER w AS prev_lactate,
           LAG(icu_los_hour) OVER w AS prev_hour
    FROM clinical.hourly_labs
    WHERE lactate IS NOT NULL
    WINDOW w AS (PARTITION BY patient_id ORDER BY icu_los_hour)
)
SELECT patient_id,
       icu_los_hour,
       lactate,
       prev_lactate,
       icu_los_hour - prev_hour                                               AS hours_between_draws,
       ROUND(((lactate - prev_lactate) / NULLIF(icu_los_hour - prev_hour, 0))::numeric, 3)
                                                                              AS lactate_velocity_per_h,
       ROUND((100 * (lactate - prev_lactate) / NULLIF(prev_lactate, 0))::numeric, 1)
                                                                              AS pct_change,
       CASE WHEN lactate >= 4                                   THEN 'Severe (>= 4 mmol/L)'
            WHEN lactate >= 2 AND lactate > prev_lactate        THEN 'Elevated and rising'
            WHEN prev_lactate >= 2 AND lactate <= 0.9 * prev_lactate THEN 'Clearing (>= 10% fall)'
            WHEN lactate >= 2                                   THEN 'Elevated, not rising'
            ELSE 'Normal' END                                                 AS lactate_trend
FROM lactate_obs
ORDER BY patient_id, icu_los_hour;

