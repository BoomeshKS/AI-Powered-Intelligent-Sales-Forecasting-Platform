import { useEffect, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { Command } from "cmdk";
import { request } from "../session";
import { Icon } from "./ui";

export default function WorkspaceSearch({initialQuery="", onClose, pages, leads, onPage, onLead, onLeads, onRecord}) {
  const [catalog,setCatalog] = useState(null);
  const [problem,setProblem] = useState("");
  const [query,setQuery] = useState(initialQuery);
  useEffect(()=>{
    const controller = new AbortController();
    request("/workspace/catalog", {signal:controller.signal}).then(setCatalog).catch(e=>{
      if(!controller.signal.aborted) setProblem(e.message);
    });
    return ()=>controller.abort();
  },[]);
  const match = query.toLowerCase().trim();
  const matches = (...values) => values.some(v=>v?.toLowerCase().includes(match));
  const leadResults = leads.filter(l=>matches(l.company_name,l.contact_name,l.email,l.industry));
  const salesResults = catalog ? [
    ...catalog.products.map(p=>({field:"sku",key:p.sku,name:p.name,detail:p.sku,icon:"product"})),
    ...catalog.reps.map(name=>({field:"rep",key:name,name,detail:"Representative",icon:"user"})),
    ...Array.from(new Set(catalog.products.map(p=>p.category).filter(Boolean))).map(name=>({field:"category",key:name,name,detail:"Category",icon:"pie"}))
  ].filter(x=>matches(x.name,x.detail)) : [];
  const routes = [...pages,{id:"profile",label:"My profile",icon:"user"}].filter(x=>matches(x.label,x.id));
  function select(callback) {
    onClose();
    callback();
  }
  return <Dialog.Root open onOpenChange={open=>{if(!open)onClose();}}>
    <Dialog.Portal>
      <Dialog.Overlay className="sg-scrim" />
      <Dialog.Content className="sg-search-dialog" aria-describedby={undefined}>
        <Dialog.Title className="sg-reader">Search SalesGenie</Dialog.Title>
        <Command shouldFilter={false} loop label="Search SalesGenie">
          <div className="sg-search-row">
            <Icon name="search" size={21}/>
            <Command.Input autoFocus value={query} onValueChange={setQuery} placeholder="Find a page, lead, product or rep…"/>
            <Dialog.Close aria-label="Close search"><Icon name="close"/></Dialog.Close>
          </div>
          <Command.List>
            <Command.Empty>No matching pages, leads or sales records.</Command.Empty>
            {routes.length>0 && <Command.Group heading="Workspace">
              {routes.map(n=><Command.Item key={n.id} value={"page:"+n.id} onSelect={()=>select(()=>onPage(n.id))}>
                <Icon name={n.icon}/>{n.label}<Icon name="next" size={15}/>
              </Command.Item>)}
            </Command.Group>}
            {leadResults.length>0 && <Command.Group heading="Leads">
              {leadResults.slice(0,20).map(l=><Command.Item key={l.lead_id} value={"lead:"+l.lead_id} onSelect={()=>select(()=>onLead(l))}>
                <Icon name="users"/>{l.company_name}<small>{l.contact_name || l.lead_status}</small>
              </Command.Item>)}
              <Command.Item value="filtered leads" onSelect={()=>select(()=>onLeads(query.trim()))}>
                <Icon name="list"/>View matching leads<Icon name="next" size={16}/>
              </Command.Item>
            </Command.Group>}
            {salesResults.length>0 && <Command.Group heading="Sales records">
              {salesResults.slice(0,30).map(s=><Command.Item key={s.field+s.key} value={s.field+":"+s.key} onSelect={()=>select(()=>onRecord(s.field,s.key))}>
                <Icon name={s.icon}/>{s.name}<small>{s.detail}</small>
              </Command.Item>)}
            </Command.Group>}
          </Command.List>
          <div className="sg-search-tips">{problem ? "Sales catalog unavailable. "+problem : !catalog ? "Loading products…" : "↑ ↓  Navigate  ·  Enter to open  ·  Esc to close"}</div>
        </Command>
      </Dialog.Content>
    </Dialog.Portal>
  </Dialog.Root>;
}
