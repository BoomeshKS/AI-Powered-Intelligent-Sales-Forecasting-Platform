import { useEffect, useRef } from "react";

function setLight(root, progress) {
  // A smooth ramp leaves room for full morning and full night near the edges.
  const x = Math.max(0,Math.min(1,(progress - .09) / .67));
  const night = x*x*(3 - 2*x);
  root.style.setProperty("--night",night.toFixed(3));
  root.style.setProperty("--dusk",(4*night*(1-night)).toFixed(3));
}

export function moveSky(event) {
  if (event.pointerType === "touch" &&
    (!event.target.closest(".sg-cover") || event.target.closest(".eg-deck"))) return;
  setLight(event.currentTarget,event.clientX / window.innerWidth);
}

export function resetSky(event) {
  if (event.pointerType !== "touch") setLight(event.currentTarget,0);
}

// Rasterize once per size. The same constellation fades back in on every pass.
function paintStars(canvas) {
  const context=canvas.getContext("2d");
  if (!context) return;
  const width=canvas.clientWidth, height=canvas.clientHeight;
  const ratio=Math.min(window.devicePixelRatio || 1,2);
  canvas.width=Math.round(width*ratio);
  canvas.height=Math.round(height*ratio);
  context.scale(ratio,ratio);
  let seed=2611;
  const random=()=>((seed=seed*16807%2147483647)/2147483647);
  const density=Math.min(1250,Math.ceil(width*height/740));
  for (let n=0;n<density;n++) {
    const x=random()*width, y=random()*height;
    const intensity=random()**4;
    const radius=.35+intensity*1.05;
    const color=random()>.8 ? "#ffebc4" : "#dbf6ff";
    context.fillStyle=color;
    context.globalAlpha=.28+random()*.7;
    if (intensity>.89) {
      const bloom=context.createRadialGradient(x,y,0,x,y,10);
      bloom.addColorStop(0,"#cdf2ff80");
      bloom.addColorStop(.35,"#8dccff27");
      bloom.addColorStop(1,"#81bcff00");
      context.fillStyle=bloom;
      context.fillRect(x-10,y-10,20,20);
      context.fillStyle=color;
      if (intensity>.94) {
        context.fillRect(x-4,y-.35,8,.7);
        context.fillRect(x-.35,y-4,.7,8);
      }
    }
    context.beginPath();
    context.arc(x,y,radius,0,2*Math.PI);
    context.fill();
  }
}

export default function LoginSky() {
  const stars=useRef(null);
  useEffect(()=>{
    const canvas=stars.current;
    const observer=new ResizeObserver(()=>paintStars(canvas));
    observer.observe(canvas);
    return ()=>observer.disconnect();
  },[]);
  return <div className="login-light" aria-hidden="true">
    <div className="login-sunset"/>
    <div className="login-night"/>
    <canvas className="login-stars" ref={stars}/>
  </div>;
}
