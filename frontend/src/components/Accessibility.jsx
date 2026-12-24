import { createContext, useContext, useEffect, useLayoutEffect, useState } from "react";
import { Minus, Plus, RotateCcw, Mic } from "lucide-react";
import { Modal } from "./WorkspaceUI";

const key = "salesgenie-text-size";
const sizes = [90, 100, 110, 120, 130, 140, 150];
const TextContext = createContext(null);
export const useTextSize = () => useContext(TextContext);

function readSize() {
  try {
    const size = Number(localStorage.getItem(key));
    if (sizes.includes(size)) return size;
  } catch { /* Browser storage can be disabled. */ }
  return 100;
}

export function TextSizeProvider({children}) {
  const [size, setSize] = useState(readSize);
  useLayoutEffect(() => {
    // Percentages preserve a reader's browser default and compose with browser zoom.
    const root = document.documentElement;
    root.style.fontSize = size + "%";
    root.dataset.textSize = size;
    root.classList.toggle("sg-large-type", size >= 120);
    root.classList.toggle("sg-largest-type", size >= 140);
    try { localStorage.setItem(key, String(size)); } catch { /* Use the in-memory setting. */ }
  }, [size]);
  useEffect(() => {
    const sync = event => { if (event.key === key) setSize(readSize()); };
    window.addEventListener("storage", sync);
    return () => window.removeEventListener("storage", sync);
  }, []);

  function adjust(action) {
    setSize(current => {
      if (action === "reset") return 100;
      return sizes[sizes.indexOf(current) + (action === "increase" ? 1 : -1)] ?? current;
    });
  }
  return <TextContext.Provider value={{size,adjust}}>{children}</TextContext.Provider>;
}

function SizeControls() {
  const {size,adjust} = useTextSize();
  return <div className="sg-size-control">
    <div role="group" aria-label="Text size">
      <button type="button" aria-label="Decrease text size" disabled={size===sizes[0]} onClick={()=>adjust("decrease")}><Minus size={18}/></button>
      <output aria-label="Current text size">{size}%</output>
      <button type="button" aria-label="Increase text size" disabled={size===sizes.at(-1)} onClick={()=>adjust("increase")}><Plus size={18}/></button>
    </div>
    <button type="button" className="sg-default-size" disabled={size===100} onClick={()=>adjust("reset")}><RotateCcw size={15}/>Reset</button>
  </div>;
}

export function SizeButton({onOpen}) {
  const [open,setOpen] = useState(false);
  return <>
    <button type="button" className="sg-size-trigger" title="Text size" aria-label="Text size" aria-haspopup="dialog"
      onClick={()=>{onOpen?.();setOpen(true);}}>Aa</button>
    {open && <Modal title="Text size" onClose={()=>setOpen(false)}>
      <section className="sg-size-panel">
        <p>Choose a comfortable size for this browser.</p>
        <SizeControls/>
        <button className="m3-btn primary" onClick={()=>setOpen(false)}>Done</button>
      </section>
    </Modal>}
  </>;
}

export function AccessibilitySettings() {
  return <section className="settings-section card sg-access-settings" aria-label="Accessibility">
    <h2>Accessibility</h2>
    <div><div><strong>Text size</strong><p>Applies across SalesGenie in this browser.</p></div><SizeControls/></div>
    <div><div><strong>Voice access</strong><p>Navigate, search and change text size by voice or keyboard.</p></div>
      <button className="button secondary" type="button" onClick={()=>window.dispatchEvent(new Event("sg-open-voice"))}>
        <Mic size={17}/>Voice access
      </button>
    </div>
  </section>;
}
