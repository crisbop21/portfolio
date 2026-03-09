import json
import os
from pathlib import Path
from datetime import datetime

DATA_DIR = Path(__file__).parent.parent / "data"
CACHE_FILE = DATA_DIR / "portfolio_cache.json"


def get_pdf_path() -> Path | None:
    """Find the most recently modified PDF in the data/ directory."""
    pdfs = sorted(DATA_DIR.glob("*.pdf"), key=os.path.getmtime, reverse=True)
    return pdfs[0] if pdfs else None


def load_cached_data() -> dict | None:
    """Load parsed portfolio data from the JSON cache if it exists."""
    if not CACHE_FILE.exists():
        return None
    with open(CACHE_FILE, "r") as f:
        return json.load(f)


def save_cached_data(parsed_data: dict, pdf_name: str) -> None:
    """Save parsed portfolio data to JSON cache with metadata."""
    cache = {
        "parsed_at": datetime.now().isoformat(),
        "source_pdf": pdf_name,
        "data": parsed_data,
    }
    DATA_DIR.mkdir(exist_ok=True)
    with open(CACHE_FILE, "w") as f:
        json.dump(cache, f, indent=2)


def get_cache_info() -> dict | None:
    """Return metadata about the cached data without loading all of it."""
    if not CACHE_FILE.exists():
        return None
    import re
    try:
        with open(CACHE_FILE, "r") as f:
            header = f.read(512)
        parsed_at = re.search(r'"parsed_at"\s*:\s*"([^"]*)"', header)
        source_pdf = re.search(r'"source_pdf"\s*:\s*"([^"]*)"', header)
        return {
            "parsed_at": parsed_at.group(1) if parsed_at else None,
            "source_pdf": source_pdf.group(1) if source_pdf else None,
        }
    except Exception:
        return None
