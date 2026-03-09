import streamlit as st
from utils.sheets import sync_portfolio_to_sheets, read_worksheet

st.header("Google Sheets Sync")

if not st.session_state.get("parsed_data"):
    st.warning("No portfolio data loaded. Upload a PDF on the Upload page first.")
    st.stop()

# --- Configuration ---
spreadsheet_name = st.text_input(
    "Google Spreadsheet Name",
    value="IBKR Template",
    help="The exact name of your Google Sheet. Make sure it's shared with your service account email.",
)

st.divider()

# --- Sync to Sheets ---
col1, col2 = st.columns(2)

with col1:
    st.subheader("Export to Sheets")
    st.caption("Push your parsed portfolio data to Google Sheets.")

    if st.button("Sync Portfolio to Sheets", type="primary"):
        with st.spinner("Syncing data to Google Sheets..."):
            try:
                results = sync_portfolio_to_sheets(
                    st.session_state.parsed_data, spreadsheet_name
                )
                st.success("Sync complete!")
                for sheet_name, count in results.items():
                    st.write(f"**{sheet_name}**: {count} rows")
            except Exception as e:
                st.error(f"Sync failed: {e}")

# --- Read from Sheets ---
with col2:
    st.subheader("Read from Sheets")
    st.caption("Read any worksheet from your spreadsheet.")

    worksheet_name = st.selectbox(
        "Worksheet",
        ["Current_port", "Positions", "Options", "Trades", "Cash", "Accounts", "Summary"],
    )

    if st.button("Load Worksheet"):
        with st.spinner(f"Reading {worksheet_name}..."):
            try:
                df = read_worksheet(spreadsheet_name, worksheet_name)
                if df.empty:
                    st.info("Worksheet is empty.")
                else:
                    st.dataframe(df, use_container_width=True)
            except Exception as e:
                st.error(f"Failed to read: {e}")
