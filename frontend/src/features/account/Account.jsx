import { useEffect, useRef, useState } from "react";
import { ArrowLeft, Pause, Play } from "lucide-react";
import { Icon, ThemeToggle, useTheme } from "../../components/ui";
import { refreshSession, request, signIn, signOut } from "../../session";
import App from "../../App";
import SalesGenieLogo from "../../components/SalesGenieLogo";
import { SizeButton } from "../../components/Accessibility";
import MotionHero from "../../components/MotionHero";
import LoginSky, { moveSky, resetSky } from "./LoginSky";
import EntryPanel, { SampleCards, VoicePrompt } from "./EntryScreen";
import useEntryVoice from "./useEntryVoice";
import "./login.css";

const workspaceNames = {salesperson:"Sales rep", manager:"Manager", admin:"Admin"};

export function AccountSettings({user}) {
  const [message,setMessage]=useState("");
  const [busy,setBusy]=useState(false);
  async function update(e) {
    e.preventDefault(); setBusy(true); setMessage("");
    try {
      const fields=Object.fromEntries(new FormData(e.currentTarget));
      await request("/auth/password",{method:"POST",body:JSON.stringify(fields)});
      await signOut();
    } catch(err) {setMessage(err.message);} finally {setBusy(false);}
  }
  return <section className="sg-panel"><h2>Account</h2><p>{user.name} · {user.email} · {user.role}</p><button className="sg-text" onClick={()=>signOut().catch(e=>setMessage(e.message))}>Sign out of this workspace</button>
    <form onSubmit={update} className="sg-form"><label>Current password<input type="password" name="current_password" autoComplete="current-password" required/></label>
    <label>New password<input type="password" name="new_password" minLength={10} maxLength={128} autoComplete="new-password" required/></label>
    <button className="button secondary" disabled={busy}>Change password and sign out</button></form>
    {message && <p role="alert">{message}</p>}</section>;
}

function speakGreeting(message) {
  if (!window.speechSynthesis || !window.SpeechSynthesisUtterance) return;
  window.speechSynthesis.cancel();
  const speech = new SpeechSynthesisUtterance(message);
  speech.lang = document.documentElement.lang || "en";
  window.speechSynthesis.speak(speech);
}

export default function Account() {
  const [greeting,setGreeting]=useState("");
  const [voice,setVoice]=useState(()=>localStorage.getItem("sg-greeting-voice")!=="off");
  function changeVoice(enabled) {
    setVoice(enabled);
    localStorage.setItem("sg-greeting-voice", enabled ? "on" : "off");
    if (!enabled) window.speechSynthesis?.cancel();
  }
  function dismissGreeting() {setGreeting("");window.speechSynthesis?.cancel();}
  useEffect(()=>{
    if (!greeting) return;
    const timer=setTimeout(()=>setGreeting(""),12000);
    return ()=>clearTimeout(timer);
  },[greeting]);
  const [user,setUser]=useState(null);
  const [loading,setLoading]=useState(!!localStorage.getItem("sg-signed-in"));
  const [theme,setTheme]=useTheme();
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  useEffect(()=>{
    let live=true;
    const ended=()=>{dismissGreeting();setUser(null);setLoading(false);setError("");window.scrollTo(0,0);};
    window.addEventListener("sg-signout",ended);
    if(localStorage.getItem("sg-signed-in")) refreshSession().then(u=>{if(live && u){setUser(u);setTheme(u.theme);}})
      .catch(err=>live&&setError(err.message)).finally(()=>live&&setLoading(false));
    return ()=>{live=false;window.removeEventListener("sg-signout",ended);};
  },[]);
  async function submit(e,create) {
    e.preventDefault(); setBusy(true);setError("");
    const fields=Object.fromEntries(new FormData(e.currentTarget));
    try{
      if(create) await request("/auth/register",{method:"POST",body:JSON.stringify(fields)});
      const u=await signIn(fields.email,fields.password);
      const hour=new Date().getHours();
      const message="Good "+(hour<12?"morning":hour<18?"afternoon":"evening")+", "+u.name+".";
      setGreeting(message);
      if(voice) speakGreeting(message);
      setTheme(u.theme);setUser(u);
    }catch(err){setError(err.message);}finally{setBusy(false);}
  }
  if(loading) return <main className="sg-loading" role="status">Opening your workspace…</main>;
  if(user) return <><App key={user.id} user={user} theme={theme} voice={voice} onVoiceChange={changeVoice}
    onProfileChange={updated=>{
      setUser(current=>current?.id===updated.id ? {...current,name:updated.name} : current);
      dismissGreeting();
    }} setTheme={v=>{setTheme(v);request("/auth/preferences",{method:"PUT",body:JSON.stringify({theme:v})}).catch(err=>setError(err.message));}}/>
    {greeting && <aside className="welcome-toast"><div role="status"><strong>{greeting}</strong><small>Welcome to SalesGenie. <a href="/profile">My profile</a></small></div>
      {window.speechSynthesis && <button onClick={()=>speakGreeting(greeting)}>Listen</button>}
      <button onClick={dismissGreeting} aria-label="Dismiss greeting">×</button></aside>}</>;
  return <MountainLogin theme={theme} setTheme={setTheme} voice={voice} changeVoice={changeVoice}
    busy={busy} error={error} setError={setError} submit={submit}/>;
}

function MountainLogin({theme,setTheme,voice,changeVoice,busy,error,setError,submit}) {
  // The selected workspace labels the form. Only the server determines account access.
  const [destination,setDestination]=useState(null);
  const [create,setCreate]=useState(false);
  const [visible,setVisible]=useState(false);
  const [motion,setMotion]=useState(true);
  const [reduced,setReduced]=useState(()=>matchMedia("(prefers-reduced-motion: reduce)").matches);
  const email=useRef(null);
  const panel=useRef(null);
  const previousPanel=useRef(destination===null);
  const intro=destination===null;
  const speech=useEntryVoice(role=>{
    setDestination(workspaceNames[role] || "");
    email.current?.focus();
  });

  useEffect(()=>{
    const query=matchMedia("(prefers-reduced-motion: reduce)");
    const update=()=>setReduced(query.matches);
    query.addEventListener("change",update);
    return ()=>query.removeEventListener("change",update);
  },[]);

  useEffect(()=>{
    if (previousPanel.current!==intro) {
      const heading=panel.current.querySelector("#access-title");
      heading.focus({preventScroll:true});
      const {top,bottom}=heading.getBoundingClientRect();
      if (top<0 || bottom>window.innerHeight) {
        heading.scrollIntoView({block:"center"});
      }
    }
    previousPanel.current=intro;
  },[intro]);

  function openForm(role) {
    setDestination(workspaceNames[role] || "");
  }
  function back() {
    speech.stop();
    setDestination(null);
    setCreate(false);
    setVisible(false);
    setError("");
  }

  return <main className="sg-login sg-access" data-motion={motion}
    onPointerMove={moveSky} onPointerDown={moveSky} onPointerLeave={resetSky}>
    <section className="sg-cover">
      <MotionHero className="login-landscape" motion={motion}>
        <LoginSky/>
      </MotionHero>
      <div className="sg-wordmark"><SalesGenieLogo/></div>
      <div className="login-caption">
        <div className="sg-cover-copy">
          <h1 className="welcome-title">
            <span className="reveal-mask"><span className="reveal-line">
              Command <span className="painted-title">center.
                <span aria-hidden="true" className="paint-layer paint-mint">center.</span>
                <span aria-hidden="true" className="paint-layer paint-olive">center.</span>
              </span>
            </span></span>
          </h1>
          <p className="reveal-mask">
            <span className="reveal-line">Follow revenue, forecast demand and prepare your next customer conversation.</span>
          </p>
        </div>
        <SampleCards motion={motion && !reduced}/>
      </div>
    </section>
    <section className="sg-signin" aria-labelledby="access-title" ref={panel}>
      <div className="sg-login-theme">
        <button className="eg-motion" aria-label={motion?"Pause animation":"Play animation"}
          title={motion?"Pause animation":"Play animation"} onClick={()=>setMotion(!motion)}>
          {motion?<Pause size={16}/>:<Play size={16}/>}
        </button>
        <SizeButton onOpen={speech.stop}/>
        <ThemeToggle theme={theme} onChange={setTheme}/>
      </div>
      {intro ? <EntryPanel speech={speech} openForm={openForm}/> :
        <div className="sg-auth-card">
          <button className="entry-back" disabled={busy} onClick={back}><ArrowLeft size={16}/>Back</button>
          <h2 id="access-title" tabIndex={-1}>{create?"Create your workspace":"Welcome back"}</h2>
          <p>{create?"Start with your own private sales workspace.":destination
            ? destination+" sign-in · Your account determines workspace access."
            : "Sign in to your SalesGenie workspace."}</p>
          <VoicePrompt speech={speech}/>
          <form className="sg-form" onSubmit={e=>{speech.stop();submit(e,create);}} aria-busy={busy}
            onFocus={speech.stopIfListening}>
            {create && <label>Full name
              <span className="access-field">
                <Icon name="users"/>
                <input name="name" autoComplete="name" placeholder="Your name" maxLength={100} required/>
              </span>
            </label>}
            <label>Email address
              <span className="access-field">
                <Icon name="mail"/>
                <input ref={email} type="email" name="email" autoComplete="username" placeholder="you@company.com" required maxLength={254}/>
              </span>
            </label>
            <div className="access-password">
              <label htmlFor="access-secret">Password</label>
              <span className="access-field sg-password">
                <Icon name="lock"/>
                <input id="access-secret" name="password" type={visible?"text":"password"}
                  minLength={create?10:1} maxLength={128} autoComplete={create?"new-password":"current-password"}
                  placeholder={create?"At least 10 characters":"Enter your password"} required/>
                <button type="button" aria-label={visible?"Hide password":"Show password"} onClick={()=>setVisible(!visible)}>{visible?"Hide":"Show"}</button>
              </span>
            </div>
            {window.speechSynthesis && <label className="voice-choice"><input type="checkbox" checked={voice} onChange={e=>changeVoice(e.target.checked)}/> Speak my welcome greeting</label>}
            {error && <p className="sg-error" role="alert">{error}</p>}
            <button className="button primary welcome-submit" disabled={busy}>
              <span>{busy?"Please wait…":create?"Create workspace":"Sign in"}</span>
              <Icon name="arrow" size={18}/>
            </button>
          </form>
          <div className="access-switch">
            {!create && <span>New to SalesGenie?</span>}
            <button className="sg-text" disabled={busy} onClick={()=>{speech.stop();setCreate(!create);setError("");setVisible(false);}}>
              {create?"Already have an account? Sign in":"Create an account"}
            </button>
          </div>
        </div>}
    </section>
  </main>;
}
