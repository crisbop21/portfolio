import streamlit as st
import pandas as pd
from utils.market_data import fetch_multiple_stocks, format_market_cap
from utils.calculations import get_valuation_signal

st.header("Positions & Valuation")

if not st.session_state.get("parsed_data"):
    st.warning("No data loaded. Please upload and parse a statement first.")
    st.stop()

data = st.session_state.parsed_data
positions = data.get("open_positions", [])

if not positions:
    st.info("No open positions found in the statement.")
    st.stop()

# Account filter
account_ids = list({p.get("account_id", "") for p in positions})
selected_account = "All Accounts"
if len(account_ids) > 1:
    selected_account = st.selectbox(
        "Filter by Account",
        ["All Accounts"] + sorted(account_ids),
    )
    if selected_account != "All Accounts":
        positions = [p for p in positions if p.get("account_id") == selected_account]

# Get unique stock symbols (exclude options-like symbols)
symbols = list({p["symbol"] for p in positions if p.get("symbol")})

# Fetch market data lazily — only on button click or if cached
if "market_data_cache" not in st.session_state:
    st.session_state.market_data_cache = {}

market_data = st.session_state.market_data_cache

if st.button("Refresh Market Data") or not market_data:
    with st.spinner(f"Fetching live market data for {len(symbols)} symbols..."):
        market_data = fetch_multiple_stocks(symbols)
        st.session_state.market_data_cache = market_data

# Build enriched table
rows = []
for pos in positions:
    symbol = pos.get("symbol", "")
    info = market_data.get(symbol, {})

    cost_basis = pos.get("cost_basis", 0)
    market_value = pos.get("market_value", 0)
    unrealized_pnl = market_value - cost_basis
    pnl_pct = (unrealized_pnl / abs(cost_basis) * 100) if cost_basis else 0

    forward_pe = info.get("forwardPE")
    valuation = get_valuation_signal(forward_pe)

    fifty_two_low = info.get("fiftyTwoWeekLow")
    fifty_two_high = info.get("fiftyTwoWeekHigh")
    current_price = pos.get("close_price") or info.get("currentPrice")

    # Calculate 52W range position (0-1)
    range_pct = None
    if fifty_two_low and fifty_two_high and current_price and fifty_two_high > fifty_two_low:
        range_pct = (current_price - fifty_two_low) / (fifty_two_high - fifty_two_low)

    rows.append({
        "Symbol": symbol,
        "Qty": pos.get("quantity", 0),
        "Cost": pos.get("cost_price", 0),
        "Current Price": current_price,
        "Market Value": market_value,
        "Unrealized P&L": unrealized_pnl,
        "P&L %": pnl_pct,
        "P/E (TTM)": info.get("trailingPE"),
        "Fwd P/E": forward_pe,
        "P/B": info.get("priceToBook"),
        "EV/EBITDA": info.get("enterpriseToEbitda"),
        "Sector": info.get("sector", "N/A"),
        "52W Low": fifty_two_low,
        "52W High": fifty_two_high,
        "52W Range %": range_pct,
        "Analyst Target": info.get("targetMeanPrice"),
        "Rating": info.get("recommendationKey", "N/A"),
        "Valuation": valuation,
        "Market Cap": info.get("marketCap"),
    })

df = pd.DataFrame(rows)

# Display table
st.dataframe(
    df,
    use_container_width=True,
    column_config={
        "Cost": st.column_config.NumberColumn(format="$%.2f"),
        "Current Price": st.column_config.NumberColumn(format="$%.2f"),
        "Market Value": st.column_config.NumberColumn(format="$%.2f"),
        "Unrealized P&L": st.column_config.NumberColumn(format="$%.2f"),
        "P&L %": st.column_config.NumberColumn(format="%.2f%%"),
        "P/E (TTM)": st.column_config.NumberColumn(format="%.1f"),
        "Fwd P/E": st.column_config.NumberColumn(format="%.1f"),
        "P/B": st.column_config.NumberColumn(format="%.2f"),
        "EV/EBITDA": st.column_config.NumberColumn(format="%.1f"),
        "52W Low": st.column_config.NumberColumn(format="$%.2f"),
        "52W High": st.column_config.NumberColumn(format="$%.2f"),
        "52W Range %": st.column_config.ProgressColumn(
            "52W Range",
            min_value=0,
            max_value=1,
            format="%.0f%%",
        ),
        "Analyst Target": st.column_config.NumberColumn(format="$%.2f"),
        "Market Cap": st.column_config.NumberColumn(format="$%.0f"),
    },
    hide_index=True,
)

# Options positions
options = data.get("options_positions", [])
if options:
    st.subheader("Options Positions")

    opt_account_filter = positions  # already filtered
    if len(account_ids) > 1 and selected_account != "All Accounts":
        options = [o for o in options if o.get("account_id") == selected_account]

    if options:
        opt_df = pd.DataFrame(options)
        st.dataframe(
            opt_df,
            use_container_width=True,
            column_config={
                "cost_basis": st.column_config.NumberColumn("Cost Basis", format="$%.2f"),
                "market_value": st.column_config.NumberColumn("Market Value", format="$%.2f"),
                "strike": st.column_config.NumberColumn("Strike", format="$%.2f"),
            },
            hide_index=True,
        )
