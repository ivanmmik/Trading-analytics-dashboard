from fastapi import APIRouter, Query, HTTPException
from typing import Optional, List
from datetime import datetime

from .. import database
from ..models import (
    Trade, TradesResponse, DashboardSummary,
    EquityPoint, PnLPoint, DrawdownPoint
)


router = APIRouter(prefix="/api", tags=["analytics"])


@router.get("/trades", response_model=TradesResponse)
async def get_trades(
    start_date: Optional[str] = Query(None, description="Start date (ISO format)"),
    end_date: Optional[str] = Query(None, description="End date (ISO format)"),
    symbol: Optional[str] = Query(None, description="Trading symbol filter"),
    side: Optional[str] = Query(None, description="Trade side (long/short)"),
    reason: Optional[str] = Query(None, description="Close reason filter"),
    limit: int = Query(1000, ge=1, le=5000),
    offset: int = Query(0, ge=0)
):
    """Получает список сделок с фильтрами и пагинацией."""
    try:
        trades = database.fetch_trades(
            start_date=start_date,
            end_date=end_date,
            symbol=symbol,
            side=side,
            reason=reason,
            limit=limit,
            offset=offset
        )
        
        # Получаем все сделки для расчёта статистики
        all_trades = database.fetch_trades(
            start_date=start_date,
            end_date=end_date,
            symbol=symbol,
            side=side,
            reason=reason,
            limit=100000
        )
        
        summary = database.calculate_summary(all_trades)
        
        return TradesResponse(
            trades=[Trade(**t) for t in trades],
            total=len(all_trades),
            summary=DashboardSummary(**summary)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/equity-curve", response_model=List[EquityPoint])
async def get_equity_curve(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    symbol: Optional[str] = Query(None),
    initial_capital: float = Query(1000.0, gt=0)
):
    """Возвращает данные для equity curve."""
    try:
        trades = database.fetch_trades(
            start_date=start_date,
            end_date=end_date,
            symbol=symbol,
            limit=100000
        )
        
        curve = database.get_equity_curve(trades, initial_capital)
        return [EquityPoint(**point) for point in curve]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/pnl-chart", response_model=List[PnLPoint])
async def get_pnl_chart(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    symbol: Optional[str] = Query(None)
):
    """Возвращает данные для PnL графика."""
    try:
        trades = database.fetch_trades(
            start_date=start_date,
            end_date=end_date,
            symbol=symbol,
            limit=100000
        )
        
        pnl_data = database.get_pnl_data(trades)
        return [PnLPoint(**point) for point in pnl_data]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/drawdown-chart", response_model=List[DrawdownPoint])
async def get_drawdown_chart(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    symbol: Optional[str] = Query(None)
):
    """Возвращает данные для графика просадок."""
    try:
        trades = database.fetch_trades(
            start_date=start_date,
            end_date=end_date,
            symbol=symbol,
            limit=100000
        )
        
        drawdown_data = database.get_drawdown_curve(trades)
        return [DrawdownPoint(**point) for point in drawdown_data]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/summary", response_model=DashboardSummary)
async def get_summary(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    symbol: Optional[str] = Query(None),
    side: Optional[str] = Query(None),
    reason: Optional[str] = Query(None)
):
    """Возвращает сводную статистику."""
    try:
        trades = database.fetch_trades(
            start_date=start_date,
            end_date=end_date,
            symbol=symbol,
            side=side,
            reason=reason,
            limit=100000
        )
        
        summary = database.calculate_summary(trades)
        return DashboardSummary(**summary)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/filters/options")
async def get_filter_options():
    """Возвращает доступные опции для фильтров."""
    try:
        symbols = database.get_unique_symbols()
        reasons = database.get_unique_reasons()
        
        return {
            "symbols": symbols,
            "reasons": reasons,
            "sides": ["long", "short"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
