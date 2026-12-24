import { useState } from "react";
import { Icon } from "../../components/ui";
import { money, pct, day } from "../../components/charts/RevenueChart";
import MotionHero from "../../components/MotionHero";
import { TeamStack } from "../../components/Portrait";
import { useDaypart } from "../../components/WorkspaceMotion";

export default function DailyBriefing({report:r,catalog,user,onNavigate,openLead,drill}) {
  const [topic,setTopic]=useState("products");
  const daypart=useDaypart();
  const product=r.products[0];
  const productName=catalog.products.find(p=>p.sku===product?.name)?.name||product?.name;
  const rep=r.reps[0], task=r.tasks[0], opportunity=r.attention[0];
  const summaries={
    products:product ? ["Leading product",productName,money(product.revenue),()=>drill("sku",product.name)] :
       ["Sales records","Import transactions","",()=>onNavigate("records")],
    follow:task ? ["Due "+day(task.due),task.title,"",()=>openLead(task.lead_id)] :
       opportunity ? ["Next opportunity",opportunity.title,opportunity.action,()=>openLead(opportunity.lead_id)] :
       ["All caught up","Explore leads","",()=>onNavigate("leads")],
    team:rep ? ["Top representative",rep.name,money(rep.revenue),()=>drill("rep",rep.name)] :
       ["Team performance","Add a target","",()=>onNavigate("performance")],
    sales:["Prior period",money(r.previous.revenue),Number(r.previous.revenue)>0 ? pct((r.summary.revenue-r.previous.revenue)/r.previous.revenue)+" change" : "Compare periods",()=>onNavigate("records")]
  };
  const [title,value,sub,go]=summaries[topic];
  return <div className="sg-daily">
    <MotionHero className="sg-brief compass-brief">
      <div className="sg-briefing-copy">
        <span className="sg-kicker">Daily briefing · Good {daypart}, {user.name.trim().split(/\s+/)[0]}</span>
        <h2 className="brief-total reveal-mask"><span className="reveal-line"><span className="brief-paint">{money(r.summary.revenue)}</span></span></h2>
        <p>{r.summary.lines?"Net sales across "+r.summary.lines+" transaction lines.":"Import your first sales file to start tracking revenue."} {task?r.tasks.length+(r.tasks.length===20?"+":"")+" follow-up"+(r.tasks.length===1?"":"s")+" due for review.":"No follow-ups due."}</p>
      </div>
    </MotionHero>
    <div className="sg-brief-bar">
      <div className="sg-topics" role="group" aria-label="Briefing topic">
        {[["products","Products","product"],["follow","Follow-ups","tasks"],["sales","Sales","chart"],["team","Team","users"]].map(([id,label,icon])=>
          <button key={id} aria-pressed={id===topic} onClick={()=>setTopic(id)}><Icon name={icon} size={16}/>{label}</button>)}
      </div>
      <button className="sg-highlight" onClick={go} aria-live="polite">
        {topic==="team" && <TeamStack rows={r.reps} demo={user.demo}/>}
        <span key={topic}><small>{title}</small><strong>{value}{sub?" · "+sub:""}</strong></span>
        <Icon name="arrow" size={17}/>
      </button>
    </div>
  </div>;
}
