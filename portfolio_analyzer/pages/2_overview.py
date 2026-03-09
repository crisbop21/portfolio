import streamlit as st
import pandas as pd
from utils.calculations import (
    calculate_total_unrealized_pnl,
    calculate_total_realized_pnl,
    calculate_allocation,
    calculate_unrealized_pnl,
    get_asset_type_allocation,
)

st.header("Portfolio Overview")

if not st.session_state.get("parsed_data"):
    st.warning("No data loaded. Please upload and parse a statement first.")
    st.stop()

data = st.session_state.parsed_data
summary = data.get("summary", {})
positions = data.get("open_positions", [])
options = data.get("options_positions", [])
trades = data.get("closed_trades", [])
accounts = data.get("accounts", [])

# Account filter
account_ids = list({p.get("account_id", "") for p in positions})
if len(account_ids) > 1:
    selected_account = st.selectbox(
        "Filter by Account",
        ["All Accounts"] + sorted(account_ids),
    )
    if selected_account != "All Accounts":
        positions = [p for p in positions if p.get("account_id") == selected_account]
        options = [o for o in options if o.get("account_id") == selected_account]
        trades = [t for t in trades if t.get("account_id") == selected_account]

# KPI Cards
total_nav = summary.get("total_nav", 0)
total_nav_prior = summary.get("total_nav_prior", 0)
twr_values = [a.get("twr", 0) for a in accounts if a.get("twr") is not None]
avg_twr = sum(twr_values) / len(twr_values) if twr_values else 0
total_unrealized = calculate_total_unrealized_pnl(positions)
total_realized = calculate_total_realized_pnl(trades)
num_positions = len(positions) + len(options)

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Total NAV", f"${total_nav:,.2f}")
col2.metric("Period Return (TWR)", f"{avg_twr:.2f}%")
col3.metric("Unrealized P&L", f"${total_unrealized:,.2f}")
col4.metric("Realized P&L", f"${total_realized:,.2f}")
col5.metric("Positions", num_positions)

st.divider()

# Charts
import plotly.express as px

chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    st.subheader("Allocation by Symbol")
    alloc_df = calculate_allocation(positions)
    if not alloc_df.empty:
        fig = px.pie(
            alloc_df,
            values="market_value",
            names="symbol",
            template="plotly_dark",
            hole=0.3,
        )
        fig.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No position data available.")

with chart_col2:
    st.subheader("Allocation by Asset Type")
    asset_df = get_asset_type_allocation(data)
    if not asset_df.empty:
        fig = px.pie(
            asset_df,
            values="market_value",
            names="asset_type",
            template="plotly_dark",
            hole=0.3,
        )
        fig.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No allocation data available.")

# Unrealized P&L bar chart
st.subheader("Unrealized P&L by Position")
pnl_df = calculate_unrealized_pnl(positions)
if not pnl_df.empty:
    pnl_df = pnl_df.sort_values("unrealized_pnl")
    colors = ["#ef4444" if v < 0 else "#22c55e" for v in pnl_df["unrealized_pnl"]]
    fig = px.bar(
        pnl_df,
        x="symbol",
        y="unrealized_pnl",
        template="plotly_dark",
        labels={"unrealized_pnl": "Unrealized P&L ($)", "symbol": "Symbol"},
        color="unrealized_pnl",
        color_continuous_scale=["#ef4444", "#fbbf24", "#22c55e"],
    )
    fig.update_layout(coloraxis_showscale=False)
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No position data for P&L chart.")

# Account breakdown
if len(accounts) > 1:
    st.subheader("Account Breakdown")
    acc_df = pd.DataFrame(accounts)
    st.dataframe(
        acc_df,
        use_container_width=True,
        column_config={
            "nav_current": st.column_config.NumberColumn("Current NAV", format="$%.2f"),
            "nav_prior": st.column_config.NumberColumn("Prior NAV", format="$%.2f"),
            "twr": st.column_config.NumberColumn("TWR %", format="%.2f%%"),
        },
    )
