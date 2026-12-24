import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import * as Dialog from "@radix-ui/react-dialog";
import { ArrowRight, Mic, Square, X } from "lucide-react";
import { microphoneProblem, parseCommand, voicePages } from "../services/voiceCommands";
import "./voice-access.css";

const examples = [
  "Open leads", "Sales forecasting", "Larger text", "Smaller text", "Reset text size",
  "Scroll down", "Go to top", "Dark mode", "Show charts", "Start chart tour",
  "Search for Atlas", "Open settings",
];
const modalSelector = 'dialog[open], [role="dialog"]:not(.sg-voice-panel), [role="alertdialog"]';
const motion = () => matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth";

export default function VoiceAccess({ onNavigate, onTextSize, onTheme, onSearch, onOpen }) {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const supported = Boolean(Recognition && window.isSecureContext);
  const [open, setOpen] = useState(false);
  const [language, setLanguage] = useState("en-IN");
  const [typed, setTyped] = useState("");
  const [error, setError] = useState("");
  const [listening, setListening] = useState(false);
  const [message, setMessage] = useState("");
  const run = useRef(null);
  const trigger = useRef(null);
  const pending = useRef(null);
  const chartWait = useRef(null);
  const latest = useRef({});
  latest.current = { onNavigate, onTextSize, onTheme, onSearch, onOpen };

  function stop(note = "") {
    run.current?.dispose();
    setListening(false);
    setMessage(note);
  }

  function showHelp(problem = "") {
    stop();
    latest.current.onOpen?.();
    setTyped("");
    setError(problem);
    setOpen(true);
  }

  useEffect(() => {
    const show = () => showHelp();
    window.addEventListener("sg-open-voice", show);
    return () => {
      window.removeEventListener("sg-open-voice", show);
      run.current?.dispose();
      chartWait.current?.();
    };
  }, []);

  useEffect(() => {
    if (!message || listening) return;
    const timer = setTimeout(() => setMessage(""), 3600);
    return () => clearTimeout(timer);
  }, [message, listening]);

  function charts(command) {
    const startTour = command.type === "tour" && command.value;
    const endTour = command.type === "tour" && !command.value;
    const findCharts = () => {
      const area = document.querySelector(".chart-explorer");
      if (!area) return false;
      const tour = area.querySelector("button.explorer-toggle");
      if (command.type === "tour" && tour && tour.getAttribute("aria-pressed") !== String(command.value)) {
        tour.click();
      }
      area.scrollIntoView({ block: "start", behavior: motion() });
      setMessage(startTour ? "Chart tour" : "Sales breakdown");
      return true;
    };
    if (findCharts()) return;
    if (endTour) { setMessage("No chart tour is running."); return; }
    latest.current.onNavigate("command");
    setMessage("Opening sales charts…");
    // Wait for the report, and disconnect as soon as a new action supersedes this one.
    const observer = new MutationObserver(() => {
      if (location.pathname !== "/command" || findCharts()) clear();
    });
    const timer = setTimeout(() => { clear(); setMessage("No charts available for this selection."); }, 6000);
    function clear() {
      observer.disconnect();
      clearTimeout(timer);
      chartWait.current = null;
    }
    chartWait.current = clear;
    observer.observe(document.querySelector(".page-content") || document.body, { childList: true, subtree: true });
  }

  function perform(command) {
    chartWait.current?.();
    const { value } = command;
    const actions = latest.current;
    switch (command.type) {
      case "stop": stop("Voice access stopped."); break;
      case "help": showHelp(); break;
      case "page":
        actions.onNavigate(value);
        setMessage(command.label);
        break;
      case "size":
        actions.onTextSize(value);
        setMessage({ increase:"Larger text", decrease:"Smaller text", reset:"Default text size" }[value]);
        break;
      case "theme":
        actions.onTheme(value);
        setMessage({ dark:"Dark theme", light:"Light theme", system:"System theme" }[value]);
        break;
      case "search": stop(); actions.onSearch(value); break;
      case "charts":
      case "tour": charts(command); break;
      case "scroll": {
        const step = Math.round(innerHeight * .68);
        const positions = { up:scrollY-step, down:scrollY+step, top:0, bottom:document.documentElement.scrollHeight };
        window.scrollTo({ top:positions[value], behavior:motion() });
        setMessage({ up:"Scroll up", down:"Scroll down", top:"Top of page", bottom:"End of page" }[value]);
        break;
      }
    }
  }

  function submit(text) {
    const command = parseCommand(text);
    if (!command) {
      setError("Command not recognized. Try an example below.");
      return;
    }
    pending.current = command;
    setOpen(false);
  }

  useEffect(() => {
    if (open || !pending.current) return;
    const command = pending.current;
    pending.current = null;
    perform(command);
  }, [open]);

  function listen() {
    if (!supported || run.current) return;
    let speech;
    try {
      speech = new Recognition();
      speech.lang = language;
      speech.continuous = true;
      speech.interimResults = false;
    } catch {
      setError(microphoneProblem());
      return;
    }
    let timeout;
    const resetTimeout = () => {
      clearTimeout(timeout);
      timeout = setTimeout(() => stop("Voice access timed out."), 45000);
    };
    const stopIfHidden = () => { if (document.hidden) stop(); };
    const stopOnEscape = e => { if (e.key === "Escape") stop("Voice access stopped."); };
    const stopOnInput = e => {
      if (e.target.matches("input,textarea,[contenteditable=true]")) stop();
    };
    const leave = () => stop();
    const modalWatch = new MutationObserver(() => {
      if (document.querySelector(modalSelector)) stop();
    });
    const dispose = () => {
      clearTimeout(timeout);
      modalWatch.disconnect();
      document.removeEventListener("visibilitychange", stopIfHidden);
      document.removeEventListener("keydown", stopOnEscape);
      document.removeEventListener("focusin", stopOnInput);
      window.removeEventListener("pagehide", leave);
      window.removeEventListener("popstate", leave);
      speech.onstart = speech.onresult = speech.onend = speech.onerror = null;
      run.current = null;
      try { speech.abort(); } catch { /* The browser already ended recognition. */ }
    };
    run.current = { dispose, speech };
    speech.onstart = () => {
      if (run.current?.speech === speech) setMessage("Say a command");
    };
    speech.onend = () => {
      if (run.current?.speech === speech) stop("Voice session ended.");
    };
    speech.onerror = event => {
      if (run.current?.speech === speech) showHelp(microphoneProblem(event.error));
    };
    speech.onresult = event => {
      for (let i=event.resultIndex ?? 0; i<event.results.length; i++) {
        if (run.current?.speech !== speech || document.hidden || document.querySelector(modalSelector)) break;
        const result=event.results[i];
        if (result.isFinal === false) continue;
        const command=parseCommand(result[0].transcript);
        if (!command) { setMessage("Try “Help” for commands."); continue; }
        resetTimeout();
        perform(command);
      }
    };
    setError("");
    setTyped("");
    setOpen(false);
    setListening(true);
    setMessage("Starting microphone…");
    resetTimeout();
    document.addEventListener("visibilitychange", stopIfHidden);
    document.addEventListener("keydown", stopOnEscape);
    document.addEventListener("focusin", stopOnInput);
    window.addEventListener("pagehide", leave);
    window.addEventListener("popstate", leave);
    // Do not keep listening behind a private form or dialog.
    modalWatch.observe(document.body, { subtree:true, childList:true, attributes:true, attributeFilter:["open","role"] });
    window.speechSynthesis?.cancel();
    try { speech.start(); }
    catch (e) { showHelp(microphoneProblem(e.name === "NotAllowedError" ? "not-allowed" : "")); }
  }

  return <>
    <button type="button" className="sg-voice-trigger" ref={trigger}
      aria-label={listening?"Stop listening":"Voice access"} title={listening?"Stop listening":"Voice access"}
      aria-pressed={listening} aria-haspopup={listening?undefined:"dialog"}
      onClick={()=>listening?stop("Voice access stopped."):showHelp()}>
      {listening?<Square size={15} fill="currentColor" aria-hidden="true"/>:<Mic size={18} aria-hidden="true"/>}
    </button>
    <Dialog.Root open={open} onOpenChange={setOpen}>
      <Dialog.Portal>
        <Dialog.Overlay className="sg-voice-shade"/>
        <Dialog.Content className="sg-voice-panel" onCloseAutoFocus={e=>{
          e.preventDefault();
          if (!document.querySelector(".sg-search-dialog")) trigger.current?.focus({preventScroll:true});
        }}>
          <header>
            <Mic size={22} aria-hidden="true"/>
            <Dialog.Title>Voice access</Dialog.Title>
            <Dialog.Close aria-label="Close voice access"><X size={19} aria-hidden="true"/></Dialog.Close>
          </header>
          <Dialog.Description>
            {supported
              ? "Start listening and say one command at a time. Your browser may send speech to its recognition provider."
              : window.isSecureContext
                ? "Speech recognition is unavailable here. Try Chrome or Edge, or type a command below."
                : "The microphone needs HTTPS or localhost. You can still type a command."}
          </Dialog.Description>
          {supported && <>
            <div className="sg-voice-start">
              <label>Speech language
                <select value={language} onChange={e=>setLanguage(e.target.value)}>
                  <option value="en-IN">English (India)</option>
                  <option value="en-US">English (US)</option>
                </select>
              </label>
              <button className="button primary" type="button" onClick={listen}>
                <Mic size={18} aria-hidden="true"/>Start listening
              </button>
            </div>
            <p>Say “Stop listening” or press Esc to stop. Listening ends after 45 seconds without a recognized command.</p>
          </>}
          {error && <p className="sg-voice-problem" role="alert">{error}</p>}
          <form onSubmit={e=>{e.preventDefault();submit(typed);}}>
            <label>Type a command
              <input value={typed} maxLength={300} placeholder="Open leads" autoComplete="off"
                onChange={e=>{setTyped(e.target.value);setError("");}}/>
            </label>
            <button type="submit" className="button primary" aria-label="Run command" disabled={!typed.trim()}>
              <ArrowRight aria-hidden="true" size={19}/>
            </button>
          </form>
          <h3>Try a command</h3>
          <div className="sg-voice-examples">{examples.map(name=>
            <button type="button" key={name} onClick={()=>submit(name)}>{name}</button>
          )}</div>
          <details><summary>All destinations</summary><p>Say “Open” followed by a page name.</p>
            <div className="sg-voice-examples">{voicePages.map(name=>
              <button type="button" key={name} onClick={()=>submit("Open "+name)}>{name}</button>
            )}</div>
          </details>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
    {(listening || message) && createPortal(<div className="sg-voice-status">
      {listening && <Mic size={18} aria-hidden="true"/>}
      <span role="status">{listening && <b>Voice access · </b>}{message}</span>
      {listening && <button type="button" onClick={()=>stop("Voice access stopped.")}>Stop</button>}
    </div>, document.body)}
  </>;
}
