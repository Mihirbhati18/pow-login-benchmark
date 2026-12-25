// Serves the test page to this computer and to phones on the same Wi-Fi.
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { networkInterfaces } from "node:os";
import { pathToFileURL } from "node:url";

// Only these files can be requested.
const FILES = {
  "/": ["index.html", "text/html; charset=utf-8"],
  "/style.css": ["style.css", "text/css; charset=utf-8"],
  "/main.js": ["main.js", "text/javascript; charset=utf-8"],
  "/lib.js": ["lib.js", "text/javascript; charset=utf-8"],
  "/worker.js": ["worker.js", "text/javascript; charset=utf-8"],
  "/sha256.wasm": ["sha256.wasm", "application/wasm"],
  "/equihash.wasm": ["equihash.wasm", "application/wasm"],
  "/equix.wasm": ["equix.wasm", "application/wasm"],
};

export const server = createServer(async (req, res) => {
  const file = FILES[req.url.split("?")[0]];
  if (req.method !== "GET" || !file) return res.writeHead(404).end("Not found");
  try {
    const body = await readFile(new URL(`public/${file[0]}`, import.meta.url));
    res.writeHead(200, { "content-type": file[1], "cache-control": "no-store", "x-content-type-options": "nosniff" }).end(body);
  } catch {
    res.writeHead(500).end("File missing. Run: npm run build");
  }
});

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) {
  const port = Number(process.env.PORT ?? 8080);
  server.listen(port, "0.0.0.0", () => {
    console.log(`This computer: http://localhost:${port}`);
    for (const [name, list] of Object.entries(networkInterfaces())) {
      for (const a of list) if (a.family === "IPv4" && !a.internal) console.log(`Phone (${name}): http://${a.address}:${port}`);
    }
  });
}
