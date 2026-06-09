from prophecy_analysis_sdk import *

meta_info = MetaInfo(
    pipeline_id="credit_stratification",
    description="Credit stratification dashboard showing FICO band distribution, risk metrics, and portfolio concentration for ABS loan tape analysis."
)

with Analysis(meta_info=meta_info) as analysis:
    analysis.text(
        text="# Credit Stratification Dashboard\n\nPortfolio breakdown by FICO credit band. Covers balance concentration, weighted-average coupon, delinquency rates, and key risk metrics across Super Prime, Prime, Near Prime, and Subprime segments."
    )

    # Bar chart: Loan Count by FICO Band
    analysis.bar_chart(
        source="fico_band_metrics",
        title="Loan Count by FICO Band",
        x_axis_column="fico_band",
        y_axis_columns=[
            YAxisColumn(name="loan_count", agg=AggregationType.SUM, color="#4c4ddc")
        ]
    )

    # Bar chart: Total Balance by FICO Band
    analysis.bar_chart(
        source="fico_band_metrics",
        title="Total Balance by FICO Band ($)",
        x_axis_column="fico_band",
        y_axis_columns=[
            YAxisColumn(name="total_balance", agg=AggregationType.SUM, color="#088ab2")
        ]
    )

    # Bar chart: Balance Concentration (%) by FICO Band
    analysis.bar_chart(
        source="fico_band_metrics",
        title="Balance Concentration by FICO Band (%)",
        x_axis_column="fico_band",
        y_axis_columns=[
            YAxisColumn(name="pct_of_total_balance", agg=AggregationType.SUM, color="#6366f1")
        ]
    )

    # Pie chart: Portfolio Share by FICO Band
    analysis.pie_chart(
        source="fico_band_metrics",
        title="Portfolio Share by FICO Band",
        x_axis_column="fico_band",
        y_axis_columns=[
            YAxisColumn(name="pct_of_total_count", agg=AggregationType.SUM, color="#4c4ddc")
        ],
        chart_style=PieStyle.DONUT
    )

    # Bar chart: Weighted Average Coupon by FICO Band
    analysis.bar_chart(
        source="fico_band_metrics",
        title="Weighted Average Coupon by FICO Band (%)",
        x_axis_column="fico_band",
        y_axis_columns=[
            YAxisColumn(name="weighted_avg_coupon_pct", agg=AggregationType.SUM, color="#f59e0b")
        ]
    )

    # Bar chart: Average FICO Score by Band
    analysis.bar_chart(
        source="fico_band_metrics",
        title="Average FICO Score by Band",
        x_axis_column="fico_band",
        y_axis_columns=[
            YAxisColumn(name="avg_fico", agg=AggregationType.SUM, color="#10b981")
        ]
    )

    # Bar chart: Delinquency Rate and Serious Delinquency Rate by FICO Band
    analysis.bar_chart(
        source="fico_band_metrics",
        title="Delinquency Rates by FICO Band (%)",
        x_axis_column="fico_band",
        y_axis_columns=[
            YAxisColumn(name="delinquency_rate_pct", agg=AggregationType.SUM, color="#ef4444"),
            YAxisColumn(name="serious_delinq_rate_pct", agg=AggregationType.SUM, color="#7c3aed")
        ],
        show_legend=True
    )

    # Bar chart: Average LTV and DTI by FICO Band
    analysis.bar_chart(
        source="fico_band_metrics",
        title="Average LTV and DTI by FICO Band (%)",
        x_axis_column="fico_band",
        y_axis_columns=[
            YAxisColumn(name="avg_ltv_pct", agg=AggregationType.SUM, color="#0891b2"),
            YAxisColumn(name="avg_dti_pct", agg=AggregationType.SUM, color="#d946ef")
        ],
        show_legend=True
    )

    # Data preview table with full metrics
    analysis.data_preview(
        source="fico_band_metrics",
        title="FICO Band Detail Table",
        columns=[
            Column(column="fico_band", label="FICO Band"),
            Column(column="loan_count", label="Loan Count"),
            Column(column="total_balance", label="Total Balance"),
            Column(column="avg_balance", label="Avg Balance"),
            Column(column="weighted_avg_coupon_pct", label="WAC (%)"),
            Column(column="weighted_avg_maturity_months", label="WAM (mo)"),
            Column(column="avg_fico", label="Avg FICO"),
            Column(column="avg_dti_pct", label="Avg DTI (%)"),
            Column(column="avg_ltv_pct", label="Avg LTV (%)"),
            Column(column="delinquency_rate_pct", label="Delinquency (%)"),
            Column(column="serious_delinq_rate_pct", label="60+ DPD (%)"),
            Column(column="pct_of_total_balance", label="% of Balance"),
            Column(column="pct_of_total_count", label="% of Count")
        ]
    )
