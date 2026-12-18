import csv, io, json
from datetime import date
from fastapi import FastAPI, Depends, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from .db import Base, engine, get_db
from . import models
from .config import CORS_ORIGINS, INITIAL_CAPITAL
from .schemas import BacktestRequest
from .portfolio import ensure_portfolio, snapshot
from .backtest import run_backtest

Base.metadata.create_all(bind=engine)
app = FastAPI(title="SWARAJ ALGO API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

@app.get("/api/health")
def health():
    return {"status":"ok","mode":"paper_only","message":"No real orders are placed."}

@app.get("/api/config")
def config():
    return {"initial_capital":INITIAL_CAPITAL,"markets":["NSE","BSE"],
            "promoter_holding":"strictly >50 and <86","low_distance_max_pct":5,
            "margin_of_safety_pct":30,"timeframe":"1D",
            "averaging_multipliers":[1,1.25,1.5],"averaging_trigger_pct":3,
            "max_adds":2,"drawdown_warning_pct":5,"block_averaging_pct":8,
            "pause_entries_pct":12}

def parse_csv(file_bytes):
    try: return list(csv.DictReader(io.StringIO(file_bytes.decode("utf-8-sig"))))
    except Exception as e: raise HTTPException(400, f"CSV parse error: {e}")

@app.post("/api/data/prices/import")
async def import_prices(file: UploadFile=File(...), db: Session=Depends(get_db)):
    rows=parse_csv(await file.read()); count=0
    for r in rows:
        try:
            d=date.fromisoformat(r["date"])
            row=models.Price(date=d,symbol=r["symbol"].strip().upper(),exchange=r["exchange"].strip().upper(),
                isin=r.get("isin",""),open=float(r["open"]),high=float(r["high"]),low=float(r["low"]),
                close=float(r["close"]),volume=int(float(r.get("volume",0) or 0)))
            db.add(row); count+=1
        except Exception as e:
            db.rollback(); raise HTTPException(400,f"Invalid price row {r}: {e}")
    db.commit()
    return {"imported_rows":count}

@app.post("/api/data/fundamentals/import")
async def import_fundamentals(file: UploadFile=File(...), db: Session=Depends(get_db)):
    rows=parse_csv(await file.read()); count=0
    for r in rows:
        try:
            db.add(models.Fundamental(date=date.fromisoformat(r["date"]),symbol=r["symbol"].strip().upper(),
                promoter_holding=float(r["promoter_holding"]),revenue=float(r["revenue"]),
                net_profit=float(r["net_profit"]),operating_cash_flow=float(r["operating_cash_flow"]),
                debt_to_equity=float(r["debt_to_equity"]),roe=float(r["roe"]),roce=float(r["roce"]),
                intrinsic_value=float(r["intrinsic_value"])))
            count+=1
        except Exception as e:
            db.rollback(); raise HTTPException(400,f"Invalid fundamental row {r}: {e}")
    db.commit()
    return {"imported_rows":count}

@app.post("/api/backtest/run")
def backtest(req: BacktestRequest, db: Session=Depends(get_db)):
    if req.end_date < req.start_date: raise HTTPException(400,"end_date must be >= start_date")
    run, report=run_backtest(db,req.start_date,req.end_date,req.initial_capital)
    return {"run_id":run.id,"report":report}

@app.get("/api/backtest/{run_id}")
def get_backtest(run_id:int, db:Session=Depends(get_db)):
    run=db.query(models.BacktestRun).filter_by(id=run_id).first()
    if not run: raise HTTPException(404,"Backtest not found")
    return {"run_id":run.id,"report":json.loads(run.report_json)}

@app.post("/api/portfolio/initialize")
def initialize(db:Session=Depends(get_db)):
    p=ensure_portfolio(db)
    return snapshot(db,p)

@app.get("/api/portfolio")
def get_portfolio(db:Session=Depends(get_db)):
    p=ensure_portfolio(db)
    return snapshot(db,p)

@app.post("/api/portfolio/carry-forward/{run_id}")
def carry_forward(run_id:int, db:Session=Depends(get_db)):
    run=db.query(models.BacktestRun).filter_by(id=run_id).first()
    if not run: raise HTTPException(404,"Backtest not found")
    report=json.loads(run.report_json)
    p=ensure_portfolio(db)
    if db.query(models.Position).filter_by(portfolio_id=p.id,status="OPEN").count():
        raise HTTPException(409,"Live paper portfolio is not empty; carry-forward blocked to prevent duplication.")
    # Create carried holdings using historical average prices and quantities.
    p.cash=float(report["cash"])
    p.initial_capital=float(report["initial_capital"])
    for h in report["open_holdings"]:
        cost=h["quantity"]*h["average_buy_price"]
        db.add(models.Position(portfolio_id=p.id,symbol=h["symbol"],exchange=h["exchange"],
            quantity=h["quantity"],average_price=h["average_buy_price"],total_cost=cost,
            adds=h.get("adds",0),last_fill_price=h["average_buy_price"],status="OPEN"))
    db.commit()
    return snapshot(db,p)

@app.get("/api/holdings")
def holdings(db:Session=Depends(get_db)):
    p=ensure_portfolio(db)
    return snapshot(db,p)["holdings"]
