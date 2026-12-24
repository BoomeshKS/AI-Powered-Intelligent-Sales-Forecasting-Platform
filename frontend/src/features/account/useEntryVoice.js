import { useCallback, useLayoutEffect, useRef, useState } from "react";
import { entryResult } from "../../services/entryCommands.js";

const hints = {
  idle: "Say “Open my workspace” or “Sign in”.",
  starting: "Allow microphone access to continue.",
  listening: "Listening… Say “Open my workspace”.",
  success: "Command recognized. Enter your email to continue.",
};
const denied = "Microphone access was blocked. Allow it in browser settings or sign in with email.";
const retry = "Try saying ‘Open my workspace’ or sign in with email.";
const problems = {
  "not-allowed": denied,
  "service-not-allowed": denied,
  "audio-capture": "No microphone found. Check your input device or sign in with email.",
  "no-speech": "No speech detected. Try again or sign in with email.",
  "language-not-supported": "Try the other English option or sign in with email.",
  network: "The browser’s speech service is offline. Try again or sign in with email.",
  timeout: "Voice entry timed out. Try again or sign in with email.",
};

export default function useEntryVoice(onContinue) {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const supported = Boolean(window.isSecureContext && Recognition);
  const [language, setLanguage] = useState("en-IN");
  const [{phase, problem}, setStatus] = useState({phase:"idle"});
  const mic = useRef(null);
  const timer = useRef(null);

  // Detach first. Some engines fire an error or end event synchronously on abort.
  const release = useCallback(() => {
    clearTimeout(timer.current);
    const speech = mic.current;
    if (!speech) return;
    mic.current = null;
    speech.onstart = speech.onresult = speech.onend = speech.onerror = speech.onnomatch = null;
    try { speech.abort(); } catch { /* The browser may already have stopped. */ }
  }, []);

  const stop = useCallback(() => {
    release();
    setStatus({phase:"idle"});
  }, [release]);

  useLayoutEffect(() => {
    const hide = () => { if (document.hidden) stop(); };
    const cancel = event => { if (event.key === "Escape") stop(); };
    document.addEventListener("visibilitychange", hide);
    document.addEventListener("keydown", cancel);
    window.addEventListener("pagehide", stop);
    window.addEventListener("popstate", stop);
    return () => {
      document.removeEventListener("visibilitychange", hide);
      document.removeEventListener("keydown", cancel);
      window.removeEventListener("pagehide", stop);
      window.removeEventListener("popstate", stop);
      release();
    };
  }, [release,stop]);

  function toggle() {
    if (mic.current || phase === "success") return stop();
    if (!supported || document.hidden) return;
    let speech;
    const fail = message => {
      if (mic.current !== speech) return;
      release();
      setStatus({phase:"error", problem:message});
    };
    try {
      speech = new Recognition();
      mic.current = speech;
      speech.lang = language;
      speech.continuous = false;
      speech.interimResults = false;
      speech.maxAlternatives = 1;
      speech.onstart = () => {
        if (mic.current !== speech) return;
        clearTimeout(timer.current);
        timer.current = setTimeout(() => fail(problems.timeout), 12000);
        setStatus({phase:"listening"});
      };
      speech.onerror = event => fail(problems[event.error] || retry);
      speech.onend = () => fail(problems["no-speech"]);
      speech.onnomatch = () => fail(retry);
      speech.onresult = event => {
        if (mic.current !== speech || document.hidden) return;
        const command = entryResult(event);
        if (command === undefined) return; // Ignore partial speech.
        if (!command) return fail(retry);
        if (command.type === "cancel") return stop();
        release();
        setStatus({phase:"success"});
        onContinue(command.role);
      };
      setStatus({phase:"starting"});
      timer.current = setTimeout(() => fail(problems.timeout), 20000);
      speech.start();
    } catch (error) {
      release();
      setStatus({phase:"error", problem:error?.name === "NotAllowedError" ? denied :
        "Voice entry could not start. Try again or sign in with email."});
    }
  }

  const unavailable = window.isSecureContext
    ? "Voice entry is unavailable in this browser."
    : "Voice entry requires HTTPS or localhost.";
  const hint = supported ? problem || hints[phase] : unavailable;
  const listening = phase === "starting" || phase === "listening";
  // Focusing a field manually should end capture. A recognized command already released it.
  const stopIfListening = () => { if (mic.current) stop(); };
  return { stopIfListening, listening, supported, hint, toggle, stop, phase, language, setLanguage };
}
