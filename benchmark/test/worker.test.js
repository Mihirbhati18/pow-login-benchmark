// Runs the real worker file outside a browser and checks its answers with separate code.
import assert from "node:assert/strict";
import { randomBytes } from "node:crypto";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";
import { proofText, targetFor } from "../public/lib.js";
import { answerIsValid } from "../scripts/check-csv.js";
import { equixIsBuilt } from "../scripts/equix.js";

const source = readFileSync(new URL("../public/worker.js", import.meta.url), "utf8");

function ask(message) {
  return new Promise((resolve) => {
    const context = vm.createContext({
      WebAssembly, performance, postMessage: resolve,
      fetch: async (file) => new Response(readFileSync(new URL(`../public/${file}`, import.meta.url))),
    });
    vm.runInContext(source, context);
    context.onmessage({ data: message });
  });
}

async function solveAndCheck(options) {
  const seed = new Uint8Array(randomBytes(32));
  const result = await ask({ type: "run", seed, ...options });
  assert.equal(result.ok, true, result.error);
  assert.ok(result.ms > 0 && result.memoryMb > 0);
  const row = {
    puzzle: options.puzzle, parts: options.parts, collision_bits: options.bits, expected_hashes: options.expected,
    seed: Buffer.from(seed).toString("hex"), nonces: result.nonces.join(" "), attempts: result.attempts,
    proofs: proofText(options, result.proofs),
  };
  assert.equal(answerIsValid(row), true);
  assert.equal(answerIsValid({ ...row, seed: randomBytes(32).toString("hex") }), false);
}

test("worker solves SHA-256", async () => {
  for (const parts of [1, 5, 20, 50]) await solveAndCheck({ puzzle: "sha256", parts, expected: 50000, target: targetFor(50000, parts) });
});

test("worker solves Equihash", async () => {
  await solveAndCheck({ puzzle: "equihash", bits: 15, parts: 4 });
  await solveAndCheck({ puzzle: "equihash", bits: 18, parts: 1 });
});

test("worker solves Equi-X", { skip: equixIsBuilt() ? false : "run npm run build:equix first" }, () => solveAndCheck({ puzzle: "equix", parts: 6 }));

test("worker reports an unusable setting instead of hanging", async () => {
  const result = await ask({ type: "run", puzzle: "missing", seed: new Uint8Array(32), parts: 1 });
  assert.equal(result.ok, false);
});
