import streamlit as st

st.header("AI Analysis Agent")

if not st.session_state.get("parsed_data"):
    st.warning("No data loaded. Please upload and parse a statement first.")
    st.stop()

MAX_CHAT_HISTORY = 20  # Keep last N messages to limit memory


def _build_compact_context(data: dict) -> str:
    """Build a compact portfolio summary instead of dumping full JSON."""
    lines = []
    summary = data.get("summary", {})
    lines.append(f"NAV: ${summary.get('total_nav', 0):,.2f} | Prior: ${summary.get('total_nav_prior', 0):,.2f}")
    lines.append(f"Period: {summary.get('period_start', 'N/A')} to {summary.get('period_end', 'N/A')}")

    positions = data.get("open_positions", [])
    if positions:
        lines.append(f"\nOPEN POSITIONS ({len(positions)}):")
        for p in positions:
            pnl = p.get("market_value", 0) - p.get("cost_basis", 0)
            lines.append(
                f"  {p.get('symbol')}: qty={p.get('quantity')} cost=${p.get('cost_basis', 0):,.2f} "
                f"mkt=${p.get('market_value', 0):,.2f} pnl=${pnl:,.2f}"
            )

    options = data.get("options_positions", [])
    if options:
        lines.append(f"\nOPTIONS ({len(options)}):")
        for o in options:
            lines.append(
                f"  {o.get('symbol')} {o.get('type', '')} strike={o.get('strike')} "
                f"exp={o.get('expiry')} qty={o.get('quantity')} mkt=${o.get('market_value', 0):,.2f}"
            )

    trades = data.get("closed_trades", [])
    if trades:
        total_realized = sum(t.get("realized_pnl", 0) for t in trades)
        lines.append(f"\nCLOSED TRADES ({len(trades)}): Total realized P&L=${total_realized:,.2f}")
        for t in trades:
            lines.append(
                f"  {t.get('symbol')}: {t.get('open_date')} -> {t.get('close_date')} "
                f"qty={t.get('quantity')} pnl=${t.get('realized_pnl', 0):,.2f}"
            )

    cash = data.get("cash_balances", [])
    if cash:
        cash_parts = [f"{c.get('currency')} ${c.get('amount', 0):,.2f}" for c in cash]
        lines.append(f"\nCASH: {', '.join(cash_parts)}")

    accounts = data.get("accounts", [])
    if accounts:
        acct_ids = [a.get("account_id", "") for a in accounts]
        lines.append(f"\nACCOUNTS: {', '.join(acct_ids)}")

    return "\n".join(lines)


data = st.session_state.parsed_data
compact_context = _build_compact_context(data)

system_prompt = f"""You are an expert portfolio analyst assistant. You have access to the user's \
Interactive Brokers portfolio data.

PORTFOLIO DATA:
{compact_context}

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

        import anthropic
        client = anthropic.Anthropic(api_key=api_key)

        # Trim chat history to limit memory
        if len(st.session_state.chat_history) > MAX_CHAT_HISTORY:
            st.session_state.chat_history = st.session_state.chat_history[-MAX_CHAT_HISTORY:]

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
