import { useEffect, useRef, useState } from "react";
import { request } from "../../session";
import ProductForm from "./ProductForm";
import { Icon, Processing } from "../../components/ui";
import RevenueChart,{day,money,pct} from "../../components/charts/RevenueChart";
import { ImportSales, SalesForm } from "./LedgerForms";
import DailyBriefing from "./DailyBriefing";
import DealBoard from "./DealBoard";
import Portrait from "../../components/Portrait";
import RevenueCompass from "./RevenueCompass";
import SalesBreakdown from "../../components/charts/SalesBreakdown";

const titles={command:"Command Center",forecast:"Sales forecasting",records:"Sales records",performance:"Team performance"};
const keys=["start","end","rep","sku","category","source","stage"];
const filtersFromUrl=()=>Object.fromEntries(keys.map(k=>[k,new URLSearchParams(location.search).get(k)||""]));
const queryOf=f=>new URLSearchParams(Object.entries(f).filter(([,v])=>v)).toString();
const metrics={revenue:"Net sales",profit:"Gross profit",units:"Units",wins:"Won deals"};
const numeric=(s)=>Number(s).toLocaleString("en-IN");
function Kpi({label,value,detail,icon,currency=true}) {
  const counter=useRef(null);
  const final=currency?money(value):numeric(value);
  useEffect(()=>{
    const el=counter.current, amount=Number(value);
    if(!amount || matchMedia("(prefers-reduced-motion: reduce)").matches)return;
    let frame=0;
    const observer=new IntersectionObserver(([entry])=>{
      if(!entry.isIntersecting)return;
      observer.disconnect();
      const start=performance.now();
      function animate(now){
        const t=Math.max(0,Math.min(1,(now-start)/620));
        const part=Math.round(amount*(1-(1-t)**3));
        el.textContent=t===1?final:currency?money(part):numeric(part);
        if(t<1)frame=requestAnimationFrame(animate);
      }
      frame=requestAnimationFrame(animate);
    });
    observer.observe(el);
    return ()=>{cancelAnimationFrame(frame);observer.disconnect();};
  },[value,currency,final]);
  return <article className="sg-kpi"><div><span>{label}</span><Icon name={icon} size={17}/></div>
    <b><span className="sg-reader">{final}</span><span aria-hidden="true" ref={counter}>{final}</span></b>
    <small>{detail}</small></article>;
}
function Table({columns,rows,empty="No matching records."}) {
  if(!rows.length) return <p className="sg-empty">{empty}</p>;
  return <div className="sg-table-wrap" tabIndex={0}><table className="sg-table"><thead><tr>{columns.map(c=><th key={c}>{c}</th>)}</tr></thead>
  <tbody>{rows.map((r,i)=><tr key={i}>{r.map((v,j)=><td key={j} data-label={columns[j]}>{v}</td>)}</tr>)}</tbody></table></div>;
}

function Forecast({report,query,revision,full}) {
  const [weeks,setWeeks]=useState(4),[metric,setMetric]=useState("revenue"),[run,setRun]=useState(null);
  const [busy,setBusy]=useState(false),[error,setError]=useState("");
  const spec=query+"&weeks="+weeks+"&metric="+metric;
  useEffect(()=>{let live=true;setRun(null);setError("");
    request("/workspace/forecasts").then(rows=>{
      const match=rows.find(r=>r.horizon===Number(weeks)&&r.result.metric===metric&&queryOf(r.result.filters)===query);
      if(live&&match)setRun({spec,...match.result,saved:true,created:match.created});
    }).catch(e=>live&&setError(e.message));return()=>{live=false;};
  },[spec,revision]);
  const result=run?.spec===spec?run:null;
  async function generate(){
    setBusy(true);setError("");
    try{setRun({spec,...await request("/workspace/forecasts?"+spec,{method:"POST"})});}catch(e){setError(e.message);}finally{setBusy(false);}
  }
  const ready=result?.status==="ready";
  const history=ready?result.history:(metric==="wins"?[]:report.monthly.filter(m=>m[metric]!=null).map(m=>({week:m.name,value:Number(m[metric])})));
  return <section className="sg-panel sg-forecast"><div className="sg-split"><div><span className="sg-kicker">Forecast studio</span><h2>{metrics[metric]} outlook</h2></div>
    <span className="sg-legend"><i/>Actual {ready&&<><i/>Forecast</>}</span></div>
    <div className="sg-chart-controls"><label>Measure<select value={metric} onChange={e=>setMetric(e.target.value)}>{Object.entries(metrics).map(([v,l])=><option key={v} value={v}>{l}</option>)}</select></label>
    <label>Horizon<select value={weeks} onChange={e=>setWeeks(Number(e.target.value))}>{[1,4,8].map(w=><option key={w} value={w}>{w} {w===1?"week":"weeks"}</option>)}</select></label>
    <button className="button primary" data-magnet disabled={busy} onClick={generate}>{busy?<Processing>Generating…</Processing>:"Generate forecast"}</button></div>
    <RevenueChart history={history} points={ready?result.points:[]} metric={metric}/>
    {error&&<p role="alert">{error}</p>}
    <p className="sg-note">{ready?`${result.saved?"Saved forecast":"Forecast generated"} · ${result.model} · weekly training through ${day(result.cutoff)}. Point estimates only.`:result?.reason||"Monthly actuals. Generate a weekly forecast from the selected history."}</p>
    {ready&&full&&<><h3>Rolling validation</h3><Table columns={["Model","MAE","RMSE","Predictions"]} rows={Object.entries(result.metrics).map(([k,m])=>[k,numeric(m.mae),numeric(m.rmse),m.observations])}/><p className="sg-note">Errors use the selected measure. The lowest mean absolute error selects the model.</p></>}
  </section>;
}

export default function SalesDesk({page,user,leads,onNavigate,onLead}) {
  const kpis=useRef(null);
  const [exportState,setExportState]=useState("");
  useEffect(()=>{
    if(exportState!=="ready")return;
    const timer=setTimeout(()=>setExportState(""),2800);
    return ()=>clearTimeout(timer);
  },[exportState]);
  const [touring,setTouring]=useState(false);
  const [filters,setFilters]=useState(filtersFromUrl),[revision,setRevision]=useState(0),[offset,setOffset]=useState(0);
  const [payload,setPayload]=useState(null),[error,setError]=useState(""),[busy,setBusy]=useState(false),[writing,setWriting]=useState(false);
  const [sort,setSort]=useState("revenue");
  const query=queryOf(filters);
  const refresh=()=>setRevision(v=>v+1);
  useEffect(()=>{const restore=()=>setFilters(filtersFromUrl());window.addEventListener("popstate",restore);return()=>window.removeEventListener("popstate",restore);},[]);
  function change(next){
    const url=new URL(location.href);
    keys.forEach(k=>next[k]?url.searchParams.set(k,next[k]):url.searchParams.delete(k));
    history.replaceState(null,"",url);setFilters(next);setOffset(0);
  }
  useEffect(()=>{
    const controller=new AbortController(),opts={signal:controller.signal};
    setBusy(true);setError("");
    const reportParams = new URLSearchParams(query);
    if (page === "command") reportParams.set("charts", "true");
    Promise.all([request("/workspace/report?"+reportParams,opts),request("/workspace/catalog",opts),
      page==="records"?request("/workspace/transactions?"+query+"&limit=50&offset="+offset,opts):[]])
      .then(([report,catalog,rows])=>{if(!controller.signal.aborted)setPayload({report,catalog,rows,query,page});})
      .catch(e=>{if(!controller.signal.aborted)setError(e.message);}).finally(()=>{if(!controller.signal.aborted)setBusy(false);});
    return()=>controller.abort();
  },[query,revision,page,offset]);
  async function write(path,method="PATCH"){
    setWriting(true);setError("");
    try{await request(path,{method});refresh();}catch(e){setError(e.message);}finally{setWriting(false);}
  }
  async function exportCsv(){
    setWriting(true);setExportState("busy");
    try{
      const records=[];
      for(let at=0;;at+=1000){const batch=await request("/workspace/transactions?"+query+"&limit=1000&offset="+at);records.push(...batch);if(batch.length<1000)break;}
      const columns=["reference","date","sku","product","category","rep","units","unit_price","unit_cost","discount","revenue","cost","currency"];
      const quote=v=>{let s=String(v??"");if(typeof v==="string" && /^[=+@\-\t\r]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"';};
      const blob=new Blob(["\uFEFF"+[columns,...records.map(r=>columns.map(k=>r[k]))].map(r=>r.map(quote).join(",")).join("\r\n")],{type:"text/csv;charset=utf-8"});
      const link=document.createElement("a");link.href=URL.createObjectURL(blob);link.download="salesgenie-sales.csv";link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
      setExportState("ready");
    }catch(e){setExportState("");setError(e.message);}finally{setWriting(false);}
  }
  const {report:r,rows=[]}=payload?.page===page && payload.query===query ? payload : {};
  const c=payload?.catalog;
  const openLead=id=>{const lead=leads.find(l=>l.lead_id===id);if(lead)onLead(lead);};
  const drill=(key,value)=>{change({...filters,[key]:value});onNavigate("records");};
  return <div className="sg-desk"><header className="sg-desk-head"><div><span className="sg-kicker">{user.demo?"Demo workspace":"Sales workspace"} / {page==="command"?"Overview":"Intelligence"}</span><h1>{titles[page]}</h1>
    {r&&<p>{filters.start||filters.end?((filters.start?day(filters.start):"Earliest")+" – "+(filters.end?day(filters.end):"Latest")):"All recorded dates"} · INR</p>}</div>
    <button className="button secondary sg-export" data-magnet onClick={exportCsv} disabled={writing||busy} aria-live="polite">
      {exportState==="busy"?<Processing>Preparing CSV…</Processing>:exportState==="ready"?<><Icon name="check" size={17}/>CSV ready</>:<><Icon name="download" size={17}/>Export sales CSV</>}
    </button></header>
    <details className="sg-panel sg-filters"><summary>Report filters {query?"· Active":""}</summary><div className="sg-fields">
      {["start","end"].map(k=><label key={k}>{k==="start"?"From":"Through"}<input type="date" value={filters[k]} onChange={e=>change({...filters,[k]:e.target.value})}/></label>)}
      {[["rep","Sales representative",c?.reps],["sku","Product",c?.products.map(p=>p.sku)],["category","Category",c?.products.map(p=>p.category)],["source","Lead source",c?.sources],["stage","Deal stage",["Open","Won","Lost"]]].map(([k,l,opts])=><label key={k}>{l}<select aria-label={l} value={filters[k]} onChange={e=>change({...filters,[k]:e.target.value})}><option value="">All</option>{[...new Set(opts||[])].map(v=><option key={v}>{v}</option>)}</select></label>)}
      <button className="button secondary" onClick={()=>change(Object.fromEntries(keys.map(k=>[k,""])))}>Reset filters</button></div>
      <p className="sg-note">Source and stage filter linked opportunities. The invoice ledger is independent of leads. Cohorts use creation date and source. Tasks use their due dates.</p></details>
    {error&&<div className="sg-error" role="alert">{error} <button onClick={refresh}>Retry</button></div>}
    {busy&&<Processing>Loading report…</Processing>}
    {r&&<>
      {page==="command"&&<><DailyBriefing report={r} catalog={c} user={user} drill={drill} openLead={openLead} onNavigate={onNavigate}/>
        <RevenueCompass/>
        <div className="sg-kpis" ref={kpis}><Kpi label="Net sales" value={r.summary.revenue} detail={"Prior period · "+money(r.previous.revenue)} icon="chart"/>
        <Kpi label="Gross profit" value={r.summary.profit} detail={r.summary.profit==null?"A transaction is missing unit cost.":"Gross margin · "+pct(r.summary.margin)} icon="spark"/>
        <Kpi label="Open pipeline" value={r.pipeline} detail={"Weighted estimate · "+money(r.weighted_pipeline)} icon="radar"/>
        <Kpi label="Won deals" value={r.won} currency={false} detail={`${r.converted} of ${r.cohort} leads converted · ${pct(r.cohort?r.converted/r.cohort:null)}`} icon="users"/></div>
        <div className="sg-kpi-scroll"><button aria-label="Previous metric" onClick={()=>kpis.current.scrollBy({left:-kpis.current.clientWidth*.75})}>← Previous</button><button aria-label="Next metric" onClick={()=>kpis.current.scrollBy({left:kpis.current.clientWidth*.75})}>Next metric →</button></div>
        <SalesBreakdown touring={touring} setTouring={setTouring} demo={user.demo} report={r} products={c.products} drill={drill} onRecords={()=>onNavigate("records")} />
        <div className="sg-overview-grid"><Forecast report={r} query={query} revision={revision}/><section className="sg-panel sg-queue"><span className="sg-kicker">Next actions</span><h2>Follow-up queue</h2>
        {r.tasks.length?r.tasks.map(t=><article key={t.id}><small>Due {day(t.due)}</small><h3>{t.title}</h3><p>{t.evidence}</p>
        <button className="sg-text" onClick={()=>openLead(t.lead_id)}>Open lead</button><div className="sg-actions">{["complete","snooze","dismiss"].map(a=><button key={a} disabled={writing} onClick={()=>write("/workspace/tasks/"+t.id+"?action="+a)}>{a==="snooze"?"Snooze 7 days":a}</button>)}</div></article>):<p className="sg-empty">Meeting action items appear here when due.</p>}</section></div></>}
      {page==="command"&&<section className="sg-panel"><div className="sg-split"><h2>Opportunity review</h2><button className="sg-text" onClick={()=>onNavigate("leads")}>View leads →</button></div>
        <Table columns={["Account or deal","Evidence","Review by","Next step"]} empty="No open opportunities or cooling leads in this selection." rows={r.attention.map(a=>[<button className="sg-text" onClick={()=>openLead(a.lead_id)}>{a.title}</button>,a.detail+(a.value==null?"":" · "+money(a.value)),day(a.deadline),a.action])}/>
        <p className="sg-note">{r.converted} wins among {r.cohort} leads in the intake cohort. {r.expected_conversions==null?"Expected conversions need a validated 90-day CRM model and eligible open leads.":r.expected_conversions+" estimated wins by day 90 across "+r.open_cohort+" eligible open leads."}</p></section>}
      {page==="forecast"&&<Forecast full report={r} query={query} revision={revision}/>}
      {page==="performance"&&<section className="sg-panel"><div className="sg-split"><div><span className="sg-kicker">Performance</span><h2>Revenue by representative</h2></div><span className="sg-note">Ranked by net sales</span></div>
        <Table columns={["Rank","Representative","Net sales","Gross profit","Lines"]} rows={r.reps.map(x=>[x.rank,<button className="sg-text sg-rep-link" onClick={()=>drill("rep",x.name)}><Portrait name={x.name} demo={user.demo}/>{x.name}</button>,money(x.revenue),money(x.profit),x.lines])}/></section>}
      {page==="performance"&&<><SalesForm kind="target" onChange={refresh}/><section className="sg-panel"><h2>Revenue targets</h2><TargetTable rows={r.targets}/></section></>}
      {page==="command"&&<section className="sg-panel"><div className="sg-split"><h2>Target progress</h2><button className="sg-text" onClick={()=>onNavigate("performance")}>View performance →</button></div><TargetTable rows={r.targets}/></section>}
      {page==="records"&&<><ImportSales onChange={refresh}/><ProductForm products={c.products} onChange={refresh}/><SalesForm kind="deal" leads={leads} products={c.products} onChange={refresh}/>
        <section className="sg-panel"><h2>Deals</h2><DealBoard deals={r.deals} writing={writing||busy} write={write} openLead={openLead}><Table columns={["Opportunity","Lead","Value","Close date","Stage"]} rows={r.deals.map(d=>[d.title,<button className="sg-text" onClick={()=>openLead(d.lead_id)}>{d.company}</button>,money(d.value),day(d.close),<select aria-label={"Stage for "+d.title} value={d.stage} disabled={writing} onChange={e=>write("/workspace/deals/"+d.id+"?stage="+e.target.value)}>{["Open","Won","Lost"].map(v=><option key={v}>{v}</option>)}</select>])}/></DealBoard></section>
        <section className="sg-panel"><div className="sg-split"><h2>Product performance</h2><label>Sort by <select value={sort} onChange={e=>setSort(e.target.value)}>{["revenue","profit","units","margin","growth"].map(v=><option key={v}>{v}</option>)}</select></label></div>
          <Table columns={["Product","Units","Net sales","Cost","Gross profit","Margin","Growth"]} rows={[...r.products].sort((a,b)=>(b[sort]??-Infinity)-(a[sort]??-Infinity)).map(x=>[<button className="sg-text" onClick={()=>drill("sku",x.name)}>{c.products.find(p=>p.sku===x.name)?.name||x.name}</button>,x.units,money(x.revenue),money(x.cost),money(x.profit),pct(x.margin),pct(x.growth)])}/></section>
        <section className="sg-panel"><h2>Transactions</h2><Table columns={["Reference","Date","Product","Representative","Units","Net sales"]} rows={rows.map(s=>[s.reference,day(s.date),s.product,s.rep,s.units,money(s.revenue)])}/>
          <div className="sg-actions"><button disabled={!offset} onClick={()=>setOffset(offset-50)}>Previous</button><span>{offset+Math.min(1,rows.length)}–{offset+rows.length} of {r.summary.lines}</span><button disabled={offset+rows.length>=r.summary.lines} onClick={()=>setOffset(offset+50)}>Next</button></div></section>
        <section className="sg-panel"><h2>Import history</h2><Table columns={["Batch","File","Lines","Imported (UTC)"]} rows={c.imports.map(i=>[i.id,i.filename,i.row_count,i.created.replace("T"," ").slice(0,16)])}/></section></>}
      <p className="sg-note">Last import (UTC) · {r.last_import?.replace("T"," ").slice(0,16)||"No imports yet"} · Comparison period {day(r.prior_start)} – {day(r.prior_end)}</p>
    </>}
  </div>;
}
function TargetTable({rows}){
  return <Table empty="No targets in this period." columns={["Representative","Period","Revenue / target","Attainment"]} rows={rows.map(t=>[t.rep,day(t.start)+" – "+day(t.end),money(t.actual)+" / "+money(t.amount),pct(t.actual/t.amount)])}/>;
}
