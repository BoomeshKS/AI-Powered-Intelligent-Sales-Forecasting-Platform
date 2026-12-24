import { useEffect, useState } from "react";

import {
  Smartphone, AudioLines, Plug, FileSpreadsheet, Layers, RefreshCw, List, LayoutDashboard,
  UsersRound, Mail, Radar, ChartNoAxesCombined, Settings, Search, Bell, Plus, ArrowUpRight,
  ChevronRight, Sun, Moon, Monitor, Sparkles, Ellipsis, X, Check, Clock, Upload, Copy, LockKeyhole,
  Trophy, ChartPie, Download, Command, ArrowRight, CalendarDays, SlidersHorizontal, Package,
  PanelLeftClose, PanelLeftOpen, MessageCircle, CircleDollarSign, UserRound, ListChecks
} from "lucide-react";

const icons = {
  phone:Smartphone, wave:AudioLines, plug:Plug, file:FileSpreadsheet, stack:Layers, sync:RefreshCw,
  list:List, grid:LayoutDashboard, users:UsersRound, mail:Mail, radar:Radar, chart:ChartNoAxesCombined,
  settings:Settings, search:Search, bell:Bell, plus:Plus, arrow:ArrowUpRight, chevron:ChevronRight,
  sun:Sun, moon:Moon, monitor:Monitor, spark:Sparkles, more:Ellipsis, close:X, check:Check,
  clock:Clock, upload:Upload, copy:Copy, lock:LockKeyhole, team:Trophy, pie:ChartPie, download:Download,
  command:Command, next:ArrowRight, calendar:CalendarDays, filters:SlidersHorizontal, product:Package,
  collapse:PanelLeftClose, expand:PanelLeftOpen, chat:MessageCircle, deal:CircleDollarSign, user:UserRound, tasks:ListChecks
};

export function Icon({name, size=18, ...props}) {
  const Symbol = icons[name] || Sparkles;
  return <Symbol aria-hidden="true" size={size} strokeWidth={1.8} {...props}/>;
}

export function Processing({children}) {
  return <span className="sg-processing" role="status"><span aria-hidden="true"><i/><i/><i/><i/><i/></span>{children}</span>;
}

export function KpiCard({ label, value, detail, icon, trend }) { return <article className="kpi-card"><div className="kpi-top"><span>{label}</span><span className="kpi-icon"><Icon name={icon} size={17}/></span></div><div className="kpi-value">{value ?? "—"}</div><div className="kpi-bottom"><span>{detail}</span>{trend && <b>{trend}</b>}</div></article>; }

export function ScoreBadge({ score, priority }) { if (score == null) return <span className="score-badge unscored">Unscored</span>; const band = priority?.toLowerCase() || (score >= 75 ? "hot" : score >= 50 ? "warm" : "cold"); return <span className={`score-badge ${band}`}><i/>{score}<small>/100</small></span>; }

export function ScoreRing({ score = 0, label = "Lead score" }) { const r=43, c=2*Math.PI*r; return <div className="score-ring"><svg viewBox="0 0 100 100" role="img" aria-label={`${label}: ${score} out of 100`}><circle cx="50" cy="50" r={r} className="ring-track"/><circle cx="50" cy="50" r={r} className="ring-value" strokeDasharray={c} strokeDashoffset={c*(1-score/100)} transform="rotate(-90 50 50)"/><text x="50" y="48" textAnchor="middle" className="ring-score">{score}</text><text x="50" y="63" textAnchor="middle" className="ring-label">OUT OF 100</text></svg></div>; }

export function ContributionChart({ drivers = [], factors = [] }) { const rows = drivers.length ? drivers.map((d) => ({ label:d.label, value:Number(d.impact), origin:"Model" })) : factors.map((f) => ({ label:f.label, value:Number(f.points), origin:"Rule" })); const max=Math.max(1,...rows.map((r)=>Math.abs(r.value))); if(!rows.length) return <EmptyState title="No score contributions yet" detail="Analyze this lead to see which factors affected its score."/>; return <div className="contribution-chart"><p className="muted">Score Contribution Analysis · {drivers.length ? "Model log-odds drivers" : "Rule-based factors"}</p>{rows.map((row,i)=><div className="contribution-row" key={`${row.label}-${i}`} title={`${row.label}: ${row.value>0?"raises":"lowers"} score (${row.value.toFixed(2)})`}><span>{row.label}</span><div className="contribution-track"><i className={row.value<0?"negative":"positive"} style={{width:`${Math.max(7,Math.abs(row.value)/max*100)}%`}}/></div><b className={row.value<0?"negative-text":"positive-text"}>{row.value>0?"+":"−"}{Math.abs(row.value).toFixed(2)}</b></div>)}</div>; }

export function EventCard({ event, onUse }) { return <article className="event-card"><div className={`event-type-icon ${event.type.toLowerCase().replace(/\s/g,"-")}`}>{event.icon}</div><div className="event-content"><div className="event-card-top"><span className="event-type-label">{event.type}</span><span className="verification-tag">Unverified</span></div><strong>{event.company}</strong><p>{event.text}</p><div className="event-metadata"><span>{event.source}</span><span>·</span><span>Undated</span><span>·</span><span>{event.priority||"Unscored"} account</span></div></div>{onUse&&<button className="event-use" onClick={()=>onUse(event)} aria-label={`Use ${event.type} signal for ${event.company} outreach`}>Use in outreach <Icon name="arrow" size={13}/></button>}</article>; }

export function EmptyState({ title, detail, action }) { return <div className="empty-state"><span className="empty-icon"><Icon name="spark"/></span><strong>{title}</strong>{detail&&<p>{detail}</p>}{action}</div>; }
export function ErrorState({ message, retry }) { return <div className="error-state" role="alert"><strong>We couldn’t load this view</strong><p>{message}</p><button className="button secondary" onClick={retry}>Try again</button></div>; }
export function Skeleton({ rows=4 }) { return <div className="skeleton-list" aria-label="Loading">{Array.from({length:rows},(_,i)=><i key={i}/>)}</div>; }

export function ThemeToggle({ theme, onChange }) { return <div className="theme-toggle" role="group" aria-label="Color theme">{[["light","sun","Light"],["dark","moon","Dark"],["system","monitor","System"]].map(([value,icon,label])=><button key={value} className={theme===value?"selected":""} onClick={()=>onChange(value)} aria-pressed={theme===value} title={`${label} theme`}><Icon name={icon} size={15}/><span>{label}</span></button>)}</div>; }

export function Toast({ toast, onClose }) { useEffect(()=>{if(!toast)return;const t=setTimeout(onClose,3600);return()=>clearTimeout(t)},[toast,onClose]); if(!toast)return null;return <div className={`toast ${toast.kind||"success"}`} role="status"><Icon name={toast.kind==="error"?"close":"check"} size={16}/>{toast.message}<button onClick={onClose} aria-label="Dismiss notification"><Icon name="close" size={14}/></button></div>; }

export function useTheme() { const [theme,setTheme]=useState(()=>localStorage.getItem("salesgenie-theme")||"system");useEffect(()=>{localStorage.setItem("salesgenie-theme",theme);const system=window.matchMedia("(prefers-color-scheme: dark)");const apply=()=>document.documentElement.dataset.theme=theme==="system"?(system.matches?"dark":"light"):theme;apply();system.addEventListener?.("change",apply);return()=>system.removeEventListener?.("change",apply)},[theme]);return [theme,setTheme]; }
