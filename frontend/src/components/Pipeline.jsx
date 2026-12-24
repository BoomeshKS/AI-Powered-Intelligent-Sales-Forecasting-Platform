import { useEffect, useRef, useState } from "react";
import { ArrowUpRight, ChartNoAxesColumn, ChevronLeft, ChevronRight, Columns3, GripVertical, List } from "lucide-react";
import { money } from "./charts/RevenueChart";
import { ScoreBadge } from "./ui";
import { api } from "../api";
import { request } from "../session";
import "./pipeline.css";

const modes = { Pipeline: Columns3, Table: List, Simulator: ChartNoAxesColumn };

export function PipelineViews({ view, onChange, simulator = false }) {
  return <div className="sg-pipe-views" role="group" aria-label={simulator ? "Deal view" : "Lead view"}>
    {Object.entries(modes).map(([name, Symbol]) => (simulator || name !== "Simulator") &&
      <button type="button" key={name} aria-pressed={view === name} onClick={() => onChange(name)}>
        <Symbol aria-hidden="true" size={16}/>{name}
      </button>)}
  </div>;
}

// The board only displays server records. A failed move never changes local totals.
export function StageBoard({ cards, stages, onMove, disabled, children }) {
  const rail = useRef(null);
  const [edges, setEdges] = useState({ left: false, right: false });
  const [drag, setDrag] = useState(null);
  const [pending, setPending] = useState(null);
  const [error, setError] = useState("");
  const lastMove = useRef(null);
  const locked = disabled || pending !== null;
  const firstFilled = stages.findIndex(stage => cards.some(card => card.stage === stage));

  useEffect(() => {
    const node = rail.current;
    function checkEdges() {
      const left = node.scrollLeft > 1;
      const right = node.scrollWidth - node.clientWidth > node.scrollLeft + 1;
      setEdges(old => old.left === left && old.right === right ? old : { left, right });
    }
    const resize = new ResizeObserver(checkEdges);
    resize.observe(node);
    node.addEventListener("scroll", checkEdges, { passive: true });
    return () => {
      node.removeEventListener("scroll", checkEdges);
      resize.disconnect();
    };
  }, [stages.length]);

  // A filtered result can live in a column outside the current phone viewport.
  useEffect(() => {
    if (lastMove.current || firstFilled < 0) return;
    const node = rail.current;
    const lane = node.children[firstFilled];
    node.scrollLeft = lane.offsetLeft - node.children[0].offsetLeft;
  }, [firstFilled, cards.length]);

  useEffect(() => {
    if (locked || !lastMove.current) return;
    const { id, keyboard } = lastMove.current;
    lastMove.current = null;
    const target = rail.current.querySelector('[data-pipe-id="' + id + '"]');
    if (!target) return;
    target.scrollIntoView({ block: "nearest", inline: "nearest" });
    if (keyboard) target.querySelector("select")?.focus({ preventScroll: true });
  }, [locked]);

  async function move(card, stage, keyboard) {
    setDrag(null);
    if (locked || !card || card.stage === stage) return;
    lastMove.current = { id: card.id, keyboard };
    setPending(card.id);
    setError("");
    try {
      await onMove(card, stage);
    } catch (exception) {
      setError(exception.message || "Unable to save this stage. Please try again.");
    } finally {
      setPending(null);
    }
  }

  function step(direction) {
    const node = rail.current;
    node.scrollBy({ left: direction * (node.children[1].offsetLeft - node.children[0].offsetLeft) });
  }

  return <div className="sg-pipeline">
    <div className="pipe-help">
      <span role="status">{pending !== null ? "Saving stage…" : "Drag a card or change its stage to save."}</span>
      {(edges.left || edges.right) && <div>
        <button type="button" aria-label="Previous stage columns" disabled={!edges.left} onClick={() => step(-1)}><ChevronLeft size={18} aria-hidden="true"/></button>
        <button type="button" aria-label="Next stage columns" disabled={!edges.right} onClick={() => step(1)}><ChevronRight size={18} aria-hidden="true"/></button>
      </div>}
    </div>
    {error && <p className="pipe-error" role="alert">{error}</p>}
    <div className="pipe-rail" ref={rail} aria-busy={locked} data-count={stages.length}>
      {stages.map(stage => {
        const lane = cards.filter(card => card.stage === stage);
        const total = lane.reduce((sum, card) => sum + Number(card.value || 0), 0);
        return <section key={stage} className="pipe-lane" aria-label={stage}
          data-stage={stage} data-over={drag?.over === stage}
          onDragOver={event => {
            if (!drag || locked) return;
            event.preventDefault();
            event.dataTransfer.dropEffect = "move";
            if (drag.over !== stage) setDrag({ ...drag, over: stage });
          }}
          onDrop={event => {
            if (!drag) return;
            event.preventDefault();
            move(cards.find(card => card.id === drag.id), stage, false);
          }}>
          <header><h3>{stage} <span>{lane.length}</span></h3>{lane[0]?.value != null && <b>{money(total)}</b>}</header>
          {lane.length === 0 && <div className="pipe-empty">{drag ? "Drop here" : "No cards"}</div>}
          {lane.map(card => <article key={card.id} draggable={!locked} data-pipe-id={card.id}
            data-moving={drag?.id === card.id || pending === card.id}
            onDragStart={event => {
              event.dataTransfer.setData("text/plain", String(card.id));
              event.dataTransfer.effectAllowed = "move";
              setDrag({ id: card.id });
            }}
            onDragEnd={() => setDrag(null)}>
            <div className="pipe-card-heading"><GripVertical size={16} aria-hidden="true"/><strong>{card.title}</strong></div>
            {children(card)}
            <select value={card.stage} aria-label={"Stage for " + card.title}
              disabled={locked} onChange={event => move(card, event.target.value, true)}>
              {stages.map(name => <option key={name}>{name}</option>)}
            </select>
          </article>)}
        </section>;
      })}
    </div>
  </div>;
}

export function LeadBoard({ leads, stages, onOpenLead, onLeadSaved, loading }) {
  async function saveStage(card, stage) {
    // The lead endpoint replaces the record, so use the latest contact details.
    const latest = await request("/leads/" + card.id);
    if (latest.lead_status !== card.stage) {
      await onLeadSaved();
      throw new Error("This lead changed elsewhere. Review the latest stage before moving it.");
    }
    await api.updateLead(card.id, { ...latest, lead_status: stage });
    await onLeadSaved();
  }

  const cards = leads.map(lead => ({
    id: lead.lead_id, title: lead.company_name, stage: lead.lead_status, lead
  }));
  return <StageBoard cards={cards} stages={stages} disabled={loading} onMove={saveStage}>
    {({ lead }) => <>
      <span className="pipe-contact">{lead.contact_name || lead.email || lead.industry || "No contact"}</span>
      <div className="pipe-actions">
        <ScoreBadge score={lead.latest_score} priority={lead.latest_priority}/>
        <button type="button" onClick={() => onOpenLead(lead)} aria-label={"Open " + lead.company_name}>
          Open <ArrowUpRight size={15} aria-hidden="true"/>
        </button>
      </div>
    </>}
  </StageBoard>;
}
