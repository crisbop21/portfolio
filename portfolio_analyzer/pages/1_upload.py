import streamlit as st
import pandas as pd
from datetime import datetime
from utils.pdf_parser import extract_text_from_pdf, parse_with_claude

st.header("Upload & Parse IBKR Statement")

uploaded_file = st.file_uploader(
    "Upload your Interactive Brokers Activity Statement PDF",
    type=["pdf"],
    help="Upload a PDF activity statement downloaded from Interactive Brokers.",
)

if uploaded_file is not None:
    if st.button("Parse Statement", type="primary"):
        with st.spinner("Extracting text from PDF..."):
            raw_text = extract_text_from_pdf(uploaded_file)

        if not raw_text.strip():
            st.error("Could not extract any text from the PDF. Please ensure it's a valid IBKR statement.")
        else:
            st.success(f"Extracted {len(raw_text):,} characters from PDF.")

            with st.expander("Raw PDF Text (preview)"):
                st.text(raw_text[:3000] + ("..." if len(raw_text) > 3000 else ""))

            api_key = st.session_state.get("anthropic_api_key")
            if not api_key:
                st.error("Please enter your Anthropic API key in the sidebar.")
                st.stop()

            with st.spinner("Parsing with Claude API... This may take a moment."):
                try:
                    parsed = parse_with_claude(raw_text, api_key=api_key)
                    st.session_state.parsed_data = parsed
                    st.session_state.parse_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    st.success("Statement parsed successfully!")
                except Exception as e:
                    st.error(f"Error parsing statement: {e}")
                    parsed = None

            if parsed:
                st.subheader("Parsed Data Preview")

                # Accounts
                if parsed.get("accounts"):
                    with st.expander("Accounts", expanded=True):
                        st.dataframe(pd.DataFrame(parsed["accounts"]), use_container_width=True)

                # Open Positions
                if parsed.get("open_positions"):
                    with st.expander(f"Open Positions ({len(parsed['open_positions'])})"):
                        st.dataframe(pd.DataFrame(parsed["open_positions"]), use_container_width=True)

                # Options
                if parsed.get("options_positions"):
                    with st.expander(f"Options Positions ({len(parsed['options_positions'])})"):
                        st.dataframe(pd.DataFrame(parsed["options_positions"]), use_container_width=True)

                # Closed Trades
                if parsed.get("closed_trades"):
                    with st.expander(f"Closed Trades ({len(parsed['closed_trades'])})"):
                        st.dataframe(pd.DataFrame(parsed["closed_trades"]), use_container_width=True)

                # Cash Balances
                if parsed.get("cash_balances"):
                    with st.expander("Cash Balances"):
                        st.dataframe(pd.DataFrame(parsed["cash_balances"]), use_container_width=True)

                # Summary
                if parsed.get("summary"):
                    with st.expander("Summary"):
                        summary = parsed["summary"]
                        cols = st.columns(4)
                        cols[0].metric("Total NAV", f"${summary.get('total_nav', 0):,.2f}")
                        cols[1].metric("Prior NAV", f"${summary.get('total_nav_prior', 0):,.2f}")
                        cols[2].metric("Period Start", summary.get("period_start", "N/A"))
                        cols[3].metric("Period End", summary.get("period_end", "N/A"))

elif st.session_state.parsed_data:
    st.info("Data already loaded. Navigate to other pages to view analysis.")
    if st.button("Clear Data"):
        st.session_state.parsed_data = None
        st.session_state.parse_time = None
        st.session_state.chat_history = []
        st.rerun()
else:
    st.info("Upload an IBKR activity statement PDF to get started.")
