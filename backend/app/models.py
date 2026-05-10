from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


class Trade(BaseModel):
    id: int
    ts: datetime
    symbol: str
    side: str
    entry_price: float
    exit_price: float
    amount: float
    leverage: float
    pnl_pct: float
    pnl_usdt: float
    reason: Optional[str] = None


class TradeFilter(BaseModel):
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    symbol: Optional[str] = None
    side: Optional[str] = None
    reason: Optional[str] = None


class PnLPoint(BaseModel):
    ts: datetime
    pnl_cumulative: float
    pnl_daily: float


class EquityPoint(BaseModel):
    ts: datetime
    equity: float


class DrawdownPoint(BaseModel):
    ts: datetime
    drawdown_pct: float


class DashboardSummary(BaseModel):
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    total_pnl_usdt: float
    avg_pnl_pct: float
    max_drawdown_pct: float
    sharpe_ratio: Optional[float] = None


class TradesResponse(BaseModel):
    trades: List[Trade]
    total: int
    summary: DashboardSummary
