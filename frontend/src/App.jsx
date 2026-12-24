
import { useEffect, useState } from "react";
import { api } from "./api";

import {
  Icon,
  ThemeToggle,
  Toast,
  EmptyState,
  ErrorState,
  Skeleton,

} from "./components/ui";


import LeadsPage from "./features/leads/LeadsPage";
import LeadWorkspace from "./features/leads/LeadWorkspace";
import LeadForm from "./features/leads/LeadForm";
import OutreachStudio from "./features/outreach/OutreachStudio";
import OpportunityRadar from "./features/leads/OpportunityRadar";
import AnalyticsPage from "./features/sales/AnalyticsPage";
import ProfilePage from "./features/account/ProfilePage";
import SettingsPage from "./features/account/SettingsPage";
import Meetings from "./features/meetings/Meetings";
import Integrations from "./features/integrations/Integrations";
import SalesGenieLogo from "./components/SalesGenieLogo";
import SalesDesk from "./features/sales/SalesDesk";
import Portrait from "./components/Portrait";
import { SizeButton, useTextSize } from "./components/Accessibility";
import VoiceAccess from "./components/VoiceAccess";
import WorkspaceSearch from "./components/WorkspaceSearch";
import { AccountSettings } from "./features/account/Account";
import { signOut } from "./session";
import PhoneView from "./components/PhoneView";

// =====================================================
// NAVIGATION
// =====================================================

const NAV = [
  { id:"command",label:"Command Center",icon:"grid" },
  { id:"forecast",label:"Sales forecasting",icon:"chart" },
  { id:"records",label:"Sales records",icon:"file" },
  { id:"performance",label:"Team performance",icon:"team" },
  { id:"leads",label:"Leads",icon:"users" },
  { id:"outreach",label:"Outreach Studio",icon:"mail" },
  { id:"meetings",label:"Conversations",icon:"wave" },
  { id:"radar",label:"Opportunity Radar",icon:"radar" },
  { id:"analytics",label:"Engagement",icon:"pie" },
  { id:"crm",label:"CRM integrations",icon:"plug" },
  { id:"settings",label:"Settings",icon:"settings" },
];

function route() {
  const path = location.pathname.replace(/^\/+|\/+$/g,"") || location.hash.slice(1) || "command";
  return /^leads\/\d+$/.test(path) ? "workspace" : path;
}

// =====================================================
// MAIN APPLICATION
// =====================================================

export default function App({user,theme,setTheme,onProfileChange,voice,onVoiceChange}) {
  const [page, updatePage] = useState(route);
  useEffect(()=>{
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    // Animating opacity leaves the floating orb in viewport coordinates.
    const animation=document.querySelector(".page-content")?.animate?.(
      [{opacity:.4},{opacity:1}],{duration:270,easing:"ease-out"}
    );
    return ()=>animation?.cancel();
  },[page]);
  const {adjust} = useTextSize();
  const [searchTerm,setSearchTerm] = useState("");
  const [searchOpen,setSearchOpen]=useState(false);
  const [recordSearch,setRecordSearch]=useState(0);
  const avatar=<Portrait name={user.name} demo={user.demo} owner/>;
  function setPage(next, id) {
    const path=next==="workspace"?"leads/"+(id||selectedId):next;
    if(location.pathname!=="/"+path) history.pushState(null,"","/"+path+location.search);
    updatePage(next);setMore(false);setMenu("");window.scrollTo(0,0);
  }
  const [more, setMore] = useState(false);
  const [phonePreview, setPhonePreview] = useState(false);
  const [crmRequest, setCrmRequest] = useState(null);
  const [meetingLead, setMeetingLead] = useState(null);
  useEffect(() => {
    const routeChanged = () => {
      updatePage(route());
      if(route()==="workspace")setSelectedId(Number(location.pathname.split("/").pop()));
      setMore(false); setMenu(""); window.scrollTo(0,0);
    };
    window.addEventListener("popstate",routeChanged);
    return () => window.removeEventListener("popstate",routeChanged);
  }, []);
  const [collapsed, setCollapsed] = useState(false);

  // Application data
  const [leads, setLeads] = useState([]);
  const [stats, setStats] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [model, setModel] = useState(null);
  const [stages, setStages] = useState([]);

  // Selected lead
  const [selectedId, setSelectedId] = useState(()=>route()==="workspace"?Number(location.pathname.split("/").pop()):null);
  const [intel, setIntel] = useState(null);

  // Search and filters
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("");


  // UI states
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [training, setTraining] = useState(false);
  const [form, setForm] = useState(null);
  const [toast, setToast] = useState(null);
  const [pendingSignal, setPendingSignal] = useState(null);

  // Menus and notifications
  const [menu, setMenu] = useState("");
  const [notifications, setNotifications] = useState([]);

  const notify = (message, kind = "success") => {
    setToast({ message, kind });
  };

  // =====================================================
  // REFRESH APPLICATION DATA
  // =====================================================

  async function refresh() {
    setLoading(true);
    setLoadError("");

    try {
      const [list, s, a, m, ss] = await Promise.all([
        api.listLeads(),
        api.stats().catch(()=>null),
        api.outreachAnalytics().catch(()=>null),
        api.getModelInfo().catch(() => null),
        api.stages(),
      ]);

      setLeads(list);
      setStats(s);
      setAnalytics(a);
      setModel(m);
      setStages(ss);

      setNotifications(
        a?.sent
          ? [
              {
                id: "sent",
                text: `${a.sent} outreach email${
                  a.sent === 1 ? "" : "s"
                } sent`,
                time: "Outreach activity",
              },
            ]
          : []
      );
    } catch (e) {
      setLoadError(e.message);
    } finally {
      setLoading(false);
    }
  }

  // Load data when application starts
  useEffect(() => {
    refresh();
  }, []);

  // =====================================================
  // SELECTED LEAD INTELLIGENCE
  // =====================================================

  useEffect(() => {
    let live=true;
    if (selectedId) {
      api
        .getIntelligence(selectedId)
        .then(value=>live&&setIntel(value))
        .catch(() => live&&setIntel(null));
    } else {
      setIntel(null);
    }
    return ()=>{live=false;};
  }, [selectedId]);

  const selected =
    leads.find((lead) => lead.lead_id === selectedId) || null;

  // =====================================================
  // NAVIGATION HELPERS
  // =====================================================

  const openLead = (lead) => {
    setSelectedId(lead.lead_id);
    setPage("workspace",lead.lead_id);
  };

  function showSearch(term=""){
    setSearchTerm(typeof term==="string" ? term : "");
    setMenu("");setMore(false);setSearchOpen(true);
  }

  useEffect(()=>{
    const shortcut = event=>{
      if((event.ctrlKey || event.metaKey) && event.key.toLowerCase()==="k"){
        event.preventDefault();
        if(!event.repeat && !document.querySelector('dialog[open], [role="dialog"]')) showSearch();
      }
    };
    window.addEventListener("keydown",shortcut);
    return ()=>window.removeEventListener("keydown",shortcut);
  },[]);

  function searchRecords(field,value){
    const params=new URLSearchParams({[field]:value});
    if(new URLSearchParams(location.search).has("phone-preview"))params.set("phone-preview","1");
    history.pushState(null,"","/records?"+params);
    setRecordSearch(n=>n+1);
    setPage("records");
  }

  // =====================================================
  // CREATE AND UPDATE LEADS
  // =====================================================

  async function saveLead(data) {
    try {
      let result;

      if (form === "edit") {
        result = await api.updateLead(selectedId, data);
      } else {
        result = await api.createLead(data);
      }

      setForm(null);

      await refresh();

      if (form !== "edit") {
        setSelectedId(result.lead_id);
      }

      notify(
        form === "edit" ? "Lead updated" : "Lead created"
      );
    } catch (e) {
      throw e;
    }
  }

  // =====================================================
  // DELETE LEAD
  // =====================================================

  async function removeLead() {
    if (
      !selected ||
      !window.confirm(
        `Delete ${selected.company_name}? This cannot be undone.`
      )
    ) {
      return;
    }

    try {
      await api.deleteLead(selected.lead_id);

      setSelectedId(null);

      await refresh();

      notify("Lead deleted");
    } catch (e) {
      notify(e.message, "error");
    }
  }

  // =====================================================
  // UPDATE LEAD STAGE
  // =====================================================

  async function changeStage(lead_status) {
    try {
      await api.updateLead(selected.lead_id, {
        ...selected,
        lead_status,
      });

      await refresh();

      notify("Stage updated");
    } catch (e) {
      notify(e.message, "error");
    }
  }

  // =====================================================
  // CSV IMPORT
  // =====================================================

  async function importCsv(file) {
    try {
      const result = await api.importCsv(file);

      await refresh();

      notify(
        `Imported ${result.imported} leads${
          result.skipped.length
            ? `; skipped ${result.skipped.length}`
            : ""
        }`
      );
    } catch (e) {
      notify(e.message, "error");
    }
  }

  // =====================================================
  // TRAIN ML MODEL
  // =====================================================

  async function trainModel(source) {
    setTraining(true);

    try {
      const next = await api.trainModel(source);

      setModel(next);

      notify("Lead scoring model trained");
    } catch (e) {
      notify(e.message, "error");
    } finally {
      setTraining(false);
    }
  }

  // =====================================================
  // ACTIVE PAGE
  // =====================================================

  const activePage =
    page === "workspace" ? "leads" : page;

  const pageName =
    page === "profile" ? "My profile" : NAV.find((n) => n.id === activePage)?.label || (page === "welcome" ? "Workspace access" : "Lead workspace");

  // =====================================================
  // APPLICATION UI
  // =====================================================

  return (
    <div className={`app-shell ${collapsed ? "is-collapsed" : ""}`}>

      {/* SIDEBAR */}
      <aside className="sidebar">

        <div className="brand-row">
          <button
            className="brand"
            onClick={() => setPage("command")}
            aria-label="SalesGenie Command Center"
          >
            <SalesGenieLogo/>
          </button>

          <button
            className="collapse-button"
            onClick={() => setCollapsed(!collapsed)}
            aria-label={
              collapsed
                ? "Expand navigation"
                : "Collapse navigation"
            }
          >
            <Icon name={collapsed?"expand":"collapse"} size={15} />
          </button>
        </div>

        <div className="workspace-select">
          <span className="workspace-initial">S</span>

          <span>
            <b>Sales workspace</b>
            <small>{user.demo?"Demo workspace":"Private workspace"}</small>
          </span>

          <span className="workspace-caret">⌄</span>
        </div>

        <span className="nav-heading">WORKSPACE</span>

        <nav className="nav-list" aria-label="Main navigation">
          {NAV.map((item) => (
            <button
              key={item.id}
              className={`nav-link ${
                activePage === item.id ? "active" : ""
              }`}
              onClick={() => {
                setMeetingLead(null);
                setPage(item.id);
                setMenu("");
              }}
              title={item.label} aria-label={item.label}
              aria-current={activePage === item.id ? "page" : undefined}
            >
              <Icon name={item.icon} />

              <span>{item.label}</span>

              {item.id === "radar" && (
                <i className="nav-count">
                  {leads.filter((l) => l.notes).length || "0"}
                </i>
              )}
            </button>
          ))}
        </nav>

        <div className="sidebar-spacer" />

        <div className="sidebar-plan">
          <span className="plan-icon">
            <Icon name="spark" size={16} />
          </span>

          <b>SalesGenie AI</b>

          <p>Signals into smarter conversations.</p>

          <button onClick={() => setPage("settings")}>
            Workspace settings
            <Icon name="arrow" size={14} />
          </button>
        </div>

        <button
          className="profile-button"
          aria-label="View my profile"
          onClick={() => setPage("profile")}
        >
          <span className="avatar">{avatar}</span>

          <span>
            <b>{user.name}</b>
            <small>{user.role}</small>
          </span>

          <Icon name="more" size={18} />
        </button>
      </aside>

      {/* MAIN CONTENT */}
      <main className="main-shell">

        {/* TOP HEADER */}
        <header className="topbar">

          <div className="mobile-brand">
            <SalesGenieLogo/>
          </div>

          <div className="breadcrumbs">
            <span>Workspace</span>
            <b>/</b>
            <strong>{pageName}</strong>
          </div>

          <div className="top-actions">

            <button className="global-search" onClick={showSearch} aria-label="Search workspace" aria-keyshortcuts="Control+k Meta+k">
              <Icon name="search" size={16} />
              <span>Search workspace</span>
              <kbd>{/Mac|iPhone|iPad/.test(navigator.platform)?"⌘ K":"Ctrl K"}</kbd>
            </button>

            <SizeButton onOpen={()=>{setMenu("");setMore(false);}}/>
            <VoiceAccess
              onOpen={()=>{setMenu("");setMore(false);}}
              onNavigate={id=>{setMeetingLead(null);setPage(id);}}
              onTheme={setTheme} onTextSize={adjust} onSearch={showSearch}/>
            <ThemeToggle
              theme={theme}
              onChange={setTheme}
            />
            {!new URLSearchParams(window.location.search).has("phone-preview") && <button className="phone-view-launch" aria-label="Phone view" onClick={()=>setPhonePreview(true)}>
              <Icon name="phone" size={16}/><span>Phone view</span></button>}

            <button
              className={`top-icon ${
                menu === "notifications" ? "pressed" : ""
              }`}
              aria-label="Notifications"
              onClick={() =>
                setMenu(
                  menu === "notifications"
                    ? ""
                    : "notifications"
                )
              }
            >
              <Icon name="bell" size={17} />

              {notifications.length > 0 && <i />}
            </button>

            <span className="top-divider" />

            <button
              className="top-avatar"
              onClick={() =>
                setMenu(menu === "user" ? "" : "user")
              }
              aria-label="Open user menu"
            >
              {avatar}
            </button>
          </div>

          {/* POPOVER */}
          {menu && (
            <div
              className="popover"
              role="dialog"
              aria-label={
                menu === "notifications"
                  ? "Notifications"
                  : "User menu"
              }
            >
              {menu === "notifications" ? (
                <>
                  <div className="popover-head">
                    <b>Notifications</b>

                    <button
                      onClick={() => setNotifications([])}
                    >
                      Clear
                    </button>
                  </div>

                  {notifications.length ? (
                    notifications.map((n) => (
                      <p
                        className="notification-row"
                        key={n.id}
                      >
                        <Icon name="mail" size={15} />

                        <span>
                          {n.text}
                          <small>{n.time}</small>
                        </span>
                      </p>
                    ))
                  ) : (
                    <p className="popover-empty">
                      You’re all caught up.
                    </p>
                  )}
                </>
              ) : (
                <>
                  <b>{user.name}</b>

                  <small className="popover-email">
                    {user.email}
                  </small>
                  <button className="popover-action" onClick={()=>setPage("profile")}>My profile <Icon name="arrow" size={14}/></button>
                  <button className="popover-action" onClick={()=>signOut().catch(e=>notify(e.message,"error"))}>Sign out</button>

                  <button
                    className="popover-action"
                    onClick={() => {
                      setPage("settings");
                      setMenu("");
                    }}
                  >
                    Settings
                    <Icon name="arrow" size={14} />
                  </button>
                </>
              )}
            </div>
          )}
        </header>

        {/* PAGE CONTENT */}
        <div className="page-content">

          {page === "profile" ? (
            <ProfilePage user={user} onProfileChange={onProfileChange}
              theme={theme} setTheme={setTheme} voice={voice} onVoiceChange={onVoiceChange}
              onSettings={()=>setPage("settings")}/>
          ) : page === "meetings" ? (
            <Meetings leads={leads} initialLead={meetingLead} onOpenLead={openLead}
              onDraft={lead=>{setSelectedId(lead.lead_id);setPendingSignal(null);setPage("outreach");notify("Meeting follow-up opened in Outreach Studio");}}
              onCRM={()=>setPage("crm")}/>
          ) : page === "crm" ? (
            <Integrations user={user} onRefresh={refresh} stages={stages} requested={crmRequest} clearRequest={()=>setCrmRequest(null)}/>
          ) : ["command","forecast","records","performance"].includes(page) ? <SalesDesk key={recordSearch} page={page} user={user} leads={leads} onNavigate={setPage} onLead={openLead}/> : loading && leads.length === 0 ? (
            <Skeleton rows={8} />
          ) : loadError && leads.length === 0 ? (
            <ErrorState
              message={loadError}
              retry={refresh}
            />
          ) : (
            <>
              {/* LEADS */}
              {page === "leads" && (
                <LeadsPage
                  onLeadSaved={refresh}
                  leads={leads}
                  stages={stages}
                  loading={loading}
                  query={query}
                  onQuery={setQuery}
                  status={status}
                  onStatus={setStatus}
                  onAdd={() => setForm("new")}
                  onImport={importCsv}
                  onOpenLead={openLead}
                  onSync={mapping=>{setCrmRequest({platform:mapping.crm_platform,contact:mapping});setPage("crm");}}
                />
              )}

              {/* LEAD WORKSPACE */}
              {page === "workspace" && (
                <>
                {selected && <button className="m3-btn lead-meetings-link" onClick={()=>{setMeetingLead(selectedId);setPage("meetings");}}><Icon name="wave" size={16}/>Meetings for {selected.company_name}</button>}
                <LeadWorkspace
                  lead={selected}
                  intel={intel}
                  model={model}
                  stages={stages}
                  onBack={() => setPage("leads")}
                  onEdit={() => setForm("edit")}
                  onDelete={removeLead}
                  onStage={changeStage}
                  onOutreach={() => setPage("outreach")}
                  onAnalyze={async () => {
                    if (!selectedId) return;

                    try {
                      setIntel(
                        await api.analyzeLead(selectedId)
                      );

                      await refresh();

                      notify("Analysis updated");
                    } catch (e) {
                      notify(e.message, "error");
                    }
                  }}
                  notify={notify}
                  refresh={refresh}
                />
                </>
              )}

              {/* OUTREACH STUDIO */}
              {page === "outreach" && (
                <><label className="sg-lead-picker">Prospect<select value={selectedId||""} onChange={e=>setSelectedId(Number(e.target.value))}><option value="">Choose a prospect</option>{leads.map(l=><option key={l.lead_id} value={l.lead_id}>{l.company_name}</option>)}</select></label><OutreachStudio onFindLead={()=>setPage("leads")}
                  lead={selected}
                  signal={pendingSignal}
                  notify={(m, e) =>
                    notify(m, e ? "error" : "success")
                  }
                  refresh={refresh}
                /></>
              )}

              {/* OPPORTUNITY RADAR */}
              {page === "radar" && (
                <OpportunityRadar
                  leads={leads}
                  onOpenLead={openLead}
                  onUse={(signal) => {
                    setSelectedId(signal.leadId);
                    setPendingSignal(signal);
                    setPage("outreach");
                  }}
                />
              )}

              {/* ANALYTICS */}
              {page === "analytics" && (
                <AnalyticsPage
                  stats={stats}
                  analytics={analytics}
                  leads={leads}
                  model={model}
                />
              )}

              {/* SETTINGS */}
              {page === "settings" && (
                <><AccountSettings user={user}/><SettingsPage canTrain={user.role!=="salesperson"}
                  theme={theme}
                  onThemeChange={setTheme}
                  model={model}
                  onTrain={trainModel}
                  training={training}
                /></>
              )}

              {/* UNKNOWN PAGE */}
              {![
                "command",
                "leads",
                "workspace",
                "outreach",
                "radar",
                "analytics",
                "settings",
              ].includes(page) && (
                <EmptyState
                  title="Page not found"
                  detail="Choose a page from the navigation."
                />
              )}
            </>
          )}
        </div>

        {/* FOOTER */}
        <footer className="app-footer">
          <span>Sales workspace</span>

          <span>
            SalesGenie AI <i>·</i> {user.demo?"DEMO WORKSPACE":"SALES INTELLIGENCE"}
          </span>
        </footer>
      </main>

      {searchOpen && <WorkspaceSearch initialQuery={searchTerm} pages={NAV} leads={leads} onClose={()=>setSearchOpen(false)}
        onPage={id=>{setMeetingLead(null);setPage(id);}} onLead={openLead}
        onLeads={value=>{setStatus("");setQuery(value);setPage("leads");}} onRecord={searchRecords}/>}
      {more && <nav className="m3-more" aria-label="More workspace pages">
        <button onClick={showSearch}><Icon name="search"/>Search workspace</button>
        {NAV.filter(n=>!["command","leads","outreach","meetings"].includes(n.id)).map(n=>
        <button key={n.id} onClick={()=>setPage(n.id)}><Icon name={n.icon}/>{n.label}</button>)}
        <button onClick={()=>setPage("profile")}><Icon name="users"/>My profile</button></nav>}
      <nav className="m3-mobile-nav" aria-label="Mobile navigation">
        {[["command","grid","Dashboard"],["leads","users","Leads"],["outreach","mail","AI / Outreach"],["meetings","wave","Conversations"]].map(([id,icon,label])=>
          <button key={id} aria-current={activePage===id?"page":undefined} onClick={()=>{setMeetingLead(null);setPage(id);}}>
            <Icon name={icon}/>{label}</button>)}
        <button aria-expanded={more} onClick={()=>setMore(!more)}><Icon name="more"/>More</button>
      </nav>

      {/* LEAD FORM */}
      {phonePreview && <PhoneView onClose={()=>{
        setPhonePreview(false);
        const savedTheme = localStorage.getItem("salesgenie-theme");
        if (["light","dark","system"].includes(savedTheme)) setTheme(savedTheme);
        refresh();
      }}/>}
      {form && (
        <LeadForm
          lead={form === "edit" ? selected : null}
          stages={stages}
          onSave={saveLead}
          onClose={() => setForm(null)}
        />
      )}

      {/* TOAST */}
      <Toast
        toast={toast}
        onClose={() => setToast(null)}
      />
    </div>
  );
}
