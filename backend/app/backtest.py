from collections import defaultdict
from datetime import timedelta
from sqlalchemy.orm import Session
from .models import Price, Fundamental, BacktestRun, Portfolio, Position, Fill
from .strategy import qualifies_fundamentals, fundamental_score, low_distance, margin_of_safety, daily_breakout
from .portfolio import paper_buy, snapshot
from .config import *
import json

def run_backtest(db: Session, start, end, capital):
    prices = db.query(Price).filter(Price.date <= end).order_by(Price.symbol, Price.date).all()
    by_symbol = defaultdict(list)
    for p in prices: by_symbol[p.symbol].append(p)
    fund_rows = db.query(Fundamental).filter(Fundamental.date <= end).order_by(Fundamental.date).all()
    funds = defaultdict(list)
    for f in fund_rows: funds[f.symbol].append(f)
    # A clean isolated portfolio is created for each run; do not mutate live portfolio.
    portfolio = Portfolio(name="BACKTEST_TEMP", cash=capital, initial_capital=capital, peak_equity=capital)
    db.add(portfolio); db.commit(); db.refresh(portfolio)
    signals = 0
    rejected_missing_fundamentals = 0
    dates = sorted({p.date for p in prices if start <= p.date <= end})
    for day in dates:
        for symbol, allbars in by_symbol.items():
            bars = [b for b in allbars if b.date <= day]
            if not bars or bars[-1].date != day: continue
            f_candidates = [f for f in funds[symbol] if f.date <= day]
            if not f_candidates:
                rejected_missing_fundamentals += 1
                continue
            f = f_candidates[-1]
            closes = [b.close for b in bars]
            dist = low_distance(closes)
            mos = margin_of_safety(bars[-1].close, f.intrinsic_value)
            passed = (qualifies_fundamentals(f) and dist is not None and dist <= LOW_DISTANCE_MAX
                      and mos is not None and mos >= MARGIN_OF_SAFETY_MIN)
            if not passed: continue
            breakout, prior_high = daily_breakout(bars)
            if not breakout: continue
            if db.query(Position).filter_by(portfolio_id=portfolio.id, symbol=symbol, status="OPEN").first():
                continue
            # Stop below recent 10-day low. Risk-budget sizing; conservative approximate.
            stop = min(x.low for x in bars[-10:]) * 0.99
            risk_per_share = max(bars[-1].close-stop, bars[-1].close*0.01)
            equity = portfolio.cash + sum(
                p.quantity * (next((x.close for x in reversed(allbars) if x.date <= day), p.average_price))
                for p in db.query(Position).filter_by(portfolio_id=portfolio.id, status="OPEN").all()
            )
            risk_budget = equity * RISK_PER_TRADE
            qty = int(min(risk_budget/risk_per_share,
                          MAX_STOCK_EXPOSURE/bars[-1].close,
                          max(0, portfolio.cash-CASH_RESERVE)/bars[-1].close))
            if qty > 0:
                ok, _ = paper_buy(db, portfolio, symbol, bars[-1].exchange, bars[-1].close, qty, 1.0, "BACKTEST")
                if ok:
                    pos = db.query(Position).filter_by(portfolio_id=portfolio.id, symbol=symbol, status="OPEN").first()
                    pos.stop_price = stop
                    db.commit()
                    signals += 1
        # No fabricated target exits: exit at intrinsic value if reached; stop if daily low breaches.
        for pos in db.query(Position).filter_by(portfolio_id=portfolio.id, status="OPEN").all():
            bar = next((x for x in by_symbol[pos.symbol] if x.date == day), None)
            if not bar: continue
            f_candidates = [f for f in funds[pos.symbol] if f.date <= day]
            intrinsic = f_candidates[-1].intrinsic_value if f_candidates else 0
            exit_price = None
            if bar.low <= pos.stop_price: exit_price = min(pos.stop_price, bar.open)
            elif intrinsic > 0 and bar.high >= intrinsic: exit_price = intrinsic
            if exit_price:
                proceeds = pos.quantity * exit_price
                cost = pos.total_cost
                portfolio.cash += proceeds
                db.add(Fill(portfolio_id=portfolio.id, symbol=pos.symbol, side="SELL",
                    date=day, price=exit_price, quantity=pos.quantity, multiplier=1.0, source="BACKTEST"))
                pos.status = "CLOSED"
                db.commit()
    open_positions = db.query(Position).filter_by(portfolio_id=portfolio.id, status="OPEN").all()
    holdings = []
    market_value = 0
    for pos in open_positions:
        bar = next((x for x in reversed(by_symbol[pos.symbol]) if x.date <= end), None)
        px = bar.close if bar else pos.average_price
        market_value += px * pos.quantity
        holdings.append({"symbol":pos.symbol,"exchange":pos.exchange,"quantity":pos.quantity,
                         "average_buy_price":round(pos.average_price,4),"last_historical_price":px,
                         "market_value":round(px*pos.quantity,2),"unrealized_pnl":round(px*pos.quantity-pos.total_cost,2),
                         "adds":pos.adds})
    sells = db.query(Fill).filter_by(portfolio_id=portfolio.id, side="SELL").all()
    buys = db.query(Fill).filter_by(portfolio_id=portfolio.id, side="BUY").all()
    realized = sum(x.quantity*x.price for x in sells) - sum(
        # Simplified cost basis allocation; production should use per-fill lot accounting.
        0 for _ in []
    )
    # Accurate realized P&L needs FIFO lot allocation; this MVP exposes sale proceeds separately.
    report = {
        "label":"OUR PAST RESULT","period_start":str(start),"period_end":str(end),
        "initial_capital":capital,"cash":round(portfolio.cash,2),
        "open_holdings":holdings,"holdings_count":len(holdings),
        "open_market_value":round(market_value,2),
        "unrealized_pnl":round(sum(x["unrealized_pnl"] for x in holdings),2),
        "signals":signals,"buy_fills":len(buys),"sell_fills":len(sells),
        "realized_pnl_status":"Requires FIFO lot-level accounting before publication",
        "data_coverage":{"price_symbols":len(by_symbol),"fundamental_symbols":len(funds),
                         "days_with_prices":len(dates),"missing_fundamental_observations":rejected_missing_fundamentals},
        "warning":"Simulation only. Verify point-in-time fundamentals, corporate actions, charges, execution assumptions and full historical coverage before treating results as validated."
    }
    run = BacktestRun(start_date=start,end_date=end,initial_capital=capital,report_json=json.dumps(report))
    db.add(run); db.commit(); db.refresh(run)
    # Keep backtest portfolio records isolated and linked by report; remove temp portfolio and rows.
    db.query(Fill).filter_by(portfolio_id=portfolio.id).delete()
    db.query(Position).filter_by(portfolio_id=portfolio.id).delete()
    db.delete(portfolio); db.commit()
    return run, report
