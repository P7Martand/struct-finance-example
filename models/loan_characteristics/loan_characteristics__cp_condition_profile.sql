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

cp_condition_agg AS (

  SELECT 
    collateral_condition,
    COUNT(*) AS loan_count,
    ROUND(SUM(current_balance), 2) AS total_balance,
    ROUND(AVG(current_balance), 2) AS avg_balance,
    ROUND(AVG(orig_rate) * 100, 2) AS avg_rate_pct,
    ROUND(AVG(fico_score), 0) AS avg_fico,
    ROUND(AVG(ltv_ratio) * 100, 2) AS avg_ltv_pct,
    ROUND(AVG(dti) * 100, 2) AS avg_dti_pct,
    ROUND(SUM(CASE
      WHEN days_dlq > 0
        THEN 1
      ELSE 0
    END) * 100.0 / NULLIF(COUNT(*), 0), 2) AS delinquency_rate_pct
  
  FROM en_enriched AS cp_source
  
  GROUP BY collateral_condition

),

cp_totals AS (

  SELECT SUM(total_balance) AS grand_total_balance
  
  FROM cp_condition_agg

),

cp_condition_profile AS (

  SELECT 
    a.collateral_condition,
    a.loan_count,
    a.total_balance,
    a.avg_balance,
    a.avg_rate_pct,
    a.avg_fico,
    a.avg_ltv_pct,
    a.avg_dti_pct,
    a.delinquency_rate_pct,
    ROUND(a.total_balance * 100.0 / NULLIF(t.grand_total_balance, 0), 2) AS pct_of_total_balance
  
  FROM cp_condition_agg AS a
  CROSS JOIN cp_totals AS t

)

SELECT *

FROM cp_condition_profile
