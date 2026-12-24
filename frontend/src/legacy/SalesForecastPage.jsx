import { useEffect, useState } from "react";
import { api } from "../api";

const money = (v) => new Intl.NumberFormat("en-US", {style:"currency",currency:"USD",maximumFractionDigits:0}).format(Number(v || 0));
const compact = (v) => new Intl.NumberFormat("en-US", {notation:"compact",maximumFractionDigits:1}).format(Number(v || 0));

function Metric({label,value,detail}) {
  return <article className="card" style={{padding:18,minWidth:0}}><span className="eyebrow">{label}</span><h2 style={{fontSize:25,margin:"10px 0 4px"}}>{value}</h2><small style={{color:"var(--muted, #94a3b8)"}}>{detail}</small></article>;
}
function LineChart({title,items,series,format=compact}) {
  const width=680,height=230,pad=38;
  const vals=items.flatMap(x=>series.map(s=>Number(x[s.key]||0)));
  const min=Math.min(0,...vals),max=Math.max(1,...vals),range=max-min||1;
  const x=i=>pad+(items.length<=1?0:i*(width-pad*2)/(items.length-1));
  const y=v=>height-pad-((v-min)/range)*(height-pad*2);
  const ticks=items.filter((_,i)=>i===0||i===items.length-1||i%Math.max(1,Math.floor(items.length/6))===0);
  return <article className="card" style={{padding:18,minWidth:0}}>
    <div className="card-heading"><h2>{title}</h2></div>
    {!items.length?<p className="inline-empty">No chart data available.</p>:<>
      <div style={{display:"flex",gap:16,flexWrap:"wrap",fontSize:12,marginBottom:8}}>{series.map(s=><span key={s.key}><i style={{display:"inline-block",width:9,height:9,borderRadius:9,background:s.color,marginRight:6}}/>{s.label}</span>)}</div>
      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={title} style={{width:"100%",height:"auto",overflow:"visible"}}>
        {[0,.25,.5,.75,1].map(t=><g key={t}><line x1={pad} x2={width-pad} y1={pad+t*(height-pad*2)} y2={pad+t*(height-pad*2)} stroke="var(--border, #334155)" strokeDasharray="3 5"/><text x={pad-7} y={pad+t*(height-pad*2)+4} textAnchor="end" fontSize="10" fill="currentColor">{format(max-t*range)}</text></g>)}
        {series.map(s=><g key={s.key}><polyline fill="none" stroke={s.color} strokeWidth="3" strokeLinejoin="round" strokeLinecap="round" points={items.map((d,i)=>`${x(i)},${y(Number(d[s.key]||0))}`).join(" ")}/>{items.map((d,i)=><circle key={i} cx={x(i)} cy={y(Number(d[s.key]||0))} r="3" fill={s.color}><title>{`${d.month}: ${s.label} ${format(d[s.key])}`}</title></circle>)}</g>)}
        {ticks.map((d)=><text key={d.month} x={x(items.indexOf(d))} y={height-9} textAnchor="middle" fontSize="10" fill="currentColor">{d.month}</text>)}
      </svg>
    </>}
  </article>;
}
function BarChart({title,items,labelKey,valueKey,metric=money}) {
  const max=Math.max(1,...items.map(x=>Math.max(0,Number(x[valueKey]||0))));
  return <article className="card" style={{padding:18,minWidth:0}}><h2>{title}</h2>{!items.length?<p className="inline-empty">No data available.</p>:<div style={{display:"grid",gap:12,marginTop:16}}>{items.slice(0,8).map((x,i)=><div key={i}><div style={{display:"flex",justifyContent:"space-between",gap:12,fontSize:12,marginBottom:5}}><b>{x[labelKey]}</b><span>{metric(x[valueKey])}</span></div><div style={{height:9,background:"var(--surface-2, #e2e8f0)",borderRadius:20,overflow:"hidden"}}><div style={{height:"100%",width:`${Math.max(1,Number(x[valueKey]||0)/max*100)}%`,background:"linear-gradient(90deg,#6366f1,#06b6d4)",borderRadius:20}}/></div></div>)}</div>}</article>;
}
export default function SalesForecastPage({leads=[]}) {
  const [data,setData]=useState(null), [loading,setLoading]=useState(true), [error,setError]=useState(""), [months,setMonths]=useState(6);
  async function load(){setLoading(true);setError("");try{setData(await api.salesDashboardOverview(months));}catch(e){setError(e.message||"Could not load sales intelligence.");}finally{setLoading(false);}}
  useEffect(()=>{load();},[months]);
  if(loading)return <div className="dashboard-page"><h1>Sales Forecasting & Intelligence</h1><p>Loading forecasting models and sales analysis…</p></div>;
  if(error)return <div className="dashboard-page"><h1>Sales Forecasting & Intelligence</h1><article className="card" style={{padding:20}}><p>{error}</p><button className="button primary" onClick={load}>Retry</button></article></div>;
  const a=data?.sales_analytics||{},r=data?.revenue_forecast||{},f=data?.sales_forecast||{},insights=data?.strategic_insights?.strategic_insights||[];
  const forecast=r.forecast||[], history=a.monthly_performance||[], evaluation=data?.forecast_evaluation||{};
  const dealForecast=(f.forecast_deals||[]).map(x=>({month:x.month,deals:x.predicted_deals}));
  const combined=[...history.slice(-12).map(x=>({...x,kind:"Actual"})),...forecast.map(x=>({month:x.month,revenue:x.predicted_revenue,profit:x.predicted_profit,kind:"Forecast"}))];
  const leadRows=leads.filter(x=>x.latest_score!=null).sort((x,y)=>Number(y.latest_score)-Number(x.latest_score)).slice(0,6);
  return <div className="dashboard-page">
    <div className="page-heading"><div><span className="eyebrow">SUPERSTORE REFERENCE DATA · USD</span><h1>Sales Forecasting & Intelligence</h1><p>Historical performance, sales/revenue/profit prediction, deal volume and business recommendations.</p></div><div className="heading-actions"><label className="eyebrow" htmlFor="forecast-months">FORECAST HORIZON</label><select id="forecast-months" value={months} onChange={e=>setMonths(Number(e.target.value))} className="button secondary"><option value={3}>3 months</option><option value={6}>6 months</option><option value={9}>9 months</option><option value={12}>12 months</option></select><button className="button secondary" onClick={load}>Refresh</button></div></div>
    <section className="kpi-grid">
      <Metric label="TOTAL SALES / REVENUE" value={money(a.total_sales)} detail={`${a.total_records||0} historical transaction rows`}/>
      <Metric label="TOTAL PROFIT" value={money(a.total_profit)} detail="Historical profit in supplied dataset"/>
      <Metric label="DEALS / ORDERS" value={compact(a.total_deals)} detail="Distinct order IDs; transaction proxy"/>
      <Metric label="FORECAST REVENUE" value={money(forecast.reduce((n,x)=>n+Number(x.predicted_revenue||0),0))} detail={`${months}-month forecast`}/>
      <Metric label="FORECAST PROFIT" value={money(forecast.reduce((n,x)=>n+Number(x.predicted_profit||0),0))} detail="Forecast profit may be negative"/>
    </section>
    <section className="command-grid top-grid"><LineChart title="Historical revenue trend" items={history.slice(-36)} series={[{key:"revenue",label:"Revenue",color:"#6366f1"}]}/><LineChart title="Historical profit trend" items={history.slice(-36)} series={[{key:"profit",label:"Profit",color:"#10b981"}]}/><LineChart title="Deal / order volume trend" items={history.slice(-36)} series={[{key:"deals",label:"Orders",color:"#f59e0b"}]} format={compact}/></section>
    <section className="command-grid top-grid"><LineChart title="Revenue forecast (actual + predicted)" items={combined} series={[{key:"revenue",label:"Revenue",color:"#6366f1"}]}/><LineChart title="Profit forecast (actual + predicted)" items={combined} series={[{key:"profit",label:"Profit",color:"#10b981"}]}/></section>
    <section className="command-grid top-grid">
      <LineChart title="Predicted deal / order volume" items={dealForecast} series={[{key:"deals",label:"Predicted orders",color:"#f59e0b"}]} format={compact}/>
      <article className="card" style={{padding:18}}><h2>Forecast model evaluation</h2><p>Chronological holdout: {evaluation.holdout_start||"—"} to {evaluation.holdout_end||"—"}</p><div className="compact-table">
        <div className="compact-row"><b>Revenue MAE</b><strong>{money(evaluation.revenue?.mae)}</strong></div>
        <div className="compact-row"><b>Revenue RMSE</b><strong>{money(evaluation.revenue?.rmse)}</strong></div>
        <div className="compact-row"><b>Revenue MAPE</b><strong>{evaluation.revenue?.mape_percentage ?? "—"}%</strong></div>
        <div className="compact-row"><b>Profit MAE</b><strong>{money(evaluation.profit?.mae)}</strong></div>
        <div className="compact-row"><b>Profit RMSE</b><strong>{money(evaluation.profit?.rmse)}</strong></div>
        <div className="compact-row"><b>Profit MAPE</b><strong>{evaluation.profit?.mape_percentage ?? "—"}%</strong></div>
      </div><p className="chart-note">Metrics are from the bundled sample dataset's latest holdout period; they do not guarantee future accuracy.</p></article>
    </section>
    <section className="command-grid lower-grid"><BarChart title="Sales by product category" items={a.category_performance||[]} labelKey="product_category" valueKey="total_sales"/><BarChart title="Profit by product category" items={a.category_performance||[]} labelKey="product_category" valueKey="total_profit"/><BarChart title="Top products by revenue" items={a.top_10_products||[]} labelKey="product_name" valueKey="total_sales"/></section>
    <section className="command-grid lower-grid"><BarChart title="Regional sales performance" items={a.region_performance||[]} labelKey="region" valueKey="total_sales"/><article className="card" style={{padding:18}}><h2>Salesperson performance</h2>{a.salesperson_field_available?<BarChart title="Sales by salesperson" items={a.salesperson_performance||[]} labelKey={a.salesperson_field.toLowerCase().replaceAll(" ","_")} valueKey="total_sales"/>:<><p>The supplied dataset has no salesperson/owner field. This chart will populate when your teammate connects CRM owner data or adds a salesperson column.</p><small>Not displayed as zero: source data is unavailable.</small></>}</article></section>
    <section className="command-grid lower-grid"><article className="card" style={{padding:18}}><h2>Strategic business insights</h2>{insights.map((x,i)=><div className="action-item" key={i} style={{cursor:"default",marginTop:12}}><span className={`action-priority ${x.type==="warning"?"high":"medium"}`}/><span><b>{x.title}</b><small>{x.message}<br/><strong>Recommended action:</strong> {x.recommendation}</small></span></div>)}<p className="chart-note">Generation mode: {data?.strategic_insights?.generation_mode || "rule-based fallback"}. LLM mode requires a configured provider API key.</p></article>
    <article className="card" style={{padding:18}}><h2>Lead qualification scores</h2>{leadRows.length?<div className="compact-table"><div className="table-labels"><span>LEAD</span><span>STAGE</span><span>SCORE / 100</span></div>{leadRows.map(x=><div className="compact-row" key={x.lead_id}><b>{x.company_name}</b><span>{x.lead_status}</span><strong>{Math.round(Number(x.latest_score))}/100</strong></div>)}</div>:<p className="inline-empty">Score leads in the Leads workspace to populate qualification scores.</p>}<p className="chart-note">Lead scores are model estimates. Conversation readiness uses an explainable heuristic overlay, not a validated transcript-trained probability model.</p></article></section>
    <p className="chart-note">Dataset note: supplied Superstore sample data is historical and denominated in USD. “Deals” represents distinct order IDs, not CRM pipeline opportunities. Salesperson metrics require owner data. Forecasts are statistical estimates, not guaranteed outcomes.</p>
  </div>;
}
