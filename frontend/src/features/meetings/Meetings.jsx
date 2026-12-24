import { useState } from "react";
import { api } from "../../api";
import { Icon, Processing } from "../../components/ui";
import MeetingIntake from "./MeetingIntake";
import { dateLabel, Notice, SoundContours, useResource } from "../../components/WorkspaceUI";

const example = {
  title: "Platform discovery", meeting_type: "Discovery",
  company: "TechCorp Solutions", source: "Sample brief",
  summary: "Sarah’s team needs daily reporting across three regions. They want to see how the platform connects to their existing warehouse before committing to a pilot.",
  key_points: ["Regional reports are compiled by hand every Friday.", "A warehouse integration is a prerequisite for the pilot."],
  action_items: [{ task: "Share the warehouse integration guide", owner: "Alex" },
    { task: "Invite the data team to a technical walkthrough", owner: "Sarah" }],
  outcome: "Technical walkthrough requested",
  transcript: "Sarah: We compile our regional reports by hand every Friday. We need daily numbers across all three regions.\n\nAlex: What would you need to see before a pilot?\n\nSarah: How the platform connects to our warehouse. I’ll invite the data team to a technical walkthrough.\n\nAlex: I’ll share the warehouse integration guide ahead of the call.",
};
const textItem = item => typeof item === "string" ? item : item?.task || item?.text || "";
const normalize = list => Array.isArray(list) ? list.filter(item=>typeof textItem(item)==="string" && textItem(item)) : [];

function Brief({ item, lead, sample, onDraft, onOpenLead }) {
  const [tab, setTab] = useState("Brief");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const tasks = normalize(item.action_items);
  async function draft() {
    setBusy(true); setError("");
    try { await api.meetingDraft(item.conversation_id); onDraft(lead); }
    catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }
  return <article className="m3-panel m3-brief">
    <div className="m3-split"><span className="m3-label"><Icon name="file" size={15}/>{sample ? "Example meeting" : "Meeting brief"}</span>
      <span className="m3-tag">{item.meeting_type || "Meeting"}</span></div>
    <h2>{item.title || "Untitled meeting"}</h2>
    {lead ? <button className="m3-text" onClick={()=>onOpenLead(lead)}>{lead.company_name}</button> : <span className="m3-meta">{sample ? item.company : "Archived lead"}</span>}
    <div className="m3-tabs">{["Brief","Transcript","Action items"].map(name=>
      <button key={name} aria-pressed={name===tab} onClick={()=>setTab(name)}>{name}{name==="Action items" && <small>{tasks.length}</small>}</button>)}</div>
    <div key={tab} className="m3-enter">
      {tab==="Brief" && <>
        <div className="m3-label violet"><Icon name="spark" size={16}/>{sample ? "Sample summary" : item.source==="extractive-fallback" ? "Extractive summary" : "Meeting summary"}</div>
        <p className="m3-summary">{item.summary || "No summary recorded."}</p>
        {normalize(item.key_points).length>0 && <><h3>Key discussion points</h3><ul className="m3-points">{normalize(item.key_points).map((p,i)=><li key={i}>{textItem(p)}</li>)}</ul></>}
        {item.outcome && <p className="m3-outcome"><Icon name="check" size={17}/>{item.outcome}</p>}
      </>}
      {tab==="Transcript" && <p className="m3-transcript">{item.transcript || "No transcript saved."}</p>}
      {tab==="Action items" && <>{tasks.length ? <ol className="m3-tasks">{tasks.map((t,i)=><li key={i}>
        <Icon name="list" size={17}/><div><strong>{textItem(t)}</strong><small>{t?.owner || "Unassigned"} · {t?.due_date || "No due date"}</small></div></li>)}</ol> :
        <p className="m3-help">No action items were extracted from this meeting.</p>}</>}
    </div>
    {!sample && lead && <button className="m3-btn" disabled={busy} onClick={draft}><Icon name="mail" size={16}/>{busy?<Processing>Preparing draft…</Processing>:"Draft follow-up"}</button>}
    {error && <Notice>{error}</Notice>}
  </article>;
}

export default function Meetings({ leads, initialLead, onOpenLead, onDraft, onCRM }) {
  const library = useResource(api.conversations);
  const [intake, setIntake] = useState(false);
  const [selectedId, setSelectedId] = useState(null);
  const [justSaved, setJustSaved] = useState(null);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState(initialLead ? String(initialLead) : "");
  const items = library.data || [];
  const rows = justSaved && !items.some(i=>i.conversation_id===justSaved.conversation_id) ? [justSaved,...items] : items;
  const names = new Map(leads.map(l=>[l.lead_id,l]));
  const visible = rows.filter(i=>(!filter || String(i.lead_id)===filter) &&
    [i.title,i.meeting_type,names.get(i.lead_id)?.company_name].join(" ").toLowerCase().includes(query.trim().toLowerCase()));
  const selected = visible.find(i=>i.conversation_id===selectedId) || visible[0];
  const showExample = !rows.length && !query && !filter;
  return <section className="m3 m3-page">
    <div className="m3-heading"><div><h1>Meetings</h1><p>Conversations, decisions, and follow-ups.</p></div>
      <button className="m3-btn primary" onClick={()=>setIntake(true)}><Icon name="plus" size={17}/>New meeting</button></div>
    <div className="m3-cover"><SoundContours/><div className="m3-cover-copy">
      <span className="m3-cap"><Icon name="wave" size={17}/>Conversation intelligence</span>
      <h2>Meeting studio</h2><p>Turn a recording or transcript into a brief for your next conversation.</p>
      <button className="m3-cover-btn" onClick={()=>setIntake(true)}><Icon name="upload" size={16}/>Import a conversation</button>
    </div></div>
    {library.error && <Notice retry={library.reload}>Meeting history is unavailable. {library.error}</Notice>}
    <div className="m3-columns"><aside className="m3-library">
      <div className="m3-panel">
        <div className="m3-split"><h2>Meeting library</h2><span className="m3-count">{rows.length}</span></div>
        <label className="m3-search"><Icon name="search" size={16}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search meetings" aria-label="Search meetings"/></label>
        <select aria-label="Filter meetings by lead" value={filter} onChange={e=>setFilter(e.target.value)}><option value="">All leads</option>
          {leads.map(l=><option key={l.lead_id} value={l.lead_id}>{l.company_name}</option>)}</select>
        <div className="m3-records">{visible.map(i=><button key={i.conversation_id} className="m3-record" aria-pressed={selected===i} onClick={()=>setSelectedId(i.conversation_id)}>
          <Icon name="wave"/><span><strong>{i.title || "Untitled meeting"}</strong><small>{names.get(i.lead_id)?.company_name || "Archived lead"} · {dateLabel(i.created_at)}</small></span></button>)}</div>
        {!visible.length && <p className="m3-help">{library.loading?"Loading meetings…":query||filter?"No matching meetings.":library.error?"Reconnect to load saved meetings.":"Your saved briefs will appear here."}</p>}
      </div>
      <button className="m3-shortcut" onClick={onCRM}><span className="m3-tile"><Icon name="plug"/></span><span><strong>CRM integrations</strong><small>Contacts and sync history</small></span><Icon name="chevron" size={16}/></button>
    </aside>
    {selected || showExample ? <Brief key={selected?.conversation_id || "sample"} item={selected || example}
      sample={!selected} lead={names.get(selected?.lead_id)} onOpenLead={onOpenLead} onDraft={onDraft}/> :
      <div className="m3-panel"><h2>No meeting selected</h2><p className="m3-help">Choose another lead or search term to view a brief.</p></div>}
    </div>
    {intake && <MeetingIntake leads={leads} initialLead={filter} onClose={()=>setIntake(false)} onSaved={item=>{
      setJustSaved(item);setSelectedId(item.conversation_id);setQuery("");setFilter("");setIntake(false);library.reload();
    }}/>}
  </section>;
}

