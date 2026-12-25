// Independent Equihash checker. It shares no code with the solver and uses Node's BLAKE2b.
import { createHash } from "node:crypto";

export const PROOF_LENGTH = 32;

export function listEntry(seedHex, part, nonce, index) {
  const message = Buffer.alloc(44);
  Buffer.from(seedHex, "hex").copy(message);
  message.writeUInt32BE(part, 32);
  message.writeUInt32BE(nonce, 36);
  message.writeUInt32BE(index >>> 2, 40);
  const slice = createHash("blake2b512").update(message).digest().subarray((index % 4) * 16, (index % 4) * 16 + 16);
  return BigInt("0x" + slice.toString("hex"));
}

export function equihashIsValid({ seed, part, nonce, bits, proof }) {
  if (!Array.isArray(proof) || proof.length !== PROOF_LENGTH || new Set(proof).size !== PROOF_LENGTH) return false;
  if (!proof.every((i) => Number.isInteger(i) && i >= 0 && i < 2 ** (bits + 1))) return false;
  let level = proof.map((i) => ({ first: i, value: listEntry(seed, part, nonce, i) }));
  for (let round = 1; level.length > 1; round++) {
    const zeroBits = round === 5 ? 6 * bits : round * bits; // the last round clears two blocks of bits
    const next = [];
    for (let i = 0; i < level.length; i += 2) {
      const [a, b] = [level[i], level[i + 1]];
      if (a.first >= b.first) return false;
      const value = a.value ^ b.value;
      if (value >> BigInt(128 - zeroBits) !== 0n) return false;
      next.push({ first: a.first, value });
    }
    level = next;
  }
  return true;
}
