import { proofText } from "./lib.js";

const LOTTERY_WAIT = 120_000; // give up after this long, to spare the battery
const MAX_TICKETS = 128; // the most the server reads, enough for 5 puzzles a second
let stopSolving = null;

const $ = (id) => document.getElementById(id);
const MESSAGES = {
  wrong_login: "Wrong username or password.",
  too_many_attempts: "Too many tries. Wait a few minutes, then try again.",
  not_drawn: "Your login wasn't drawn this time. Try again, or use a device you've logged in on before.",
  stopped: "Stopped. You can try again whenever you like.",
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
    const finish = (fn, value) => { worker.terminate(); stopSolving = null; fn(value); };
    stopSolving = () => finish(resolve, null);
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

/** Keeps solving puzzles, one ticket each, until a ticket is drawn, the time is up or the person stops. */
async function enterLottery(login, reply) {
  const start = Date.now();
  const tickets = [];
  let stopped = false;
  const tick = () => {
    const seconds = Math.floor((Date.now() - start) / 1000);
    $("timer").textContent = `${seconds} seconds so far. It stops by itself after ${LOTTERY_WAIT / 60_000} minutes.`;
  };
  const stop = () => { stopped = true; stopSolving?.(); };
  $("stop").onclick = stop;
  const giveUp = setTimeout(stop, LOTTERY_WAIT);
  const timer = setInterval(tick, 1000);
  tick();
  $("waiting").hidden = false;
  show("Too many wrong logins are coming from your network, so logins are being drawn at random. Keep this page open while your browser collects tickets.");
  try {
    while (reply.status === 428 && !stopped) {
      const { seed } = reply.challenge;
      const answer = await solve(reply.challenge);
      if (!answer) break;
      reply = await send({ ...login, answer, tickets });
      tickets.push(seed);
      if (tickets.length > MAX_TICKETS) tickets.shift();
    }
    if (reply.status !== 428) return reply;
    return { error: Date.now() - start >= LOTTERY_WAIT ? "not_drawn" : "stopped" };
  } finally {
    clearTimeout(giveUp);
    clearInterval(timer);
    $("waiting").hidden = true;
  }
}

$("form").onsubmit = async (event) => {
  event.preventDefault();
  const login = { username: $("username").value, password: $("password").value };
  $("submit").disabled = true;
  show("Logging in…");
  try {
    let reply = await send(login);
    // A second round covers a puzzle that expired while a slow phone was solving it.
    for (let round = 0; reply.status === 428 && !reply.lottery && round < 2; round++) {
      show("Too many failed tries, so your browser is solving a short puzzle. This takes about a second.");
      reply = await send({ ...login, answer: await solve(reply.challenge) });
    }
    if (reply.lottery) reply = await enterLottery(login, reply);
    if (reply.ok) show("You're logged in.");
    else show(MESSAGES[reply.error] ?? "That didn't work. Try again.", true);
  } catch {
    show("Couldn't finish logging in. Check your connection and try again.", true);
  } finally {
    $("password").value = "";
    $("submit").disabled = false;
  }
};
