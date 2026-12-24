import * as Avatar from "@radix-ui/react-avatar";
import teamPhoto from "../assets/demo-team.jpg";

const demoTeam = ["Mira Shah","Asha Iyer","Dev Rao"];

export default function Portrait({name, demo, owner=false, className=""}) {
  // The demo image is a horizontal strip with three equal portraits.
  const index = demo ? (owner ? 0 : demoTeam.indexOf(name)) : -1;
  const initials = name.trim().split(/\s+/).slice(0,2).map(n=>n[0]).join("").toUpperCase();
  return <Avatar.Root className={"sg-person "+className} aria-hidden="true">
    {index>=0 && <Avatar.Image alt="" className="sg-person-image" src={teamPhoto} style={{objectPosition:index*50+"% center"}}/>}
    <Avatar.Fallback>{initials}</Avatar.Fallback>
  </Avatar.Root>;
}

export function TeamStack({rows,demo}) {
  const names=rows.slice(0,3).map(r=>r.name);
  return <span className="sg-stack" title={names.join(", ")} aria-hidden="true">
    {names.map(name=><Portrait name={name} demo={demo} key={name}/>)}
    {rows.length>3 && <span>+{rows.length-3}</span>}
  </span>;
}
