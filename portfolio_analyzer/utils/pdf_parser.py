import json
import os
from dotenv import load_dotenv

load_dotenv()

EXTRACTION_PROMPT = """You are a financial data extractor. Extract all portfolio data from this \
Interactive Brokers activity statement and return ONLY valid JSON, no markdown, \
no explanation. Return this exact structure:
{
  "accounts": [{ "account_id": "", "name": "", "currency": "", "nav_current": 0, "nav_prior": 0, "twr": 0 }],
  "open_positions": [{
    "account_id": "", "symbol": "", "description": "", "quantity": 0, "cost_price": 0,
    "cost_basis": 0, "close_price": 0, "market_value": 0, "currency": ""
  }],
  "closed_trades": [{
    "account_id": "", "symbol": "", "open_date": "", "close_date": "", "quantity": 0,
    "realized_pnl": 0, "short_term": true
  }],
  "options_positions": [{
    "account_id": "", "symbol": "", "description": "", "quantity": 0, "expiry": "",
    "strike": 0, "type": "", "cost_basis": 0, "market_value": 0
  }],
  "cash_balances": [{ "account_id": "", "currency": "", "amount": 0 }],
  "summary": { "total_nav": 0, "total_nav_prior": 0, "period_start": "", "period_end": "" }
}

Important:
- Extract ALL accounts if the statement contains multiple accounts.
- For open_positions, use the closing/market price for close_price.
- For closed_trades, set short_term to true if held less than 1 year.
- Dates should be in YYYY-MM-DD format.
- All numeric values should be numbers, not strings.
- If a section has no data, return an empty array for that section.
- Return ONLY the JSON object, nothing else."""


def extract_text_from_pdf(pdf_file) -> str:
    """Extract raw text from a PDF file using pdfplumber."""
    import pdfplumber

    text_parts = []
    with pdfplumber.open(pdf_file) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts)


EXTRACT_TOOL = {
    "name": "save_portfolio_data",
    "description": "Save the extracted portfolio data from the IBKR statement.",
    "input_schema": {
        "type": "object",
        "properties": {
            "accounts": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "account_id": {"type": "string"},
                        "name": {"type": "string"},
                        "currency": {"type": "string"},
                        "nav_current": {"type": "number"},
                        "nav_prior": {"type": "number"},
                        "twr": {"type": "number"},
                    },
                },
            },
            "open_positions": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "account_id": {"type": "string"},
                        "symbol": {"type": "string"},
                        "description": {"type": "string"},
                        "quantity": {"type": "number"},
                        "cost_price": {"type": "number"},
                        "cost_basis": {"type": "number"},
                        "close_price": {"type": "number"},
                        "market_value": {"type": "number"},
                        "currency": {"type": "string"},
                    },
                },
            },
            "closed_trades": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "account_id": {"type": "string"},
                        "symbol": {"type": "string"},
                        "open_date": {"type": "string"},
                        "close_date": {"type": "string"},
                        "quantity": {"type": "number"},
                        "realized_pnl": {"type": "number"},
                        "short_term": {"type": "boolean"},
                    },
                },
            },
            "options_positions": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "account_id": {"type": "string"},
                        "symbol": {"type": "string"},
                        "description": {"type": "string"},
                        "quantity": {"type": "number"},
                        "expiry": {"type": "string"},
                        "strike": {"type": "number"},
                        "type": {"type": "string"},
                        "cost_basis": {"type": "number"},
                        "market_value": {"type": "number"},
                    },
                },
            },
            "cash_balances": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "account_id": {"type": "string"},
                        "currency": {"type": "string"},
                        "amount": {"type": "number"},
                    },
                },
            },
            "summary": {
                "type": "object",
                "properties": {
                    "total_nav": {"type": "number"},
                    "total_nav_prior": {"type": "number"},
                    "period_start": {"type": "string"},
                    "period_end": {"type": "string"},
                },
            },
        },
        "required": ["accounts", "open_positions", "closed_trades", "options_positions", "cash_balances", "summary"],
    },
}


MAX_TEXT_LENGTH = 100_000  # Cap raw text to avoid huge API calls


def parse_with_claude(raw_text: str, api_key: str = None) -> dict:
    """Send raw PDF text to Claude API for structured extraction using tool use."""
    import anthropic

    # Truncate very large PDFs to stay within reasonable memory/token limits
    if len(raw_text) > MAX_TEXT_LENGTH:
        raw_text = raw_text[:MAX_TEXT_LENGTH]

    client = anthropic.Anthropic(api_key=api_key)

    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=8192,
        tools=[EXTRACT_TOOL],
        tool_choice={"type": "tool", "name": "save_portfolio_data"},
        messages=[
            {
                "role": "user",
                "content": f"{EXTRACTION_PROMPT}\n\nHere is the raw text from an Interactive Brokers activity statement PDF:\n\n{raw_text}\n\nExtract all data and call the save_portfolio_data tool with the results.",
            }
        ],
    )

    # With tool_choice forced, the response will be a tool_use block
    for block in message.content:
        if block.type == "tool_use":
            return block.input

    raise ValueError("Claude did not return structured data")
