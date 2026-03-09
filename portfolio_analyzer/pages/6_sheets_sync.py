import streamlit as st
import pandas as pd
import json
from pathlib import Path

st.header("Google Sheets Sync")

SECRETS_DIR = Path(__file__).parent.parent / ".streamlit"
SECRETS_FILE = SECRETS_DIR / "secrets.toml"

# --- Step 1: Check secrets / credentials ---
secrets_ok = False
try:
    creds = st.secrets["gcp_service_account"]
    if creds.get("client_email") and creds.get("private_key"):
        secrets_ok = True
except Exception:
    pass


def _save_json_key_to_secrets(json_text: str) -> str:
    """Parse a GCP JSON key and write it to .streamlit/secrets.toml.

    Returns the client_email on success, raises on failure.
    """
    key_data = json.loads(json_text)

    required = ["type", "project_id", "private_key", "client_email"]
    missing = [f for f in required if f not in key_data]
    if missing:
        raise ValueError(f"JSON key is missing required fields: {', '.join(missing)}")

    SECRETS_DIR.mkdir(parents=True, exist_ok=True)

    lines = ["[gcp_service_account]"]
    for k, v in key_data.items():
        # Escape backslashes and quotes for TOML string values
        escaped = str(v).replace("\\", "\\\\").replace('"', '\\"')
        lines.append(f'{k} = "{escaped}"')

    SECRETS_FILE.write_text("\n".join(lines) + "\n")
    return key_data["client_email"]


if not secrets_ok:
    st.warning(
        "**Google credentials not configured yet.** "
        "Paste your GCP service-account JSON key below to get started."
    )

    json_key = st.text_area(
        "Paste your GCP Service Account JSON key",
        height=200,
        placeholder='{\n  "type": "service_account",\n  "project_id": "...",\n  ...\n}',
        help=(
            "Go to GCP Console → IAM → Service Accounts → Keys → Create JSON key. "
            "Paste the entire contents here."
        ),
    )

    if st.button("Save Credentials", type="primary"):
        if not json_key.strip():
            st.error("Please paste your JSON key first.")
        else:
            try:
                email = _save_json_key_to_secrets(json_key.strip())
                st.success(
                    f"Credentials saved! Service account: **{email}**\n\n"
                    "**Important:** Share your Google Sheet with this email (Editor access)."
                )
                st.info("Reloading app to pick up new credentials...")
                st.cache_resource.clear()
                st.rerun()
            except json.JSONDecodeError:
                st.error("Invalid JSON. Please paste the complete JSON key file contents.")
            except ValueError as e:
                st.error(str(e))
            except Exception as e:
                st.error(f"Failed to save credentials: {e}")

    st.stop()

# Show connected account
try:
    st.success(f"Connected as: **{st.secrets['gcp_service_account']['client_email']}**")
except Exception:
    pass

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
st.subheader("Push Portfolio to Google Sheets")

spreadsheet_name = st.text_input(
    "Spreadsheet Name",
    value="IBKR Template",
    help="The exact name of your Google Sheet (must be shared with your service account).",
)

st.caption(
    "Positions → **Current_port** tab. "
    "Other data → Options, Trades, Cash, Accounts, Summary tabs."
)

if st.button("Push Portfolio to Sheets", type="primary", use_container_width=True):
    with st.spinner("Pushing data to Google Sheets..."):
        try:
            from utils.sheets import sync_portfolio_to_sheets

            st.cache_resource.clear()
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
                    "- Make sure the sheet is shared with your service account email (Editor)\n"
                    "- Check that the Google Sheets API is enabled in your GCP project\n"
                    "- Try re-pasting your JSON key using the button below"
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

st.divider()

# --- Step 7: Reconfigure credentials ---
with st.expander("Reconfigure Google Credentials"):
    st.caption("Paste a new JSON key to replace the current credentials.")
    new_json_key = st.text_area(
        "New GCP Service Account JSON key",
        height=150,
        key="reconfigure_json_key",
        placeholder='{\n  "type": "service_account",\n  ...\n}',
    )
    if st.button("Update Credentials"):
        if not new_json_key.strip():
            st.error("Please paste your JSON key first.")
        else:
            try:
                email = _save_json_key_to_secrets(new_json_key.strip())
                st.success(f"Credentials updated! Service account: **{email}**")
                st.cache_resource.clear()
                st.rerun()
            except json.JSONDecodeError:
                st.error("Invalid JSON.")
            except Exception as e:
                st.error(f"Failed: {e}")
