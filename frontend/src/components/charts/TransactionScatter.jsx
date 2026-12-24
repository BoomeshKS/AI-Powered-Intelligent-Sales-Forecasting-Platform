import { money, day } from "./RevenueChart";
import { axis, labelWidth, shortMoney, usePlotWidth } from "./ChartFrame";

// Each product keeps the same colour as its ranked bar. Pair the colour
// with a distinct shape so the plot still works in monochrome.
const marks = [
  "M-4.5 0a4.5 4.5 0 1 0 9 0a4.5 4.5 0 1 0-9 0",
  "M0 -6 6 0 0 6 -6 0Z",
  "M-4 -4H4V4H-4Z",
  "M0 -6 5.5 4 -5.5 4Z",
  "M-5 -2H-2V-5H2V-2H5V2H2V5H-2V2H-5Z",
  "M-5.5 -4 5.5 -4 0 6Z",
];
const color = i => "var(--sales-series-"+(i+1)+")";

function productKey(products,points) {
  const names = new Map();
  const top = products.slice(0,products.length>6?5:6);
  top.forEach(({label},i)=>{
    if (!names.has(label)) names.set(label,i);
  });
  const index = point => names.get(point.product) ?? 5;
  const used = new Set(points.map(index));
  const entries = [...used].sort((a,b)=>a-b).map(i=>({
    i, label:top[i]?.label ?? "Other products",
  }));
  return {index,entries};
}

export default function TransactionScatter({ data, products, id, setId }) {
  const [ref, width, labelSize] = usePlotWidth();
  const points = data.points;
  const selected = points.find(p => p.id === id) || points.at(-1);
  const {index,entries} = productKey(products,points);
  const xAxis = axis(points.map(p => p.revenue), width < 19*labelSize ? 2 : width < 29*labelSize ? 3 : 4);
  const yAxis = axis(points.map(p => p.profit), 3);
  const left = Math.max(55,labelWidth(yAxis,shortMoney,labelSize)+8);
  const right = width-Math.max(32,labelWidth(xAxis,shortMoney,labelSize)/2+2);
  const top = 22, bottom = Math.min(460,Math.max(170,width*.35));
  const x = value => left+(value-xAxis.low)/(xAxis.high-xAxis.low)*(right-left);
  const y = value => bottom-(value-yAxis.low)/(yAxis.high-yAxis.low)*(bottom-top);
  return <div ref={ref} className="scatter-body">
    {selected ? <>
      <ul className="sg-scatter-key" aria-label="Plotted products">
        {entries.map(({i,label})=><li key={i}>
          <svg aria-hidden="true" viewBox="-6 -6 12 12"><path d={marks[i]} fill={color(i)}/></svg>
          {label}
        </li>)}
      </ul>
      <div className="scatter-y">Gross profit (₹)</div>
      <svg viewBox={`0 0 ${width} ${bottom+30}`} role="img" aria-label="Gross profit against net sales. Use the invoice selector to inspect every plotted point.">
        {yAxis.ticks.map(tick => <g key={tick}>
          <line x1={left} x2={right} y1={y(tick)} y2={y(tick)} className="plot-grid"/>
          <text x={left-8} y={y(tick)+4} textAnchor="end">{shortMoney(tick)}</text>
        </g>)}
        {xAxis.ticks.map(tick => <g key={tick}>
          <line x1={x(tick)} x2={x(tick)} y1={top} y2={bottom} className="plot-grid"/>
          <text x={x(tick)} y={bottom+21} textAnchor="middle">{shortMoney(tick)}</text>
        </g>)}
        <line className="plot-zero" x1={left} x2={right} y1={y(0)} y2={y(0)}/>
        <line className="plot-zero" x1={x(0)} x2={x(0)} y1={top} y2={bottom}/>
        {points.map(point => <path key={point.id} className="scatter-point" d={marks[index(point)]}
          transform={`translate(${x(point.revenue)} ${y(point.profit)})`} style={{fill:color(index(point))}}
          data-chart-tip={point.reference+" · "+point.product+"\n"+money(point.revenue)+" net sales\n"+money(point.profit)+" gross profit · "+day(point.date)}
          onClick={() => setId(point.id)}/>)}
        <circle className="scatter-selected" cx={x(selected.revenue)} cy={y(selected.profit)} r="7"/>
      </svg>
      <div className="scatter-x">Net sales (₹)</div>
      <label className="point-picker">Inspect invoice line
        <select value={selected.id} onChange={e => setId(Number(e.target.value))}>
          {points.map(p => <option key={p.id} value={p.id}>{p.reference} · {p.product}</option>)}
        </select>
      </label>
      <div className="point-readout" aria-live="polite"><b>{money(selected.revenue)}</b> sales · <b>{money(selected.profit)}</b> profit · {day(selected.date)}</div>
    </> : <p className="sg-empty">Add transaction costs to compare sales and gross profit.</p>}
    {(data.costed_lines > points.length || data.missing_cost_lines > 0) && <p className="figure-note">
      {data.costed_lines > points.length && `${points.length} of ${data.costed_lines} costed lines sampled across the sales range. `}
      {data.missing_cost_lines > 0 && `${data.missing_cost_lines} ${data.missing_cost_lines===1?"line lacks":"lines lack"} a recorded cost.`}
    </p>}
  </div>;
}
