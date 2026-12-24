// Re-checks every answer with Node's own SHA-256, then prints a summary.
// Usage: npm run check -- results/file.csv
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { parseCsv, percentile, targetFor } from "../public/lib.js";

export function hashOf(seedHex, part, nonce) {
  const message = Buffer.alloc(40);
  Buffer.from(seedHex, "hex").copy(message);
  message.writeUInt32BE(part, 32);
  message.writeUInt32BE(nonce, 36);
  return createHash("sha256").update(message).digest();
}

export function answerIsValid(row) {
  const parts = Number(row.parts);
  const nonces = row.nonces.split(" ").filter(Boolean).map(Number);
  const target = targetFor(Number(row.expected_hashes), parts);
  return /^[0-9a-f]{64}$/.test(row.seed) && nonces.length === parts
    && nonces.every((n, i) => Number.isInteger(n) && n >= 0 && n <= 0xffffffff && hashOf(row.seed, i, n).readUInt32BE(0) < target)
    && Number(row.hashes_done) === nonces.reduce((s, n) => s + n + 1, 0);
}

function main(files) {
  if (!files.length) { console.error("Usage: npm run check -- results/file.csv"); return 2; }
  const rows = files.flatMap((f) => parseCsv(readFileSync(f, "utf8")));
  const groups = Map.groupBy(rows, (r) => [r.device, r.puzzle, `${r.parts} part(s)`, `${r.expected_hashes} hashes`].join(" | "));
  let bad = 0;
  for (const [name, list] of groups) {
    const solved = list.filter((r) => r.status === "solved");
    const wrong = solved.filter((r) => !answerIsValid(r)).length;
    bad += wrong;
    const t = solved.map((r) => Number(r.total_ms)); // full wait, including starting the solver
    const speeds = solved.map((r) => r.hashes_done / r.solve_ms / 1000); // million hashes per second
    const middle = (list) => percentile(list, 0.5).toFixed(2);
    console.log(name);
    console.log(`  runs ${list.length}, solved ${solved.length}, problems ${list.length - solved.length}, wrong answers ${wrong}, page hidden ${list.filter((r) => r.page_hidden === "true").length}`);
    if (t.length) console.log(`  wait: median ${percentile(t, 0.5).toFixed(0)} ms, p95 ${percentile(t, 0.95).toFixed(0)} ms, slowest ${Math.max(...t).toFixed(0)} ms`);
    if (speeds.length >= 10) console.log(`  speed: ${middle(speeds.slice(0, 5))} M hashes/s in the first 5 runs, ${middle(speeds.slice(-5))} in the last 5`);
  }
  return bad ? 1 : 0;
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) process.exitCode = main(process.argv.slice(2));
