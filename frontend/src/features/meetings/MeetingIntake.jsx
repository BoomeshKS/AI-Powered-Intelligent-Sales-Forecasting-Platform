import { useEffect, useRef, useState } from "react";
import { api } from "../../api";
import { Icon, Processing } from "../../components/ui";
import { Modal, Notice, useResource } from "../../components/WorkspaceUI";

export default function MeetingIntake({ leads, initialLead, onClose, onSaved }) {
  const capabilities = useResource(api.capabilities);
  const [leadId, setLeadId] = useState(initialLead || leads[0]?.lead_id || "");
  const [title, setTitle] = useState("");
  const [type, setType] = useState("Discovery");
  const [text, setText] = useState("");
  const [mode, setMode] = useState("Transcript");
  const [file, setFile] = useState(null);
  const [url, setUrl] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const reader = useRef(0);

  useEffect(() => {
    if (!file) { setUrl(""); return; }
    const local = URL.createObjectURL(file);
    setUrl(local);
    return () => URL.revokeObjectURL(local);
  }, [file]);

  async function readNotes(notes) {
    if (!notes) return;
    const id = ++reader.current;
    setError("");
    if (!/\.(txt|md)$/i.test(notes.name) || notes.size > 1024 * 1024) {
      setError("Choose a .txt or .md document under 1 MiB."); return;
    }
    setBusy("Reading notes…");
    try {
      const content = await notes.text();
      if (id === reader.current) setText(content);
    } catch { setError("This document could not be read."); }
    finally { setBusy(""); }
  }

  async function transcribe() {
    setBusy("Transcribing audio…"); setError("");
    try {
      const result = await api.transcribe(file);
      setText(result.transcript); setMode("Transcript");
    } catch (e) { setError(e.message); }
    finally { setBusy(""); }
  }

  async function submit(event) {
    event.preventDefault();
    setError(""); setBusy("Saving meeting brief…");
    try {
      const item = await api.summarize({ lead_id: Number(leadId), title: title.trim(),
        meeting_type: type, transcript: text.trim() });
      onSaved(item);
    } catch (e) { setError(e.message); }
    finally { setBusy(""); }
  }

  return <Modal title="New meeting" busy={Boolean(busy)} onClose={onClose}>
    <form onSubmit={submit}><fieldset disabled={Boolean(busy)}>
      <label>Meeting title<input autoFocus required maxLength="250" placeholder="e.g. Platform discovery call" value={title} onChange={e=>setTitle(e.target.value)}/></label>
      <div className="m3-inputs"><label>Linked lead<select required value={leadId} onChange={e=>setLeadId(e.target.value)}>
        <option value="">Select lead</option>{leads.map(l=><option key={l.lead_id} value={l.lead_id}>{l.company_name}</option>)}
      </select></label><label>Meeting type<select value={type} onChange={e=>setType(e.target.value)}>
        {["Discovery","Demo","Negotiation","Follow-up"].map(t=><option key={t}>{t}</option>)}
      </select></label></div>
      <div className="m3-tabs" aria-label="Input method">{["Transcript","Recording"].map(m=>
        <button type="button" key={m} aria-pressed={mode===m} onClick={()=>{setMode(m);setError("");}}>{m}</button>)}</div>
      {url && <audio controls src={url} aria-label="Preview selected recording"/>}
      {mode === "Recording" ? <>
        <label className="m3-file"><Icon name="wave"/>Select recording
          <small>MP3, M4A, WAV, OGG, WebM, MP4 or FLAC · up to 24 MiB</small>
          <input type="file" accept=".mp3,.m4a,.wav,.ogg,.webm,.mp4,.flac" onChange={e=>{
            const audio = e.target.files[0];
            setError(""); setFile(null);
            if (audio && audio.size > 0 && audio.size <= 24*1024*1024) setFile(audio);
            else if (audio) setError("Choose a nonempty recording up to 24 MiB.");
          }}/>
        </label>
        <p className="m3-help">{capabilities.data?.transcription_configured
          ? "Transcribing sends this recording to Groq. Review the returned text before saving."
          : capabilities.loading ? "Checking transcription availability…" : "Groq transcription is unavailable. You can listen here and paste or import the transcript."}</p>
        {capabilities.error && <Notice retry={capabilities.reload}>Could not check transcription availability.</Notice>}
        <button type="button" className="m3-btn primary" disabled={!file || !capabilities.data?.transcription_configured} onClick={transcribe}>Transcribe recording</button>
      </> : <>
        <label>Transcript or meeting notes<textarea required minLength="20" rows="6" value={text} onChange={e=>setText(e.target.value)} placeholder="Paste the conversation or import your meeting notes…"/></label>
        <label className="m3-inline-file"><Icon name="file" size={16}/> Import .txt or .md
          <input type="file" aria-label="Import transcript document" accept=".txt,.md" onChange={e=>readNotes(e.target.files[0])}/>
        </label>
        {text.length > 18000 && <p className="m3-help">The full transcript is saved. AI analysis uses the first 18,000 characters.</p>}
        {!leads.length && <p className="m3-help">Add a lead in Leads before saving a meeting.</p>}
        <div className="m3-form-end"><button type="button" className="m3-btn" onClick={onClose}>Cancel</button>
          <button className="m3-btn primary" disabled={!leadId || !title.trim() || text.trim().length<20}><Icon name="spark" size={16}/>Generate and save brief</button></div>
      </>}
    </fieldset></form>
    {busy && <p className="m3-busy"><Processing>{busy}</Processing></p>}
    {error && <Notice>{error}</Notice>}
  </Modal>;
}

