// Runs puzzles off the main thread so the page stays responsive.
const ready = (async () => {
  const res = await fetch("sha256.wasm");
  if (!res.ok) throw new Error("Could not load sha256.wasm");
  const { instance } = await WebAssembly.instantiate(await res.arrayBuffer(), {});
  return instance.exports;
})();

// Short calls matter: browsers switch to optimised code only when a function is called again.
// One long call would leave the first (and in real logins, only) puzzle in slow code.
const CHUNK = 5000;

function solvePart(wasm, part, target) {
  for (let start = 0; start + CHUNK <= 2 ** 32; start += CHUNK) {
    const nonce = wasm.solve(part, start, CHUNK, target);
    if (nonce >= 0) return nonce;
  }
  return -1;
}

function measureSpeed(wasm) {
  const warmUp = performance.now(); // target 0 can never be met, so this only uses time
  while (performance.now() - warmUp < 500) wasm.solve(0, 0, CHUNK, 0);
  let hashes = 0;
  const start = performance.now();
  while (performance.now() - start < 2000) {
    wasm.solve(0, hashes, CHUNK, 0);
    hashes += CHUNK;
  }
  return { hashesPerSecond: hashes / ((performance.now() - start) / 1000) };
}

function run(wasm, { seed, parts, target }) {
  new Uint8Array(wasm.memory.buffer, wasm.seedPtr(), 32).set(seed);
  const nonces = [];
  const start = performance.now();
  for (let part = 0; part < parts; part++) {
    const nonce = solvePart(wasm, part, target);
    if (nonce < 0) throw new Error("No solution found");
    nonces.push(nonce);
  }
  return {
    ms: performance.now() - start,
    nonces,
    hashes: nonces.reduce((sum, n) => sum + n + 1, 0),
    memoryMb: wasm.memory.buffer.byteLength / 2 ** 20,
  };
}

onmessage = async ({ data }) => {
  try {
    const wasm = await ready;
    postMessage({ ok: true, ...(data.type === "speed" ? measureSpeed(wasm) : run(wasm, data)) });
  } catch (err) {
    postMessage({ ok: false, error: String(err?.message ?? err) });
  }
};
