import streamlit as st
import pandas as pd

st.header("Google Sheets Sync")

# --- Step 1: Check secrets / credentials ---
secrets_ok = False
try:
    creds = st.secrets["gcp_service_account"]
    if creds.get("client_email") and creds.get("private_key"):
        secrets_ok = True
except Exception:
    pass

if not secrets_ok:
    st.error(
        "**Google credentials not configured.**\n\n"
        "1. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`\n"
        "2. Fill in your GCP service account JSON key values\n"
        "3. Restart the app"
    )
    st.stop()

# --- Step 2: Check data loaded ---
if not st.session_state.get("parsed_data"):
    st.warning("No portfolio data loaded. Upload a PDF on the **Upload** page first.")
    st.stop()

# --- Step 3: Show data summary ---
data = st.session_state.parsed_data
positions = data.get("open_positions", [])
options = data.get("options_positions", [])
trades = data.get("closed_trades", [])
cash = data.get("cash_balances", [])

st.info(
    f"**Data ready:** {len(positions)} positions, {len(options)} options, "
    f"{len(trades)} trades, {len(cash)} cash entries"
)

# --- Step 4: Push to Sheets ---
st.subheader("Push to Google Sheets")

spreadsheet_name = st.text_input(
    "Spreadsheet Name",
    value="IBKR Template",
    help="The exact name of your Google Sheet (must be shared with your service account).",
)

st.caption(
    f"Positions will go to the **Current_port** tab. "
    f"Other data goes to Options, Trades, Cash, Accounts, Summary tabs."
)

if st.button("Push Data to Sheets", type="primary", use_container_width=True):
    with st.spinner("Pushing data to Google Sheets..."):
        try:
            from utils.sheets import sync_portfolio_to_sheets
            results = sync_portfolio_to_sheets(data, spreadsheet_name)
            if results:
                st.success("Sync complete!")
                for sheet_name, count in results.items():
                    st.write(f"- **{sheet_name}**: {count} rows written")
            else:
                st.warning("No data was synced. Make sure your PDF was parsed correctly.")
        except Exception as e:
            st.error(f"**Sync failed:** {e}")
            with st.expander("Troubleshooting"):
                st.markdown(
                    "- Verify the spreadsheet name matches exactly\n"
                    "- Make sure the sheet is shared with your service account email\n"
                    "- Check that the Google Sheets API is enabled in your GCP project"
                )

st.divider()

# --- Step 5: Download as CSV fallback ---
st.subheader("Download as CSV")
st.caption("Alternative: download your data as CSV files.")

if positions:
    df = pd.DataFrame(positions)
    st.download_button(
        "Download Positions CSV",
        df.to_csv(index=False),
        file_name="positions.csv",
        mime="text/csv",
    )

if options:
    df = pd.DataFrame(options)
    st.download_button(
        "Download Options CSV",
        df.to_csv(index=False),
        file_name="options.csv",
        mime="text/csv",
    )

st.divider()

# --- Step 6: Read from Sheets ---
st.subheader("Read from Sheets")

worksheet_name = st.selectbox(
    "Worksheet",
    ["Current_port", "Options", "Trades", "Cash", "Accounts", "Summary"],
)

if st.button("Load Worksheet"):
    with st.spinner(f"Reading {worksheet_name}..."):
        try:
            from utils.sheets import read_worksheet
            df = read_worksheet(spreadsheet_name, worksheet_name)
            if df.empty:
                st.info("Worksheet is empty.")
            else:
                st.dataframe(df, use_container_width=True)
        except Exception as e:
            st.error(f"Failed to read: {e}")
