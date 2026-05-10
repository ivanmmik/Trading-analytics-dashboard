"""
Data Adapter Layer
Читает данные из SQLite базы торгового бота (отдельный слой, не ядро бота)
"""

import sqlite3
import os
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from pathlib import Path


# Путь к базе данных бота (настраивается через переменную окружения)
DEFAULT_DB_PATH = "/Users/ivangilinaa/Documents/MIKHAILOV CAPITAL/trade_reviews.sqlite3"
DB_PATH = os.getenv("TRADE_DB_PATH", DEFAULT_DB_PATH)


def get_db_connection() -> sqlite3.Connection:
    """Создаёт подключение к базе данных."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def fetch_trades(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    symbol: Optional[str] = None,
    side: Optional[str] = None,
    reason: Optional[str] = None,
    limit: int = 1000,
    offset: int = 0
) -> List[Dict[str, Any]]:
    """Получает сделки с фильтрами."""
    conn = get_db_connection()
    
    query = "SELECT * FROM trade_reviews WHERE 1=1"
    params = []
    
    if start_date:
        query += " AND ts >= ?"
        params.append(start_date)
    if end_date:
        query += " AND ts <= ?"
        params.append(end_date)
    if symbol:
        query += " AND symbol = ?"
        params.append(symbol)
    if side:
        query += " AND side = ?"
        params.append(side)
    if reason:
        query += " AND reason = ?"
        params.append(reason)
    
    query += " ORDER BY ts DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    
    cursor = conn.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


def fetch_all_trades() -> List[Dict[str, Any]]:
    """Получает все сделки для аналитики."""
    conn = get_db_connection()
    cursor = conn.execute("SELECT * FROM trade_reviews ORDER BY ts ASC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_unique_symbols() -> List[str]:
    """Возвращает список уникальных символов."""
    conn = get_db_connection()
    cursor = conn.execute("SELECT DISTINCT symbol FROM trade_reviews ORDER BY symbol")
    rows = cursor.fetchall()
    conn.close()
    return [row["symbol"] for row in rows]


def get_unique_reasons() -> List[str]:
    """Возвращает список уникальных причин закрытия."""
    conn = get_db_connection()
    cursor = conn.execute("SELECT DISTINCT reason FROM trade_reviews WHERE reason IS NOT NULL ORDER BY reason")
    rows = cursor.fetchall()
    conn.close()
    return [row["reason"] for row in rows if row["reason"]]


def calculate_summary(trades: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Вычисляет сводную статистику по сделкам."""
    if not trades:
        return {
            "total_trades": 0,
            "winning_trades": 0,
            "losing_trades": 0,
            "win_rate": 0.0,
            "total_pnl_usdt": 0.0,
            "avg_pnl_pct": 0.0,
            "max_drawdown_pct": 0.0,
            "sharpe_ratio": None
        }
    
    total = len(trades)
    winning = sum(1 for t in trades if t["pnl_pct"] > 0)
    losing = sum(1 for t in trades if t["pnl_pct"] < 0)
    win_rate = winning / total * 100 if total > 0 else 0
    
    total_pnl_usdt = sum(t["pnl_usdt"] for t in trades)
    avg_pnl_pct = sum(t["pnl_pct"] for t in trades) / total if total > 0 else 0
    
    # Расчёт максимальной просадки
    max_drawdown = calculate_max_drawdown(trades)
    
    # Расчёт Sharpe Ratio (упрощённый)
    pnl_pcts = [t["pnl_pct"] for t in trades]
    sharpe = calculate_sharpe_ratio(pnl_pcts)
    
    return {
        "total_trades": total,
        "winning_trades": winning,
        "losing_trades": losing,
        "win_rate": round(win_rate, 2),
        "total_pnl_usdt": round(total_pnl_usdt, 4),
        "avg_pnl_pct": round(avg_pnl_pct, 4),
        "max_drawdown_pct": round(max_drawdown, 2),
        "sharpe_ratio": round(sharpe, 2) if sharpe else None
    }


def calculate_max_drawdown(trades: List[Dict[str, Any]]) -> float:
    """Вычисляет максимальную просадку в процентах."""
    if not trades:
        return 0.0
    
    sorted_trades = sorted(trades, key=lambda x: x["ts"])
    peak = 0.0
    max_dd = 0.0
    cumulative = 0.0
    
    for trade in sorted_trades:
        cumulative += trade["pnl_pct"]
        if cumulative > peak:
            peak = cumulative
        dd = peak - cumulative
        if dd > max_dd:
            max_dd = dd
    
    return max_dd


def calculate_sharpe_ratio(pnl_pcts: List[float], risk_free_rate: float = 0.0) -> Optional[float]:
    """Вычисляет упрощённый Sharpe Ratio."""
    if len(pnl_pcts) < 2:
        return None
    
    import statistics
    
    mean_return = statistics.mean(pnl_pcts)
    std_dev = statistics.stdev(pnl_pcts)
    
    if std_dev == 0:
        return None
    
    return (mean_return - risk_free_rate) / std_dev


def get_equity_curve(trades: List[Dict[str, Any]], initial_capital: float = 1000.0) -> List[Dict[str, Any]]:
    """Возвращает данные для equity curve."""
    if not trades:
        return []
    
    sorted_trades = sorted(trades, key=lambda x: x["ts"])
    equity = initial_capital
    curve = []
    
    for trade in sorted_trades:
        equity += trade["pnl_usdt"]
        curve.append({
            "ts": trade["ts"],
            "equity": round(equity, 4)
        })
    
    return curve


def get_pnl_data(trades: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Возвращает данные для PnL графика (кумулятивный и дневной)."""
    if not trades:
        return []
    
    sorted_trades = sorted(trades, key=lambda x: x["ts"])
    cumulative = 0.0
    pnl_data = []
    
    for trade in sorted_trades:
        cumulative += trade["pnl_usdt"]
        pnl_data.append({
            "ts": trade["ts"],
            "pnl_cumulative": round(cumulative, 4),
            "pnl_daily": round(trade["pnl_usdt"], 4)
        })
    
    return pnl_data


def get_drawdown_curve(trades: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Возвращает данные для графика просадок."""
    if not trades:
        return []
    
    sorted_trades = sorted(trades, key=lambda x: x["ts"])
    peak = 0.0
    cumulative = 0.0
    drawdowns = []
    
    for trade in sorted_trades:
        cumulative += trade["pnl_pct"]
        if cumulative > peak:
            peak = cumulative
        drawdown = peak - cumulative
        drawdowns.append({
            "ts": trade["ts"],
            "drawdown_pct": round(drawdown, 4)
        })
    
    return drawdowns
