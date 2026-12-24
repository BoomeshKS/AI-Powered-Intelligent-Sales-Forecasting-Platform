import { useEffect, useMemo, useState } from "react";
import { api } from "../api";

const SPAM = ["free", "guarantee", "act now", "limited time", "urgent", "100%", "click here", "no obligation", "winner", "risk-free", "buy now"];
const wordCount = (text) => (text.match(/\b[\w'-]+\b/g) || []).length;

function qualityReport(subject, body, lead) {
  const words = wordCount(body);
  const combined = `${subject} ${body}`.toLowerCase();
  const spam = SPAM.filter((term) => combined.includes(term));
  const personalized = Boolean((lead?.contact_name && body.toLowerCase().includes(lead.contact_name.split(" ")[0].toLowerCase())) || (lead?.company_name && combined.includes(lead.company_name.toLowerCase())));
  const sentences = (body.match(/[.!?]+/g) || []).length || 1;
  const syllables = (body.toLowerCase().match(/[aeiouy]{1,2}/g) || []).length;
  const ease = Math.max(0, Math.min(100, Math.round(206.835 - 1.015 * (words / sentences) - 84.6 * (syllables / Math.max(words, 1)))));
  const hasCta = /\b(call|chat|demo|minutes|meeting|reply|connect|talk|walkthrough|time)\b/i.test(body);
  const score = Math.max(0, 100 - (words >= 40 && words <= 160 ? 0 : 20) - (personalized ? 0 : 25) - (hasCta ? 0 : 25) - (subject.length >= 3 && subject.length <= 70 ? 0 : 10) - 10 * spam.length - (ease < 45 ? 10 : 0));
  const personalization = lead?.contact_name && body.toLowerCase().includes(lead.contact_name.split(" ")[0].toLowerCase()) ? "Strong" : personalized ? "Company-level" : "Low";
  const suggestions = [];
  if (words < 40) suggestions.push(`Draft is short at ${words} words. Add one useful, specific reason for reaching out.`);
  if (words > 160) suggestions.push(`Trim the ${words}-word draft to 160 words or fewer.`);
  if (!personalized) suggestions.push("Add the contact's first name or a company-specific detail.");
  if (!hasCta) suggestions.push("End with one clear, low-friction question or call to action.");
  if (subject.length < 3 || subject.length > 70) suggestions.push("Keep the subject between 3 and 70 characters.");
  if (spam.length) suggestions.push(`Review spam-trigger wording: ${spam.join(", ")}.`);
  if (ease < 45) suggestions.push("Simplify long sentences to make the message easier to scan.");
  return { score, words, spam, personalized, personalization, hasCta, ease, suggestions };
}

function signalsFromNotes(notes = "") {
  const sentences = notes.split(/(?<=[.!?])\s+|\n+/).map((sentence) => sentence.trim()).filter(Boolean);
  const tests = [
    { type: "Funding", icon: "$", re: /\b(?:raised|raises|secured|closed|announced|completed)\b.{0,65}\b(?:funding|series [a-f]|seed round|capital round|investment round)|\b(?:seed|series [a-f])\s+round\b/i },
    { type: "Hiring", icon: "+", re: /\b(?:hiring spike|rapid hiring|hired \d+|hiring \d+|open roles|new roles|scaling (?:the )?team|expanding (?:the )?team|hiring for)\b/i },
    { type: "Product launch", icon: "✦", re: /\b(?:launched|launching|released|unveiled|introduced|rolled out)\b.{0,65}\b(?:new )?(?:product|platform|service|feature|solution)\b|\b(?:new product|product launch|platform launch)\b/i },
  ];
  return sentences.flatMap((sentence) => {
    const speculative = /\b(?:not|never|paused|postponed|delayed|planning to|plans to|will|might|may)\b.{0,35}\b(?:raise|funding|hire|hiring|launch|release)\b/i.test(sentence);
    const match = speculative ? null : tests.find(({ re }) => re.test(sentence));
    return match ? [{ ...match, text: sentence.replace(/[.!?]+$/, "") }] : [];
  }).slice(0, 4);
}

function MiniMeter({ score }) { return <div className="quality-meter"><i style={{ width: `${score}%` }} /></div>; }

export default function OutreachWorkspace({ lead, onNotify, onRefresh }) {
  const [tone, setTone] = useState("professional");
  const [goal, setGoal] = useState("intro");
  const [chosenSignal, setChosenSignal] = useState("");
  const [campaign, setCampaign] = useState(null);
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [busy, setBusy] = useState(false);
  const [engagement, setEngagement] = useState(null);
  const [recommendation, setRecommendation] = useState(null);
  const signals = useMemo(() => signalsFromNotes(lead?.notes), [lead?.notes]);
  const quality = useMemo(() => qualityReport(subject, body, lead), [subject, body, lead]);

  useEffect(() => {
    setCampaign(null); setSubject(""); setBody(""); setChosenSignal(""); setEngagement(null); setRecommendation(null);
    if (!lead) return;
    let current = true;
    api.outreachCampaigns(lead.lead_id).then((items) => {
      if (!current) return;
      const draft = items.find((item) => item.campaign_status === "Draft");
      if (draft) { setCampaign(draft); setSubject(draft.email_subject || ""); setBody(draft.email_content || ""); }
    }).catch((error) => onNotify(`Could not restore saved drafts. ${error.message}`, true));
    return () => { current = false; };
  }, [lead?.lead_id]);

  async function loadFollowUp() {
    if (!lead) return;
    try { const [e, r] = await Promise.all([api.engagement(lead.lead_id), api.recommendation(lead.lead_id)]); setEngagement(e); setRecommendation(r); }
    catch (error) { onNotify(`Could not load engagement details. ${error.message}`, true); }
  }

  useEffect(() => { loadFollowUp(); }, [lead?.lead_id]);

  async function generate() {
    if (!lead) return;
    setBusy(true);
    try {
      const created = await api.generateOutreach(lead.lead_id, { tone, goal, ...(chosenSignal ? { trigger_event: chosenSignal } : {}) });
      setCampaign(created); setSubject(created.email_subject || ""); setBody(created.email_content || "");
      onNotify("Personalized draft generated");
    } catch (error) { onNotify(`Could not generate draft. ${error.message}`, true); }
    finally { setBusy(false); }
  }

  async function saveDraft() {
    if (!campaign || campaign.campaign_status !== "Draft") return;
    setBusy(true);
    try { const saved = await api.editOutreach(campaign.campaign_id, { email_subject: subject, email_content: body }); setCampaign(saved); onNotify("Draft saved"); }
    catch (error) { onNotify(`Could not save draft. ${error.message}`, true); }
    finally { setBusy(false); }
  }

  async function send() {
    if (!campaign || campaign.campaign_status !== "Draft") return;
    setBusy(true);
    try {
      const saved = await api.editOutreach(campaign.campaign_id, { email_subject: subject, email_content: body });
      const sent = await api.sendOutreach(saved.campaign_id); setCampaign(sent);
      onNotify(sent.delivery === "smtp" ? "Email sent successfully" : "Marked as sent (manual delivery)");
      await loadFollowUp(); await onRefresh();
    } catch (error) { onNotify(`Could not send this draft. ${error.message}`, true); }
    finally { setBusy(false); }
  }

  async function track(type) {
    if (!campaign) return;
    setBusy(true);
    try { await api.recordEvent(lead.lead_id, type, campaign.campaign_id); await loadFollowUp(); await onRefresh(); onNotify(`${type[0].toUpperCase()}${type.slice(1)} event recorded`); }
    catch (error) { onNotify(`Could not record engagement. ${error.message}`, true); }
    finally { setBusy(false); }
  }

  if (!lead) return <section className="card outreach-empty"><div className="empty-state"><span>✉</span><strong>Choose a prospect to get started</strong><p>Select a lead from the prospect workspace, then build a grounded, personalized message.</p></div></section>;

  return <div className="page-stack outreach-page">
    <section className="welcome-row outreach-welcome"><div><div className="eyebrow"><span className="pulse-dot" /> MILESTONE 2 / PERSONALIZED OUTREACH</div><h1>Make every first line count.</h1><p>Build a relevant message, check its quality, and keep every interaction in context.</p></div><div className="recipient-chip"><span className="company-avatar">{lead.company_name.slice(0, 1)}</span><span><small>WRITING TO</small><strong>{lead.contact_name || "Contact not added"}</strong><small>{lead.company_name}</small></span></div></section>

    <div className="outreach-grid">
      <section className="card compose-card"><div className="section-heading"><div><span className="eyebrow">01 / COMPOSE</span><h2>Start with the right context</h2></div><span className="step-number">01</span></div>
        <div className="compose-options"><label className="input-label">OUTREACH GOAL<select value={goal} onChange={(e) => setGoal(e.target.value)} disabled={!!campaign}><option value="intro">Introduction</option><option value="follow_up">Follow-up</option><option value="demo">Book a demo</option><option value="re_engage">Re-engage</option></select></label><label className="input-label">TONE<select value={tone} onChange={(e) => setTone(e.target.value)} disabled={!!campaign}><option value="professional">Professional</option><option value="friendly">Friendly</option><option value="direct">Direct</option></select></label></div>
        <div className="signal-box"><div className="signal-heading"><span className="signal-icon">⌁</span><span><strong>Trigger events</strong><small>Evidence found in this prospect's notes</small></span><span className="signal-count">{signals.length}</span></div>
          {signals.length ? <div className="signal-list">{signals.map((signal, i) => <button className={`signal-option ${chosenSignal === signal.text ? "selected" : ""}`} key={`${signal.type}-${i}`} onClick={() => setChosenSignal(chosenSignal === signal.text ? "" : signal.text)}><span className="signal-type">{signal.icon}</span><span><strong>{signal.type}</strong><small>{signal.text}</small></span><span className="radio-dot" /></button>)}</div> : <p className="signal-empty">No funding, hiring, or launch language found in the saved notes. Add a source-backed update to the company notes to use it here.</p>}
          {chosenSignal && <div className="signal-source"><span>✓</span> Draft will reference this note verbatim as its opening context.</div>}
        </div>
        {!campaign && <button className="button button-dark full generate-button" onClick={generate} disabled={busy}>{busy ? <><span className="spinner" /> Preparing your draft…</> : <><span>✦</span> Generate personalized draft <b>↗</b></>}</button>}
        {campaign && <div className="campaign-state"><span className={`status-dot ${campaign.campaign_status.toLowerCase()}`} /> Campaign {campaign.campaign_status.toLowerCase()} <span>{campaign.source}</span></div>}
      </section>

      <section className="card editor-card"><div className="section-heading"><div><span className="eyebrow">02 / REFINE</span><h2>Your message</h2></div><span className={`draft-status ${campaign?.campaign_status === "Sent" ? "sent" : ""}`}>{campaign?.campaign_status || "NOT GENERATED"}</span></div>
        {campaign ? <><label className="input-label subject-input">SUBJECT<input maxLength="300" value={subject} onChange={(e) => setSubject(e.target.value)} disabled={campaign.campaign_status !== "Draft"} /></label><div className="email-body-wrap"><div className="email-to"><span>TO</span><strong>{lead.contact_name || lead.company_name}</strong><small>{lead.email || "No email address on file"}</small></div><label className="input-label body-label">MESSAGE<textarea value={body} onChange={(e) => setBody(e.target.value)} rows={12} disabled={campaign.campaign_status !== "Draft"} /></label><div className="email-signature"><span className="signature-avatar">S</span><span><strong>SalesGenie AI</strong><small>Personalized sales outreach</small></span></div></div>
          {campaign.campaign_status === "Draft" ? <div className="editor-actions"><button className="button button-outline" onClick={saveDraft} disabled={busy}>Save draft</button><button className="button button-dark" onClick={send} disabled={busy || !subject.trim() || !body.trim()}>{busy ? "Sending…" : "Send email"}<b>↗</b></button></div> : <div className="sent-banner">✓ {campaign.delivery === "smtp" ? "Delivered via SMTP" : "Recorded as sent. Connect SMTP to deliver from this workspace."}</div>}
          {campaign.campaign_status !== "Draft" && <div className="event-controls"><span>SIMULATE AN ENGAGEMENT EVENT</span>{["opened", "clicked", "replied", "bounced"].map((event) => <button key={event} disabled={busy} onClick={() => track(event)}>{event}</button>)}</div>}
        </> : <div className="editor-placeholder"><div className="mail-illustration"><span>✉</span><i>✦</i></div><strong>Your draft will appear here</strong><p>Choose an intent and tone, then generate a message grounded in the prospect profile.</p><div className="placeholder-detail"><span>✳</span> No invented company news or unsupported claims</div></div>}
      </section>

      <aside className="quality-column"><section className="card quality-card"><div className="section-heading"><div><span className="eyebrow">03 / QUALITY CHECK</span><h2>Send with confidence</h2></div><span className="quality-mark">◎</span></div><div className="quality-score-row"><span className="quality-score">{campaign ? quality.score : "—"}</span><span className="quality-of">/100</span><span className={`quality-label ${!campaign ? "muted-label" : quality.score >= 80 ? "good" : quality.score >= 60 ? "medium" : "low"}`}>{!campaign ? "Awaiting draft" : quality.score >= 80 ? "Looking good" : quality.score >= 60 ? "Needs a polish" : "Review before sending"}</span></div><MiniMeter score={campaign ? quality.score : 0} />
          <div className="quality-stats"><div><span>Length</span><b className={campaign && (quality.words < 40 || quality.words > 160) ? "bad-value" : ""}>{campaign ? `${quality.words} words` : "—"}</b></div><div><span>Personalization</span><b>{campaign ? quality.personalization : "—"}</b></div><div><span>Reading ease</span><b>{campaign ? `${quality.ease}/100` : "—"}</b></div><div><span>Spam triggers</span><b className={quality.spam.length ? "bad-value" : ""}>{campaign ? quality.spam.length : "—"}</b></div></div>
          {campaign && quality.suggestions.length ? <div className="suggestions"><strong>Suggested improvements</strong>{quality.suggestions.slice(0, 4).map((suggestion) => <p key={suggestion}><span>↗</span>{suggestion}</p>)}</div> : campaign ? <div className="quality-success">✓ Clear, personalized, and ready for a human review.</div> : <p className="quality-hint">A live quality check will update as you edit the subject and message.</p>}
        </section>
        <section className="card next-card"><div className="section-heading"><div><span className="eyebrow">NEXT BEST ACTION</span><h2>Keep the conversation moving</h2></div><span className="spark-badge">✦ AI</span></div>{recommendation ? <><strong className="next-action">{recommendation.action}</strong><p>{recommendation.reason}</p><div className="next-meta"><span>URGENCY <b>{recommendation.urgency}</b></span><span>CHANNEL <b>{recommendation.channel}</b></span></div></> : <p className="muted-copy">Loading engagement guidance…</p>}{engagement && <div className="engagement-strip"><span>Sent <b>{engagement.counts.sent}</b></span><span>Opened <b>{engagement.counts.opened}</b></span><span>Replied <b>{engagement.counts.replied}</b></span></div>}</section>
      </aside>
    </div>
  </div>;
}
