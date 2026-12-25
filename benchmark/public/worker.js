// Runs one puzzle off the main thread so the page stays responsive.
//
// Solvers are called in short steps on purpose: browsers switch to optimised code only when a
// function is called again. One long call would leave the first (and in real logins, only)
// puzzle in slow code.

async function load(file) {
  const res = await fetch(file);
  if (!res.ok) throw new Error(`Could not load ${file}. Has it been built?`);
  const { instance } = await WebAssembly.instantiate(await res.arrayBuffer(), {});
  return instance.exports;
}

const uint32BE = (n) => [n >>> 24, (n >>> 16) & 255, (n >>> 8) & 255, n & 255];

function inSteps(total, step, fn) {
  for (let from = 0; from < total; from += step) fn(from, Math.min(from + step, total));
}

// Every solver has begin(options) and solvePart(part) => { nonce, attempts, proof }.
const SOLVERS = {
  sha256: {
    file: "sha256.wasm",
    begin(wasm, { seed, target }) {
      this.target = target;
      new Uint8Array(wasm.memory.buffer, wasm.seedPtr(), 32).set(seed);
    },
    solvePart(wasm, part) {
      const step = 5000;
      for (let start = 0; start + step <= 2 ** 32; start += step) {
        const nonce = wasm.solve(part, start, step, this.target);
        if (nonce >= 0) return { nonce, attempts: nonce + 1 };
      }
      throw new Error("No solution found");
    },
  },

  equihash: {
    file: "equihash.wasm",
    begin(wasm, { seed, bits }) {
      this.size = wasm.setup(bits);
      if (!this.size) throw new Error("Not enough memory");
      this.input = new Uint8Array(wasm.memory.buffer, wasm.seedPtr(), 40);
      this.input.set(seed);
    },
    solvePart(wasm, part) {
      const step = 4096;
      for (let nonce = 0; ; nonce++) {
        this.input.set([...uint32BE(part), ...uint32BE(nonce)], 32);
        inSteps(this.size / 4, 1024, (from, to) => wasm.generate(from, to));
        for (let round = 1; round <= 4; round++) {
          inSteps(wasm.startRound(), step, (from, to) => wasm.collide(round, from, to));
          wasm.endRound();
        }
        const rows = wasm.startRound();
        for (let from = 0; from < rows; from += step) {
          if (wasm.finish(from, Math.min(from + step, rows))) {
            return { nonce, attempts: nonce + 1, proof: new Uint32Array(wasm.memory.buffer, wasm.solutionPtr(), 32).slice() };
          }
        }
      }
    },
  },

  equix: {
    file: "equix.wasm",
    begin(wasm, { seed }) {
      this.seed = seed;
    },
    solvePart(wasm, part) {
      for (let nonce = 0; ; nonce++) {
        // Look the buffer up each time, because growing memory replaces it.
        new Uint8Array(wasm.memory.buffer, wasm.challenge_ptr(), 40).set([...this.seed, ...uint32BE(part), ...uint32BE(nonce)]);
        if (wasm.solve(40) > 0) {
          return { nonce, attempts: nonce + 1, proof: new Uint8Array(wasm.memory.buffer, wasm.solutions_ptr(), 16).slice() };
        }
      }
    },
  },
};

function run(solver, wasm, options) {
  const found = [];
  const start = performance.now();
  solver.begin(wasm, options);
  for (let part = 0; part < options.parts; part++) found.push(solver.solvePart(wasm, part));
  return {
    ms: performance.now() - start,
    nonces: found.map((f) => f.nonce),
    attempts: found.reduce((sum, f) => sum + f.attempts, 0),
    proofs: found.map((f) => f.proof),
    memoryMb: wasm.memory.buffer.byteLength / 2 ** 20,
  };
}

// Attempts per second (SHA-256), or milliseconds per puzzle (the others), after a warm-up.
function measureSpeed(solver, wasm, options) {
  if (options.puzzle === "sha256") {
    solver.begin(wasm, { ...options, target: 0 }); // target 0 can never be met, so this only uses time
    const spend = (ms) => {
      let hashes = 0;
      const start = performance.now();
      while (performance.now() - start < ms) { wasm.solve(0, hashes, 5000, 0); hashes += 5000; }
      return hashes / ((performance.now() - start) / 1000);
    };
    spend(500);
    return { hashesPerSecond: spend(2000) };
  }
  solver.begin(wasm, options);
  solver.solvePart(wasm, 0);
  let parts = 0;
  const start = performance.now();
  while (performance.now() - start < 2500) solver.solvePart(wasm, ++parts);
  return { msPerPart: (performance.now() - start) / parts };
}

onmessage = async ({ data }) => {
  try {
    const solver = SOLVERS[data.puzzle];
    const wasm = await load(solver.file);
    postMessage({ ok: true, ...(data.type === "speed" ? measureSpeed(solver, wasm, data) : run(solver, wasm, data)) });
  } catch (err) {
    postMessage({ ok: false, error: String(err?.message ?? err) });
  }
};
