// These are destinations on the sign-in screen. The account determines access.
const roles = new Map([
  ["sales rep", "salesperson"],
  ["sales representative", "salesperson"],
  ["sales person", "salesperson"],
  ["salesperson", "salesperson"],
  ["manager", "manager"],
  ["admin", "admin"],
  ["administrator", "admin"],
]);

export function parseEntryCommand(transcript) {
  if (typeof transcript !== "string") return null;
  const text = transcript.toLowerCase()
    .replace(/[.,!?-]+/g, " ").replace(/\s+/g, " ").trim()
    .replace(/^please /, "").replace(/ please$/, "")
    .replace(/\bwork space\b/, "workspace");
  if (/^(cancel|stop|stop listening|microphone off|never mind)$/.test(text)) {
    return { type: "cancel" };
  }
  const destination = text.replace(/^(?:open|go to|show) (?:my |the )?/, "");
  if (/^(?:sign|log)(?: me | ?)in(?: with email)?$/.test(text) ||
      (destination !== text && /^(?:(?:sales )?workspace|sales ?genie(?: ai)?(?: workspace)?|sign ?in|log ?in)$/.test(destination))) {
    return { type: "open", role: null };
  }
  const name = destination.replace(/^(?:sign in as|log in as) (?:a |an )?/, "")
    .replace(/ (?:workspace|sign ?in|log ?in)$/, "");
  const role = roles.get(name);
  return role ? { type: "open", role } : null;
}

// The top hypothesis of a final, single utterance is the only accepted input.
export function entryResult(event) {
  const result = event.results?.[event.resultIndex ?? 0];
  if (!result?.isFinal) return;
  return parseEntryCommand(result[0]?.transcript);
}
