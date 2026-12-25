// Checks Equi-X answers with the verify function in Tor's own library.
// It does not use the solver, but it is not an independent implementation. The tests also
// compare the build with known answers from the original C version.
import { existsSync, readFileSync } from "node:fs";

const file = new URL("../public/equix.wasm", import.meta.url);
export const equixIsBuilt = () => existsSync(file);

let wasm;
export function loadEquix() {
  if (!equixIsBuilt()) throw new Error("equix.wasm is missing. Run: npm run build:equix");
  wasm ??= new WebAssembly.Instance(new WebAssembly.Module(readFileSync(file)), {}).exports;
  return wasm;
}

export function equixIsValid(challenge, proofHex) {
  if (challenge.length > 40 || !/^[0-9a-f]{32}$/.test(proofHex)) return false;
  const { memory, challenge_ptr, solutions_ptr, verify } = loadEquix();
  new Uint8Array(memory.buffer, challenge_ptr(), 40).set(challenge);
  new Uint8Array(memory.buffer, solutions_ptr(), 16).set(Buffer.from(proofHex, "hex"));
  return verify(challenge.length) === 1;
}
