from prophecy_analysis_sdk import *

meta_info = MetaInfo(
    pipeline_id="loan_characteristics",
    description="Loan characteristics dashboard showing rate, term, and collateral condition profiles with balance distribution and risk metrics."
)

with Analysis(meta_info=meta_info) as analysis:
    analysis.text(
        text="# Loan Characteristics Dashboard\n\nPortfolio analysis by interest rate bucket, loan term bucket, and collateral condition (New vs Used). Each profile shows loan counts, balance concentration, average credit metrics, and delinquency rates."
    )

    # ── Rate Profile Section ──

    analysis.text(
        text="## Interest Rate Profile"
    )

    # Bar chart: Loan Count by Rate Bucket
    analysis.bar_chart(
        source="rate_profile_data",
        title="Loan Count by Rate Bucket",
        x_axis_column="rate_bucket",
        y_axis_columns=[
            YAxisColumn(name="loan_count", agg=AggregationType.SUM, color="#4c4ddc")
        ]
    )

    # Bar chart: Total Balance by Rate Bucket
    analysis.bar_chart(
        source="rate_profile_data",
        title="Total Balance by Rate Bucket ($)",
        x_axis_column="rate_bucket",
        y_axis_columns=[
            YAxisColumn(name="total_balance", agg=AggregationType.SUM, color="#088ab2")
        ]
    )

    # Bar chart: Delinquency Rate by Rate Bucket
    analysis.bar_chart(
        source="rate_profile_data",
        title="Delinquency Rate by Rate Bucket (%)",
        x_axis_column="rate_bucket",
        y_axis_columns=[
            YAxisColumn(name="delinquency_rate_pct", agg=AggregationType.SUM, color="#ef4444")
        ]
    )

    # Bar chart: Avg FICO and Avg LTV by Rate Bucket
    analysis.bar_chart(
        source="rate_profile_data",
        title="Avg FICO and Avg LTV by Rate Bucket",
        x_axis_column="rate_bucket",
        y_axis_columns=[
            YAxisColumn(name="avg_fico", agg=AggregationType.SUM, color="#10b981"),
            YAxisColumn(name="avg_ltv_pct", agg=AggregationType.SUM, color="#f59e0b")
        ],
        show_legend=True
    )

    # Data preview: Rate Profile
    analysis.data_preview(
        source="rate_profile_data",
        title="Rate Profile Detail",
        columns=[
            Column(column="rate_bucket", label="Rate Bucket"),
            Column(column="loan_count", label="Loan Count"),
            Column(column="total_balance", label="Total Balance"),
            Column(column="avg_balance", label="Avg Balance"),
            Column(column="avg_fico", label="Avg FICO"),
            Column(column="avg_ltv_pct", label="Avg LTV (%)"),
            Column(column="avg_dti_pct", label="Avg DTI (%)"),
            Column(column="delinquency_rate_pct", label="Delinquency (%)"),
            Column(column="pct_of_total_balance", label="% of Balance")
        ]
    )

    # ── Term Profile Section ──

    analysis.text(
        text="## Loan Term Profile"
    )

    # Bar chart: Loan Count by Term Bucket
    analysis.bar_chart(
        source="term_profile_data",
        title="Loan Count by Term Bucket",
        x_axis_column="term_bucket",
        y_axis_columns=[
            YAxisColumn(name="loan_count", agg=AggregationType.SUM, color="#6366f1")
        ]
    )

    # Bar chart: Total Balance by Term Bucket
    analysis.bar_chart(
        source="term_profile_data",
        title="Total Balance by Term Bucket ($)",
        x_axis_column="term_bucket",
        y_axis_columns=[
            YAxisColumn(name="total_balance", agg=AggregationType.SUM, color="#0891b2")
        ]
    )

    # Pie chart: Balance Share by Term Bucket
    analysis.pie_chart(
        source="term_profile_data",
        title="Balance Share by Term Bucket",
        x_axis_column="term_bucket",
        y_axis_columns=[
            YAxisColumn(name="pct_of_total_balance", agg=AggregationType.SUM, color="#4c4ddc")
        ],
        chart_style=PieStyle.DONUT
    )

    # Bar chart: Delinquency and Avg Rate by Term Bucket
    analysis.bar_chart(
        source="term_profile_data",
        title="Delinquency Rate and Avg Rate by Term (%)",
        x_axis_column="term_bucket",
        y_axis_columns=[
            YAxisColumn(name="delinquency_rate_pct", agg=AggregationType.SUM, color="#ef4444"),
            YAxisColumn(name="avg_rate_pct", agg=AggregationType.SUM, color="#f59e0b")
        ],
        show_legend=True
    )

    # Data preview: Term Profile
    analysis.data_preview(
        source="term_profile_data",
        title="Term Profile Detail",
        columns=[
            Column(column="term_bucket", label="Term Bucket"),
            Column(column="loan_count", label="Loan Count"),
            Column(column="total_balance", label="Total Balance"),
            Column(column="avg_balance", label="Avg Balance"),
            Column(column="avg_rate_pct", label="Avg Rate (%)"),
            Column(column="avg_fico", label="Avg FICO"),
            Column(column="avg_ltv_pct", label="Avg LTV (%)"),
            Column(column="delinquency_rate_pct", label="Delinquency (%)"),
            Column(column="pct_of_total_balance", label="% of Balance")
        ]
    )

    # ── Condition Profile Section ──

    analysis.text(
        text="## Collateral Condition Profile (New vs Used)"
    )

    # Bar chart: Loan Count by Condition
    analysis.bar_chart(
        source="condition_profile_data",
        title="Loan Count by Condition",
        x_axis_column="collateral_condition",
        y_axis_columns=[
            YAxisColumn(name="loan_count", agg=AggregationType.SUM, color="#4c4ddc")
        ]
    )

    # Bar chart: Total Balance by Condition
    analysis.bar_chart(
        source="condition_profile_data",
        title="Total Balance by Condition ($)",
        x_axis_column="collateral_condition",
        y_axis_columns=[
            YAxisColumn(name="total_balance", agg=AggregationType.SUM, color="#088ab2")
        ]
    )

    # Bar chart: Risk Metrics by Condition
    analysis.bar_chart(
        source="condition_profile_data",
        title="Risk Metrics by Condition (%)",
        x_axis_column="collateral_condition",
        y_axis_columns=[
            YAxisColumn(name="delinquency_rate_pct", agg=AggregationType.SUM, color="#ef4444"),
            YAxisColumn(name="avg_ltv_pct", agg=AggregationType.SUM, color="#0891b2"),
            YAxisColumn(name="avg_dti_pct", agg=AggregationType.SUM, color="#d946ef")
        ],
        show_legend=True
    )

    # Pie chart: Balance Share by Condition
    analysis.pie_chart(
        source="condition_profile_data",
        title="Balance Share: New vs Used",
        x_axis_column="collateral_condition",
        y_axis_columns=[
            YAxisColumn(name="pct_of_total_balance", agg=AggregationType.SUM, color="#4c4ddc")
        ],
        chart_style=PieStyle.DONUT
    )

    # Data preview: Condition Profile
    analysis.data_preview(
        source="condition_profile_data",
        title="Condition Profile Detail",
        columns=[
            Column(column="collateral_condition", label="Condition"),
            Column(column="loan_count", label="Loan Count"),
            Column(column="total_balance", label="Total Balance"),
            Column(column="avg_balance", label="Avg Balance"),
            Column(column="avg_rate_pct", label="Avg Rate (%)"),
            Column(column="avg_fico", label="Avg FICO"),
            Column(column="avg_ltv_pct", label="Avg LTV (%)"),
            Column(column="avg_dti_pct", label="Avg DTI (%)"),
            Column(column="delinquency_rate_pct", label="Delinquency (%)"),
            Column(column="pct_of_total_balance", label="% of Balance")
        ]
    )
