// Solves every study puzzle and saves the answers, for testing the login server.
// Usage: node scripts/make-answers.js ../server/tests/answers.json
import { randomBytes } from "node:crypto";
import { writeFileSync } from "node:fs";
import { proofText, STUDY_COUNTS, STUDY_HASHES, targetFor, toHex } from "../public/lib.js";
import { askWorker } from "./run-worker.js";

const settings = [5, 20, 50].map((parts) => [`sha256-${parts}`, { puzzle: "sha256", parts, target: targetFor(STUDY_HASHES, parts) }]);
for (const [name, parts] of Object.entries(STUDY_COUNTS)) {
  const [puzzle, bits] = name.split("-");
  settings.push([name, { puzzle, parts, bits: Number(bits) || undefined }]);
}

const answers = {};
for (const [name, options] of settings) {
  answers[name] = { parts: options.parts, target: options.target ?? 0, answers: [] };
  for (let i = 0; i < 3; i++) {
    const seed = new Uint8Array(randomBytes(32));
    const result = await askWorker({ type: "run", seed, ...options });
    if (!result.ok) throw new Error(`${name}: ${result.error}`);
    answers[name].answers.push({ seed: toHex(seed), nonces: result.nonces, proofs: proofText(options, result.proofs).split(" ").filter(Boolean) });
  }
}
writeFileSync(process.argv[2], JSON.stringify(answers, null, 1) + "\n");
console.log(`Saved ${settings.length} puzzles`);
