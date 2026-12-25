import assert from "node:assert/strict";
import { randomBytes } from "node:crypto";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { packNumbers, unpackNumbers } from "../public/lib.js";
import { answerIsValid } from "../scripts/check-csv.js";
import { equihashIsValid } from "../scripts/equihash.js";

const module = new WebAssembly.Module(readFileSync(new URL("../public/equihash.wasm", import.meta.url)));

// All solutions in one list.
function solutions(seed, part, nonce, bits) {
  const wasm = new WebAssembly.Instance(module, {}).exports;
  const size = wasm.setup(bits);
  Buffer.from(seed, "hex").copy(new Uint8Array(wasm.memory.buffer, wasm.seedPtr(), 40));
  const view = new DataView(wasm.memory.buffer, wasm.seedPtr(), 40);
  view.setUint32(32, part);
  view.setUint32(36, nonce);
  wasm.generate(0, size / 4);
  for (let round = 1; round <= 4; round++) {
    wasm.collide(round, 0, wasm.startRound());
    wasm.endRound();
  }
  const rows = wasm.startRound();
  const found = [];
  for (let from = wasm.finish(0, rows); from; from = wasm.finish(from, rows)) {
    found.push([...new Uint32Array(wasm.memory.buffer, wasm.solutionPtr(), 32)]);
  }
  return found;
}

test("every solution passes the independent checker, at every memory size", () => {
  for (const [bits, lists] of [[15, 30], [16, 10], [17, 5], [18, 3]]) {
    const seed = randomBytes(32).toString("hex");
    let found = 0;
    for (let nonce = 0; nonce < lists; nonce++) {
      for (const proof of solutions(seed, 2, nonce, bits)) {
        found++;
        assert.ok(equihashIsValid({ seed, part: 2, nonce, bits, proof }));
      }
    }
    assert.ok(found > 0, `no solutions for ${bits} bits`);
  }
});

test("finds about 2 solutions per list, as theory predicts", () => {
  const seed = randomBytes(32).toString("hex");
  let found = 0;
  for (let nonce = 0; nonce < 200; nonce++) found += solutions(seed, 0, nonce, 15).length;
  assert.ok(found / 200 > 1.5 && found / 200 < 2.5, `average was ${found / 200}`);
});

test("checker rejects changed proofs", () => {
  const seed = randomBytes(32).toString("hex");
  let nonce = 0;
  let proof;
  while (!proof) [proof] = solutions(seed, 0, nonce++, 15);
  nonce--;
  const good = { seed, part: 0, nonce, bits: 15, proof };
  const swapped = [...proof.slice(16), ...proof.slice(0, 16)];
  assert.equal(equihashIsValid(good), true);
  assert.equal(equihashIsValid({ ...good, part: 1 }), false);
  assert.equal(equihashIsValid({ ...good, nonce: nonce + 1 }), false);
  assert.equal(equihashIsValid({ ...good, bits: 16 }), false);
  assert.equal(equihashIsValid({ ...good, proof: swapped }), false, "wrong order");
  assert.equal(equihashIsValid({ ...good, proof: Array(32).fill(proof[0]) }), false, "repeated entry");
  assert.equal(equihashIsValid({ ...good, proof: proof.slice(0, 16) }), false, "too short");
  assert.equal(equihashIsValid({ ...good, proof: [...proof.slice(0, 31), 2 ** 20] }), false, "out of range");

  const row = { puzzle: "equihash", seed, parts: "1", nonces: String(nonce), attempts: String(nonce + 1), collision_bits: "15", proofs: packNumbers(proof, 16) };
  assert.equal(answerIsValid(row), true);
  assert.equal(answerIsValid({ ...row, proofs: "" }), false);
  assert.equal(answerIsValid({ ...row, attempts: String(nonce + 2) }), false);
});

test("packed proofs survive a round trip", () => {
  for (const width of [16, 17, 18, 19]) {
    const numbers = Array.from({ length: 32 }, () => randomBytes(4).readUInt32BE() % 2 ** width);
    assert.deepEqual(unpackNumbers(packNumbers(numbers, width), width, 32), numbers);
  }
});
