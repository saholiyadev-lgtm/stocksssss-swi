from pydantic import BaseModel, Field
from datetime import date

class BacktestRequest(BaseModel):
    start_date: date
    end_date: date
    initial_capital: float = Field(default=2_000_000, gt=0)

class CarryRequest(BaseModel):
    portfolio_name: str = "SWARAJ ALGO Paper Fund"
