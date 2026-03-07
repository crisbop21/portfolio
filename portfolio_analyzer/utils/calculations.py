import pandas as pd


def calculate_unrealized_pnl(positions: list[dict]) -> pd.DataFrame:
    """Calculate unrealized P&L for each open position."""
    if not positions:
        return pd.DataFrame()

    df = pd.DataFrame(positions)
    df["unrealized_pnl"] = df["market_value"] - df["cost_basis"]
    df["pnl_pct"] = (df["unrealized_pnl"] / df["cost_basis"].abs()) * 100
    return df


def calculate_total_unrealized_pnl(positions: list[dict]) -> float:
    """Calculate total unrealized P&L across all positions."""
    return sum(p["market_value"] - p["cost_basis"] for p in positions) if positions else 0.0


def calculate_total_realized_pnl(trades: list[dict]) -> float:
    """Calculate total realized P&L from closed trades."""
    return sum(t["realized_pnl"] for t in trades) if trades else 0.0


def calculate_trade_stats(trades: list[dict]) -> dict:
    """Calculate trade statistics from closed trades."""
    if not trades:
        return {
            "total_trades": 0,
            "winning_trades": 0,
            "losing_trades": 0,
            "win_rate": 0.0,
            "avg_win": 0.0,
            "avg_loss": 0.0,
            "best_trade": 0.0,
            "worst_trade": 0.0,
            "total_realized_pnl": 0.0,
        }

    pnls = [t["realized_pnl"] for t in trades]
    winners = [p for p in pnls if p > 0]
    losers = [p for p in pnls if p < 0]

    return {
        "total_trades": len(trades),
        "winning_trades": len(winners),
        "losing_trades": len(losers),
        "win_rate": len(winners) / len(trades) * 100 if trades else 0,
        "avg_win": sum(winners) / len(winners) if winners else 0,
        "avg_loss": sum(losers) / len(losers) if losers else 0,
        "best_trade": max(pnls) if pnls else 0,
        "worst_trade": min(pnls) if pnls else 0,
        "total_realized_pnl": sum(pnls),
    }


def get_valuation_signal(forward_pe, sector_median_pe=18.0) -> str:
    """Determine valuation signal based on forward P/E vs sector median."""
    if forward_pe is None:
        return "N/A"
    if forward_pe < sector_median_pe * 0.8:
        return "Cheap"
    if forward_pe > sector_median_pe * 1.2:
        return "Expensive"
    return "Fair"


def calculate_allocation(positions: list[dict]) -> pd.DataFrame:
    """Calculate portfolio allocation by symbol."""
    if not positions:
        return pd.DataFrame()

    df = pd.DataFrame(positions)
    total_mv = df["market_value"].sum()
    if total_mv == 0:
        return df
    df["weight_pct"] = (df["market_value"] / total_mv) * 100
    return df


def calculate_holding_days(open_date: str, close_date: str) -> int:
    """Calculate the number of days between open and close dates."""
    try:
        open_dt = pd.to_datetime(open_date)
        close_dt = pd.to_datetime(close_date)
        return (close_dt - open_dt).days
    except Exception:
        return 0


def get_asset_type_allocation(data: dict) -> pd.DataFrame:
    """Calculate allocation by asset type (stocks, options, cash)."""
    rows = []

    stock_mv = sum(p.get("market_value", 0) for p in data.get("open_positions", []))
    if stock_mv:
        rows.append({"asset_type": "Stocks", "market_value": stock_mv})

    options_mv = sum(p.get("market_value", 0) for p in data.get("options_positions", []))
    if options_mv:
        rows.append({"asset_type": "Options", "market_value": options_mv})

    cash_total = sum(b.get("amount", 0) for b in data.get("cash_balances", []))
    if cash_total:
        rows.append({"asset_type": "Cash", "market_value": cash_total})

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)
    total = df["market_value"].sum()
    if total:
        df["weight_pct"] = (df["market_value"] / total) * 100
    return df
