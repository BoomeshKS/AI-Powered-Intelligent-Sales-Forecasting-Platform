import { useEffect, useRef, useState } from "react";

const chapters=["Products","Sales mix","Representatives","Sales and profit","Monthly sales"];
const motion=()=>matchMedia("(prefers-reduced-motion: reduce)").matches?"instant":"smooth";

export default function ChartTour({enabled,onToggle,children}) {
  const section=useRef(null), gallery=useRef(null), switcher=useRef(null);
  const [active,setActive]=useState(0);
  useEffect(()=>{
    if(!enabled)return;
    const root=section.current, cards=Array.from(gallery.current.children);
    let frame=0;
    function update(){
      frame=0;
      const anchor=Math.max(parseFloat(getComputedStyle(cards[0]).scrollMarginTop)+24, innerHeight*.24);
      const tops=cards.map(card=>card.getBoundingClientRect().top);
      let index=0;
      while(index+1<tops.length && tops[index+1]<=anchor)index++;
      const fraction=index===tops.length-1?0:Math.max(0,Math.min(1,(anchor-tops[index])/(tops[index+1]-tops[index]||1)));
      root.style.setProperty("--tour-progress",String((index+fraction)/(tops.length-1)));
      setActive(index);
    }
    function schedule(){if(!frame)frame=requestAnimationFrame(update);}
    const resize=new ResizeObserver(schedule);resize.observe(gallery.current);
    window.addEventListener("scroll",schedule,{passive:true});
    window.addEventListener("resize",schedule);
    switcher.current.focus({preventScroll:true});
    root.scrollIntoView({behavior:motion(),block:"start"});schedule();
    return ()=>{resize.disconnect();window.removeEventListener("scroll",schedule);window.removeEventListener("resize",schedule);cancelAnimationFrame(frame);};
  },[enabled]);
  function jump(index){
    const card=gallery.current.children[index];
    const heading=card.querySelector("h2");
    heading.tabIndex=-1;heading.focus({preventScroll:true});
    card.scrollIntoView({behavior:motion(),block:"start"});
  }
  return <section className={"chart-explorer"+(enabled?" touring":"")} ref={section} aria-label="Sales chart explorer">
    <header className="explorer-head"><h2>Sales breakdown</h2>
      <button ref={switcher} type="button" className="explorer-toggle" aria-pressed={enabled} onClick={()=>onToggle(!enabled)}>{enabled?"Back to grid":"Start chart tour"} <span aria-hidden="true">{enabled?"▦":"↗"}</span></button>
    </header>
    <div className="explorer-body">
      {enabled&&<nav className="tour-guide" aria-label="Chart chapters">
        <strong>Chart tour</strong><small>{active+1} of {chapters.length}</small>
        <div className="tour-track" aria-hidden="true"><i/></div>
        <ol>{chapters.map((title,i)=><li key={title}><button aria-current={active===i?"step":undefined} onClick={()=>jump(i)}>{title}</button></li>)}</ol>
        <select aria-label="Jump to chart" value={active} onChange={e=>jump(Number(e.target.value))}>{chapters.map((title,i)=><option value={i} key={title}>{title}</option>)}</select>
      </nav>}
      <div ref={gallery} className="sales-gallery">{children}</div>
    </div>
  </section>;
}
