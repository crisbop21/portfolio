import sys
from pathlib import Path

# Ensure the app directory is on sys.path so `from utils.xxx` works
# regardless of how Streamlit Cloud sets the working directory
_app_dir = str(Path(__file__).resolve().parent)
if _app_dir not in sys.path:
    sys.path.insert(0, _app_dir)

import streamlit as st
from datetime import datetime

st.set_page_config(
    page_title="IBKR Portfolio Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize session state
if "parsed_data" not in st.session_state:
    st.session_state.parsed_data = None
if "parse_time" not in st.session_state:
    st.session_state.parse_time = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# Sidebar
with st.sidebar:
    st.title("IBKR Portfolio Analyzer")
    st.divider()

    if st.session_state.parsed_data:
        data = st.session_state.parsed_data
        summary = data.get("summary", {})
        positions = data.get("open_positions", [])
        options = data.get("options_positions", [])

        st.success("PDF Uploaded & Parsed")
        st.metric("Total NAV", f"${summary.get('total_nav', 0):,.2f}")
        st.caption(f"Period: {summary.get('period_start', 'N/A')} to {summary.get('period_end', 'N/A')}")
        st.caption(f"Positions: {len(positions)} stocks, {len(options)} options")
        if st.session_state.parse_time:
            st.caption(f"Parsed: {st.session_state.parse_time}")
    else:
        st.info("No data loaded. Upload a PDF on the Upload page.")

    st.divider()
    st.text_input(
        "Anthropic API Key",
        type="password",
        key="anthropic_api_key",
        help="Required for the AI Analysis Agent page.",
    )
    st.caption("Built with Streamlit + Claude API")

# Navigation
upload_page = st.Page("pages/1_upload.py", title="Upload & Parse", icon="📤")
overview_page = st.Page("pages/2_overview.py", title="Portfolio Overview", icon="📊")
positions_page = st.Page("pages/3_positions.py", title="Positions & Valuation", icon="💹")
trades_page = st.Page("pages/4_trades.py", title="Trade History", icon="📈")
agent_page = st.Page("pages/5_agent.py", title="AI Analysis Agent", icon="🤖")
sheets_page = st.Page("pages/6_sheets_sync.py", title="Google Sheets Sync", icon="📋")

pg = st.navigation([upload_page, overview_page, positions_page, trades_page, agent_page, sheets_page])
pg.run()
