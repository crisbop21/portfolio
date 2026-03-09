import streamlit as st
import pandas as pd
from datetime import datetime


@st.cache_resource(ttl=300)
def get_gspread_client():
    """Authenticate and return a gspread client using Streamlit secrets."""
    import gspread

    creds = dict(st.secrets["gcp_service_account"])
    return gspread.service_account_from_dict(creds)


def get_spreadsheet(spreadsheet_name: str):
    """Open a Google Spreadsheet by name."""
    client = get_gspread_client()
    return client.open(spreadsheet_name)


def read_worksheet(spreadsheet_name: str, worksheet_name: str) -> pd.DataFrame:
    """Read a worksheet into a pandas DataFrame."""
    sheet = get_spreadsheet(spreadsheet_name)
    worksheet = sheet.worksheet(worksheet_name)
    data = worksheet.get_all_records()
    return pd.DataFrame(data)


def write_worksheet(
    spreadsheet_name: str,
    worksheet_name: str,
    df: pd.DataFrame,
    clear_first: bool = True,
) -> int:
    """Write a DataFrame to a worksheet. Returns number of rows written."""
    import gspread

    sheet = get_spreadsheet(spreadsheet_name)

    try:
        worksheet = sheet.worksheet(worksheet_name)
    except gspread.exceptions.WorksheetNotFound:
        worksheet = sheet.add_worksheet(
            title=worksheet_name, rows=max(len(df) + 1, 100), cols=max(len(df.columns), 10)
        )

    if clear_first:
        worksheet.clear()

    if df.empty:
        worksheet.update([df.columns.tolist()], value_input_option="USER_ENTERED")
        return 0

    values = [df.columns.tolist()] + df.astype(str).values.tolist()
    worksheet.update(values, value_input_option="USER_ENTERED")
    return len(df)


def sync_portfolio_to_sheets(parsed_data: dict, spreadsheet_name: str) -> dict:
    """Sync all parsed portfolio data to a Google Spreadsheet.

    Creates/updates worksheets: Positions, Options, Trades, Cash, Summary, Accounts.
    Returns a dict with row counts per sheet.
    """
    results = {}

    # Open positions -> Current_port tab
    positions = parsed_data.get("open_positions", [])
    if positions:
        df = pd.DataFrame(positions)
        results["Current_port"] = write_worksheet(spreadsheet_name, "Current_port", df)

    # Options positions
    options = parsed_data.get("options_positions", [])
    if options:
        df = pd.DataFrame(options)
        results["Options"] = write_worksheet(spreadsheet_name, "Options", df)

    # Closed trades
    trades = parsed_data.get("closed_trades", [])
    if trades:
        df = pd.DataFrame(trades)
        results["Trades"] = write_worksheet(spreadsheet_name, "Trades", df)

    # Cash balances
    cash = parsed_data.get("cash_balances", [])
    if cash:
        df = pd.DataFrame(cash)
        results["Cash"] = write_worksheet(spreadsheet_name, "Cash", df)

    # Accounts
    accounts = parsed_data.get("accounts", [])
    if accounts:
        df = pd.DataFrame(accounts)
        results["Accounts"] = write_worksheet(spreadsheet_name, "Accounts", df)

    # Summary as a key-value sheet
    summary = parsed_data.get("summary", {})
    if summary:
        summary["synced_at"] = datetime.now().isoformat()
        df = pd.DataFrame(
            [{"field": k, "value": v} for k, v in summary.items()]
        )
        results["Summary"] = write_worksheet(spreadsheet_name, "Summary", df)

    return results
