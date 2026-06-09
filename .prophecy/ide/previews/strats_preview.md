# Loan Tape Analysis -- Project Preview

**Total Loans**: 65,867
**Total Origination Balance**: $2,505,973,393
**Total Current Balance**: $2,034,742,702

---

## Project Overview

This project analyzes an auto loan securitization tape containing 65,867 loans with approximately $2.5 billion in origination balance. Two analytical pipelines stratify the portfolio by credit quality and loan characteristics, producing summary-level metrics suitable for investor reporting, surveillance, and risk monitoring.

Both pipelines are generic -- they rely only on standard loan tape column names and contain no vehicle-specific logic.

---

## Pipeline 1: Credit Stratification

Stratifies the portfolio by FICO band and computes weighted-average risk metrics and delinquency rates at each tier.

### FICO Band Summary

| FICO Band   | Loan Count | % of Count | Orig Balance       | % of Orig Bal | Curr Balance       | % of Curr Bal |
|-------------|------------|------------|--------------------|--------------|--------------------|--------------|
| Super Prime | 51,413     | 78.06%     | $1,918,279,256     | 76.55%       | $1,547,001,378     | 76.03%       |
| Prime       | 11,933     | 18.12%     | $483,896,661       | 19.31%       | $399,954,006       | 19.66%       |
| Near Prime  | 2,521      | 3.83%      | $103,797,477       | 4.14%        | $87,787,318        | 4.31%        |

### Weighted-Average Metrics by FICO Band

| FICO Band   | WA Interest Rate | WA Orig LTV | WA Curr LTV | Avg Orig Amount | Avg Curr Balance | Avg Orig Term | Avg Loan Age |
|-------------|-----------------|-------------|-------------|-----------------|-----------------|---------------|-------------|
| Super Prime | 5.26%           | 100.01%     | 84.84%      | $37,311         | $30,090         | 64.7 mo       | 11.7 mo     |
| Prime       | 6.33%           | 118.25%     | 102.33%     | $40,551         | $33,517         | 69.7 mo       | 13.1 mo     |
| Near Prime  | 8.77%           | 123.04%     | 108.41%     | $41,173         | $34,822         | 71.6 mo       | 13.3 mo     |

### Delinquency

Zero delinquencies across all FICO bands at the snapshot date (30+ DPD, 60+ DPD, and 90+ DPD counts are all 0).

### Key Observations -- Credit

- The portfolio is heavily concentrated in Super Prime borrowers (78% of loans, 77% of balance), consistent with a prime auto ABS shelf.
- WA interest rate increases monotonically from Super Prime (5.26%) to Near Prime (8.77%), reflecting appropriate risk-based pricing.
- WA origination LTV runs above 100% across all tiers, reaching 123% for Near Prime. This is typical of auto loans where negative equity and dealer markups push LTV above par.
- Current LTV has compressed relative to origination LTV across all bands, indicating normal amortization and/or collateral value appreciation.
- The pool is relatively seasoned at 11-13 months on average, with zero delinquencies -- a clean snapshot.

---

## Pipeline 2: Loan Characteristics

Stratifies the portfolio across three dimensions -- Original Loan Term, Interest Rate buckets, and Loan-to-Value bands -- with per-bucket loan counts, balance concentration, and weighted-average metrics.

### Term Distribution

| Term Bucket   | Loan Count | % of Count | Orig Balance     | % of Orig Bal | Avg Orig Amt | WA Rate | WA Orig LTV |
|---------------|------------|------------|------------------|--------------|--------------|---------|-----------  |
| 73+ months    | 34,111     | 51.79%     | $1,459,106,000   | 58.23%       | $42,775      | 6.04%   | 114.29%     |
| 61-72 months  | 23,505     | 35.69%     | $780,993,536     | 31.17%       | $33,227      | 5.37%   | 93.16%      |
| 49-60 months  | 6,611      | 10.04%     | $227,120,304     | 9.06%        | $34,355      | 3.82%   | 85.77%      |
| 37-48 months  | 1,504      | 2.28%      | $36,314,025      | 1.45%        | $24,145      | 4.40%   | 73.90%      |
| 0-36 months   | 136        | 0.21%      | $2,439,529       | 0.10%        | $17,938      | 5.38%   | 64.23%      |

### LTV Distribution

| LTV Bucket | Loan Count | % of Count | Orig Balance     | % of Orig Bal | Avg Orig Amt | WA Rate | WA Orig LTV |
|------------|------------|------------|------------------|--------------|--------------|---------|-----------  |
| >110%      | 24,219     | 36.77%     | $1,126,940,298   | 44.97%       | $46,531      | 6.05%   | 127.75%     |
| 100-110%   | 8,955      | 13.60%     | $379,191,754     | 15.13%       | $42,344      | 5.43%   | 105.11%     |
| 90-100%    | 7,917      | 12.02%     | $307,134,271     | 12.26%       | $38,794      | 5.29%   | 95.17%      |
| 80-90%     | 6,560      | 9.96%      | $229,838,899     | 9.17%        | $35,036      | 5.17%   | 85.26%      |
| <=80%      | 18,216     | 27.66%     | $462,868,172     | 18.47%       | $25,410      | 5.12%   | 63.05%      |

### Interest Rate

All 65,867 loans fall in the 0-2% bucket as stored in the tape. The raw rate field appears to represent a monthly or decimal-format rate (all values below 0.10). The balance-weighted annualized average across the pool is approximately 5.61%.

### Key Observations -- Characteristics

- Over half the pool (51.8% by count, 58.2% by balance) has original terms exceeding 72 months, reflecting the industry trend toward extended auto loan terms. Combined with the 61-72 month bucket, loans of 5+ years make up 87.5% of the portfolio.
- Short-term loans (36 months or less) are negligible at 0.2% of count.
- Higher-term buckets carry higher WA rates (6.04% for 73+ vs. 3.82% for 49-60 months) and higher origination LTVs (114% vs. 86%), indicating a positive correlation between term extension, rate, and leverage.
- The LTV distribution is top-heavy: 50.4% of loans by count (60.1% by balance) originated above 100% LTV. This is structurally typical of new-vehicle auto ABS where GAP/warranty products and dealer fees inflate the financed amount above collateral value.
- Loans at or below 80% LTV represent 27.7% of count but only 18.5% of balance, reflecting their smaller average loan sizes ($25,410 vs. $46,531 for >110% LTV).

---

## Dashboards

Two Analysis dashboards are available for interactive exploration:

- **Credit Stratification Dashboard** (`apps/credit_stratification_dashboard.py`) -- Bar charts for loan count and balance by FICO band, donut chart for origination balance distribution, WA rate and LTV comparison, and a full data preview table.
- **Loan Characteristics Dashboard** (`apps/loan_characteristics_dashboard.py`) -- Bar charts for loan count, origination balance, and WA interest rate across all stratification buckets, plus a full data preview table.

---

## Data Notes

- All weighted-average metrics (WA rate, WA LTV) are balance-weighted using origination balance.
- Delinquency rates are calculated as count-based ratios (delinquent loans / total loans in band).
- The interest rate field in the source tape stores rates in decimal form (e.g., 0.056 rather than 5.6%). The pipelines compute WA rates using these raw values.
- Pipelines are designed to be generic and reusable with any loan tape that shares the same standard column names (fico_band, orig_loan_amount, curr_loan_balance, orig_loan_interest_rate, orig_ltv, curr_ltv, orig_loan_term, loan_age, days_delinquent).
