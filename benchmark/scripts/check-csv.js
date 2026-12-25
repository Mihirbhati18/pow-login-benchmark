// Re-checks every answer without using the solvers, then prints a summary.
// Usage: npm run check -- results/file.csv
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { parseCsv, percentile, targetFor, unpackNumbers } from "../public/lib.js";
import { equihashIsValid, PROOF_LENGTH } from "./equihash.js";
import { equixIsValid } from "./equix.js";

export function challengeFor(seedHex, part, nonce) {
  const message = Buffer.alloc(40);
  Buffer.from(seedHex, "hex").copy(message);
  message.writeUInt32BE(part, 32);
  message.writeUInt32BE(nonce, 36);
  return message;
}

export const hashOf = (seedHex, part, nonce) => createHash("sha256").update(challengeFor(seedHex, part, nonce)).digest();

function partIsValid(row, part, nonce, proof) {
  const { seed, puzzle } = row;
  if (puzzle === "sha256") return hashOf(seed, part, nonce).readUInt32BE(0) < targetFor(Number(row.expected_hashes), Number(row.parts));
  if (puzzle === "equix") return equixIsValid(challengeFor(seed, part, nonce), proof ?? "");
  if (puzzle === "equihash") {
    const bits = Number(row.collision_bits);
    return bits >= 15 && bits <= 18 && equihashIsValid({ seed, part, nonce, bits, proof: unpackNumbers(proof ?? "", bits + 1, PROOF_LENGTH) });
  }
  return false;
}

export function answerIsValid(row) {
  const parts = Number(row.parts);
  const nonces = row.nonces.split(" ").filter(Boolean).map(Number);
  const proofs = (row.proofs ?? "").split(" ");
  const attempts = Number(row.attempts || row.hashes_done); // older files have only hashes_done
  return /^[0-9a-f]{64}$/.test(row.seed) && nonces.length === parts
    && nonces.every((n, i) => Number.isInteger(n) && n >= 0 && n <= 0xffffffff && partIsValid(row, i, n, proofs[i]))
    && attempts === nonces.reduce((s, n) => s + n + 1, 0);
}

function main(files) {
  if (!files.length) { console.error("Usage: npm run check -- results/file.csv"); return 2; }
  const rows = files.flatMap((f) => parseCsv(readFileSync(f, "utf8")));
  const groups = Map.groupBy(rows, (r) => [
    r.device, r.power_note, r.puzzle, r.collision_bits && `${r.collision_bits} bits`, `${r.parts} part(s)`,
    r.expected_hashes && `${r.expected_hashes} hashes`,
  ].filter(Boolean).join(" | "));
  let bad = 0;
  for (const [name, list] of groups) {
    const solved = list.filter((r) => r.status === "solved");
    const wrong = solved.filter((r) => !answerIsValid(r)).length;
    bad += wrong;
    // Phones slow down hidden pages, so those runs are left out of the timing. See docs/method.md.
    const timed = solved.filter((r) => r.page_hidden !== "true");
    const t = timed.map((r) => Number(r.total_ms)); // full wait, including starting the solver
    const isHash = list[0].puzzle === "sha256";
    const speeds = timed.map((r) => (isHash ? r.hashes_done / 1e6 : Number(r.attempts)) / (r.solve_ms / 1000));
    const middle = (list) => percentile(list, 0.5).toFixed(2);
    console.log(name);
    console.log(`  runs ${list.length}, solved ${solved.length}, problems ${list.length - solved.length}, wrong answers ${wrong}, left out because the page was hidden ${solved.length - timed.length}`);
    if (t.length) console.log(`  wait: median ${percentile(t, 0.5).toFixed(0)} ms, p95 ${percentile(t, 0.95).toFixed(0)} ms, slowest ${Math.max(...t).toFixed(0)} ms, solver memory ${solved[0].wasm_memory_mb} MB`);
    if (speeds.length >= 10) console.log(`  speed: ${middle(speeds.slice(0, 5))} ${isHash ? "million hashes" : "attempts"} per second in the first 5 runs, ${middle(speeds.slice(-5))} in the last 5`);
  }
  return bad ? 1 : 0;
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) process.exitCode = main(process.argv.slice(2));
