import { useEffect, useRef, useState } from "react";
import { Icon } from "./ui";

export function useResource(load) {
  const [version, setVersion] = useState(0);
  const [result, setResult] = useState({ data: null, error: "", loading: true });
  useEffect(() => {
    let active = true;
    setResult(previous => ({ ...previous, loading: true, error: "" }));
    load().then(data => {
      if (active) setResult({ data, loading: false, error: "" });
    }).catch(error => {
      if (active) setResult(previous => ({ ...previous, loading: false, error: error.message || "Unable to load data." }));
    });
    return () => { active = false; };
  }, [load, version]);
  return { ...result, reload: () => setVersion(value => value + 1) };
}

export function dateLabel(value) {
  if (!value) return "—";
  const utc = /Z$|[+-]\d\d:\d\d$/.test(value) ? value : value + "Z";
  const date = new Date(utc);
  return isNaN(date) ? "—" : date.toLocaleString(undefined, {
    month: "short", day: "numeric", hour: "numeric", minute: "2-digit",
  });
}

export function Notice({ children, retry }) {
  return <div className="m3-notice" role="alert">
    <span>{children}</span>
    {retry && <button type="button" onClick={retry}>Retry</button>}
  </div>;
}

export function Modal({ title, busy, onClose, children }) {
  const ref = useRef(null);
  useEffect(() => {
    const dialog = ref.current;
    dialog.showModal();
    return () => dialog.close();
  }, []);
  return <dialog ref={ref} className="m3 m3-dialog" aria-label={title}
    onCancel={event => { event.preventDefault(); if (!busy) onClose(); }}>
    <header><h2>{title}</h2><button className="m3-icon" aria-label="Close" disabled={busy} onClick={onClose}><Icon name="close"/></button></header>
    {children}
  </dialog>;
}

// Layered sound contours for the meeting artwork. This is illustrative, not audio data.
export function SoundContours() {
  const ref = useRef(null);
  useEffect(() => {
    const canvas = ref.current;
    function draw() {
      const width = canvas.clientWidth, height = canvas.clientHeight;
      if (!width || !height) return;
      const scale = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = width * scale; canvas.height = height * scale;
      const ctx = canvas.getContext("2d");
      if (!ctx) return;
      ctx.scale(scale, scale);
      const color = ctx.createLinearGradient(0, 0, width, 0);
      color.addColorStop(0, "rgba(91,198,158,0)");
      color.addColorStop(.28, "rgba(111,229,192,.55)");
      color.addColorStop(.64, "rgba(189,250,212,.9)");
      color.addColorStop(1, "rgba(160,149,247,.65)");
      ctx.strokeStyle = color;
      ctx.lineWidth = .85;
      for (let index = 0; index < 52; index++) {
        const layer = index / 51;
        ctx.beginPath();
        for (let x = 0; x <= width; x += 2) {
          const t = x / width;
          const envelope = Math.sin(Math.PI * t) ** .8;
          const wave = .23 * Math.sin(9 * t + 2.6 * layer) + .14 * Math.cos(16 * t - layer);
          const y = height * (.55 + envelope * (wave + (layer - .5) * .53));
          if (x === 0) ctx.moveTo(x,y); else ctx.lineTo(x,y);
        }
        ctx.stroke();
      }
    }
    const observer = new ResizeObserver(draw);
    observer.observe(canvas);
    draw();
    return () => observer.disconnect();
  }, []);
  return <canvas className="m3-contours" ref={ref} aria-hidden="true"/>;
}

export function Welcome({ onEnter }) {
  return <section className="m3 m3-welcome">
    <div className="m3-cover"><SoundContours/><div className="m3-cover-copy">
      <span className="m3-cap">SalesGenie AI</span><h1>Sales workspace</h1>
      <p>Review meetings, prepare follow-ups, and sync your contacts.</p>
    </div></div>
    <div className="m3-panel"><h2>Open your workspace</h2><p>This local workspace uses shared access.</p>
      <button className="m3-btn primary" onClick={onEnter}>Enter workspace</button>
    </div>
  </section>;
}

