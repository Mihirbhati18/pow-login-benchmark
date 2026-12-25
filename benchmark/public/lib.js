// Shared by the web page, the worker, the tests and the CSV checker.
export const COLUMNS = [
  "session_id", "run_no", "timestamp", "device", "user_agent", "puzzle", "parts",
  "expected_hashes", "total_ms", "solve_ms", "hashes_done", "wasm_memory_mb", "power_note",
  "page_hidden", "status", "error", "seed", "nonces",
  "collision_bits", "attempts", "proofs",
];

// Median work as a share of average work: 1 part is exponential, 5 parts is a gamma distribution.
export const MEDIAN_SHARE = { 1: Math.LN2, 5: 4.6709 / 5 };

// First 32 bits of the hash must be below this value.
export function targetFor(expectedHashes, parts) {
  return Math.max(1, Math.min(0xffffffff, Math.round(2 ** 32 / (expectedHashes / parts))));
}

// Difficulty that should give a 1-second median at this speed.
export function hashesForOneSecond(hashesPerSecond, parts) {
  return Math.round(hashesPerSecond / MEDIAN_SHARE[parts]);
}

export function percentile(values, p) {
  if (!values.length) return NaN;
  const s = [...values].sort((a, b) => a - b);
  const x = (s.length - 1) * p;
  const lo = Math.floor(x);
  return s[lo] + (s[Math.ceil(x)] - s[lo]) * (x - lo);
}

// Equihash proofs are 32 numbers of `width` bits each, packed to keep the CSV small.
export function packNumbers(numbers, width) {
  const bits = [...numbers].map((n) => n.toString(2).padStart(width, "0")).join("");
  const bytes = bits.match(/.{1,8}/g).map((b) => parseInt(b.padEnd(8, "0"), 2));
  return btoa(String.fromCharCode(...bytes));
}

export function unpackNumbers(text, width, count) {
  const bits = [...atob(text)].map((c) => c.charCodeAt(0).toString(2).padStart(8, "0")).join("");
  if (bits.length !== Math.ceil((width * count) / 8) * 8) return [];
  return Array.from({ length: count }, (_, i) => parseInt(bits.slice(i * width, (i + 1) * width), 2));
}

export const toHex = (bytes) => [...bytes].map((b) => b.toString(16).padStart(2, "0")).join("");

// Answers as text for the CSV. SHA-256 needs only its nonces.
export function proofText({ puzzle, bits }, proofs) {
  if (puzzle === "equihash") return proofs.map((p) => packNumbers(p, bits + 1)).join(" ");
  return puzzle === "equix" ? proofs.map(toHex).join(" ") : "";
}

function cell(value) {
  let s = String(value ?? "");
  if (/^[=+\-@\t\r]/.test(s)) s = "'" + s; // stop spreadsheets running text as a formula
  return /[",\r\n]/.test(s) ? `"${s.replaceAll('"', '""')}"` : s;
}

export function toCsv(rows) {
  return [COLUMNS.join(","), ...rows.map((r) => COLUMNS.map((c) => cell(r[c])).join(","))].join("\r\n") + "\r\n";
}

export function parseCsv(text) {
  const table = [[""]];
  let quoted = false;
  const src = text.replace(/^\uFEFF/, "");
  for (let i = 0; i < src.length; i++) {
    const ch = src[i];
    const row = table.at(-1);
    if (quoted) {
      if (ch !== '"') row[row.length - 1] += ch;
      else if (src[i + 1] === '"') { row[row.length - 1] += '"'; i++; }
      else quoted = false;
    } else if (ch === '"') quoted = true;
    else if (ch === ",") row.push("");
    else if (ch === "\n") table.push([""]);
    else if (ch !== "\r") row[row.length - 1] += ch;
  }
  const [head, ...body] = table.filter((r) => r.length > 1 || r[0] !== "");
  return body.map((r) => Object.fromEntries(head.map((h, i) => [h, r[i] ?? ""])));
}
