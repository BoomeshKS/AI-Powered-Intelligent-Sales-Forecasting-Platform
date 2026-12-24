const SIGNALS = [
  { type:"Funding", icon:"$", pattern:/\b(?:raised|raises|secured|closed|announced|completed)\b.{0,80}\b(?:funding|series [a-f]|seed round|capital round|investment round)|\b(?:seed|series [a-f])\s+round\b/i },
  { type:"Hiring", icon:"+", pattern:/\b(?:hiring spike|rapid hiring|hired \d+|hiring \d+|open roles|new roles|scaling (?:the )?team|expanding (?:the )?team|hiring for)\b/i },
  { type:"Product launch", icon:"✦", pattern:/\b(?:launched|launching|released|unveiled|introduced|rolled out)\b.{0,70}\b(?:new )?(?:product|platform|service|feature|solution)\b|\b(?:new product|product launch|platform launch)\b/i },
];

export function detectNoteSignals(leads = []) {
  return leads.flatMap((lead) => (lead.notes || "").split(/(?<=[.!?])\s+|\n+/).map((text) => text.trim()).filter(Boolean).flatMap((text, index) => {
    const speculative=/\b(?:not|never|paused|postponed|delayed|planning to|plans to|will|might|may)\b.{0,35}\b(?:raise|funding|hire|hiring|launch|release)\b/i.test(text);
    const match=speculative?null:SIGNALS.find((signal)=>signal.pattern.test(text));
    return match?[{id:`${lead.lead_id}-${index}-${match.type}`,leadId:lead.lead_id,company:lead.company_name,leadScore:lead.latest_score,priority:lead.latest_priority,type:match.type,icon:match.icon,text:text.replace(/[.!?]+$/,""),source:"Prospect notes",verification:"Unverified",freshness:"Undated"}]:[];
  }));
}
