// Checks Equi-X answers for the login server, one per line: "<challenge hex> <proof hex>".
// Replies "1" or "0" on its own line, in the same order.
import { createInterface } from "node:readline";
import { equixIsValid, loadEquix } from "./equix.js";

loadEquix();
for await (const line of createInterface({ input: process.stdin })) {
  const [challenge, proof] = line.split(" ");
  process.stdout.write(equixIsValid(Buffer.from(challenge, "hex"), proof ?? "") ? "1\n" : "0\n");
}
