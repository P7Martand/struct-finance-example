{{
  config({    
    "materialized": "ephemeral",
    "database": "dev",
    "schema": "schema"
  })
}}

WITH lc_loan_tape AS (

  SELECT * 
  
  FROM {{ ref('loan_tape')}}

),

en_enriched AS (

  SELECT 
    TRY_CAST(orig_loan_interest_rate AS DOUBLE) AS orig_rate,
    TRY_CAST(orig_loan_term AS INTEGER) AS orig_term,
    TRY_CAST(orig_loan_amount AS DOUBLE) AS orig_amount,
    TRY_CAST(curr_principal_balance AS DOUBLE) AS current_balance,
    TRY_CAST(original_fico AS DOUBLE) AS fico_score,
    CAST(fico_band AS VARCHAR) AS credit_tier,
    TRY_CAST(orig_ltv AS DOUBLE) AS ltv_ratio,
    TRY_CAST(dti_ratio AS DOUBLE) AS dti,
    TRY_CAST(days_delinquent AS INTEGER) AS days_dlq,
    CAST(new_used_flag AS VARCHAR) AS collateral_condition,
    TRY_CAST(remaining_amortization_term AS INTEGER) AS remaining_term,
    TRY_CAST(loan_age AS INTEGER) AS age_months,
    CAST(borrower_state AS VARCHAR) AS borrower_state,
    CASE
      WHEN TRY_CAST(orig_loan_interest_rate AS DOUBLE) < 0.03
        THEN '0-3%'
      WHEN TRY_CAST(orig_loan_interest_rate AS DOUBLE) < 0.05
        THEN '3-5%'
      WHEN TRY_CAST(orig_loan_interest_rate AS DOUBLE) < 0.07
        THEN '5-7%'
      WHEN TRY_CAST(orig_loan_interest_rate AS DOUBLE) < 0.09
        THEN '7-9%'
      WHEN TRY_CAST(orig_loan_interest_rate AS DOUBLE) < 0.12
        THEN '9-12%'
      ELSE '12%+'
    END AS rate_bucket,
    CASE
      WHEN TRY_CAST(orig_loan_term AS INTEGER) <= 36
        THEN '0-36 mo'
      WHEN TRY_CAST(orig_loan_term AS INTEGER) <= 48
        THEN '37-48 mo'
      WHEN TRY_CAST(orig_loan_term AS INTEGER) <= 60
        THEN '49-60 mo'
      WHEN TRY_CAST(orig_loan_term AS INTEGER) <= 72
        THEN '61-72 mo'
      ELSE '73+ mo'
    END AS term_bucket,
    CASE
      WHEN TRY_CAST(orig_loan_amount AS DOUBLE) < 15000
        THEN 'Under 15K'
      WHEN TRY_CAST(orig_loan_amount AS DOUBLE) < 25000
        THEN '15K-25K'
      WHEN TRY_CAST(orig_loan_amount AS DOUBLE) < 35000
        THEN '25K-35K'
      WHEN TRY_CAST(orig_loan_amount AS DOUBLE) < 50000
        THEN '35K-50K'
      ELSE '50K+'
    END AS balance_bucket,
    CASE
      WHEN TRY_CAST(orig_ltv AS DOUBLE) <= 0.8
        THEN '0-80%'
      WHEN TRY_CAST(orig_ltv AS DOUBLE) <= 1.0
        THEN '80-100%'
      WHEN TRY_CAST(orig_ltv AS DOUBLE) <= 1.2
        THEN '100-120%'
      ELSE '120%+'
    END AS ltv_bucket
  
  FROM lc_loan_tape AS en_loan_tape

)

SELECT *

FROM en_enriched
