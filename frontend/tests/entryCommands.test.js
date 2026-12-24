import { test } from "node:test";
import assert from "node:assert/strict";
import { entryResult, parseEntryCommand } from "../src/services/entryCommands.js";

test("entry phrases can only open the ordinary login", () => {
  for (const phrase of [
    "Please, open my workspace.", "Open my work space!", "Sign in", "Sign-in with email",
    "Log me in", "Login", "open SalesGenie", "Open Sales Genie AI, please", "Go to the login",
    "Open my sales workspace", "Show the SalesGenie workspace",
  ]) {
    assert.deepEqual(parseEntryCommand(phrase), {type:"open", role:null}, phrase);
  }
});

test("workspace names are limited to known sign-in choices", () => {
  for (const [phrase,role] of [
    ["Open the sales rep workspace", "salesperson"],
    ["Sales person", "salesperson"],
    ["Open manager workspace", "manager"],
    ["Sign in as a manager", "manager"],
    ["Admin login", "admin"],
    ["Go to the administrator workspace", "admin"],
  ]) assert.deepEqual(parseEntryCommand(phrase), {type:"open", role}, phrase);
});

test("cancellation, unknown commands and arbitrary values never select login", () => {
  for (const phrase of ["Stop listening", "Cancel!", "Microphone off", "Stop"]) {
    assert.deepEqual(parseEntryCommand(phrase), {type:"cancel"});
  }
  for (const phrase of [
    "", null, "do not sign in", "open settings", "sign in then delete", "create a manager",
    "Open my workspace and send an email", "sign in with my password", "open someone else's workspace",
    "https://example.com", "constructor", "__proto__",
  ]) assert.equal(parseEntryCommand(phrase), null, phrase);
});

test("browser recognition ignores interim speech, stale results and lower ranked guesses", () => {
  const final = (...items) => Object.assign(items.map(transcript => ({transcript})), {isFinal:true});
  const interim = Object.assign([{transcript:"Sign in"}], {isFinal:false});
  assert.equal(entryResult({results:[interim]}), undefined);
  assert.equal(entryResult({results:[]}), undefined);
  assert.equal(entryResult({results:[final("unrecognized", "Sign in")]}), null);
  assert.deepEqual(entryResult({resultIndex:1, results:[final("Open admin workspace"), final("Cancel")]}),
    {type:"cancel"});
  assert.deepEqual(entryResult({results:[final("open my workspace")]}), {type:"open", role:null});
});
