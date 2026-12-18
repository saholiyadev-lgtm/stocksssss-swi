from datetime import date
from sqlalchemy.orm import Session
from .models import Portfolio, Position, Fill, Price
from .config import *

def latest_price(db: Session, symbol: str):
    row = db.query(Price).filter(Price.symbol == symbol).order_by(Price.date.desc()).first()
    return row.close if row else None

def snapshot(db: Session, portfolio: Portfolio):
    positions = db.query(Position).filter_by(portfolio_id=portfolio.id, status="OPEN").all()
    holdings = []
    market_value = 0.0
    invested = 0.0
    for p in positions:
        price = latest_price(db, p.symbol)
        if price is None:
            price = p.average_price
            stale = True
        else:
            stale = False
        mv = p.quantity * price
        cost = p.total_cost
        market_value += mv
        invested += cost
        holdings.append({
            "symbol": p.symbol, "exchange": p.exchange, "quantity": p.quantity,
            "average_buy_price": round(p.average_price, 4),
            "live_price": round(price, 4), "market_value": round(mv, 2),
            "invested": round(cost, 2), "unrealized_pnl": round(mv-cost, 2),
            "unrealized_pnl_pct": round((mv-cost)/cost*100, 2) if cost else 0,
            "adds": p.adds, "stale_price": stale
        })
    equity = portfolio.cash + market_value
    peak = max(portfolio.peak_equity, equity)
    dd = (peak-equity)/peak if peak else 0
    portfolio.peak_equity = peak
    return {
        "portfolio_id": portfolio.id, "initial_capital": portfolio.initial_capital,
        "cash": round(portfolio.cash, 2), "market_value": round(market_value, 2),
        "equity": round(equity, 2), "invested": round(invested, 2),
        "unrealized_pnl": round(sum(x["unrealized_pnl"] for x in holdings), 2),
        "drawdown_pct": round(dd*100, 2), "holdings_count": len(holdings),
        "holdings": holdings, "price_source_note": "Latest imported/provider quote; stale flag shown per holding."
    }

def ensure_portfolio(db: Session):
    p = db.query(Portfolio).first()
    if not p:
        p = Portfolio(cash=INITIAL_CAPITAL, initial_capital=INITIAL_CAPITAL, peak_equity=INITIAL_CAPITAL)
        db.add(p); db.commit(); db.refresh(p)
    return p

def paper_buy(db, portfolio, symbol, exchange, price, quantity, multiplier=1.0, source="PAPER"):
    cost = price * quantity
    if quantity <= 0 or cost > portfolio.cash:
        return False, "INSUFFICIENT_CASH"
    existing = db.query(Position).filter_by(portfolio_id=portfolio.id, symbol=symbol, status="OPEN").first()
    total_exposure = existing.total_cost if existing else 0
    if total_exposure + cost > MAX_STOCK_EXPOSURE:
        return False, "STOCK_EXPOSURE_CAP"
    if existing:
        existing.quantity += quantity
        existing.total_cost += cost
        existing.average_price = existing.total_cost / existing.quantity
        existing.last_fill_price = price
        if multiplier > 1:
            existing.adds += 1
    else:
        existing = Position(portfolio_id=portfolio.id, symbol=symbol, exchange=exchange,
            quantity=quantity, average_price=price, total_cost=cost, adds=0,
            last_fill_price=price)
        db.add(existing)
    portfolio.cash -= cost
    db.add(Fill(portfolio_id=portfolio.id, symbol=symbol, side="BUY", date=date.today(),
        price=price, quantity=quantity, multiplier=multiplier, source=source))
    db.commit()
    return True, "FILLED"

def try_average(db, portfolio, position, price):
    equity = snapshot(db, portfolio)["equity"]
    dd = (portfolio.peak_equity-equity)/portfolio.peak_equity if portfolio.peak_equity else 0
    if dd >= DRAWDOWN_BLOCK_AVERAGING: return False, "DRAWDOWN_BLOCK"
    if position.adds >= MAX_ADDS: return False, "MAX_ADDS_REACHED"
    trigger = position.average_price * (1-AVERAGING_STEP)
    if price > trigger: return False, "TRIGGER_NOT_REACHED"
    multiplier = AVERAGING_MULTIPLIERS[position.adds+1]
    # Quantity multiplier is based on original initial quantity, reconstructed from first fill.
    first = db.query(Fill).filter_by(portfolio_id=portfolio.id, symbol=position.symbol, side="BUY").order_by(Fill.id.asc()).first()
    base_qty = first.quantity if first else position.quantity
    target_qty = int(base_qty * multiplier)
    qty = max(0, target_qty)
    ok, reason = paper_buy(db, portfolio, position.symbol, position.exchange, price, qty, multiplier)
    return ok, reason
