import pdfplumber
import anthropic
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
    text_parts = []
    with pdfplumber.open(pdf_file) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts)


def parse_with_claude(raw_text: str, api_key: str = None) -> dict:
    """Send raw PDF text to Claude API for structured extraction."""
    client = anthropic.Anthropic(api_key=api_key)

    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        messages=[
            {
                "role": "user",
                "content": f"Here is the raw text from an Interactive Brokers activity statement PDF:\n\n{raw_text}\n\nExtract the data as specified.",
            }
        ],
        system=EXTRACTION_PROMPT,
    )

    response_text = message.content[0].text

    # Try to parse JSON, handling potential edge cases
    try:
        return json.loads(response_text)
    except json.JSONDecodeError:
        # Try to extract JSON from the response if wrapped in other text
        start = response_text.find("{")
        end = response_text.rfind("}") + 1
        if start != -1 and end > start:
            return json.loads(response_text[start:end])
        raise ValueError("Could not parse Claude's response as JSON")
