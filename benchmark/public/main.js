import { STUDY_COUNTS, STUDY_HASHES, targetFor, hashesForOneSecond, percentile, proofText, toHex, toCsv } from "./lib.js";

const $ = (id) => document.getElementById(id);
const ROWS = "pow-rows";
const ACTIVE = "pow-active-run"; // set during a run, so a crash or closed page is still recorded
const RUN_LIMIT_MS = 60000;

let rows = JSON.parse(localStorage.getItem(ROWS) ?? "[]");
let stopRequested = false;
let cancelTask = null;

function addRow(row) {
  rows.push(row);
  localStorage.removeItem(ACTIVE);
  showSaved();
  try {
    localStorage.setItem(ROWS, JSON.stringify(rows));
    return true;
  } catch {
    return false; // browser storage is full; the row is still in memory for download
  }
}

function showSaved() {
  $("saved").textContent = rows.length ? `${rows.length} runs saved.` : "Nothing saved yet.";
  $("download").disabled = $("clear").disabled = rows.length === 0;
}

// Sends one job to the worker, with a time limit.
function task(worker, message, limit = RUN_LIMIT_MS) {
  return new Promise((resolve, reject) => {
    const finish = (fn, value) => { clearTimeout(timer); cancelTask = null; fn(value); };
    const timer = setTimeout(() => finish(reject, new Error("Timed out")), limit);
    cancelTask = () => finish(reject, new Error("Stopped"));
    worker.onmessage = ({ data }) => (data.ok ? finish(resolve, data) : finish(reject, new Error(data.error)));
    worker.onerror = (e) => finish(reject, new Error(e.message || "Worker failed"));
    worker.postMessage(message);
  });
}

const newWorker = () => new Worker("worker.js");

function chosenPuzzle() {
  const [puzzle, bits] = $("puzzle").value.split("-");
  return { puzzle, bits: Number(bits) || undefined, parts: Number($(puzzle === "sha256" ? "parts" : "count").value) };
}

function showSettings() {
  const kind = $("puzzle").value === "sha256" ? "sha256" : "memory";
  for (const el of document.querySelectorAll("[data-for]")) el.hidden = el.dataset.for !== kind;
  $("count").value = STUDY_COUNTS[$("puzzle").value] ?? 1;
  $("hashes").value = STUDY_HASHES;
}
$("puzzle").onchange = showSettings;

function setBusy(busy) {
  for (const el of $("form").elements) if (el.id !== "stop") el.disabled = busy;
  $("stop").hidden = !busy;
  $("clear").disabled = busy || rows.length === 0;
}

const ms = (v) => (Number.isFinite(v) ? `${Math.round(v).toLocaleString()} ms` : "–");

function showResults(done) {
  const times = done.filter((r) => r.status === "solved").map((r) => r.total_ms);
  $("results").hidden = false;
  $("median").textContent = ms(percentile(times, 0.5));
  $("p95").textContent = times.length >= 20 ? ms(percentile(times, 0.95)) : "needs 20 runs";
  $("solved").textContent = `${times.length} of ${done.length}`;
  $("failed").textContent = done.length - times.length;
}

$("speed").onclick = async () => {
  const worker = newWorker();
  const chosen = chosenPuzzle();
  setBusy(true);
  $("status").textContent = "Measuring speed for a few seconds…";
  try {
    const seed = crypto.getRandomValues(new Uint8Array(32));
    const { hashesPerSecond, msPerPart } = await task(worker, { type: "speed", ...chosen, seed });
    if (chosen.puzzle === "sha256") {
      $("hashes").value = Math.max(1000, hashesForOneSecond(hashesPerSecond, chosen.parts));
      $("status").textContent = `This device tries about ${Math.round(hashesPerSecond).toLocaleString()} hashes per second.`;
    } else {
      $("count").value = Math.max(1, Math.min(1000, Math.round(1000 / msPerPart)));
      $("status").textContent = `One puzzle takes about ${Math.round(msPerPart).toLocaleString()} ms on this device.`;
    }
  } catch (err) {
    $("status").textContent = `Speed check did not finish: ${err.message}`;
  } finally {
    worker.terminate();
    setBusy(false);
  }
};

$("form").onsubmit = async (event) => {
  event.preventDefault();
  const chosen = chosenPuzzle();
  const { puzzle, bits, parts } = chosen;
  const expected = puzzle === "sha256" ? Number($("hashes").value) : undefined;
  const runs = Number($("runs").value);
  const common = {
    session_id: toHex(crypto.getRandomValues(new Uint8Array(4))),
    device: $("device").value.trim(),
    user_agent: navigator.userAgent,
    puzzle,
    parts,
    collision_bits: bits,
    expected_hashes: expected,
    power_note: $("power").value,
  };
  localStorage.setItem("pow-device", common.device);
  const target = expected && targetFor(expected, parts);
  const done = [];
  let hidden = false;
  const noteHidden = () => { if (document.hidden) hidden = true; };
  document.addEventListener("visibilitychange", noteHidden);

  let storageFull = false;
  stopRequested = false;
  setBusy(true);
  $("bar").hidden = false;
  $("bar").max = runs;
  $("bar").value = 0;

  for (let n = 1; n <= runs && !stopRequested && !storageFull; n++) {
    $("status").textContent = `Run ${n} of ${runs}…`;
    const seed = crypto.getRandomValues(new Uint8Array(32));
    const row = { ...common, run_no: n, timestamp: new Date().toISOString(), seed: toHex(seed) };
    localStorage.setItem(ACTIVE, JSON.stringify(row));
    hidden = document.hidden;
    const started = performance.now();
    const worker = newWorker(); // fresh every run, like a real login
    try {
      const r = await task(worker, { type: "run", ...chosen, seed, target });
      Object.assign(row, {
        status: "solved", total_ms: Number((performance.now() - started).toFixed(2)), solve_ms: Number(r.ms.toFixed(2)), hashes_done: puzzle === "sha256" ? r.attempts : undefined,
        attempts: r.attempts, wasm_memory_mb: r.memoryMb, nonces: r.nonces.join(" "), proofs: proofText(chosen, r.proofs),
      });
    } catch (err) {
      if (stopRequested) { localStorage.removeItem(ACTIVE); break; } // stopped by the user, not a failure
      Object.assign(row, { status: err.message === "Timed out" ? "timeout" : "error", error: err.message });
    } finally {
      worker.terminate();
    }
    row.page_hidden = hidden;
    done.push(row);
    storageFull = !addRow(row);
    showResults(done);
    $("bar").value = n;
  }

  document.removeEventListener("visibilitychange", noteHidden);
  setBusy(false);
  $("status").textContent = storageFull
    ? "Browser storage is full. Download the CSV now, before closing this page, then delete the saved results."
    : `${stopRequested ? "Stopped" : "Finished"}: ${done.length} runs saved. Download the CSV below.`;
};

$("stop").onclick = () => { stopRequested = true; cancelTask?.(); };

$("download").onclick = () => {
  const url = URL.createObjectURL(new Blob([toCsv(rows)], { type: "text/csv" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = `pow-results-${new Date().toISOString().slice(0, 19).replaceAll(":", "-")}.csv`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
};

// Two taps instead of a pop-up, so results are not deleted by accident.
let armed = false;
$("clear").onclick = () => {
  if (!armed) {
    armed = true;
    $("clear").textContent = `Tap again to delete ${rows.length} runs`;
    setTimeout(() => { armed = false; $("clear").textContent = "Delete saved results"; }, 4000);
    return;
  }
  rows = [];
  localStorage.removeItem(ROWS);
  showSaved();
};

showSettings();
$("device").value = localStorage.getItem("pow-device") ?? "";
const interrupted = localStorage.getItem(ACTIVE);
if (interrupted) {
  addRow({ ...JSON.parse(interrupted), status: "interrupted", error: "Page closed or crashed during this run" });
  $("status").textContent = "The last test was interrupted. That run is saved as a problem.";
}
showSaved();
