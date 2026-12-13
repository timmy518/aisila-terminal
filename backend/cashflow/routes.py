"""현금흐름 계산 API."""
from fastapi import APIRouter

from cashflow.exchange import get_usd_krw_rate
from cashflow.kr import get_stock_data_kr
from cashflow.models import PortfolioRequest
from cashflow.simulator import simulate
from cashflow.us import get_stock_data_us

router = APIRouter()

@router.post("/api/simulate")
async def simulate_cashflow(portfolio: PortfolioRequest):
    return simulate(portfolio, get_usd_krw_rate(), get_stock_data_us, get_stock_data_kr)
