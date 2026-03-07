import streamlit as st
import anthropic
import json
from utils.market_data import fetch_multiple_stocks

st.header("AI Analysis Agent")

if not st.session_state.get("parsed_data"):
    st.warning("No data loaded. Please upload and parse a statement first.")
    st.stop()

data = st.session_state.parsed_data

# Fetch current valuation data for context
positions = data.get("open_positions", [])
symbols = list({p["symbol"] for p in positions if p.get("symbol")})

valuation_data = {}
if symbols:
    with st.spinner("Loading current market data..."):
        valuation_data = fetch_multiple_stocks(symbols)

# Build system prompt with portfolio context
portfolio_context = json.dumps(data, indent=2, default=str)
valuation_context = json.dumps(valuation_data, indent=2, default=str)

system_prompt = f"""You are an expert portfolio analyst assistant. You have access to the user's \
Interactive Brokers portfolio data and current market valuations.

PORTFOLIO DATA:
{portfolio_context}

CURRENT MARKET VALUATIONS:
{valuation_context}

Use this data to answer the user's questions about their portfolio. Be specific with numbers, \
percentages, and actionable insights. Format monetary values with currency symbols and 2 decimal places. \
When discussing risk, reference specific positions and their weights. \
If you don't have enough data to answer a question, say so clearly."""

# Display chat history
for message in st.session_state.chat_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("Ask about your portfolio..."):
    st.session_state.chat_history.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        full_response = ""

        api_key = st.session_state.get("anthropic_api_key")
        if not api_key:
            st.error("Please enter your Anthropic API key in the sidebar.")
            st.stop()

        client = anthropic.Anthropic(api_key=api_key)

        # Build messages for API
        api_messages = [
            {"role": m["role"], "content": m["content"]}
            for m in st.session_state.chat_history
        ]

        with client.messages.stream(
            model="claude-sonnet-4-20250514",
            max_tokens=2048,
            system=system_prompt,
            messages=api_messages,
        ) as stream:
            for text in stream.text_stream:
                full_response += text
                message_placeholder.markdown(full_response + "▌")

        message_placeholder.markdown(full_response)

    st.session_state.chat_history.append({"role": "assistant", "content": full_response})

# Suggested questions
if not st.session_state.chat_history:
    st.subheader("Suggested Questions")
    suggestions = [
        "Which positions are most overvalued based on current metrics?",
        "What is my sector concentration risk?",
        "Summarize my worst performing trades",
        "What is my total exposure to tech stocks?",
        "Which options are expiring soon?",
        "Give me an overall portfolio health check",
    ]
    cols = st.columns(2)
    for i, suggestion in enumerate(suggestions):
        with cols[i % 2]:
            if st.button(suggestion, key=f"suggest_{i}"):
                st.session_state.chat_history.append({"role": "user", "content": suggestion})
                st.rerun()
