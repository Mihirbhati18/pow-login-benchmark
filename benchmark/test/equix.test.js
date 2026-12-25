import assert from "node:assert/strict";
import { test } from "node:test";
import { equixIsBuilt, equixIsValid, loadEquix } from "../scripts/equix.js";

const skip = equixIsBuilt() ? false : "run npm run build:equix first";

function solve(text) {
  const wasm = loadEquix();
  const challenge = Buffer.from(text);
  new Uint8Array(wasm.memory.buffer, wasm.challenge_ptr(), 40).set(challenge);
  const count = wasm.solve(challenge.length);
  const items = new Uint16Array(wasm.memory.buffer, wasm.solutions_ptr(), 8 * Math.max(0, count));
  return { count, items: [...items] };
}

const hex = (items) => Buffer.from(Uint16Array.from(items).buffer).toString("hex");

// Known answers from test_crypto_equix() in the original C version of Tor.
test("Equi-X build gives the same answers as Tor's C version", { skip }, () => {
  assert.deepEqual(solve("zzz"), { count: 1, items: [0xae21, 0xd392, 0x3215, 0xdd9c, 0x2f08, 0x93df, 0x232c, 0xe5dc] });
  assert.deepEqual(solve("rrr"), { count: 1, items: [0x0873, 0x57a8, 0x73e0, 0x912e, 0x1ca8, 0xad96, 0x9abd, 0xd7de] });
  assert.equal(solve("qqq").count, 0);
  assert.equal(solve("0123456789").count, 0);
  assert.equal(solve("bsipdp").count, -1, "unusable challenge");
});

test("Equi-X verify accepts Tor's example and rejects changed ones", { skip }, () => {
  const a = Buffer.from("a");
  assert.equal(equixIsValid(a, hex([0x2227, 0xa173, 0x365a, 0xb47d, 0x1bb2, 0xa077, 0x0d5e, 0xf25f])), true);
  assert.equal(equixIsValid(a, hex([0x1bb2, 0xa077, 0x0d5e, 0xf25f, 0x2220, 0xa173, 0x365a, 0xb47d])), false, "wrong order");
  assert.equal(equixIsValid(a, hex([0x2220, 0xa173, 0x365a, 0xb47d, 0x1bb2, 0xa077, 0x0d5e, 0xf25f])), false, "wrong sum");
  assert.equal(equixIsValid(a, ""), false);
});
