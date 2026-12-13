"""현금흐름 요청 모델."""
from typing import List

from pydantic import BaseModel

class ManualAsset(BaseModel):
    asset_type: str
    name: str
    principal: float
    annual_rate: float
    payment_frequency: int
    interest_type: str = "simple"
    apply_tax: bool = False
    apply_health: bool = True


class StockAsset(BaseModel):
    ticker: str
    shares: float
    market: str
    apply_tax: bool = False
    apply_health: bool = True


class PortfolioRequest(BaseModel):
    manual_assets: List[ManualAsset]
    stocks: List[StockAsset]
