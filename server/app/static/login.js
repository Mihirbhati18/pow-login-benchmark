import { proofText } from "./lib.js";

const $ = (id) => document.getElementById(id);
const MESSAGES = {
  wrong_login: "Wrong username or password.",
  too_many_attempts: "Too many tries. Wait a few minutes, then try again.",
  busy: "The server is busy. Try again in a minute.",
};

function show(text, bad = false) {
  $("status").textContent = text;
  $("status").className = bad ? "bad" : "";
}

async function send(login) {
  const res = await fetch("api/login", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(login),
  });
  return { status: res.status, ...(await res.json()) };
}

function solve({ puzzle, parts, bits, target, seed, token }) {
  return new Promise((resolve, reject) => {
    const worker = new Worker("worker.js");
    const finish = (fn, value) => { worker.terminate(); fn(value); };
    worker.onerror = () => finish(reject, new Error("Worker failed"));
    worker.onmessage = ({ data }) => {
      if (!data.ok) return finish(reject, new Error(data.error));
      const proofs = proofText({ puzzle, bits }, data.proofs).split(" ").filter(Boolean);
      finish(resolve, { token, nonces: data.nonces, proofs });
    };
    const bytes = Uint8Array.from(seed.match(/../g), (h) => parseInt(h, 16));
    worker.postMessage({ type: "run", puzzle, parts, bits, target, seed: bytes });
  });
}

$("form").onsubmit = async (event) => {
  event.preventDefault();
  const login = { username: $("username").value, password: $("password").value };
  $("submit").disabled = true;
  show("Logging in…");
  try {
    let reply = await send(login);
    // A second round covers a puzzle that expired while a slow phone was solving it.
    for (let round = 0; reply.status === 428 && round < 2; round++) {
      show("Too many failed tries, so your browser is solving a short puzzle. This takes about a second.");
      reply = await send({ ...login, answer: await solve(reply.challenge) });
    }
    if (reply.ok) show("You're logged in.");
    else show(MESSAGES[reply.error] ?? "That didn't work. Try again.", true);
  } catch {
    show("Couldn't finish logging in. Check your connection and try again.", true);
  } finally {
    $("password").value = "";
    $("submit").disabled = false;
  }
};
