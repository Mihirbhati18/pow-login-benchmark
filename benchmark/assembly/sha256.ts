// SHA-256 puzzle solver (AssemblyScript, compiled to WebAssembly).
// Message, 40 bytes: seed (32) | part number (4, big-endian) | nonce (4, big-endian).
// With padding it fits in a single 64-byte SHA-256 block.
// A nonce solves the puzzle when the first 32 bits of the hash are below the target.

const K = memory.data<u32>([
  0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
  0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
  0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
  0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
  0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
  0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
  0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
  0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
]);
const W = memory.data(256); // message schedule
const SEED = memory.data(32);
const DIGEST = memory.data(32);

export function seedPtr(): usize { return SEED; }
export function digestPtr(): usize { return DIGEST; }

function prepare(part: u32): void {
  for (let i: usize = 0; i < 8; i++) store<u32>(W + i * 4, bswap<u32>(load<u32>(SEED + i * 4)));
  store<u32>(W + 32, part);
  store<u32>(W + 40, 0x80000000); // padding bit
  for (let i: usize = 11; i < 15; i++) store<u32>(W + i * 4, 0);
  store<u32>(W + 60, 320); // message length in bits
}

function out(i: usize, v: u32): void { store<u32>(DIGEST + i * 4, bswap<u32>(v)); }

// Returns the first 32 bits of the hash. Writes all 32 bytes only when asked.
// @ts-ignore: decorator
@inline
function hash(nonce: u32, full: bool): u32 {
  store<u32>(W + 36, nonce);
  for (let i: usize = 16; i < 64; i++) {
    const x = load<u32>(W + (i - 15) * 4);
    const y = load<u32>(W + (i - 2) * 4);
    const s0 = rotr<u32>(x, 7) ^ rotr<u32>(x, 18) ^ (x >>> 3);
    const s1 = rotr<u32>(y, 17) ^ rotr<u32>(y, 19) ^ (y >>> 10);
    store<u32>(W + i * 4, load<u32>(W + (i - 16) * 4) + s0 + load<u32>(W + (i - 7) * 4) + s1);
  }
  let a: u32 = 0x6a09e667, b: u32 = 0xbb67ae85, c: u32 = 0x3c6ef372, d: u32 = 0xa54ff53a;
  let e: u32 = 0x510e527f, f: u32 = 0x9b05688c, g: u32 = 0x1f83d9ab, h: u32 = 0x5be0cd19;
  for (let i: usize = 0; i < 64; i++) {
    const S1 = rotr<u32>(e, 6) ^ rotr<u32>(e, 11) ^ rotr<u32>(e, 25);
    const t1 = h + S1 + ((e & f) ^ (~e & g)) + load<u32>(K + i * 4) + load<u32>(W + i * 4);
    const S0 = rotr<u32>(a, 2) ^ rotr<u32>(a, 13) ^ rotr<u32>(a, 22);
    const t2 = S0 + ((a & b) ^ (a & c) ^ (b & c));
    h = g; g = f; f = e; e = d + t1;
    d = c; c = b; b = a; a = t1 + t2;
  }
  if (full) {
    out(0, a + 0x6a09e667); out(1, b + 0xbb67ae85); out(2, c + 0x3c6ef372); out(3, d + 0xa54ff53a);
    out(4, e + 0x510e527f); out(5, f + 0x9b05688c); out(6, g + 0x1f83d9ab); out(7, h + 0x5be0cd19);
  }
  return a + 0x6a09e667;
}

export function digest(part: u32, nonce: u32): void {
  prepare(part);
  hash(nonce, true);
}

// Tries `count` nonces from `start`. Returns the winning nonce, or -1 if none worked.
export function solve(part: u32, start: u32, count: u32, target: u32): f64 {
  prepare(part);
  for (let i: u32 = 0; i < count; i++) {
    if (hash(start + i, false) < target) return <f64>(start + i);
  }
  return -1;
}
