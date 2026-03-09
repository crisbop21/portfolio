import streamlit as st
import pandas as pd
from datetime import datetime
from utils.data_store import (
    get_pdf_path,
    load_cached_data,
    save_cached_data,
    get_cache_info,
)

st.header("Upload & Parse IBKR Statement")


def _parse_and_cache(pdf_source, pdf_name: str, api_key: str):
    """Parse a PDF and save the result to both session state and disk cache."""
    import gc
    from utils.pdf_parser import extract_text_from_pdf, parse_with_claude

    with st.spinner("Extracting text from PDF..."):
        raw_text = extract_text_from_pdf(pdf_source)

    if not raw_text.strip():
        st.error("Could not extract any text from the PDF. Please ensure it's a valid IBKR statement.")
        return

    text_len = len(raw_text)
    st.success(f"Extracted {text_len:,} characters from PDF.")

    with st.expander("Raw PDF Text (preview)"):
        st.text(raw_text[:3000] + ("..." if text_len > 3000 else ""))

    with st.spinner("Parsing with Claude API... This may take a moment."):
        try:
            parsed = parse_with_claude(raw_text, api_key=api_key)
        except Exception as e:
            st.error(f"Error parsing statement: {e}")
            parsed = None
        finally:
            # Free raw text immediately after parsing
            del raw_text
            gc.collect()

    if parsed:
        st.session_state.parsed_data = parsed
        st.session_state.parse_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        # Clear stale caches
        st.session_state.pop("market_data_cache", None)
        save_cached_data(parsed, pdf_name)
        st.success("Statement parsed and cached successfully!")
        _show_preview(parsed)


def _show_preview(parsed: dict):
    """Display a preview of parsed data."""
    st.subheader("Parsed Data Preview")

    if parsed.get("accounts"):
        with st.expander("Accounts", expanded=True):
            st.dataframe(pd.DataFrame(parsed["accounts"]), use_container_width=True)

    if parsed.get("open_positions"):
        with st.expander(f"Open Positions ({len(parsed['open_positions'])})"):
            st.dataframe(pd.DataFrame(parsed["open_positions"]), use_container_width=True)

    if parsed.get("options_positions"):
        with st.expander(f"Options Positions ({len(parsed['options_positions'])})"):
            st.dataframe(pd.DataFrame(parsed["options_positions"]), use_container_width=True)

    if parsed.get("closed_trades"):
        with st.expander(f"Closed Trades ({len(parsed['closed_trades'])})"):
            st.dataframe(pd.DataFrame(parsed["closed_trades"]), use_container_width=True)

    if parsed.get("cash_balances"):
        with st.expander("Cash Balances"):
            st.dataframe(pd.DataFrame(parsed["cash_balances"]), use_container_width=True)

    if parsed.get("summary"):
        with st.expander("Summary"):
            summary = parsed["summary"]
            cols = st.columns(4)
            cols[0].metric("Total NAV", f"${summary.get('total_nav', 0):,.2f}")
            cols[1].metric("Prior NAV", f"${summary.get('total_nav_prior', 0):,.2f}")
            cols[2].metric("Period Start", summary.get("period_start", "N/A"))
            cols[3].metric("Period End", summary.get("period_end", "N/A"))


# --- Auto-load from cache on first visit ---
if not st.session_state.get("parsed_data"):
    cache = load_cached_data()
    if cache:
        st.session_state.parsed_data = cache["data"]
        st.session_state.parse_time = cache.get("parsed_at", "unknown")
        st.toast("Loaded portfolio data from cache.")

# --- Section 1: Local PDF in data/ directory ---
st.subheader("Option 1: Load from data/ directory")
local_pdf = get_pdf_path()
cache_info = get_cache_info()

if local_pdf:
    st.info(f"Found PDF: `{local_pdf.name}`")
    if cache_info:
        st.caption(
            f"Last parsed: {cache_info['parsed_at']} from `{cache_info['source_pdf']}`"
        )

    if st.button("Refresh from local PDF", type="primary"):
        api_key = st.session_state.get("anthropic_api_key")
        if not api_key:
            st.error("Please enter your Anthropic API key in the sidebar.")
        else:
            _parse_and_cache(str(local_pdf), local_pdf.name, api_key)
elif cache_info:
    st.caption(
        f"Using cached data (parsed {cache_info['parsed_at']} from `{cache_info['source_pdf']}`). "
        "Drop a new PDF into `data/` to refresh."
    )
else:
    st.caption(
        "Place your IBKR statement PDF in the `portfolio_analyzer/data/` directory, "
        "then reload this page."
    )

st.divider()

# --- Section 2: Manual upload ---
st.subheader("Option 2: Upload a PDF")
uploaded_file = st.file_uploader(
    "Upload your Interactive Brokers Activity Statement PDF",
    type=["pdf"],
    help="Upload a PDF activity statement downloaded from Interactive Brokers.",
)

if uploaded_file is not None:
    if st.button("Parse Statement", type="primary"):
        api_key = st.session_state.get("anthropic_api_key")
        if not api_key:
            st.error("Please enter your Anthropic API key in the sidebar.")
        else:
            _parse_and_cache(uploaded_file, uploaded_file.name, api_key)

# --- Current data status ---
if st.session_state.get("parsed_data"):
    st.divider()
    st.success("Data is loaded and ready. Navigate to other pages to view analysis.")
    if st.button("Clear Data"):
        import gc
        st.session_state.parsed_data = None
        st.session_state.parse_time = None
        st.session_state.chat_history = []
        st.session_state.pop("market_data_cache", None)
        gc.collect()
        st.rerun()
