import { useEffect, useState } from "react";
import { ArrowUpRight, ChartNoAxesColumn, RotateCcw } from "lucide-react";
import { StageBoard, PipelineViews } from "../../components/Pipeline";
import { day, money } from "../../components/charts/RevenueChart";

const stages = ["Open", "Won", "Lost"];
const presets = [["Qualified", 30], ["Proposal", 60], ["Won", 100]];
const sample = { id: "sample", title: "Custom scenario" };

function savedChance(deal) {
  if (deal.stage === "Won") return 100;
  if (deal.stage === "Lost") return 0;
  return deal.win_probability == null ? null : Math.round(Number(deal.win_probability) * 10000) / 100;
}

// A scenario is deliberately local. Only the real board has a write callback.
function DealSimulator({ deals, selected, select }) {
  const [chance, setChance] = useState(null);
  const [amount, setAmount] = useState("");
  useEffect(() => {
    setChance(null);
    setAmount("");
  }, [selected.id]);
  const custom = selected.id === sample.id;
  const valid = amount !== "" && Number.isFinite(Number(amount)) && Number(amount) >= 0;
  const value = custom ? (valid ? Number(amount) : null) : Number(selected.value);
  const saved = savedChance(selected);
  const percent = chance ?? saved ?? 50;
  const current = value == null ? null : value * (percent / 100);
  const others = deals.filter(deal => deal.stage === "Open" && deal.id !== selected.id);
  const baseline = others.every(deal => deal.win_probability != null)
    ? others.reduce((sum, deal) => sum + Number(deal.value) * Number(deal.win_probability), 0)
    : null;
  return <div className="sg-simulator">
    <div className="sim-inputs">
      <label>Deal simulator
        <select aria-label="Deal to simulate" value={selected.id} onChange={event => select(event.target.value)}>
          {deals.map(deal => <option key={deal.id} value={deal.id}>{deal.title} · {money(deal.value)}</option>)}
          <option value={sample.id}>{sample.title}</option>
        </select>
      </label>
      {custom && <label>Example amount (INR)
        <input type="number" min="0" step=".01" placeholder="Enter a deal value" value={amount}
          onChange={event => setAmount(event.target.value)}/>
      </label>}
      <div className="sim-presets" role="group" aria-label="Example probabilities">
        {presets.map(([name, value]) => <button key={name} type="button" aria-pressed={percent === value}
          onClick={() => setChance(value)}>{name}<span>{value}%</span></button>)}
      </div>
      <label className="sim-range">Win probability <b>{percent}%</b>
        <input type="range" min="0" max="100" step="0.01" value={percent} aria-label="Simulated win probability"
          aria-valuetext={percent + "%"} onChange={event => setChance(Number(event.target.value))}/>
      </label>
      <p>These example probabilities only affect this preview.</p>
    </div>
    <div className="sim-results">
      <div className="sim-result-head"><span>Weighted deal value</span>
        <button type="button" onClick={() => {setChance(null); setAmount("");}} disabled={chance == null && !amount}>
          <RotateCcw size={14} aria-hidden="true"/> Reset
        </button>
      </div>
      <output aria-live="polite">{current == null ? "—" : money(current)}</output>
      <span>{current == null ? "Enter a non-negative deal value" : money(value) + " × " + percent + "%"}</span>
      <div className="sim-track" aria-hidden="true"><i style={{ width: percent + "%" }}/></div>
      {!custom && <p>{selected.stage} · {saved == null ? "No saved probability. Starts at 50%." : "Current weight " + saved + "%"}</p>}
      {selected.stage === "Open" && <p>{baseline == null ? "Other open deals have missing probabilities."
        : <>Projected weighted total for these open deals <strong>{money(baseline + current)}</strong></>}</p>}
    </div>
  </div>;
}

export default function DealBoard({ deals, writing, write, openLead, children }) {
  const [view, setView] = useState("Pipeline");
  const [choice, setChoice] = useState(null);
  const selected = choice === sample.id ? sample : deals.find(deal => String(deal.id) === choice)
    || deals.find(deal => deal.stage === "Open") || deals[0] || sample;
  return <div className="sg-deal-board">
    <PipelineViews view={view} onChange={setView} simulator/>
    {view === "Simulator" ?
      <DealSimulator selected={selected} select={setChoice} deals={deals}/> :
      view === "Table" || !deals.length ? children :
      <StageBoard cards={deals} stages={stages} disabled={writing}
        onMove={(card, stage) => write("/workspace/deals/" + card.id + "?stage=" + stage)}>
        {deal => <>
          <button type="button" className="pipe-company" onClick={() => openLead(deal.lead_id)}>
            {deal.company}<ArrowUpRight size={14} aria-hidden="true"/>
          </button>
          <span className="pipe-contact">{deal.rep} · {deal.stage === "Open" ? "Due" : "Closed"} {day(deal.close)}</span>
          <div className="pipe-actions"><b>{money(deal.value)}</b>
            <button type="button" onClick={() => {setChoice(String(deal.id)); setView("Simulator");}}
              aria-label={"Simulate " + deal.title}>
              <ChartNoAxesColumn size={16} aria-hidden="true"/> Simulate
            </button>
          </div>
        </>}
      </StageBoard>}
  </div>;
}
