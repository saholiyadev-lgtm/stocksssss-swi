from sqlalchemy import String, Float, Integer, Date, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from .db import Base

class Price(Base):
    __tablename__ = "prices"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    date: Mapped[object] = mapped_column(Date, index=True)
    symbol: Mapped[str] = mapped_column(String(40), index=True)
    exchange: Mapped[str] = mapped_column(String(8))
    isin: Mapped[str] = mapped_column(String(20), default="")
    open: Mapped[float] = mapped_column(Float)
    high: Mapped[float] = mapped_column(Float)
    low: Mapped[float] = mapped_column(Float)
    close: Mapped[float] = mapped_column(Float)
    volume: Mapped[int] = mapped_column(Integer, default=0)

class Fundamental(Base):
    __tablename__ = "fundamentals"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    date: Mapped[object] = mapped_column(Date, index=True)
    symbol: Mapped[str] = mapped_column(String(40), index=True)
    promoter_holding: Mapped[float] = mapped_column(Float)
    revenue: Mapped[float] = mapped_column(Float)
    net_profit: Mapped[float] = mapped_column(Float)
    operating_cash_flow: Mapped[float] = mapped_column(Float)
    debt_to_equity: Mapped[float] = mapped_column(Float)
    roe: Mapped[float] = mapped_column(Float)
    roce: Mapped[float] = mapped_column(Float)
    intrinsic_value: Mapped[float] = mapped_column(Float)

class BacktestRun(Base):
    __tablename__ = "backtest_runs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    start_date: Mapped[object] = mapped_column(Date)
    end_date: Mapped[object] = mapped_column(Date)
    initial_capital: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(30), default="completed")
    report_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class Portfolio(Base):
    __tablename__ = "portfolios"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), default="SWARAJ ALGO Paper Fund")
    cash: Mapped[float] = mapped_column(Float, default=2_000_000.0)
    initial_capital: Mapped[float] = mapped_column(Float, default=2_000_000.0)
    peak_equity: Mapped[float] = mapped_column(Float, default=2_000_000.0)
    paused: Mapped[int] = mapped_column(Integer, default=0)

class Position(Base):
    __tablename__ = "positions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portfolio_id: Mapped[int] = mapped_column(ForeignKey("portfolios.id"))
    symbol: Mapped[str] = mapped_column(String(40), index=True)
    exchange: Mapped[str] = mapped_column(String(8))
    quantity: Mapped[int] = mapped_column(Integer)
    average_price: Mapped[float] = mapped_column(Float)
    total_cost: Mapped[float] = mapped_column(Float)
    adds: Mapped[int] = mapped_column(Integer, default=0)
    last_fill_price: Mapped[float] = mapped_column(Float)
    stop_price: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(20), default="OPEN")

class Fill(Base):
    __tablename__ = "fills"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portfolio_id: Mapped[int] = mapped_column(Integer, index=True)
    symbol: Mapped[str] = mapped_column(String(40), index=True)
    side: Mapped[str] = mapped_column(String(8))
    date: Mapped[object] = mapped_column(Date)
    price: Mapped[float] = mapped_column(Float)
    quantity: Mapped[int] = mapped_column(Integer)
    multiplier: Mapped[float] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String(20), default="BACKTEST")
    charges: Mapped[float] = mapped_column(Float, default=0.0)
