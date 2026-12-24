import { useEffect, useRef, useState } from "react";
import {
  ArrowRight, AudioLines, Check, Mail, RotateCcw, ShieldCheck,
  Square, ChartColumn, UserRoundCheck,
} from "lucide-react";
import "./entry.css";

// Public examples only. The sales ledger is loaded after authentication.
const cards = [
  { title:"Net sales", amount:"₹25,67,450", color:"#0d7c6c", line:"M2 34 L13 26 21 30 34 19 45 23 56 12 65 16 81 4" },
  { title:"Open pipeline", amount:"₹37,800", color:"#7252b4", line:"M2 33 L11 30 22 14 32 19 43 12 50 20 64 16 70 20 81 9" },
  { title:"Gross profit", amount:"₹15,45,550", color:"#ac5514", line:"M2 35 L10 31 19 34 28 22 39 25 48 16 58 15 66 9 74 13 81 6" },
];
const roles = [
  { id:"salesperson", label:"Sales rep", description:"Leads and outreach", Icon:UserRoundCheck },
  { id:"manager", label:"Manager", description:"Revenue and team", Icon:ChartColumn },
  { id:"admin", label:"Admin", description:"Users and access", Icon:ShieldCheck },
];

export function SampleCards({ motion }) {
  const [slide,setSlide] = useState(0);
  const [hover,setHover] = useState(false);
  const [focus,setFocus] = useState(false);
  const card = cards[slide];
  const touch = useRef(null);
  const change = step=>setSlide(i=>(i+step+cards.length)%cards.length);
  useEffect(()=>{
    if (!motion || hover || focus) return;
    const timer = setInterval(()=>{
      if (!document.hidden) setSlide(i=>(i+1)%cards.length);
    }, 4400);
    return ()=>clearInterval(timer);
  },[motion,hover,focus]);

  function tilt(event) {
    if (!motion || event.pointerType==="touch") return;
    const bounds=event.currentTarget.getBoundingClientRect();
    const x=(event.clientX-bounds.left)/bounds.width-.5;
    const y=(event.clientY-bounds.top)/bounds.height-.5;
    event.currentTarget.style.setProperty("--pitch",(-14*y)+"deg");
    event.currentTarget.style.setProperty("--yaw",(18*x)+"deg");
  }
  function swipe(event) {
    const start=touch.current;
    touch.current=null;
    if (!start) return;
    const dx=event.clientX-start.x;
    if (Math.abs(dx)>35 && Math.abs(dx)>Math.abs(event.clientY-start.y)) {
      change(dx<0?1:-1);
      // Suppress only the click synthesized immediately after this swipe.
      touch.current={swiped:true};
    }
  }
  function navigate(event) {
    if (event.key!=="ArrowLeft" && event.key!=="ArrowRight") return;
    event.preventDefault();
    change(event.key==="ArrowLeft"?-1:1);
  }

  return <div className="eg-deck" role="group" aria-label="Sales preview"
    onKeyDown={navigate} onMouseEnter={()=>setHover(true)} onMouseLeave={()=>setHover(false)}
    onFocus={()=>setFocus(true)} onBlur={()=>setFocus(false)}>
    <button className="eg-card" aria-label={`Sample ${card.title}, ${card.amount}. Show next card`}
      onPointerMove={tilt}
      onPointerLeave={e=>{
        e.currentTarget.style.removeProperty("--pitch");
        e.currentTarget.style.removeProperty("--yaw");
      }}
      onPointerDown={e=>{touch.current=e.pointerType==="touch"?{x:e.clientX,y:e.clientY}:null;}}
      onPointerCancel={()=>{touch.current=null;}} onPointerUp={swipe}
      onClick={e=>{
        if (!e.detail || !touch.current?.swiped) change(1);
        touch.current=null;
      }}>
      <span className="eg-stack" aria-hidden="true">
        {cards.map(({title,amount,color,line},i)=>{
          const depth=(i-slide+cards.length)%cards.length;
          return <span key={title} className="eg-face" data-depth={depth}>
            <span className="eg-metric"><small>{title}</small><b>{amount}</b></span>
            <span className="eg-spark">
              <small>Sample</small>
              <svg viewBox="0 0 84 42" width="84" height="42" style={{color}}>
                <defs><linearGradient id={`eg-tint-${i}`} x2="0" y2="1">
                  <stop stopColor="currentColor" stopOpacity=".38"/>
                  <stop offset="1" stopColor="currentColor" stopOpacity="0"/>
                </linearGradient></defs>
                <path d={line+" L81 42H2Z"} fill={`url(#eg-tint-${i})`}/>
                <path d={line} fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
            </span>
          </span>;
        })}
      </span>
    </button>
    <div className="eg-slides" role="group" aria-label="Sample sales cards">
      {cards.map(({title},i)=><button key={title} aria-label={title}
        aria-pressed={slide===i} onClick={()=>setSlide(i)}/>)}
    </div>
  </div>;
}

export default function EntryPanel({speech,openForm}) {
  const {supported,hint,toggle,language,setLanguage}=speech;
  return <div id="login-intro">
    <div className="eg-eyebrow">Sales intelligence</div>
    <h2 id="access-title" tabIndex={-1}>Your sales, <br/><em>in focus.</em></h2>
    <p className="eg-desc">See what’s selling, follow up on leads and forecast your next month.</p>
    <div className="eg-actions">
      <button className="eg-voice" aria-describedby="eg-feedback eg-privacy" disabled={!supported}
        onClick={()=>{toggle();openForm();}}>
        <AudioLines size={22}/>Try voice entry<ArrowRight size={18}/>
      </button>
      <button className="eg-email" onClick={()=>openForm()}><Mail size={19}/>Sign in with email</button>
    </div>
    <p className="eg-hint" id="eg-feedback">{hint}</p>
    {supported && <div className="eg-privacy" id="eg-privacy">
      <select value={language} aria-label="Voice entry language" onChange={e=>setLanguage(e.target.value)}>
        <option value="en-IN">English (India)</option>
        <option value="en-US">English (US)</option>
      </select>
      <span>Your browser may process speech online.</span>
    </div>}
    <div className="eg-workspaces">
      <h3>Choose your workspace</h3>
      <div className="eg-roles" role="group" aria-label="Open a workspace sign-in">
        {roles.map(({id,label,description,Icon})=>
          <button key={id} onClick={()=>openForm(id)} aria-label={label+" sign-in"} title={description}>
            <Icon size={20} aria-hidden="true"/>
            <span>{label}</span>
            <small>{description}</small>
          </button>)}
      </div>
    </div>
  </div>;
}

export function VoicePrompt({speech}) {
  const {phase,hint,listening,toggle}=speech;
  if (phase==="idle") return null;
  return <div className="login-listener" data-phase={phase}>
    {phase==="success" ? <Check size={19}/> :
      <span className="eg-wave" aria-hidden="true"><i/><i/><i/><i/><i/></span>}
    <span className="eg-hint" role="status">{hint}</span>
    {phase!=="success" &&
      <button type="button" onClick={toggle} aria-label={listening?"Stop listening":"Retry voice entry"}
        title={listening?"Stop listening":"Retry voice entry"}>
        {listening?<Square size={15}/>:<RotateCcw size={16}/>}
      </button>}
  </div>;
}
