import assert from "node:assert/strict";
import { randomBytes } from "node:crypto";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { COLUMNS, hashesForOneSecond, medianShare, parseCsv, percentile, targetFor, toCsv } from "../public/lib.js";
import { answerIsValid, hashOf } from "../scripts/check-csv.js";
import { server } from "../server.js";

const { instance } = await WebAssembly.instantiate(readFileSync(new URL("../public/sha256.wasm", import.meta.url)), {});
const wasm = instance.exports;
const setSeed = (seed) => new Uint8Array(wasm.memory.buffer, wasm.seedPtr(), 32).set(seed);

function solvedRow(parts, expected) {
  const seed = randomBytes(32);
  setSeed(seed);
  const nonces = Array.from({ length: parts }, (_, p) => wasm.solve(p, 0, 0xffffffff, targetFor(expected, parts)));
  return {
    puzzle: "sha256", seed: seed.toString("hex"), parts, expected_hashes: expected, nonces: nonces.join(" "),
    hashes_done: nonces.reduce((s, n) => s + n + 1, 0),
  };
}

test("WebAssembly SHA-256 matches Node for random inputs and edge cases", () => {
  for (let i = 0; i < 2000; i++) {
    const seed = randomBytes(32);
    const part = i % 7;
    const nonce = [0, 1, 0x7fffffff, 0x80000000, 0xffffffff][i] ?? randomBytes(4).readUInt32BE();
    setSeed(seed);
    wasm.digest(part, nonce);
    const got = Buffer.from(new Uint8Array(wasm.memory.buffer, wasm.digestPtr(), 32)).toString("hex");
    assert.equal(got, hashOf(seed.toString("hex"), part, nonce).toString("hex"));
  }
});

test("solve returns the first valid nonce, and -1 when there is none", () => {
  const seed = randomBytes(32);
  setSeed(seed);
  const target = targetFor(500, 1);
  const nonce = wasm.solve(0, 0, 0xffffffff, target);
  for (let n = 0; n < nonce; n++) assert.ok(hashOf(seed.toString("hex"), 0, n).readUInt32BE(0) >= target);
  assert.ok(hashOf(seed.toString("hex"), 0, nonce).readUInt32BE(0) < target);
  assert.equal(wasm.solve(0, 0, 1000, 0), -1);
});

test("median work matches the formula used to set difficulty", () => {
  for (const parts of [1, 5, 20, 50]) {
    const work = Array.from({ length: 40000 }, () => {
      let sum = 0;
      for (let i = 0; i < parts; i++) sum -= Math.log(1 - Math.random());
      return sum / parts;
    });
    assert.ok(Math.abs(percentile(work, 0.5) / medianShare(parts) - 1) < 0.04, `${parts} parts`);
  }
});

test("average work matches the chosen difficulty, for 1 and 5 parts", () => {
  for (const parts of [1, 5]) {
    let total = 0;
    for (let i = 0; i < 3000; i++) total += solvedRow(parts, 2000).hashes_done;
    assert.ok(Math.abs(total / 3000 / 2000 - 1) < 0.12, `average was ${total / 3000}`);
  }
});

test("checker accepts real answers and rejects changed ones", () => {
  const row = solvedRow(5, 5000);
  assert.equal(answerIsValid(row), true);
  assert.equal(answerIsValid({ ...row, seed: randomBytes(32).toString("hex") }), false);
  assert.equal(answerIsValid({ ...row, nonces: row.nonces.split(" ").slice(1).join(" ") }), false);
  assert.equal(answerIsValid({ ...row, hashes_done: row.hashes_done + 1 }), false);
  assert.equal(answerIsValid({ ...row, nonces: "" }), false);
});

test("CSV survives commas, quotes and line breaks, and blocks formulas", () => {
  const row = Object.fromEntries(COLUMNS.map((c) => [c, "x"]));
  row.device = 'Redmi "12", 4 GB\nblue';
  row.error = "=1+1";
  const [back] = parseCsv(toCsv([row]));
  assert.equal(back.device, row.device);
  assert.equal(back.error, "'=1+1");
});

test("statistics helpers", () => {
  assert.equal(percentile([4, 1, 3, 2], 0.5), 2.5);
  assert.equal(percentile([1, 2, 3], 1), 3);
  assert.equal(hashesForOneSecond(1e6, 1), 1442695);
});

test("server only hands out listed files", async (t) => {
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  t.after(() => server.close());
  const base = `http://127.0.0.1:${server.address().port}`;
  const wasmRes = await fetch(`${base}/sha256.wasm`);
  assert.equal(wasmRes.headers.get("content-type"), "application/wasm");
  await wasmRes.arrayBuffer();
  for (const path of ["/server.js", "/package.json", "/%2e%2e/package.json", "/constructor"]) {
    assert.equal((await fetch(base + path)).status, 404, path);
  }
});
