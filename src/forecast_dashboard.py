
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json


def render_forecast_dashboard(REPORTS):

    historical = pd.read_csv(
        REPORTS / "forecast_historical_weekly.csv"
    )

    evaluation = pd.read_csv(
        REPORTS / "forecast_model_evaluation.csv"
    )

    forecast = pd.read_csv(
        REPORTS / "four_week_forecast.csv"
    )

    with open(
        REPORTS / "forecast_assumptions.json"
    ) as file:
        assumptions = json.load(file)

    st.subheader(
        "Four-week Demand & Profitability Forecast"
    )

    st.info(
        "Forecast period: November 23 to December 20, "
        "2026. Forecasts are based on all eight "
        "post-launch weeks. Sidebar filters do not "
        "change this analysis."
    )

    # KPI cards

    total_orders = forecast["predicted_orders"].sum()
    total_gmv = forecast["predicted_gmv"].sum()
    total_margin = forecast["predicted_margin"].sum()

    best_model = assumptions["selected_model"]

    best_mape = evaluation.loc[
        evaluation["model"] == best_model,
        "mape_pct"
    ].iloc[0]

    c1, c2, c3 = st.columns(3)

    c1.metric("Selected Model", best_model)

    c2.metric(
        "Backtest MAPE",
        f"{best_mape:.2f}%"
    )

    c3.metric(
        "Forecasted Orders",
        f"{total_orders:,}"
    )

    c4, c5, c6 = st.columns(3)

    c4.metric(
        "Forecasted GMV",
        f"₹{total_gmv:,.2f}"
    )

    c5.metric(
        "Forecasted Margin",
        f"₹{total_margin:,.2f}"
    )

    c6.metric(
        "Margin per Order",
        f"₹{total_margin / total_orders:,.2f}"
        if total_orders > 0 else "N/A"
    )

    # Historical and forecasted demand

    st.subheader("Historical vs Forecasted Demand")

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=historical["week"],
            y=historical["night_orders"],
            mode="lines+markers",
            name="Historical Demand",
            line=dict(color="#7DD3FC", width=3)
        )
    )

    forecast_weeks = [
        historical["week"].iloc[-1]
    ] + forecast["week"].tolist()

    forecast_orders = [
        historical["night_orders"].iloc[-1]
    ] + forecast["predicted_orders"].tolist()

    fig.add_trace(
        go.Scatter(
            x=forecast_weeks,
            y=forecast_orders,
            mode="lines+markers",
            name="Forecasted Demand",
            line=dict(
                color="#818CF8",
                width=3,
                dash="dash"
            )
        )
    )

    break_even = assumptions["break_even_orders"]

    if break_even is not None:

        fig.add_hline(
            y=break_even,
            line_dash="dot",
            line_color="#F87171",
            annotation_text=f"Break-even: {break_even:,}"
        )

    fig.add_vrect(
        x0=16.5,
        x1=20.5,
        fillcolor="#818CF8",
        opacity=0.08,
        line_width=0
    )

    fig.update_layout(
        xaxis_title="Week",
        yaxis_title="Night Orders",
        hovermode="x unified"
    )

    fig.update_xaxes(dtick=1)

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # Model evaluation

    st.subheader("Forecasting Model Evaluation")

    fig = px.bar(
        evaluation,
        x="model",
        y="mae",
        color="model",
        text_auto=".2f",
        title="Model Comparison — Lower MAE is Better"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        evaluation.round(4),
        use_container_width=True,
        hide_index=True
    )

    # Forecast results

    st.subheader("Four-week Forecast Results")

    display_columns = [
        "week",
        "week_start",
        "week_end",
        "predicted_orders",
        "predicted_gmv",
        "predicted_margin",
        "predicted_margin_per_order"
    ]

    st.dataframe(
        forecast[display_columns].round(2),
        use_container_width=True,
        hide_index=True
    )

    # Break-even analysis

    st.subheader("Break-even Analysis")

    weekly_demand = forecast["predicted_orders"].mean()

    if break_even is not None:

        shortfall = max(
            break_even - weekly_demand, 0
        )

        growth_required = (
            shortfall / weekly_demand * 100
            if weekly_demand > 0 else None
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Weekly Forecast",
            f"{weekly_demand:,.0f}"
        )

        c2.metric(
            "Break-even Orders",
            f"{break_even:,}"
        )

        c3.metric(
            "Additional Orders Needed",
            f"{shortfall:,.0f}"
        )

        st.progress(
            min(weekly_demand / break_even, 1.0)
        )

        if growth_required is not None:

            st.caption(
                f"Demand must increase by "
                f"{growth_required:.2f}% "
                f"to reach break-even."
            )

    # Scenario analysis

    st.subheader("Demand Sensitivity Analysis")

    scenarios = pd.DataFrame({
        "scenario": [
            "Low Demand (-10%)",
            "Base Forecast",
            "High Demand (+10%)"
        ],
        "orders": [
            forecast["low_demand_orders"].sum(),
            total_orders,
            forecast["high_demand_orders"].sum()
        ],
        "margin": [
            forecast["low_demand_margin"].sum(),
            total_margin,
            forecast["high_demand_margin"].sum()
        ]
    })

    fig = px.bar(
        scenarios,
        x="scenario",
        y="margin",
        color="scenario",
        text_auto=".2f",
        title="Four-week Contribution Margin by Scenario"
    )

    fig.add_hline(y=0)

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        scenarios.round(2),
        use_container_width=True,
        hide_index=True
    )

    # Interactive what-if simulator

    st.subheader("Interactive Profitability Simulator")

    demand_change = st.slider(
        "Expected Demand Change (%)",
        min_value=-30,
        max_value=100,
        value=0,
        step=5
    )

    active_stores = st.slider(
        "Number of Night-enabled Stores",
        min_value=1,
        max_value=assumptions["night_enabled_stores"],
        value=assumptions["night_enabled_stores"]
    )

    simulated_orders = round(
        total_orders * (1 + demand_change / 100)
    )

    variable_margin = assumptions[
        "variable_margin_per_order"
    ]

    fixed_cost_per_store = (
        assumptions["weekly_fixed_cost"]
        / assumptions["night_enabled_stores"]
    )

    simulated_fixed_cost = (
        active_stores * fixed_cost_per_store * 4
    )

    simulated_margin = (
        simulated_orders * variable_margin
        - simulated_fixed_cost
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Simulated Orders",
        f"{simulated_orders:,}"
    )

    c2.metric(
        "Fixed Store Costs",
        f"₹{simulated_fixed_cost:,.2f}"
    )

    c3.metric(
        "Simulated Margin",
        f"₹{simulated_margin:,.2f}"
    )

    if simulated_margin >= 0:

        st.success(
            "This scenario reaches positive "
            "contribution margin."
        )

    else:

        st.warning(
            "This scenario remains unprofitable."
        )

    st.caption(
        "The simulator assumes demand and per-order "
        "economics remain unchanged when store count "
        "changes, unless demand is manually adjusted. "
        "It is a sensitivity analysis, not an "
        "operational prediction."
    )

    # Assumptions and limitations

    with st.expander(
        "Forecast Assumptions & Limitations"
    ):

        st.json(assumptions)

        st.write(
            "Only eight historical weeks are available. "
            "Model evaluation uses four one-week-ahead "
            "backtest observations. Future accuracy "
            "is not guaranteed."
        )

        st.write(
            "Low and high demand scenarios are "
            "sensitivity estimates, not statistical "
            "prediction intervals."
        )

    st.download_button(
        label="Download Four-week Forecast",
        data=forecast.to_csv(index=False),
        file_name="zippto_four_week_forecast.csv",
        mime="text/csv"
    )
