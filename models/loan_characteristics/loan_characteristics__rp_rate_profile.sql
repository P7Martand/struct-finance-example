{{
  config({    
    "materialized": "ephemeral",
    "database": "dev",
    "schema": "schema"
  })
}}

WITH en_enriched AS (

  SELECT *
  
  FROM {{ ref('loan_characteristics__en_enriched')}}

),

rp_rate_agg AS (

  SELECT 
    rate_bucket,
    COUNT(*) AS loan_count,
    ROUND(SUM(current_balance), 2) AS total_balance,
    ROUND(AVG(current_balance), 2) AS avg_balance,
    ROUND(AVG(fico_score), 0) AS avg_fico,
    ROUND(AVG(ltv_ratio) * 100, 2) AS avg_ltv_pct,
    ROUND(AVG(dti) * 100, 2) AS avg_dti_pct,
    ROUND(SUM(CASE
      WHEN days_dlq > 0
        THEN 1
      ELSE 0
    END) * 100.0 / NULLIF(COUNT(*), 0), 2) AS delinquency_rate_pct
  
  FROM en_enriched AS rp_source
  
  GROUP BY rate_bucket

),

rp_totals AS (

  SELECT SUM(total_balance) AS grand_total_balance
  
  FROM rp_rate_agg

),

rp_rate_profile AS (

  SELECT 
    a.rate_bucket,
    a.loan_count,
    a.total_balance,
    a.avg_balance,
    a.avg_fico,
    a.avg_ltv_pct,
    a.avg_dti_pct,
    a.delinquency_rate_pct,
    ROUND(a.total_balance * 100.0 / NULLIF(t.grand_total_balance, 0), 2) AS pct_of_total_balance
  
  FROM rp_rate_agg AS a
  CROSS JOIN rp_totals AS t

)

SELECT *

FROM rp_rate_profile
