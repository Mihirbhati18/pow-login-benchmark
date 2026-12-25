// Runs the real browser worker file in Node.
import { readFileSync } from "node:fs";
import vm from "node:vm";

const publicFile = (name) => new URL(`../public/${name}`, import.meta.url);
const source = readFileSync(publicFile("worker.js"), "utf8");

export function askWorker(message) {
  return new Promise((resolve) => {
    const context = vm.createContext({
      WebAssembly, performance, postMessage: resolve,
      fetch: async (file) => new Response(readFileSync(publicFile(file))),
    });
    vm.runInContext(source, context);
    context.onmessage({ data: message });
  });
}
