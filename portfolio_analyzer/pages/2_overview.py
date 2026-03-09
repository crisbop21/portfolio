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

# Charts — using Streamlit built-in (Altair-based, no extra deps)
chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    st.subheader("Allocation by Symbol")
    alloc_df = calculate_allocation(positions)
    if not alloc_df.empty:
        chart_df = alloc_df[["symbol", "weight_pct"]].sort_values("weight_pct", ascending=False)
        st.bar_chart(chart_df, x="symbol", y="weight_pct", horizontal=True)
    else:
        st.info("No position data available.")

with chart_col2:
    st.subheader("Allocation by Asset Type")
    asset_df = get_asset_type_allocation(data)
    if not asset_df.empty:
        st.bar_chart(asset_df, x="asset_type", y="weight_pct")
    else:
        st.info("No allocation data available.")

# Unrealized P&L bar chart
st.subheader("Unrealized P&L by Position")
pnl_df = calculate_unrealized_pnl(positions)
if not pnl_df.empty:
    pnl_df = pnl_df.sort_values("unrealized_pnl")
    chart_data = pnl_df[["symbol", "unrealized_pnl"]].copy()
    st.bar_chart(chart_data, x="symbol", y="unrealized_pnl")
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
