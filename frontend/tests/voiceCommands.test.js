import {test} from "node:test";
import assert from "node:assert/strict";
import {microphoneProblem, parseCommand, voicePages} from "../src/services/voiceCommands.js";

test("every advertised workspace page can be opened by name", () => {
  for (const label of voicePages) {
    const command = parseCommand("Please, open the " + label + ".");
    assert.equal(command.type, "page");
    assert.equal(command.label, label);
  }
  assert.equal(parseCommand("Go to the command centre!").value, "command");
  assert.equal(parseCommand("Show me the pipeline").value, "leads");
  assert.equal(parseCommand("Open Hub Spot").value, "crm");
});

test("text, display and chart commands use only known actions", () => {
  for (const [text, type, value] of [
    ["Make the font size large", "size", "increase"],
    ["Bigger text", "size", "increase"],
    ["Decrease font size please.", "size", "decrease"],
    ["Reset text size", "size", "reset"],
    ["Go to top", "scroll", "top"],
    ["Scroll down", "scroll", "down"],
    ["Switch to light mode", "theme", "light"],
    ["Start chart tour", "tour", true],
    ["Stop chart tour", "tour", false],
  ]) assert.deepEqual(parseCommand(text), {type, value});
  assert.deepEqual(parseCommand("Show charts"), {type:"charts"});
  assert.deepEqual(parseCommand("Help"), {type:"help"});
  assert.deepEqual(parseCommand("Stop listening"), {type:"stop"});
});

test("search preserves punctuation in the query", () => {
  assert.deepEqual(parseCommand("Open search"), {type:"search", value:""});
  assert.deepEqual(parseCommand("Search for R. Gupta."), {type:"search", value:"R. Gupta"});
});

test("mixed instructions, arbitrary targets and sensitive actions cannot run", () => {
  for (const text of [
    "Send an email", "Sync contacts", "Delete leads", "Sign out", "Approve",
    "Open profile and sign out", "Open https://example.com", "Click submit", "",
  ]) assert.equal(parseCommand(text), null);
});

test("microphone failures give distinct recovery advice", () => {
  assert.match(microphoneProblem("not-allowed"), /permissions/);
  assert.match(microphoneProblem("network"), /connection/);
  assert.match(microphoneProblem("audio-capture"), /device/);
  assert.match(microphoneProblem("other"), /type a command/);
});
