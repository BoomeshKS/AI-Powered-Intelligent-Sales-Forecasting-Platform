import { useId, useState } from "react";
import { TrendingUp } from "lucide-react";
import { axis, ChartFocus, labelWidth, monthName, shortMoney, usePlotWidth } from "./ChartFrame";

const currencyFormat = new Intl.NumberFormat("en-IN",{style:"currency",currency:"INR",minimumFractionDigits:0,maximumFractionDigits:2});
export const money = v => v == null ? "Unavailable" : currencyFormat.format(v);
export const compact = v => new Intl.NumberFormat("en-IN",{notation:"compact",maximumFractionDigits:1}).format(v);
export const pct = v => v == null ? "—" : (100*v).toFixed(1)+"%";
export const day = v => v ? new Date(v.slice(0,10)+"T12:00:00").toLocaleDateString("en-IN",{day:"numeric",month:"short",year:"numeric"}) : "—";

const metricNames = { revenue:"Net sales", profit:"Gross profit", units:"Units", wins:"Won deals" };
const formatDate = value => value.length===7 ? monthName(value) : day(value);

export default function RevenueChart({history,points=[],metric="revenue"}) {
  if (!history.length && !points.length)
    return <p className="sg-empty">Import historical sales to plot actual results.</p>;
  return <RevenueView key={metric+":"+history.at(-1)?.week} history={history} points={points} metric={metric}/>;
}

function RevenueView({history,points,metric}) {
  const [range, setRange] = useState(0);
  const [cursor, setCursor] = useState(null);
  const weekly = history[0]?.week.length===10;
  const ranges = (weekly?[4,13,26]:[3,6,12]).filter(n=>n<history.length);
  const count = ranges.includes(range)?range:0;
  const visible = count?history.slice(-count):history;
  const data = [...visible,...points];
  const last = visible.length-1;
  const cash=["revenue","profit"].includes(metric);
  const fmt=cash?money:n=>Number(n).toLocaleString("en-IN");
  const peak=visible.reduce((best,d,i)=>Number(d.value)>Number(visible[best].value)?i:best,0);
  const selected=Math.max(0,cursor!=null && cursor<data.length?cursor:last);
  const options = ranges.length>0 && <div className="sg-history-switch" role="group" aria-label="Actual history shown">
    <span>History</span>
    {[...ranges,0].map(n=><button key={n} type="button" aria-pressed={count===n}
      aria-label={n?"Last "+n+" recorded "+(weekly?"weeks":"months"):"All history"}
      onClick={()=>{setRange(n);setCursor(null);}}>{n?n+(weekly?"W":"M"):"All"}</button>)}
  </div>;
  const plot = <>
    {visible.length>0 && <button type="button" className="sg-high-point" onClick={()=>setCursor(peak)}>
      <TrendingUp size={16} aria-hidden="true"/> Actual peak <strong>{fmt(visible[peak].value)}</strong> · {formatDate(visible[peak].week)}
    </button>}
    <RevenuePlot {...{data,last,peak,metric,cash,fmt,selected,setCursor}}/>
  </>;
  return <div className="sg-revenue-view">
    <div className="sg-history-toolbar">{options}
      <ChartFocus title={metricNames[metric]+" outlook"} actions={options}
        description={(weekly?"Weekly":"Monthly")+" actuals"+(points.length?" · Dashed line shows the forecast.":"")}>
        {plot}
      </ChartFocus>
    </div>
    {plot}
  </div>;
}

function RevenuePlot({data,last,peak,metric,cash,fmt,selected,setCursor}) {
  const [ref,width,labelSize]=usePlotWidth();
  const [hover,setHover]=useState(null);
  const gradient=useId();
  const active=hover!=null && hover<data.length?hover:selected;
  const scale=axis(data.map(d=>d.value));
  const left=Math.max(60,labelWidth(scale,cash?shortMoney:compact,labelSize)+10);
  const right=width-12,bottom=Math.min(460,Math.max(188,width*.37));
  const x=i=>data.length===1?(left+right)/2:left+(right-left)*i/(data.length-1);
  const y=v=>bottom-(bottom-25)*(v-scale.low)/(scale.high-scale.low);
  const line=(rows,offset)=>rows.map((d,i)=>(i?"L":"M")+x(i+offset)+","+y(d.value)).join(" ");
  const actual=line(data.slice(0,last+1),0);
  const hasForecast=last<data.length-1;
  const first=Math.max(0,last);
  const forecast=line(data.slice(first),first);
  const label=i=>formatDate(data[i].week)+" · "+(i>last?"Forecast":"Actual");
  function nearest(event){
    const box=event.currentTarget.getBoundingClientRect();
    const fraction=((event.clientX-box.left)*width/box.width-left)/(right-left);
    return Math.round(Math.max(0,Math.min(1,fraction))*(data.length-1));
  }
  return <div className="sg-chart" ref={ref}>
    <div className="sg-chart-detail">{label(active)} <b>{fmt(data[active].value)}</b></div>
    <div className="sg-trend-wrap">
      <svg role="img" aria-label={metricNames[metric]+" over time. Use the period slider for individual values."}
        viewBox={"0 0 "+width+" "+(bottom+33)}
        onPointerMove={e=>{if(e.pointerType!=="touch")setHover(nearest(e));}}
        onClick={e=>setCursor(nearest(e))} onPointerLeave={()=>setHover(null)}>
        <defs>
          <linearGradient x1="0" y1="0" x2="0" y2="1" id={gradient}>
            <stop offset="0%" stopColor="var(--sales-series-1)" stopOpacity=".34"/>
            <stop offset="100%" stopColor="var(--sales-series-1)" stopOpacity=".015"/>
          </linearGradient>
          <linearGradient x1="0" y1="0" x2="0" y2="1" id={gradient+"-forecast"}>
            <stop offset="0%" stopColor="var(--sales-series-2)" stopOpacity=".28"/>
            <stop offset="100%" stopColor="var(--sales-series-2)" stopOpacity=".015"/>
          </linearGradient>
        </defs>
        {scale.ticks.map(t=><g key={t}><line x1={left} x2={right} y1={y(t)} y2={y(t)} className="sg-gridline"/><text x={left-7} y={y(t)+4} textAnchor="end">{cash?shortMoney(t):compact(t)}</text></g>)}
        {last>=0&&<>
          <path d={actual+" L"+x(last)+","+y(0)+" L"+left+","+y(0)+" Z"} fill={"url(#"+gradient+")"}/>
          <path className="sg-actual" d={actual}/>
          <circle cx={x(peak)} cy={y(data[peak].value)} r="11" className="sg-peak-halo"/>
          <circle cx={x(peak)} cy={y(data[peak].value)} r="4" className="sg-peak-dot"/>
        </>}
        {hasForecast&&<>
          {last>=0&&<line x1={x(last)} x2={x(last)} y1="12" y2={bottom} className="sg-boundary"/>}
          <path d={forecast+" L"+x(data.length-1)+","+y(0)+" L"+x(first)+","+y(0)+" Z"} fill={"url(#"+gradient+"-forecast)"}/>
          <path className="sg-future" d={forecast}/>
        </>}
        <line className="sg-cursor" x1={x(active)} x2={x(active)} y1="14" y2={bottom}/>
        <circle cx={x(active)} cy={y(data[active].value)} r="5" className="sg-dot" style={{fill:active>last?"var(--sales-series-2)":"var(--sales-series-1)"}}/>
        <text x={data.length>1?(width<labelSize*20?4:left):x(0)} y={bottom+24} textAnchor={data.length>1?"start":"middle"}>{data[0].week}</text>
        {data.length>1&&<text x={right} y={bottom+24} textAnchor="end">{data.at(-1).week}</text>}
      </svg>
      {hover!=null && <div aria-hidden="true" className="sg-trend-tip" style={{left:x(active),top:y(data[active].value),
        transform:"translate("+(x(active)>width/2?"calc(-100% - 8px)":"8px")+", "+(y(data[active].value)<95?"8px":"calc(-100% - 8px)")+")"}}>
        <strong>{fmt(data[active].value)}</strong>{label(active)}
      </div>}
    </div>
    <label className="sg-range">Inspect period<input type="range" min="0" max={data.length-1} value={selected}
      aria-valuetext={label(selected)+" · "+fmt(data[selected].value)} onChange={e=>setCursor(Number(e.target.value))}/></label>
  </div>;
}
