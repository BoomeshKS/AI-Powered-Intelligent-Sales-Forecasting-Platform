import { money } from "./RevenueChart";
import { monthName, shortMoney } from "./ChartFrame";

const bands = ["Up to 25%", "25–50%", "50–75%", "Above 75%"];

export default function MonthlyHeatmap({ data, active, setActive }) {
  const values = data.categories.flatMap(row => row.months);
  const maximum = Math.max(0, ...values);
  const selection = active && data.categories.find(row => row.name === active.name && row.category === active.category);
  const selectedMonth = active ? data.months.indexOf(active.month) : -1;
  const selectedValue = selection && selectedMonth >= 0 ? selection.months[selectedMonth] : null;
  return <>
    <div className="heat-scroll" role="region" aria-label="Monthly sales by category, scroll horizontally for all months" tabIndex={0}>
      <table className="sales-heatmap"><thead><tr><th scope="col">Category</th>
        {data.months.map(month => <th key={month} scope="col">{monthName(month)}</th>)}</tr></thead>
        <tbody>{data.categories.map(row => <tr key={(row.category===null?"group:":"category:")+row.name}>
          <th scope="row">{row.name}</th>
          {row.months.map((value,i) => {
            const month = data.months[i];
            const level = value < 0 ? "negative" : maximum>0 ? Math.ceil(4*value/maximum) : 0;
            const relative = value > 0 ? " · "+(100*value/maximum).toFixed(1)+"% of peak" : "";
            return <td key={month}>{value==null ? <span className="heat-missing" aria-label="No invoice lines">—</span> :
              <button className={"heat-cell heat-"+level} aria-pressed={selection===row && selectedMonth===i}
                onClick={() => setActive({name:row.name, category:row.category, month})}
                aria-label={row.name+", "+monthName(month)+", "+money(value)+relative}
                data-chart-tip={row.name+" · "+monthName(month)+"\n"+money(value)+" net sales"+relative}>{shortMoney(value)}</button>}</td>;
          })}
        </tr>)}</tbody>
      </table>
    </div>
    <div className="heat-footer">
      <div className="heat-scale">
        {maximum>0 && <>
          <strong>Share of peak ({money(maximum)})</strong>
          {bands.map((label,i)=><span key={label}><i aria-hidden="true" className={"heat-"+(i+1)}/>{label}</span>)}
        </>}
        {values.some(value=>value<0)&&<span><i aria-hidden="true" className="heat-negative"/>Negative</span>}
        {values.some(value=>value!=null&&Number(value)===0)&&<span><i aria-hidden="true" className="heat-0"/>Zero</span>}
        {values.includes(null)&&<span>— No sales records</span>}
      </div>
      <span aria-live="polite">{selectedValue!=null ? `${selection.name} · ${monthName(active.month)} · ${money(selectedValue)}` : "Select a cell for its exact value."}</span>
    </div>
  </>;
}
