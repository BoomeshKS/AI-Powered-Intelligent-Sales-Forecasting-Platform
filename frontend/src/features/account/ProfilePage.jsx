import { useState } from "react";
import { request } from "../../session";
import { Icon, ThemeToggle } from "../../components/ui";
import "./profile.css";
import Portrait from "../../components/Portrait";

export default function ProfilePage({user, onProfileChange, theme, setTheme, voice, onVoiceChange, onSettings}) {
  const [name, setName] = useState(user.name);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const changed = name.trim() !== user.name;

  async function save(event) {
    event.preventDefault();
    if (!changed || saving || !name.trim()) return;
    setSaving(true);
    setMessage("");
    setError("");
    try {
      const updated = await request("/auth/me", {
        method: "PATCH",
        body: JSON.stringify({name: name.trim()})
      });
      setName(updated.name);
      onProfileChange(updated);
      setMessage("Your display name has been saved.");
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  return <div className="profile-page">
    <h1>My profile</h1>
    <header className="profile-identity">
      <Portrait className="profile-portrait" name={user.name} demo={user.demo} owner/>
      <div>
        <h2>{user.name}</h2>
        <p>{user.email}</p>
      </div>
    </header>
    <div className="account-profile-grid">
      <section className="sg-panel">
        <h2>Account details</h2>
        <form className="sg-form" onSubmit={save}>
          <label>Display name
            <input autoComplete="name" required maxLength={100} value={name} disabled={saving}
              onChange={event=>{setName(event.target.value); setMessage(""); setError("");}}/>
          </label>
          <dl className="profile-details">
            <div><dt>Role</dt><dd>{user.role}</dd></div>
            <div><dt>Workspace</dt><dd>{user.demo ? "Demo workspace" : "Sales workspace"}</dd></div>
          </dl>
          <div className="profile-buttons">
            <button className="button primary" disabled={!changed || !name.trim() || saving}>{saving ? "Saving…" : "Save changes"}</button>
            {name!==user.name && <button type="button" className="sg-text" disabled={saving} onClick={()=>{setName(user.name);setError("");}}>Cancel</button>}
          </div>
          {error && <p role="alert">{error}</p>}
          {message && <p role="status">{message}</p>}
        </form>
      </section>
      <section className="sg-panel profile-options">
        <h2>Preferences</h2>
        <div>Appearance</div>
        <ThemeToggle theme={theme} onChange={setTheme}/>
        {window.speechSynthesis && <label className="profile-voice">
          <input type="checkbox" checked={voice} onChange={event=>onVoiceChange(event.target.checked)}/>
          Speak my greeting on this device
        </label>}
        <button className="sg-text" onClick={onSettings}>Password and account settings <Icon name="arrow" size={16}/></button>
      </section>
    </div>
  </div>;
}
