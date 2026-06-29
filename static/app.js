let sessionId = null;
let mediaRecorder = null;
let chunks = [];
let busy = false;

const $ = (id) => document.getElementById(id);

const statusPill = $("status-pill");
const casePicker = $("case-picker");
const consult = $("consult");
const feedbackEl = $("feedback");
const transcript = $("transcript");
const micBtn = $("mic-btn");
const micLabel = $("mic-label");
const player = $("player");

// --- Case selection ---
document.querySelectorAll(".case").forEach((btn) => {
  btn.addEventListener("click", () => startSession(btn.dataset.id));
});

async function startSession(caseId) {
  setStatus("Starting…");
  const fd = new FormData();
  fd.append("case_id", caseId);
  const res = await fetch("/api/session", { method: "POST", body: fd });
  if (!res.ok) { setStatus("Error"); return; }
  const data = await res.json();
  sessionId = data.session_id;

  casePicker.classList.add("hidden");
  feedbackEl.classList.add("hidden");
  consult.classList.remove("hidden");
  transcript.innerHTML = "";
  $("consult-title").textContent = data.case.title;
  $("consult-station").textContent = data.case.station;
  setStatus("In consultation");

  addBubble("patient", data.patient_text);
  playAudio(data.patient_audio);
}

// --- Mic: hold to talk ---
async function setupRecorder() {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  mediaRecorder = new MediaRecorder(stream);
  mediaRecorder.ondataavailable = (e) => chunks.push(e.data);
  mediaRecorder.onstop = sendTurn;
}

async function startRec() {
  if (busy) return;
  if (!mediaRecorder) {
    try { await setupRecorder(); }
    catch { alert("Microphone access is required for the demo."); return; }
  }
  chunks = [];
  mediaRecorder.start();
  micBtn.classList.add("recording");
  micLabel.textContent = "Listening… release to send";
}

function stopRec() {
  if (mediaRecorder && mediaRecorder.state === "recording") {
    mediaRecorder.stop();
    micBtn.classList.remove("recording");
  }
}

async function sendTurn() {
  const blob = new Blob(chunks, { type: "audio/webm" });
  if (blob.size < 800) { micLabel.textContent = "Hold to talk"; return; }

  setBusy(true);
  const thinking = addBubble("patient", "…", true);

  const fd = new FormData();
  fd.append("session_id", sessionId);
  fd.append("audio", blob, "turn.webm");

  try {
    const res = await fetch("/api/turn", { method: "POST", body: fd });
    const data = await res.json();
    thinking.remove();
    addBubble("doctor", data.doctor_text);
    addBubble("patient", data.patient_text);
    playAudio(data.patient_audio);
  } catch {
    thinking.remove();
    addBubble("patient", "[connection error — try again]");
  } finally {
    setBusy(false);
  }
}

micBtn.addEventListener("mousedown", startRec);
micBtn.addEventListener("mouseup", stopRec);
micBtn.addEventListener("mouseleave", stopRec);
micBtn.addEventListener("touchstart", (e) => { e.preventDefault(); startRec(); });
micBtn.addEventListener("touchend", (e) => { e.preventDefault(); stopRec(); });

// --- End & feedback ---
$("end-btn").addEventListener("click", async () => {
  setStatus("Scoring…");
  const fd = new FormData();
  fd.append("session_id", sessionId);
  const res = await fetch("/api/feedback", { method: "POST", body: fd });
  const fb = await res.json();
  renderFeedback(fb);
  consult.classList.add("hidden");
  feedbackEl.classList.remove("hidden");
  setStatus("Feedback ready");
});

$("restart-btn").addEventListener("click", () => {
  feedbackEl.classList.add("hidden");
  casePicker.classList.remove("hidden");
  setStatus("Select a case");
});

// --- Helpers ---
function addBubble(role, text, thinking = false) {
  const div = document.createElement("div");
  div.className = "bubble " + role + (thinking ? " thinking" : "");
  const who = role === "doctor" ? "You (Doctor)" : "Patient";
  div.innerHTML = `<span class="who">${who}</span>${escapeHtml(text)}`;
  transcript.appendChild(div);
  transcript.scrollTop = transcript.scrollHeight;
  return div;
}

function renderFeedback(fb) {
  $("fb-overall").textContent = fb.overall || "";
  const domains = $("fb-domains");
  domains.innerHTML = "";
  (fb.domains || []).forEach((d) => {
    const el = document.createElement("div");
    el.className = "fb-domain";
    el.innerHTML = `
      <div class="fb-domain-head">
        <span class="fb-domain-name">${escapeHtml(d.name)}</span>
        <span class="fb-score score-${d.score}">${d.score}/4</span>
      </div>
      <div class="fb-domain-comment">${escapeHtml(d.comment || "")}</div>`;
    domains.appendChild(el);
  });
  fillList("fb-did-well", fb.did_well || []);
  fillList("fb-improve", fb.improve || []);
}

function fillList(id, items) {
  const ul = $(id);
  ul.innerHTML = "";
  items.forEach((t) => {
    const li = document.createElement("li");
    li.textContent = t;
    ul.appendChild(li);
  });
}

function playAudio(dataUri) {
  if (!dataUri) return;
  player.src = dataUri;
  player.play().catch(() => {});
}

function setBusy(state) {
  busy = state;
  micBtn.classList.toggle("busy", state);
  micLabel.textContent = state ? "Patient is responding…" : "Hold to talk";
}

function setStatus(text) { statusPill.textContent = text; }

function escapeHtml(s) {
  return (s || "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}
