import streamlit as st
import pandas as pd
from utils.calculations import calculate_trade_stats, calculate_holding_days

st.header("Trade History")

if not st.session_state.get("parsed_data"):
    st.warning("No data loaded. Please upload and parse a statement first.")
    st.stop()

data = st.session_state.parsed_data
trades = data.get("closed_trades", [])

if not trades:
    st.info("No closed trades found in the statement.")
    st.stop()

# Account filter
account_ids = list({t.get("account_id", "") for t in trades})
if len(account_ids) > 1:
    selected_account = st.selectbox(
        "Filter by Account",
        ["All Accounts"] + sorted(account_ids),
    )
    if selected_account != "All Accounts":
        trades = [t for t in trades if t.get("account_id") == selected_account]

# Add holding days
for t in trades:
    t["holding_days"] = calculate_holding_days(t.get("open_date", ""), t.get("close_date", ""))
    t["term"] = "Short" if t.get("short_term", True) else "Long"

# Trade statistics
stats = calculate_trade_stats(trades)

st.subheader("Trade Statistics")
col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Total Trades", stats["total_trades"])
col2.metric("Win Rate", f"{stats['win_rate']:.1f}%")
col3.metric("Avg Win", f"${stats['avg_win']:,.2f}")
col4.metric("Avg Loss", f"${stats['avg_loss']:,.2f}")
col5.metric("Total Realized P&L", f"${stats['total_realized_pnl']:,.2f}")

col6, col7 = st.columns(2)
col6.metric("Best Trade", f"${stats['best_trade']:,.2f}")
col7.metric("Worst Trade", f"${stats['worst_trade']:,.2f}")

st.divider()

# Trades table
st.subheader("All Closed Trades")
trades_df = pd.DataFrame(trades)
display_cols = [
    "symbol", "open_date", "close_date", "quantity",
    "realized_pnl", "term", "holding_days",
]
available_cols = [c for c in display_cols if c in trades_df.columns]

st.dataframe(
    trades_df[available_cols],
    use_container_width=True,
    column_config={
        "symbol": "Symbol",
        "open_date": "Open Date",
        "close_date": "Close Date",
        "quantity": "Quantity",
        "realized_pnl": st.column_config.NumberColumn("Realized P&L", format="$%.2f"),
        "term": "Term",
        "holding_days": "Holding Days",
    },
    hide_index=True,
)

st.divider()

# Charts
import plotly.express as px

chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    st.subheader("Realized P&L by Symbol")
    pnl_by_symbol = trades_df.groupby("symbol")["realized_pnl"].sum().reset_index()
    pnl_by_symbol = pnl_by_symbol.sort_values("realized_pnl")
    fig = px.bar(
        pnl_by_symbol,
        x="symbol",
        y="realized_pnl",
        template="plotly_dark",
        labels={"realized_pnl": "Realized P&L ($)", "symbol": "Symbol"},
        color="realized_pnl",
        color_continuous_scale=["#ef4444", "#fbbf24", "#22c55e"],
    )
    fig.update_layout(coloraxis_showscale=False)
    st.plotly_chart(fig, use_container_width=True)

with chart_col2:
    st.subheader("Monthly P&L")
    trades_df["close_month"] = pd.to_datetime(trades_df["close_date"], errors="coerce").dt.to_period("M")
    monthly_pnl = trades_df.groupby("close_month")["realized_pnl"].sum().reset_index()
    monthly_pnl["close_month"] = monthly_pnl["close_month"].astype(str)
    fig = px.bar(
        monthly_pnl,
        x="close_month",
        y="realized_pnl",
        template="plotly_dark",
        labels={"realized_pnl": "Realized P&L ($)", "close_month": "Month"},
        color="realized_pnl",
        color_continuous_scale=["#ef4444", "#fbbf24", "#22c55e"],
    )
    fig.update_layout(coloraxis_showscale=False)
    st.plotly_chart(fig, use_container_width=True)
