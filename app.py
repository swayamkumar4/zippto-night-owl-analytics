
from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.express as px

from src.forecast_dashboard import render_forecast_dashboard
from src.chatbot_dashboard import render_chatbot_dashboard

from src.prepare_data import (
    prepare_data,
    processed_data_exists
)

ROOT = Path(__file__).resolve().parent
PROCESSED = ROOT / "data/processed"
REPORTS = ROOT / "reports"

st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🌙",
    layout="wide"
)


# ==================== PREPARE DATA ====================

if not processed_data_exists():

    try:

        with st.spinner(
            "Preparing Zippto datasets. "
            "First startup may take a few minutes..."
        ):

            prepare_data()

    except Exception as error:

        st.error(
            "Unable to prepare the required datasets. "
            "Please check the deployment logs."
        )

        print(f"Data preparation error: {error}")

        st.stop()


# ==================== LOAD DATA ====================

@st.cache_data
def load_data():

    orders = pd.read_parquet(
        PROCESSED / "orders_with_economics.parquet"
    )

    store_nights = pd.read_parquet(
        PROCESSED / "store_nights.parquet"
    )

    experiment = pd.read_csv(
        REPORTS / "experiment_summary.csv"
    )

    tests = pd.read_csv(
        REPORTS / "experiment_statistical_tests.csv"
    )

    weekly = pd.read_csv(
        REPORTS / "experiment_weekly_lift.csv"
    )

    segments = pd.read_csv(
        REPORTS / "daytime_customer_segments.csv"
    )

    daytime_experiment = pd.read_csv(
        REPORTS / "daytime_experiment_summary.csv"
    )

    daytime_tests = pd.read_csv(
        REPORTS / "daytime_statistical_tests.csv"
    )

    return (
        orders,
        store_nights,
        experiment,
        tests,
        weekly,
        segments,
        daytime_experiment,
        daytime_tests
    )


(
    orders,
    store_nights,
    experiment,
    tests,
    weekly,
    segments,
    daytime_experiment,
    daytime_tests
) = load_data()


# ==================== HEADER ====================

st.title("🌙 Zippto Night Owl")

st.caption(
    "Profitability & Growth Analytics | Data Analyst Project"
)


# ==================== SIDEBAR FILTERS ====================

st.sidebar.header("Dashboard Filters")

cities = sorted(orders["city"].unique())

selected_cities = st.sidebar.multiselect(
    "City",
    cities,
    default=cities
)

selected_bands = st.sidebar.multiselect(
    "Hour Band",
    ["Day", "Night"],
    default=["Day", "Night"]
)

selected_weeks = st.sidebar.slider(
    "Week Range",
    min_value=1,
    max_value=16,
    value=(9, 16)
)

groups = ["control", "free_delivery"]

selected_groups = st.sidebar.multiselect(
    "Experiment Group",
    groups,
    default=groups
)


# ==================== FILTER DATA ====================

filtered = orders[
    orders["city"].isin(selected_cities)
    & orders["hour_band"].isin(selected_bands)
    & orders["week"].between(
        selected_weeks[0],
        selected_weeks[1]
    )
    & orders["experiment_group"].isin(selected_groups)
].copy()

if filtered.empty:
    st.warning("No orders match the selected filters.")
    st.stop()


# ==================== FIXED STORE COSTS ====================

empty_cost = 0

if "Night" in selected_bands:

    empty_cost = store_nights.loc[
        store_nights["city"].isin(selected_cities)
        & store_nights["week"].between(
            selected_weeks[0],
            selected_weeks[1]
        ),
        "unallocated_store_cost"
    ].sum()

    empty_cost *= len(selected_groups) / len(groups)


# ==================== KPI CALCULATIONS ====================

order_count = len(filtered)

gmv = filtered["gmv"].sum()

net_gmv = filtered["net_gmv"].sum()

aov = filtered["gmv"].mean()

total_margin = (
    filtered["contribution_margin"].sum()
    - empty_cost
)

margin_per_order = total_margin / order_count

on_time = filtered["on_time"].mean() * 100

refund_rate = (
    filtered["refund_amount"].sum() / gmv * 100
    if gmv > 0 else 0
)

night = filtered[
    filtered["hour_band"] == "Night"
]

night_counts = night.groupby("customer_id").size()

repeat_rate = (
    (night_counts >= 2).mean() * 100
    if len(night_counts) > 0
    else None
)


# ==================== KPI CARDS ====================

c1, c2, c3 = st.columns(3)

c1.metric(
    "Delivered Orders",
    f"{order_count:,}"
)

c2.metric(
    "GMV",
    f"₹{gmv:,.2f}"
)

c3.metric(
    "Average Order Value",
    f"₹{aov:,.2f}"
)

c4, c5, c6 = st.columns(3)

c4.metric(
    "Contribution Margin / Order",
    f"₹{margin_per_order:,.2f}"
)

c5.metric(
    "Night Repeat Rate",
    f"{repeat_rate:.2f}%"
    if repeat_rate is not None
    else "N/A"
)

c6.metric(
    "On-time Delivery",
    f"{on_time:.2f}%"
)

st.caption(
    "Night repeat rate is calculated within the "
    "selected filters and date range."
)

st.divider()


# ==================== DASHBOARD TABS ====================

(
    overview_tab,
    margin_tab,
    city_tab,
    experiment_tab,
    daytime_tab,
    forecast_tab,
    data_tab,
    chatbot_tab
) = st.tabs([
    "Overview",
    "Unit Economics",
    "City Analysis",
    "Experiment",
    "Daytime Behaviour",
    "Demand Forecast",
    "Data Explorer",
    "Ask Your Data"
])


# ==================== TAB 1: OVERVIEW ====================

with overview_tab:

    st.subheader("Order Trends")

    weekly_orders = (
        filtered.groupby(["week", "hour_band"])
        .size()
        .reset_index(name="orders")
    )

    fig = px.bar(
        weekly_orders,
        x="week",
        y="orders",
        color="hour_band",
        barmode="stack",
        title="Weekly Delivered Orders"
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    left, right = st.columns(2)

    band_counts = (
        filtered.groupby("hour_band")
        .size()
        .reset_index(name="orders")
    )

    with left:

        fig = px.pie(
            band_counts,
            names="hour_band",
            values="orders",
            hole=0.5,
            title="Order Distribution"
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    with right:

        hourly = (
            filtered.groupby("hour")
            .size()
            .reset_index(name="orders")
        )

        fig = px.bar(
            hourly,
            x="hour",
            y="orders",
            title="Orders by Hour (IST)"
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Net GMV",
        f"₹{net_gmv:,.2f}"
    )

    c2.metric(
        "Refund Rate",
        f"{refund_rate:.2f}%"
    )

    c3.metric(
        "Total Margin",
        f"₹{total_margin:,.2f}"
    )


# ==================== TAB 2: UNIT ECONOMICS ====================

with margin_tab:

    st.subheader("Contribution Margin Analysis")

    economics = (
        filtered.groupby("hour_band")
        .agg(
            orders=("order_id", "count"),
            revenue=("net_revenue", "sum"),
            rider_cost=("rider_cost_per_order", "sum"),
            packaging=("packaging_cost", "sum"),
            store_cost=("allocated_store_cost", "sum"),
            margin=("contribution_margin", "sum")
        )
        .reset_index()
    )

    economics.loc[
        economics["hour_band"] == "Night",
        "store_cost"
    ] += empty_cost

    economics.loc[
        economics["hour_band"] == "Night",
        "margin"
    ] -= empty_cost

    economics["margin_per_order"] = (
        economics["margin"] / economics["orders"]
    )

    fig = px.bar(
        economics,
        x="hour_band",
        y="margin_per_order",
        color="hour_band",
        text_auto=".2f",
        title="Contribution Margin per Order"
    )

    fig.add_hline(y=0)

    st.plotly_chart(
        fig,
        width="stretch"
    )

    st.dataframe(
        economics.round(2),
        width="stretch",
        hide_index=True
    )

    cost_breakdown = economics.copy()

    for column in [
        "revenue",
        "rider_cost",
        "packaging",
        "store_cost"
    ]:

        cost_breakdown[column] /= (
            cost_breakdown["orders"]
        )

    cost_breakdown = cost_breakdown.melt(
        id_vars="hour_band",
        value_vars=[
            "revenue",
            "rider_cost",
            "packaging",
            "store_cost"
        ],
        var_name="component",
        value_name="amount"
    )

    fig = px.bar(
        cost_breakdown,
        x="component",
        y="amount",
        color="hour_band",
        barmode="group",
        title="Revenue and Costs per Order"
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    st.info(
        "Store costs are allocated across orders "
        "within each store-night. Shared fixed costs "
        "are not incremental experiment costs."
    )


# ==================== TAB 3: CITY ANALYSIS ====================

with city_tab:

    st.subheader("City Performance")

    city_summary = (
        filtered.groupby(["city", "hour_band"])
        .agg(
            orders=("order_id", "count"),
            gmv=("gmv", "sum"),
            net_gmv=("net_gmv", "sum"),
            aov=("gmv", "mean"),
            margin=("contribution_margin", "sum"),
            on_time=("on_time", "mean")
        )
        .reset_index()
    )

    city_summary["empty_cost"] = 0.0

    if "Night" in selected_bands:

        city_empty = (
            store_nights[
                store_nights["city"].isin(selected_cities)
                & store_nights["week"].between(
                    selected_weeks[0],
                    selected_weeks[1]
                )
            ]
            .groupby("city")["unallocated_store_cost"]
            .sum()
        )

        city_summary["empty_cost"] = (
            city_summary["city"].map(city_empty).fillna(0)
            * len(selected_groups) / len(groups)
        )

        city_summary.loc[
            city_summary["hour_band"] != "Night",
            "empty_cost"
        ] = 0

        city_summary["margin"] -= (
            city_summary["empty_cost"]
        )

    city_summary["margin_per_order"] = (
        city_summary["margin"] / city_summary["orders"]
    )

    city_summary["on_time"] *= 100

    fig = px.bar(
        city_summary,
        x="city",
        y="margin_per_order",
        color="hour_band",
        barmode="group",
        text_auto=".2f",
        title="City-wise Contribution Margin"
    )

    fig.add_hline(y=0)

    st.plotly_chart(
        fig,
        width="stretch"
    )

    st.dataframe(
        city_summary.round(2),
        width="stretch",
        hide_index=True
    )

    st.subheader("City Drill-down")

    drill_city = st.selectbox(
        "Select a city",
        sorted(filtered["city"].unique())
    )

    city_data = filtered[
        filtered["city"] == drill_city
    ]

    store_summary = (
        city_data.groupby(["store_id", "hour_band"])
        .agg(
            orders=("order_id", "count"),
            gmv=("gmv", "sum"),
            margin=("contribution_margin", "sum")
        )
        .reset_index()
    )

    fig = px.bar(
        store_summary,
        x="store_id",
        y="orders",
        color="hour_band",
        barmode="group",
        title=f"Store-level Orders: {drill_city}"
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    drill_store = st.selectbox(
        "Select a store",
        sorted(city_data["store_id"].unique())
    )

    store_data = city_data[
        city_data["store_id"] == drill_store
    ]

    hourly_store = (
        store_data.groupby("hour")
        .size()
        .reset_index(name="orders")
    )

    fig = px.bar(
        hourly_store,
        x="hour",
        y="orders",
        title=f"Hourly Orders: {drill_store}"
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )


# ==================== TAB 4: EXPERIMENT ====================

with experiment_tab:

    st.subheader("Free Delivery vs Control")

    st.info(
        "Experiment results use the complete randomized "
        "population and all eight post-launch weeks. "
        "Sidebar filters do not change statistical results."
    )

    st.dataframe(
        experiment.round(4),
        width="stretch",
        hide_index=True
    )

    left, right = st.columns(2)

    with left:

        fig = px.bar(
            experiment,
            x="experiment_group",
            y="orders_per_user",
            color="experiment_group",
            text_auto=".4f",
            title="Night Orders per Assigned User"
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    with right:

        fig = px.bar(
            experiment,
            x="experiment_group",
            y="margin_per_user",
            color="experiment_group",
            text_auto=".2f",
            title="Contribution Margin per User"
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    st.subheader("Statistical Significance")

    st.dataframe(
        tests,
        width="stretch",
        hide_index=True
    )

    st.subheader("Novelty Effect")

    fig = px.line(
        weekly,
        x="launch_week",
        y="lift_pct",
        markers=True,
        title="Free-delivery Lift Over Time",
        labels={
            "launch_week": "Week Since Launch",
            "lift_pct": "Lift (%)"
        }
    )

    fig.add_hline(y=0)

    st.plotly_chart(
        fig,
        width="stretch"
    )

    first_lift = weekly.iloc[0]["lift_pct"]
    last_lift = weekly.iloc[-1]["lift_pct"]

    st.warning(
        f"Free-delivery frequency lift declines from "
        f"{first_lift:.2f}% in week 1 to "
        f"{last_lift:.2f}% in week 8."
    )


# ==================== TAB 5: DAYTIME BEHAVIOUR ====================

with daytime_tab:

    st.subheader(
        "Daytime Behaviour & Cannibalization"
    )

    st.info(
        "This analysis compares the complete eight-week "
        "pre-launch and post-launch periods. "
        "Sidebar filters do not affect this tab."
    )

    adopters = segments[
        segments["customer_segment"] == "Night Adopters"
    ].iloc[0]

    pre_day = segments["pre_day_orders"].sum()

    post_day = segments["post_day_orders"].sum()

    growth = 100 * (post_day - pre_day) / pre_day

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Night Adopters",
        f"{int(adopters['customers']):,}"
    )

    c2.metric(
        "Daytime Order Growth",
        f"{growth:.2f}%"
    )

    c3.metric(
        "Adopter Total Order Growth",
        f"{adopters['total_order_change_pct']:.2f}%"
    )

    st.subheader("Customer Segment Comparison")

    comparison = segments.melt(
        id_vars="customer_segment",
        value_vars=[
            "pre_day_orders_per_user",
            "post_day_orders_per_user"
        ],
        var_name="period",
        value_name="orders_per_user"
    )

    comparison["period"] = comparison["period"].map({
        "pre_day_orders_per_user": "Pre-launch",
        "post_day_orders_per_user": "Post-launch"
    })

    fig = px.bar(
        comparison,
        x="customer_segment",
        y="orders_per_user",
        color="period",
        barmode="group",
        text_auto=".3f",
        title="Daytime Orders per Customer"
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    fig = px.bar(
        segments,
        x="customer_segment",
        y="total_order_change_pct",
        color="customer_segment",
        text_auto=".2f",
        title="Total Order Growth by Customer Segment",
        labels={
            "total_order_change_pct": "Growth (%)",
            "customer_segment": "Customer Segment"
        }
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    st.dataframe(
        segments.round(2),
        width="stretch",
        hide_index=True
    )

    st.subheader(
        "Randomized Experiment Comparison"
    )

    left, right = st.columns(2)

    with left:

        fig = px.bar(
            daytime_experiment,
            x="experiment_group",
            y="total_orders_per_user",
            color="experiment_group",
            text_auto=".3f",
            title="Total Orders per Assigned User"
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    with right:

        fig = px.bar(
            daytime_experiment,
            x="experiment_group",
            y="total_margin_per_user",
            color="experiment_group",
            text_auto=".2f",
            title="Total Margin per Assigned User"
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    st.subheader("Statistical Tests")

    st.dataframe(
        daytime_tests,
        width="stretch",
        hide_index=True
    )

    st.success(
        "No statistically significant evidence of "
        "daytime order cannibalization from free delivery."
    )

    st.warning(
        "Free delivery increases total order frequency "
        "but significantly reduces total contribution "
        "margin per assigned user."
    )

    st.caption(
        "Adopter comparisons are observational. "
        "Randomized comparisons estimate the effect "
        "of free delivery, not the night-service launch."
    )


# ==================== TAB 6: DEMAND FORECAST ====================

with forecast_tab:

    render_forecast_dashboard(REPORTS)


# ==================== TAB 7: DATA EXPLORER ====================

with data_tab:

    st.subheader("Aggregated Data Explorer")

    st.caption(
        "Explore and download aggregated business metrics "
        "without exposing individual transaction records."
    )

    summary = (
        filtered.groupby(
            ["city", "hour_band", "week", "experiment_group"],
            as_index=False
        )
        .agg(
            orders=("gmv", "size"),
            gross_gmv=("gmv", "sum"),
            net_gmv=("net_gmv", "sum"),
            refunded_gmv=("refund_amount", "sum"),
            contribution_margin=("contribution_margin", "sum"),
            aov=("gmv", "mean"),
            on_time_rate=("on_time", "mean")
        )
    )

    summary["margin_per_order"] = (
        summary["contribution_margin"] / summary["orders"]
    )

    summary["on_time_rate"] *= 100

    summary = summary[
        summary["orders"] >= 10
    ].copy()

    summary = summary.round(2)

    summary = summary.sort_values(
        ["week", "city", "hour_band", "experiment_group"]
    )

    st.dataframe(
        summary,
        width="stretch",
        hide_index=True
    )

    st.caption(
        f"Showing {len(summary):,} aggregated groups. "
        "Groups containing fewer than 10 orders are excluded. "
        "On-time rate is expressed as a percentage."
    )

    st.download_button(
        label="Download Aggregated Analytics",
        data=summary.to_csv(index=False),
        file_name="zippto_aggregated_analytics.csv",
        mime="text/csv"
    )


# ==================== FOOTER ====================

st.divider()

st.caption(
    "Zippto Night Owl Analytics | Python, DuckDB, "
    "Streamlit and Plotly"
)


# Ask Your Data - GenAI Chatbot
with chatbot_tab:
    render_chatbot_dashboard()
