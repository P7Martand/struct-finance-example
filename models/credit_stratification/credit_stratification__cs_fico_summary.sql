{{
  config({    
    "materialized": "ephemeral",
    "database": "dev",
    "schema": "schema"
  })
}}

WITH loan_tape_seed AS (

  SELECT * 
  
  FROM {{ ref('loan_tape')}}

),

cs_valid_loans AS (

  SELECT * 
  
  FROM loan_tape_seed AS cs_loan_tape
  
  WHERE fico_band IS NOT NULL AND CAST(fico_band AS VARCHAR) != 'null'

),

cs_fico_agg AS (

  SELECT 
    CAST(fico_band AS VARCHAR) AS fico_band,
    COUNT(*) AS loan_count,
    ROUND(SUM(TRY_CAST(curr_principal_balance AS DOUBLE)), 2) AS total_balance,
    ROUND(AVG(TRY_CAST(curr_principal_balance AS DOUBLE)), 2) AS avg_balance,
    ROUND(
      SUM(TRY_CAST(orig_loan_interest_rate AS DOUBLE) * TRY_CAST(curr_principal_balance AS DOUBLE))
      / NULLIF(SUM(TRY_CAST(curr_principal_balance AS DOUBLE)), 0)
      * 100, 
      2) AS weighted_avg_coupon_pct,
    ROUND(
      SUM(TRY_CAST(remaining_amortization_term AS DOUBLE) * TRY_CAST(curr_principal_balance AS DOUBLE))
      / NULLIF(SUM(TRY_CAST(curr_principal_balance AS DOUBLE)), 0), 
      1) AS weighted_avg_maturity_months,
    ROUND(AVG(TRY_CAST(original_fico AS DOUBLE)), 0) AS avg_fico,
    ROUND(AVG(TRY_CAST(dti_ratio AS DOUBLE)) * 100, 2) AS avg_dti_pct,
    ROUND(AVG(TRY_CAST(orig_ltv AS DOUBLE)) * 100, 2) AS avg_ltv_pct,
    ROUND(
      SUM(CASE
        WHEN TRY_CAST(days_delinquent AS INTEGER) > 0
          THEN 1
        ELSE 0
      END)
      * 100.0
      / NULLIF(COUNT(*), 0), 
      2) AS delinquency_rate_pct,
    ROUND(
      SUM(CASE
        WHEN TRY_CAST(days_delinquent AS INTEGER) >= 60
          THEN 1
        ELSE 0
      END)
      * 100.0
      / NULLIF(COUNT(*), 0), 
      2) AS serious_delinq_rate_pct
  
  FROM cs_valid_loans
  
  GROUP BY CAST(fico_band AS VARCHAR)

),

cs_pool_totals AS (

  SELECT 
    SUM(total_balance) AS grand_total_balance,
    SUM(loan_count) AS grand_total_count
  
  FROM cs_fico_agg

),

cs_fico_summary AS (

  SELECT 
    a.fico_band,
    a.loan_count,
    a.total_balance,
    a.avg_balance,
    a.weighted_avg_coupon_pct,
    a.weighted_avg_maturity_months,
    a.avg_fico,
    a.avg_dti_pct,
    a.avg_ltv_pct,
    a.delinquency_rate_pct,
    a.serious_delinq_rate_pct,
    ROUND(a.total_balance * 100.0 / NULLIF(t.grand_total_balance, 0), 2) AS pct_of_total_balance,
    ROUND(CAST(a.loan_count AS DOUBLE) * 100.0 / NULLIF(t.grand_total_count, 0), 2) AS pct_of_total_count
  
  FROM cs_fico_agg AS a
  CROSS JOIN cs_pool_totals AS t

)

SELECT *

FROM cs_fico_summary
