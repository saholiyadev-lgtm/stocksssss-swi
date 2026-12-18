# SWARAJ ALGO — NSE/BSE Historical-to-Live Paper Portfolio

Private research/paper-trading MVP. It does **not** place real orders.
Historical results are simulated from licensed, point-in-time data; no sample P&L is presented as real.

## Stack
- FastAPI + SQLAlchemy + PostgreSQL
- React + Vite
- Provider adapter interface (CSV by default; licensed market-data provider can be connected)
- Daily strategy replay, paper ledger, controlled averaging, live quote refresh endpoint

## Run locally
1. Copy `.env.example` to `.env` and configure `DATABASE_URL`.
2. Backend:
   ```bash
   cd backend
   python -m venv .venv
   # Windows: .venv\Scripts\activate
   # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload
   ```
3. Frontend:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
4. Open http://localhost:5173 and API docs at http://localhost:8000/docs.

## Import historical data
Upload a CSV with columns:
`date, symbol, exchange, open, high, low, close, volume, isin`
Dates must be ISO (`YYYY-MM-DD`). Prices must be split/bonus adjusted consistently.
Fundamentals CSV columns:
`date, symbol, promoter_holding, revenue, net_profit, operating_cash_flow, debt_to_equity, roe, roce, intrinsic_value`
These must be point-in-time values known on the specified date. Do not backfill today's fundamentals into historical dates.

POST `/api/data/prices/import` and `/api/data/fundamentals/import` with CSV file uploads.

## Historical replay
POST `/api/backtest/run` with:
```json
{"start_date":"2026-10-18","end_date":"2026-12-18","initial_capital":2000000}
```
The replay uses only imported records. If data coverage is missing, affected stocks/dates cannot generate valid signals. The returned report includes coverage counts and open positions. The replay end-state can be carried into the paper portfolio with `/api/portfolio/carry-forward/{run_id}`.

## Strategy defaults
- NSE + BSE
- promoter holding strictly >50 and <86
- fundamental score >=70/100
- 52-week low distance <=5%
- margin of safety >=30%
- Daily swing breakout (close above prior confirmed 20-day high; configurable)
- Initial capital ₹20,00,000
- investable allocation ₹14,00,000; reserve ₹6,00,000
- per-stock gross exposure cap ₹2,00,000
- averaging multipliers 1.00x, 1.25x, 1.50x; max two adds
- averaging trigger: each subsequent trigger is 3% below the latest weighted average entry
- drawdown >=8% blocks averaging; >=12% blocks new entries
- drawdown warning >=5%

Risk sizing uses a 0.5% equity risk budget and stop below a recent swing low with a configurable buffer. A position is rejected if the risk estimate, cash, exposure, or quantity constraints fail. This is a simulation, not a guarantee against gap losses.

## Render deployment
- Create a private GitHub repository and push this project.
- Create Render PostgreSQL.
- Create a Render Web Service for `backend`, build `pip install -r requirements.txt`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- Set `DATABASE_URL` to Render's **internal** database URL and `CORS_ORIGINS` to your frontend URL.
- Create a Render Static Site for `frontend`, build `npm install && npm run build`, publish `dist`; set `VITE_API_BASE_URL` to backend URL.
- Create a Background Worker only after adding a scheduler/worker process and securing a single-worker lock. Do not run duplicate scanners from multiple web instances.
- Use Render-managed PostgreSQL backups and test restores. Never store data in local JSON/filesystem on Render.
- Keep API credentials in Render environment variables, never in GitHub or frontend variables.

## Data licensing and truthfulness
A broker API key does not automatically grant redistribution rights. For a public website, obtain the appropriate NSE/BSE or licensed vendor rights. This code intentionally ships with CSV ingestion and provider interfaces rather than scraping exchange websites.
