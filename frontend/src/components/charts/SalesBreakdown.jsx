import { useMemo, useState } from "react";
import { ChartColumn } from "lucide-react";
import { money, pct } from "./RevenueChart";
import { axis, ChartCard, monthName, shortMoney } from "./ChartFrame";
import TransactionScatter from "./TransactionScatter";
import ChartTour from "./ChartTour";
import MonthlyHeatmap from "./MonthlyHeatmap";

const colorAt = index => `var(--sales-series-${index + 1})`;
const shareLabel = ratio => ratio>0 && ratio<.001 ? "<0.1%" : pct(ratio);
const summary = row => [
  money(row.revenue)+" net sales",
  row.profit==null ? "Cost unavailable" : money(row.profit)+" gross profit",
  row.units+" units · "+row.lines+" invoice "+(row.lines===1?"line":"lines"),
].join("\n");

function ProductSales({ rows, drill }) {
  const [compare, setCompare] = useState(false);
  const top = rows.slice(0, 5);
  const scale = axis(top.flatMap(r=>compare && r.profit!=null ? [r.revenue,r.profit] : [r.revenue]));
  const position = value => 100 * (value - scale.low) / (scale.high - scale.low);
  const zero = position(0);
  const bar = value => ({
    "--start":Math.min(zero,position(value))+"%",
    "--span":Math.abs(position(value)-zero)+"%",
  });
  const actions = <div className="sg-product-actions">
    <button type="button" className="sg-compare" aria-pressed={compare} onClick={()=>setCompare(!compare)}>
      <ChartColumn size={16} aria-hidden="true"/>Compare profit
    </button>
    {compare && <div className="sg-bar-key"><span>Net sales</span><span>Gross profit</span></div>}
  </div>;
  return <ChartCard title="Sales by product" actions={actions} description={rows.length > 5 ? "Top five products ranked by net sales." : "Net sales for each product, highest first."}>
    <div className={"product-chart"+(compare?" paired-sales":"")} style={{"--zero":zero+"%"}}>
      <div className="product-axis" aria-hidden="true">{scale.ticks.map(tick => <span key={tick} style={{bottom:position(tick)+"%"}}>{shortMoney(tick)}</span>)}</div>
      <div className="product-columns" style={{"--count":top.length}}>
        <div className="product-guides" aria-hidden="true">{scale.ticks.map(tick => <i key={tick} style={{bottom:position(tick)+"%"}}/>)}</div>
        {top.map((row, i) => {
          const amount = Number(row.revenue);
          const name = row.label;
          return <button className="product-column" key={row.name} onClick={() => drill("sku",row.name)}
            aria-label={name+", "+summary(row)+". View sales records."} data-chart-tip={name+"\n"+summary(row)}>
            <span className="product-plot">
              <i style={{...bar(amount),background:colorAt(compare?0:i)}}/>
              {compare && row.profit!=null && <i className="sg-profit-bar" style={bar(row.profit)}/>}
              <strong className={amount < 0 ? "negative-value" : ""} style={{bottom:position(amount)+"%"}}>{shortMoney(amount)}</strong>
            </span>
            <span className="product-name">{name}</span>
            {compare && <span className="sg-profit-label">{row.profit==null?"N/A":shortMoney(row.profit)}</span>}
          </button>;
        })}
      </div>
    </div>
  </ChartCard>;
}

const dimensions = {
  category: { label:"Category", plural:"categories" },
  sku: { label:"Product", plural:"products" },
  rep: { label:"Representative", plural:"representatives" },
};

// Keep the same top-five + Other convention used by the category API.
// The underlying signed totals are checked before aggregation.
function mixRows(dimension, source) {
  const limit = source.length > 6 ? 5 : 6;
  const rows = source.slice(0,limit).map(row => ({
    name:row.label ?? row.name,
    value:dimension === "category" ? row.category : row.name,
    revenue:Number(row.revenue),
  }));
  if (source.length > limit) {
    const rest = source.slice(limit);
    rows.push({
      name:"Other ("+rest.length+" "+dimensions[dimension].plural+")",
      value:null,
      revenue:rest.reduce((sum,row)=>sum+Math.round(Number(row.revenue)*100),0)/100,
    });
  }
  return rows;
}

function SalesMix({ report, products, drill }) {
  const [dimension,setDimension] = useState("category");
  const [selected,setSelected]=useState(null);
  const [hover,setHover]=useState(null);
  const {label,plural} = dimensions[dimension];
  const total = Number(report.summary.revenue);
  const source = {category:report.charts.categories, sku:products, rep:report.reps}[dimension];
  const rows = useMemo(()=>mixRows(dimension,source),[dimension,source]);
  const negative = dimension==="category" ? report.charts.negative_category : source.some(row=>row.revenue<0);
  const drawable = total > 0 && !negative;
  const active = rows.find(row=>row===(hover||selected));
  const actions = <div className="sg-mix-switch" role="group" aria-label="Group net sales by">
    {Object.entries(dimensions).map(([key,item])=><button type="button" key={key}
      aria-pressed={dimension===key} onClick={()=>{setDimension(key);setSelected(null);setHover(null);}}>
      {item.label}
    </button>)}
  </div>;
  let offset = 0;
  const markers = [];
  const segments = drawable ? rows.map((row, i) => {
    const start = offset;
    const size = 100 * row.revenue / total;
    offset += size;
    if (!size) return null;
    const label = row.name+" · "+shareLabel(row.revenue/total);
    const toggle = () => setSelected(selected===row?null:row);
    if (size>=6) {
      const angle = (start+size/2)*Math.PI/50;
      const x = 100+80*Math.cos(angle), y = 100+80*Math.sin(angle);
      markers.push(<text key={i} x={x} y={y} textAnchor="middle" dominantBaseline="central" style={{"--segment":colorAt(i)}}
        transform={`rotate(90 ${x} ${y})`} aria-hidden="true">{i+1}</text>);
    }
    return <circle key={i} cx="100" cy="100" r="80" pathLength="100" stroke={colorAt(i)}
      className={active===row?"sg-slice is-active":"sg-slice"}
      strokeDasharray={size+" 100"} strokeDashoffset={-start}
      role="button" tabIndex={0} aria-label={"Highlight "+label+", "+money(row.revenue)} aria-pressed={selected===row}
      data-chart-tip={label+"\n"+money(row.revenue)+" net sales"}
      onPointerEnter={e=>{if(e.pointerType!=="touch")setHover(row);}} onPointerLeave={()=>setHover(null)}
      onFocus={e=>{if(e.target.matches(":focus-visible"))setHover(row);}} onBlur={()=>setHover(null)}
      onKeyDown={e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();toggle();}}}
      onClick={toggle}/>;
  }) : [];
  return <ChartCard title={"Sales mix by "+label.toLowerCase()} actions={actions}
    description={drawable ? "Share of net sales across "+plural+". Select a name to view records." :
      "Showing totals only. A percentage mix requires positive net sales and no negative groups."}>
    <div className={"category-layout"+(drawable ? "" : " signed-mix")}>
      {drawable && <div className="category-ring sg-live-ring" role="group" aria-label={label+" shares of "+money(total)+". Select a segment to highlight its share."}>
        <svg viewBox="0 0 200 200" className={active?"sg-donut selected":"sg-donut"}>{segments}{markers}</svg>
        <div><strong>{active?shareLabel(active.revenue/total):shortMoney(total)}</strong><span>{active?active.name:"Net sales"}</span></div>
      </div>}
      <ul className="category-legend">{rows.map((row,i) => <li key={dimension+":"+i}
        className={drawable && active===row?"sg-category-highlight":""}
        onPointerEnter={e=>{if(e.pointerType!=="touch")setHover(row);}} onPointerLeave={()=>setHover(null)}
        onFocus={()=>setHover(row)} onBlur={()=>setHover(null)}>
        <span className="series-chip" style={{background:colorAt(i)}} aria-hidden="true">{i+1}</span>
        <div>{row.value != null ? <button data-chart-tip={row.name+"\n"+money(row.revenue)+" · View sales records"} onClick={() => drill(dimension,row.value)}>{row.name}</button> : <span>{row.name}</span>}
          <small>{money(row.revenue)}</small></div>
        {drawable && <b>{shareLabel(row.revenue/total)}</b>}
      </li>)}</ul>
    </div>
  </ChartCard>;
}

export function RepresentativeChart({ rows, drill, demo }) {
  const top = rows.slice(0, 5);
  const {low,high} = axis(top.map(row=>row.revenue));
  const position = value => 100*(value-low)/(high-low);
  return <ChartCard title="Sales by representative" description={rows.length>5?"Top five representatives by net sales.":"Representatives ranked by net sales."}>
    {top.length ? <ol className="rep-bars">{top.map((row,i) => <li key={row.name}>
      <button onClick={() => drill("rep",row.name)} aria-label={row.name+", "+summary(row)+". View sales records."}
        data-chart-tip={row.name+"\n"+summary(row)}>
        <span className="rep-line"><span className="rep-person">{demo && ["Mira Shah","Asha Iyer","Dev Rao"].includes(row.name) && <i className="rep-photo" aria-hidden="true" style={{backgroundPositionX:(["Mira Shah","Asha Iyer","Dev Rao"].indexOf(row.name)*50)+"%"}}/>}{row.name}</span><strong>{money(row.revenue)}</strong></span>
        <span className="rep-track" aria-hidden="true"><i style={{left:Math.min(position(0),position(row.revenue))+"%",width:Math.abs(position(row.revenue)-position(0))+"%",background:colorAt(i)}}/></span>
        <small>{row.lines} invoice {row.lines===1?"line":"lines"} · {row.profit==null?"Cost unavailable":money(row.profit)+" gross profit"}</small>
      </button>
    </li>)}</ol> : <p className="sg-empty">No sales in this selection.</p>}
  </ChartCard>;
}

export default function SalesBreakdown({ report, products, drill, onRecords, demo, touring, setTouring }) {
  const [invoice, setInvoice] = useState(null);
  const [month, setMonth] = useState(null);
  const rankedProducts = useMemo(()=>{
    const names = new Map(products.map(p=>[p.sku,p.name]));
    return report.products.map(row=>({...row,label:names.get(row.name)||row.name}));
  },[products,report.products]);
  const data = report.charts;
  if (!data) return null;
  if (!report.summary.lines) return <section className="sg-panel"><h2>Sales breakdown</h2>
    <p>No sales match this selection. Review your filters or import transaction history.</p>
    <button className="sg-text" onClick={onRecords}>Open sales records →</button></section>;
  const monthCount=data.months.length;
  return <ChartTour enabled={touring} onToggle={setTouring}>
    <ProductSales rows={rankedProducts} drill={drill}/>
    <SalesMix report={report} products={rankedProducts} drill={drill}/>
    <RepresentativeChart rows={report.reps} drill={drill} demo={demo}/>
    <ChartCard title="Sales vs. gross profit" description="One mark per invoice line with a recorded cost, grouped by product name.">
      <TransactionScatter data={data} products={rankedProducts} id={invoice} setId={setInvoice}/>
    </ChartCard>
    <ChartCard className="heatmap-card" title="Monthly sales by category"
      description={`Net sales across ${monthCount} recorded ${monthCount===1?"month":"months"}, ${monthName(data.months[0])} – ${monthName(data.months.at(-1))}.`}>
      <MonthlyHeatmap data={data} active={month} setActive={setMonth}/>
    </ChartCard>
  </ChartTour>;
}
