import { useEffect, useState } from "react";

const cards = ".sg-panel, .card, .m3-panel, .m3-cover";

function currentLight(){
  const hour = new Date().getHours();
  return hour < 12 ? "morning" : hour < 18 ? "afternoon" : "evening";
}

export function useDaypart() {
  const [part,setPart] = useState(currentLight);
  useEffect(()=>{
    const update = ()=>setPart(currentLight());
    const clock = window.setInterval(update,60000);
    document.addEventListener("visibilitychange",update);
    return ()=>{
      clearInterval(clock);
      document.removeEventListener("visibilitychange",update);
    };
  },[]);
  return part;
}

export default function WorkspaceMotion() {
  const light=useDaypart();
  useEffect(()=>{document.documentElement.dataset.daypart=light;},[light]);

  useEffect(()=>{
    const enabled=matchMedia("(prefers-reduced-motion:no-preference) and (hover:hover) and (pointer:fine)");
    let button=null;
    function reset(){
      button?.style.removeProperty("translate");
      button=null;
    }
    function move(e) {
      const next=e.target.closest?.("[data-magnet]:enabled");
      if (next!==button) reset();
      if(!next || !enabled.matches)return;
      button=next;
      const r=button.getBoundingClientRect();
      const dx=(e.clientX-r.left)/r.width-.5, dy=(e.clientY-r.top)/r.height-.5;
      button.style.translate=(dx*6)+"px "+(dy*5)+"px";
    }
    document.addEventListener("pointermove",move,{passive:true});
    document.addEventListener("pointerout",reset);
    enabled.addEventListener("change",reset);
    return ()=>{
      reset();
      document.removeEventListener("pointermove",move);
      document.removeEventListener("pointerout",reset);
      enabled.removeEventListener("change",reset);
    };
  },[]);
  useEffect(() => {
    const root = document.getElementById("root");
    const preference = window.matchMedia("(prefers-reduced-motion: reduce)");
    if (!window.IntersectionObserver || !window.MutationObserver || !Element.prototype.animate) return;
    const seen = new WeakSet();
    const running = new Set();
    const observer = new IntersectionObserver(entries => {
      for (const {target, isIntersecting} of entries) {
        if (!isIntersecting) continue;
        observer.unobserve(target);
        if (preference.matches || seen.has(target)) continue;
        seen.add(target);
        const animation = target.animate([
          {opacity: .42, transform: "translateY(13px)"},
          {opacity: 1, transform: "translateY(0)"},
        ], {duration: 300, easing: "cubic-bezier(.2,.7,.2,1)"});
        running.add(animation);
        animation.finished.then(() => running.delete(animation), () => running.delete(animation));
      }
    }, {rootMargin: "0px 0px -2% 0px"});

    function watch(element) {
      if (element.matches(cards) && element.closest(".page-content") && !element.parentElement?.closest(cards) && !seen.has(element))
        observer.observe(element);
    }
    function visit(node, callback) {
      if (!(node instanceof Element)) return;
      if (node.matches(cards)) callback(node);
      node.querySelectorAll(cards).forEach(callback);
    }
    const mutations = new MutationObserver(records => {
      for (const record of records) {
        record.removedNodes.forEach(node => visit(node, element => observer.unobserve(element)));
        record.addedNodes.forEach(node => visit(node, watch));
      }
    });
    function applyPreference() {
      mutations.disconnect();
      observer.disconnect();
      for (const animation of running) animation.cancel();
      if (!preference.matches) {
        visit(root, watch);
        mutations.observe(root, {childList:true, subtree:true});
      }
    }
    applyPreference();
    preference.addEventListener("change",applyPreference);
    return () => {
      preference.removeEventListener("change",applyPreference);
      mutations.disconnect();
      observer.disconnect();
      for (const animation of running) animation.cancel();
    };
  }, []);
  return null;
}
