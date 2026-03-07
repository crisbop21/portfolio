import yfinance as yf
import streamlit as st
import pandas as pd


@st.cache_data(ttl=3600)
def fetch_stock_info(symbol: str) -> dict:
    """Fetch valuation metrics and info for a single stock symbol."""
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info
        return {
            "symbol": symbol,
            "currentPrice": info.get("currentPrice") or info.get("regularMarketPrice"),
            "trailingPE": info.get("trailingPE"),
            "forwardPE": info.get("forwardPE"),
            "priceToBook": info.get("priceToBook"),
            "enterpriseToEbitda": info.get("enterpriseToEbitda"),
            "marketCap": info.get("marketCap"),
            "sector": info.get("sector", "N/A"),
            "industry": info.get("industry", "N/A"),
            "fiftyTwoWeekLow": info.get("fiftyTwoWeekLow"),
            "fiftyTwoWeekHigh": info.get("fiftyTwoWeekHigh"),
            "targetMeanPrice": info.get("targetMeanPrice"),
            "recommendationMean": info.get("recommendationMean"),
            "recommendationKey": info.get("recommendationKey", "N/A"),
        }
    except Exception:
        return {
            "symbol": symbol,
            "currentPrice": None,
            "trailingPE": None,
            "forwardPE": None,
            "priceToBook": None,
            "enterpriseToEbitda": None,
            "marketCap": None,
            "sector": "N/A",
            "industry": "N/A",
            "fiftyTwoWeekLow": None,
            "fiftyTwoWeekHigh": None,
            "targetMeanPrice": None,
            "recommendationMean": None,
            "recommendationKey": "N/A",
        }


def fetch_multiple_stocks(symbols: list[str]) -> dict[str, dict]:
    """Fetch info for multiple symbols, returning a dict keyed by symbol."""
    results = {}
    for symbol in symbols:
        results[symbol] = fetch_stock_info(symbol)
    return results


def format_market_cap(value) -> str:
    """Format market cap into human-readable string."""
    if value is None:
        return "N/A"
    if value >= 1e12:
        return f"${value / 1e12:.1f}T"
    if value >= 1e9:
        return f"${value / 1e9:.1f}B"
    if value >= 1e6:
        return f"${value / 1e6:.1f}M"
    return f"${value:,.0f}"
