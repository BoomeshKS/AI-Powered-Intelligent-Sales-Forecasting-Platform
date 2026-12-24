import { useEffect, useId, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Maximize2, X } from "lucide-react";
import "./presentation.css";
import "./chart-palette.css";

const compactINR = new Intl.NumberFormat("en-IN", {
  style: "currency", currency: "INR", notation: "compact", maximumFractionDigits: 1,
});
export const shortMoney = value => compactINR.format(value);
export const monthName = month => new Date(month + "-01T12:00:00").toLocaleDateString("en-IN", {
  month: "short", year: "numeric",
});

// The native modal brings the chart above the sticky navigation, traps focus,
// handles Escape, and restores the user's place in the tour on close.
export function ChartFocus({ title, description, children, actions }) {
  const modal = useRef(null);
  const heading = useId();
  const [presenting, setPresenting] = useState(false);
  function open() {
    setPresenting(true);
    modal.current.showModal();
  }
  return <>
    <button type="button" className="sg-focus-trigger" onClick={open} aria-haspopup="dialog"
      aria-label={"Focus "+title} title="View chart full screen"><Maximize2 aria-hidden="true" size={17}/></button>
    <dialog ref={modal} className="sg-chart-stage" aria-labelledby={heading} onClose={()=>setPresenting(false)}>
      <div className="sg-stage-wrap">
        <header className="sg-stage-head">
          <div><span className="sg-kicker">SalesGenie · Presentation</span><h2 id={heading}>{title}</h2></div>
          <button type="button" onClick={()=>modal.current.close()}><X aria-hidden="true" size={18}/>Exit focus</button>
        </header>
        {presenting && <div className="sg-stage-plot">
          <div className="sg-stage-caption"><p>{description}</p>{actions}</div>
          {children}
        </div>}
      </div>
    </dialog>
  </>;
}

// Keep the detail bubble clear of the viewport edges and scrolling heatmap.
// The referenced values are also present in the controls' accessible names.
function ChartTip({ anchor }) {
  const bubble = useRef(null);
  useLayoutEffect(()=>{
    const box = anchor.getBoundingClientRect();
    const el = bubble.current;
    const left = box.left+(box.width-el.offsetWidth)/2;
    const above = box.top-el.offsetHeight-10;
    el.style.left = Math.max(8,Math.min(innerWidth-el.offsetWidth-8,left))+"px";
    el.style.top = Math.max(8,above>=8 ? above : Math.min(innerHeight-el.offsetHeight-8,box.bottom+10))+"px";
  }, [anchor]);
  const [title,...lines] = anchor.dataset.chartTip.split("\n");
  return createPortal(<div className="sg-chart-tip" aria-hidden="true" ref={bubble}>
    <strong>{title}</strong>
    {lines.map((line,i)=><span key={i}>{line}</span>)}
  </div>, anchor.closest("dialog") || document.body);
}

export function ChartCard({ title, description, children, className = "", actions }) {
  const [anchor,setAnchor] = useState(null);
  const clear = () => setAnchor(null);
  useEffect(()=>{
    if (!anchor) return;
    const dismiss = e => { if (e.key==="Escape") clear(); };
    document.addEventListener("keydown", dismiss);
    document.addEventListener("scroll", clear, true);
    window.addEventListener("resize", clear);
    return ()=>{
      document.removeEventListener("keydown", dismiss);
      document.removeEventListener("scroll", clear, true);
      window.removeEventListener("resize", clear);
    };
  }, [anchor]);
  return <section className={"sg-panel sales-figure " + className}
    onPointerOver={e=>{if(e.pointerType!=="touch") setAnchor(e.target.closest("[data-chart-tip]"));}}
    onPointerLeave={clear} onPointerDown={clear}
    onFocus={e=>{if(e.target.matches(":focus-visible"))setAnchor(e.target.closest("[data-chart-tip]"));}}
    onBlur={clear}>
    <header className="figure-heading">
      <div className="sg-figure-title"><h2>{title}</h2>
        <ChartFocus title={title} description={description} actions={actions}>{children}</ChartFocus>
      </div>
      <p>{description}</p>
      {actions}
    </header>
    {children}
    {anchor?.isConnected && <ChartTip anchor={anchor}/>}
  </section>;
}

export function usePlotWidth() {
  const ref = useRef(null);
  const [width, setWidth] = useState(480);
  const [labelSize, setLabelSize] = useState(13);
  useEffect(() => {
    const element = ref.current;
    if (!element) return;
    const measure = () => {
      setWidth(Math.max(200, element.clientWidth));
      const label = element.querySelector("svg text");
      if (label) setLabelSize(parseFloat(getComputedStyle(label).fontSize));
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  return [ref, width, labelSize];
}

// Leave room for the widest formatted currency label as text size changes.
export function labelWidth(scale, format, labelSize) {
  return Math.ceil(Math.max(...scale.ticks.map(tick=>format(tick).length)) * labelSize * .65);
}

export function axis(values, divisions = 4) {
  let low = 0, high = 0;
  for (const value of values) {
    low = Math.min(low, value);
    high = Math.max(high, value);
  }
  const raw = (high - low || 1) / divisions;
  const magnitude = 10 ** Math.floor(Math.log10(raw));
  const step = ([1, 2, 2.5, 5, 10].find(n => n >= raw / magnitude) || 10) * magnitude;
  const first = Math.floor(low / step);
  const last = Math.max(first + 1, Math.ceil(high / step));
  return { low: first * step, high: last * step, ticks: Array.from({length:last-first+1}, (_, i) => (first+i)*step) };
}
