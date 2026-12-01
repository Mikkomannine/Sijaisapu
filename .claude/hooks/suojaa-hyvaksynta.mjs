#!/usr/bin/env node
// PreToolUse-hook: suojaa SDD-hyväksynnät.
//
// Säännöt (koskevat tiedostoja specs/<NNN>-*/spec.md | design.md | tasks.md):
// 1. Claude ei saa lisätä riviä "tila: HYVÄKSYTTY". Vain kehittäjä hyväksyy.
// 2. Hyväksyttyä spec.md:tä tai design.md:tä ei saa muokata. Muutosehdotukset
//    kirjataan tiedostoon muutokset.md.
// 3. Hyväksytystä tasks.md:stä ei saa poistaa hyväksyntää (vain ruksit ja
//    toteutusmerkinnät muuttuvat).
//
// Exit 2 estää työkalukutsun ja välittää stderr-viestin Claudelle.
// Huom: hook valvoo vain Edit/Write/MultiEdit-työkaluja, ei Bash-komentoja.

import { existsSync, readFileSync } from "node:fs";

const APPROVED = /^tila:\s*HYVÄKSYTTY\b/m;
const GUARDED = /\/specs\/[^/]+\/(spec|design|tasks)\.md$/;

function block(message) {
  process.stderr.write(`${message}\n`);
  process.exit(2);
}

function applyEdit(text, oldString, newString, replaceAll) {
  if (typeof oldString !== "string" || typeof newString !== "string") return text;
  if (oldString === "") return text;
  if (replaceAll) return text.split(oldString).join(newString);
  const index = text.indexOf(oldString);
  if (index === -1) return text;
  return text.slice(0, index) + newString + text.slice(index + oldString.length);
}

let raw = "";
process.stdin.setEncoding("utf8");
for await (const chunk of process.stdin) raw += chunk;

let input;
try {
  input = JSON.parse(raw);
} catch {
  process.exit(0); // Ei tulkittavaa syötettä: älä estä.
}

const toolInput = input?.tool_input ?? {};
const filePath = String(toolInput.file_path ?? "");
const normalized = filePath.replace(/\\/g, "/");
const match = normalized.match(GUARDED);
if (!match) process.exit(0);

const kind = match[1]; // spec | design | tasks
const before = existsSync(filePath) ? readFileSync(filePath, "utf8") : "";

let after;
if (typeof toolInput.content === "string") {
  after = toolInput.content; // Write
} else if (Array.isArray(toolInput.edits)) {
  after = toolInput.edits.reduce(
    (text, e) => applyEdit(text, e.old_string, e.new_string, e.replace_all),
    before,
  ); // MultiEdit
} else {
  after = applyEdit(before, toolInput.old_string, toolInput.new_string, toolInput.replace_all); // Edit
}

const wasApproved = APPROVED.test(before);
const isApproved = APPROVED.test(after);

if (!wasApproved && isApproved) {
  block(
    `Estetty: vain kehittäjä voi hyväksyä tiedoston ${normalized} (rivi "tila: HYVÄKSYTTY"). ` +
      "Jätä tila LUONNOKSEKSI ja pyydä kehittäjää tarkistamaan ja hyväksymään se.",
  );
}

if (wasApproved && (kind === "spec" || kind === "design") && after !== before) {
  block(
    `Estetty: ${normalized} on hyväksytty ja lukittu. ` +
      "Kirjaa muutosehdotus saman kansion tiedostoon muutokset.md ja pyydä kehittäjää päättämään.",
  );
}

if (wasApproved && kind === "tasks" && !isApproved) {
  block(
    `Estetty: ${normalized} on hyväksytty, eikä sen hyväksyntää saa poistaa. ` +
      "Hyväksytyssä tehtävälistassa saa muuttaa vain ruksit ja toteutusmerkinnät.",
  );
}

process.exit(0);
