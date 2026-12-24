import { useEffect, useRef } from "react";

const TAU = 2 * Math.PI;
// Sample a toroidal coil once. Scrolling rotates the model.
const surface = Array.from({length: 144}, (_, i) => {
  const u = TAU * i / 144;
  return Array.from({length: 32}, (_, j) => {
    const v = TAU * j / 32;
    const tube = .36 + .10 * Math.cos(3*u + 2*v);
    const radius = .69 + tube * Math.cos(v);
    return [radius*Math.cos(u), tube*Math.sin(v) + .18*Math.sin(2*u), radius*Math.sin(u), i%12===0];
  });
}).flat();

export default function RevenueCompass() {
  const canvas = useRef(null);
  useEffect(() => {
    const el=canvas.current, ctx=el.getContext("2d");
    if (!ctx) return;
    const stage=el.parentElement;
    const dashboard=stage.closest(".sg-desk");
    const topbar=dashboard.closest(".main-shell").querySelector(".topbar");
    const mobileNav=dashboard.closest(".app-shell").querySelector(".m3-mobile-nav");
    const preference=matchMedia("(prefers-reduced-motion: reduce)");
    let frame=0, lastView="";
    const tones=Array.from({length:64},(_,i)=>{
      const light=i/63;
      return "rgb("+Math.round(28+132*light)+" "+Math.round(112+121*light)+" "+Math.round(98+91*light)+")";
    });
    function paint() {
      frame=0;
      const rect=el.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      const w=rect.width, h=rect.height, dpr=Math.min(devicePixelRatio||1,2);
      const pw=Math.round(w*dpr), ph=Math.round(h*dpr);
      if(el.width!==pw || el.height!==ph){el.width=pw;el.height=ph;}
      ctx.setTransform(dpr,0,0,dpr,0,0);
      const bounds=dashboard.getBoundingClientRect();
      const viewportBottom=innerHeight-mobileNav.offsetHeight;
      stage.style.left=(bounds.left+bounds.width/2)+"px";
      stage.style.top=((topbar.offsetHeight+viewportBottom)/2)+"px";
      const remaining=bounds.bottom-innerHeight;
      const fade=Math.max(0,Math.min(1,remaining/Math.max(h,1)));
      stage.style.setProperty("--orb-fade",String(fade));
      if (!fade) return;
      const angle=preference.matches ? 0 : window.scrollY*.004;
      const yaw=.4 + angle;
      const pitch=.64 + Math.sin(angle*.75)*.42;
      const view=[pw,ph,yaw,pitch].join(",");
      if(view===lastView)return;
      lastView=view;
      ctx.clearRect(0,0,w,h);
      const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
      const size=Math.min(w,h)*.41;
      const dots=surface.map(([x,y,z,seam])=>{
        const a=x*cy-z*sy, b=z*cy+x*sy;
        return [a,y*cp-b*sp,b*cp+y*sp,seam];
      }).sort((a,b)=>a[2]-b[2]);
      for(const [x,y,z,seam] of dots){
        const light=Math.max(0,Math.min(1,.46+.39*z-.23*y-.12*x));
        const zoom=3.9/(3.9-z*.35);
        ctx.fillStyle=seam ? "#c0ce72" : tones[Math.round(light*63)];
        ctx.beginPath();
        ctx.arc(w/2+x*size*zoom,h/2+y*size*zoom,Math.max(.66,size*.012)*(seam?1.22:1)*zoom,0,TAU);
        ctx.fill();
      }
    }
    function schedule() {
      if (!frame) frame=requestAnimationFrame(paint);
    }
    const resize=new ResizeObserver(schedule);
    resize.observe(el);
    resize.observe(dashboard);
    resize.observe(topbar);
    resize.observe(mobileNav);
    window.addEventListener("scroll",schedule,{passive:true});
    window.addEventListener("resize",schedule);
    preference.addEventListener("change",schedule);
    schedule();
    return ()=>{
      resize.disconnect();
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll",schedule);
      window.removeEventListener("resize",schedule);
      preference.removeEventListener("change",schedule);
    };
  },[]);
  return <div className="revenue-sculpture" aria-hidden="true"><canvas ref={canvas}/></div>;
}
