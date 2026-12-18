import {useEffect,useState} from 'react';
const API=import.meta.env.VITE_API_BASE_URL||'http://localhost:8000';
type Holding={symbol:string;exchange:string;quantity:number;average_buy_price:number;live_price:number;market_value:number;invested:number;unrealized_pnl:number;unrealized_pnl_pct:number;stale_price:boolean;adds:number};
type Portfolio={initial_capital:number;cash:number;market_value:number;equity:number;unrealized_pnl:number;drawdown_pct:number;holdings_count:number;holdings:Holding[]};
const money=(n:number)=>new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:0}).format(n||0);
export default function App(){
 const [p,setP]=useState<Portfolio|null>(null); const [err,setErr]=useState('');
 async function load(){try{const r=await fetch(API+'/api/portfolio');if(!r.ok)throw new Error(await r.text());setP(await r.json());setErr('')}catch(e:any){setErr(e.message||'API unavailable')}}
 useEffect(()=>{load();const t=setInterval(load,30000);return()=>clearInterval(t)},[]);
 const pnl=p?.unrealized_pnl||0;
 return <main>
  <header><div className="brand">SWARAJ <span>ALGO</span></div><div className="pill">PAPER PORTFOLIO · NSE + BSE</div></header>
  <section className="hero"><div className="eyebrow">INSTITUTIONAL EQUITY INTELLIGENCE</div><h1>OUR PAST RESULT</h1><p>Historical strategy replay carried forward into a continuously tracked paper portfolio.</p>
   <div className="capital">{money(p?.initial_capital||2000000)}</div><small>INITIAL VIRTUAL CAPITAL</small>
  </section>
  {err&&<div className="notice">Backend connection: {err}. Start the FastAPI server to load portfolio data.</div>}
  <section className="stats">
   <article><label>PORTFOLIO EQUITY</label><strong>{money(p?.equity||0)}</strong></article>
   <article><label>UNREALIZED P&amp;L</label><strong className={pnl>=0?'positive':'negative'}>{money(pnl)}</strong></article>
   <article><label>UNREALIZED RETURN</label><strong className={pnl>=0?'positive':'negative'}>{p?.initial_capital?(pnl/p.initial_capital*100).toFixed(2):'0.00'}%</strong></article>
   <article><label>AVAILABLE CASH</label><strong>{money(p?.cash||0)}</strong></article>
   <article><label>OPEN STOCKS</label><strong>{p?.holdings_count??0}</strong></article>
   <article><label>PORTFOLIO DRAWDOWN</label><strong>{(p?.drawdown_pct||0).toFixed(2)}%</strong></article>
  </section>
  <section className="panel"><div className="panelhead"><h2>Current Holdings</h2><button onClick={load}>Refresh prices</button></div>
   <div className="tablewrap"><table><thead><tr><th>STOCK</th><th>QTY</th><th>HIST. AVG BUY</th><th>LIVE / LATEST PRICE</th><th>MARKET VALUE</th><th>UNREALIZED P&amp;L</th></tr></thead>
   <tbody>{p?.holdings?.map(h=><tr key={h.symbol}><td><b>{h.symbol}</b><small>{h.exchange}{h.stale_price?' · STALE PRICE':''}</small></td><td>{h.quantity}</td><td>{money(h.average_buy_price)}</td><td>{money(h.live_price)}</td><td>{money(h.market_value)}</td><td className={h.unrealized_pnl>=0?'positive':'negative'}>{money(h.unrealized_pnl)}<small>{h.unrealized_pnl_pct}%</small></td></tr>)}
   {(!p?.holdings?.length)&&<tr><td colSpan={6} className="empty">No historical holdings imported yet. Import verified data and run a backtest.</td></tr>}</tbody></table></div>
  </section>
  <section className="panel"><h2>Strategy Controls</h2><div className="rules"><span>Promoter holding <b>50%–86% exclusive</b></span><span>52-week low distance <b>≤ 5%</b></span><span>Margin of safety <b>≥ 30%</b></span><span>Daily breakout <b>Confirmed close</b></span><span>Averaging <b>1x → 1.25x → 1.5x</b></span><span>Trigger <b>3% below weighted average</b></span><span>Maximum adds <b>2</b></span><span>Drawdown block <b>8%</b></span></div></section>
  <footer><div className="footerbrand">SWARAJ ALGO</div><div className="founded">FOUNDED BY</div><div className="founder">DEV SAHOLIYA</div><p>Research · Valuation · Market Intelligence</p><small>© 2026 SWARAJ ALGO. All rights reserved. Paper simulation only.</small></footer>
 </main>
}
