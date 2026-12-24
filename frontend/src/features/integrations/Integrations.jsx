import { useEffect, useState } from "react";
import { api } from "../../api";
import { Icon } from "../../components/ui";
import { parseCsv } from "../../services/csv";
import HubSpotConnect from "./HubSpotConnect";
import "./integrations.css";
import { dateLabel, Modal, Notice, useResource } from "../../components/WorkspaceUI";

const providers = {
  hubspot: { name: "HubSpot", mark: "H", detail: "Import contacts from HubSpot or a CSV export." },
  salesforce: { name: "Salesforce", mark: "sf", detail: "Import a contact export" },
  zoho: { name: "Zoho CRM", mark: "Z", detail: "Connector planned" },
};
const fields = ["external_id","company_name","contact_name","contact_title","email","phone","industry","website","notes","lead_status"];
const aliases = {
  external_id:["record id","contact id","id"], company_name:["company name","company","account name"],
  contact_name:["contact name","full name","name"], contact_title:["job title","title"],
};

function normalizeExport(text, stages) {
  const rows = parseCsv(text.replace(/^\uFEFF/,""));
  if (!rows.length) throw new Error("The CSV contains no contacts.");
  const ids = new Set();
  return rows.map((row,i)=>{
    const result = {};
    for (const field of fields) {
      const header = [field,...(aliases[field] || [])].find(k=>row[k]);
      if (header) result[field]=row[header];
    }
    if (!result.contact_name) {
      const name = [row["first name"],row["last name"]].filter(Boolean).join(" ");
      if (name) result.contact_name=name;
    }
    if (!result.external_id || !result.company_name) throw new Error(`Row ${i+2} needs an external ID and company name.`);
    if (ids.has(result.external_id)) throw new Error(`Row ${i+2} repeats a contact ID.`);
    ids.add(result.external_id);
    if (result.lead_status && !stages.includes(result.lead_status)) throw new Error(`Row ${i+2} has an unknown sales stage.`);
    return result;
  });
}

function SyncDialog({ platform, contact, personal, configured, stages, onClose, onCommit, onConnectionChange, onConnect }) {
  const [selected,setSelected]=useState(new Set());
  const [personalSource,setPersonalSource]=useState(false);
  function preview(rows) {
    setRecords(rows);
    setSelected(new Set(rows.map(r=>r.external_id)));
  }
  function toggle(id) {
    setSelected(current=>{
      const copy=new Set(current);
      if(copy.has(id)) copy.delete(id); else copy.add(id);
      return copy;
    });
  }
  const [records, setRecords] = useState(null);
  const [next,setNext] = useState(null);
  const [skipped,setSkipped] = useState(0);
  const [busy,setBusy] = useState("");
  const [error,setError] = useState("");
  const [receipt,setReceipt] = useState(null);
  const [source,setSource] = useState("");
  const hubspot = platform==="hubspot";

  async function fetchPage(cursor, own=personalSource) {
    setError(""); setBusy("Reading HubSpot contacts…");
    try {
      const params = contact ? {external_id:contact.external_id} : cursor ? {after:cursor} : {};
      const data=await api.hubspotContacts(params,own);
      setPersonalSource(own);
      preview(data.records);setSkipped(data.skipped);setNext(data.next);setReceipt(null);
      setSource(own?"Personal HubSpot connection":"Workspace HubSpot connection");
    } catch(e) { setError(e.message); onConnectionChange(); } finally {setBusy("");}
  }

  async function readExport(file) {
    if (!file) return;
    setError("");setRecords(null);setReceipt(null);setNext(null);setSkipped(0);
    setBusy("Reading export…");
    try {
      if (file.size>4*1024*1024) throw new Error("Choose a CSV smaller than 4 MiB.");
      const imported=normalizeExport(await file.text(),stages);
      if (contact && (imported.length!==1 || imported[0].external_id!==contact.external_id))
        throw new Error("To sync this lead, choose a single row with its matching CRM ID.");
      preview(imported);setSource(file.name);
    } catch(e) {setError(e.message);} finally {setBusy("");}
  }

  async function commit() {
    setBusy("Syncing contacts…");setError("");
    try {
      const result=await api.syncContacts(platform,records.filter(r=>selected.has(r.external_id)));
      setReceipt(result);setRecords(null);onCommit();
    } catch(e) {setError(e.message);} finally {setBusy("");}
  }

  return <Modal title={`${providers[platform]?.name || platform} contact sync`} busy={Boolean(busy)} onClose={onClose}>
    {receipt ? <div className="m3-receipt" role="status"><Icon name="check"/><h3>Sync complete</h3>
      <p>{receipt.records_created} created · {receipt.records_updated} updated</p></div> : <>
      {hubspot && !records && <div className="m3-connect">
        <h3>{personal || configured ? "Preview HubSpot contacts" : "HubSpot connection"}</h3>
        <p className="m3-help">Import contacts into SalesGenie. Use the same HubSpot account each time so contact IDs match. HubSpot stays unchanged.</p>
        {personal && <button className="m3-btn primary" disabled={Boolean(busy)} onClick={()=>fetchPage(null,true)}>Preview contacts</button>}
        {configured && <button className="m3-btn" disabled={Boolean(busy)} onClick={()=>fetchPage(null,false)}>Preview workspace contacts</button>}
        {!personal && !configured && <button className="m3-btn" disabled={Boolean(busy)} onClick={onConnect}>Connect HubSpot</button>}
      </div>}
      {!records && <label className="m3-file"><Icon name="upload"/>Choose a CRM export
        <small>CSV · required columns: external_id and company_name</small>
        <input type="file" disabled={Boolean(busy)} accept=".csv,text/csv" onChange={e=>readExport(e.target.files[0])}/></label>}
      {records && <div className="sg-review">
        <h3>{records.length ? "Choose contacts" : "No contacts on this page"}</h3>
        <p className="m3-help">{source}{skipped>0 && ` · ${skipped} skipped without a usable name, company or email`}</p>
        {records.length>0 && <>
          <label className="sg-select">
            <input type="checkbox" checked={selected.size===records.length} disabled={Boolean(busy)}
              ref={el=>{if(el)el.indeterminate=selected.size>0 && selected.size<records.length;}}
              onChange={e=>setSelected(new Set(e.target.checked ? records.map(r=>r.external_id) : []))}/>
            Select all on this page
          </label>
          <span role="status" className="m3-help">{selected.size} of {records.length} selected</span>
          <ul className="sg-review-list">{records.map(r=><li key={r.external_id}>
            <label className="sg-select">
              <input type="checkbox" checked={selected.has(r.external_id)} disabled={Boolean(busy)}
                onChange={()=>toggle(r.external_id)}/>
              <span><b>{r.contact_name || r.company_name}</b>
                <small>{[r.company_name_inferred?"No company listed":r.contact_name && r.company_name, r.email!==r.company_name && r.email, "ID "+r.external_id].filter(Boolean).join(" · ")}</small>
              </span>
            </label>
          </li>)}</ul>
          <p className="m3-help">Matching CRM IDs or email addresses update existing leads. New contacts create leads.</p>
        </>}
      </div>}
    </>}
    {error && <Notice>{error}</Notice>}
    {busy && <p className="m3-busy" role="status">{busy}</p>}
    <div className="m3-form-end"><button className="m3-btn" disabled={Boolean(busy)} onClick={onClose}>{receipt?"Done":"Cancel"}</button>
      {records?.length>0 && <button className="m3-btn primary" disabled={Boolean(busy)||!selected.size} onClick={commit}><Icon name="sync" size={16}/>Sync {selected.size} {selected.size===1?"contact":"contacts"}</button>}
      {next && <button className="m3-btn" disabled={Boolean(busy)} onClick={()=>fetchPage(next)}>{receipt || records?.length===0?"Preview next page":"Skip to next page"}</button>}
    </div>
  </Modal>;
}

export default function Integrations({ user, onRefresh, stages, requested, clearRequest }) {
  const logs=useResource(api.crmLogs), capabilities=useResource(api.capabilities);
  const [dialog,setDialog]=useState(requested || null);
  const [connecting,setConnecting]=useState(false);
  const [message,setMessage]=useState("");
  const [problem,setProblem]=useState("");
  const [working,setWorking]=useState(false);
  const personal=Boolean(capabilities.data?.hubspot_personal_connected);
  const configured=Boolean(capabilities.data?.hubspot_configured);
  useEffect(()=>{
    if(!personal) return;
    const reload = capabilities.reload;
    const timer=setInterval(reload,60000);
    window.addEventListener("focus",reload);
    return ()=>{ clearInterval(timer); window.removeEventListener("focus",reload); };
  },[personal]);
  async function checkConnection(disconnect=false){
    setWorking(true);setMessage("");setProblem("");
    try{
      if(disconnect){
        await api.disconnectHubspot();
        setMessage("Personal connection closed. Imported leads are still available.");
        capabilities.reload();
      } else {
        const result=await api.hubspotStatus();
        setMessage(result.message);
      }
    } catch (error) {setProblem(error.message);}
    finally {setWorking(false);}
  }
  function connect() { setConnecting(true); setMessage("");setProblem(""); }
  const [filter,setFilter]=useState("");
  const rows=(logs.data || []).filter(l=>!filter || l.crm_platform===filter);
  useEffect(()=>{if (requested) clearRequest();},[requested,clearRequest]);
  const latest=logs.data?.[0];
  return <section className="m3 m3-page"><div className="m3-heading"><div><h1>CRM integrations</h1>
    <p>Bring account contacts into your lead workspace.</p></div></div>
    <div className="m3-cover m3-crm-cover"><div className="m3-routing-art" aria-hidden="true">
      <i/><i/><i/><span><Icon name="plug" size={36}/></span></div>
      <div className="m3-cover-copy"><span className="m3-cap"><Icon name="sync" size={16}/>Contact synchronization</span><h2>Connection center</h2>
      <p>{latest ? `Last sync · ${providers[latest.crm_platform]?.name || latest.crm_platform} · ${dateLabel(latest.created_at)}` : "Review contact changes before they reach your pipeline."}</p></div></div>
    {capabilities.error && <Notice retry={capabilities.reload}>Connection settings are unavailable. {capabilities.error}</Notice>}
    {problem && <Notice>{problem}</Notice>}
    {message && <p className="sg-hub-result" role="status">{message}</p>}
    <div className="m3-providers">{Object.entries(providers).map(([key,p])=><article className="m3-panel m3-provider" key={key}>
      <div className="m3-split"><span aria-hidden="true" className={`m3-provider-mark ${key}`}>{p.mark}</span>
        <span className={"m3-tag"+(key==="hubspot" && personal?" sg-hub-live":"")}>
          {key==="zoho"?"Planned":key==="salesforce"?"File import":personal?"Connected":configured?"Configured":capabilities.loading?"Checking…":"Not connected"}
        </span></div>
      <h2>{p.name}</h2><p>{key==="hubspot" && personal?"Personal connection · Valid for 30 minutes after verification.":p.detail}</p>
      {key!=="zoho" && <div className="sg-hub-actions">
        {key==="hubspot" && !personal && <button className="m3-btn primary" onClick={connect} disabled={working || capabilities.loading}>
          <Icon name="plug" size={16}/>Connect HubSpot</button>}
        <button className={"m3-btn"+(key==="hubspot" && personal?" primary":"")} onClick={()=>setDialog({platform:key})}><Icon name="sync" size={16}/>Sync contacts</button>
        {key==="hubspot" && personal && <button className="m3-btn" disabled={working} onClick={()=>checkConnection(true)}>Disconnect</button>}
        {key==="hubspot" && configured && <button className="m3-btn" disabled={working} onClick={()=>checkConnection()}>Test workspace access</button>}
      </div>}
    </article>)}</div>
    <section className="m3-panel"><div className="m3-split"><h2>Sync history</h2><select aria-label="Filter sync history" value={filter} onChange={e=>setFilter(e.target.value)}>
      <option value="">All sources</option><option value="hubspot">HubSpot</option><option value="salesforce">Salesforce</option><option value="generic">Generic</option></select></div>
      {logs.error && <Notice retry={logs.reload}>Sync history is unavailable. {logs.error}</Notice>}
      {rows.length ? <ul className="m3-log">{rows.map(l=><li key={l.sync_id}><span className="m3-tile"><Icon name="sync" size={16}/></span><div><b>{providers[l.crm_platform]?.name || l.crm_platform}</b><small>{dateLabel(l.created_at)}</small></div>
        <span>{l.records_created} created · {l.records_updated} updated</span><span className="m3-tag">{l.status}</span></li>)}</ul> :
        !logs.error && <p className="m3-help">{logs.loading?"Loading sync history…":"No syncs to show for this view."}</p>}
    </section>
    {connecting && <HubSpotConnect demo={user.demo} onClose={()=>setConnecting(false)} onConnected={()=>{
      setConnecting(false);capabilities.reload();setDialog(dialog || {platform:"hubspot"});
    }}/>}
    {dialog && !connecting && <SyncDialog platform={dialog.platform} contact={dialog.contact} configured={configured} personal={personal}
      stages={stages} onConnect={connect} onConnectionChange={capabilities.reload}
      onClose={()=>setDialog(null)} onCommit={()=>{logs.reload();onRefresh();}}/>}
  </section>;
}

