// Only named, read-only workspace actions can run from speech or typed commands.
// Never map a transcript to an arbitrary selector, URL or button label.
const pages = [
  ["command", "Command Center", "command centre", "dashboard", "home"],
  ["forecast", "Sales forecasting", "forecasts", "forecast", "sales forecast", "forecasting"],
  ["records", "Sales records", "records", "deals", "transactions"],
  ["performance", "Team performance", "performance", "team"],
  ["leads", "Leads", "lead management", "lead pipeline", "pipeline", "contacts"],
  ["outreach", "Outreach Studio", "outreach"],
  ["meetings", "Conversations", "meetings"],
  ["radar", "Opportunity Radar", "radar"],
  ["analytics", "Engagement", "analytics"],
  ["crm", "CRM integrations", "integrations", "hub spot", "hubspot", "crm", "c r m"],
  ["settings", "Settings", "preferences"],
  ["profile", "My profile", "profile"],
];

export const voicePages = pages.map(([, label]) => label);

const normalize = text => text.toLowerCase().replace(/[.,!?-]+/g, " ").replace(/\s+/g, " ").trim();

export function parseCommand(transcript) {
  const original = transcript.trim().replace(/^please[,\s]+/i, "");
  const text = normalize(original).replace(/ please$/, "");
  const destination = text.replace(/^(open|go to|take me to|show me|show|visit|navigate to) (the )?/, "");
  if (!text) return null;
  if (/^(stop|stop listening|microphone off|turn off (the )?microphone|stop voice access|cancel)$/.test(text)) {
    return { type: "stop" };
  }
  if (/^(voice commands|help|voice help|commands)$/.test(destination)) return { type: "help" };
  if (/^(workspace search|search workspace|search)$/.test(destination)) return { type: "search", value: "" };
  const search = /^search(?:\s+for)?\s+(.+)/i.exec(original);
  if (search) return { type: "search", value: search[1].replace(/[.?]$/, "").trim().slice(0, 160) };

  const page = pages.find(([, ...names]) => names.some(name => normalize(name) === destination));
  if (page) return { type: "page", value: page[0], label: page[1] };
  if (/^(charts|graphs|sales breakdown|sales charts)$/.test(destination)) return { type: "charts" };
  if (/^(start|open|begin|show) (the )?chart tour$/.test(text)) return { type: "tour", value: true };
  if (/^(end|stop|close|exit) (the )?chart tour$/.test(text)) return { type: "tour", value: false };

  const direction = /^(?:scroll|page|move|go) (?:to )?(?:the )?(up|down|top|bottom)$/.exec(text);
  if (direction) return { type: "scroll", value: direction[1] };
  const theme = /^(?:switch to |turn on |use |enable )?(dark|light|system) (?:theme|mode)$/.exec(text);
  if (theme) return { type: "theme", value: theme[1] };
  const size = text.replace(/^(?:make|set) (?:the )?/, "").replace(/^(?:the )?font size /, "font ");
  if (/^(?:increase|enlarge) (?:the )?(?:text|font)(?: size)?$|^(?:bigger|larger|large) (?:text|font)$|^(?:text|font) (?:bigger|larger|large)$|^zoom in$/.test(size)) {
    return { type: "size", value: "increase" };
  }
  if (/^(?:decrease|reduce) (?:the )?(?:text|font)(?: size)?$|^(?:smaller|small) (?:text|font)$|^(?:text|font) (?:smaller|small)$|^zoom out$/.test(size)) {
    return { type: "size", value: "decrease" };
  }
  if (/^(?:reset|normal|default) (?:the )?(?:text|font)(?: size)?$|^(?:text|font) (?:normal|default)$|^reset zoom$/.test(size)) {
    return { type: "size", value: "reset" };
  }
  return null;
}

export function microphoneProblem(reason) {
  const issues = {
    "not-allowed": "Microphone access was blocked. Allow it for this site in your browser’s permissions to use speech.",
    "service-not-allowed": "Speech recognition is disabled in this browser. Check your browser settings.",
    "audio-capture": "No microphone is available. Check your input device and try again.",
    "no-speech": "No speech was detected. Try speaking after the listening indicator appears.",
    "network": "The browser’s speech service is unavailable. Check your connection or type a command.",
    "language-not-supported": "This speech language is unavailable. Try another English option.",
  };
  return issues[reason] || "The browser couldn’t start or continue listening. Try again or type a command.";
}
