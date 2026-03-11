/* ── State ──────────────────────────────────────────────────────── */
let mediaRecorder = null;
let audioChunks   = [];
let isRecording   = false;
let sessionId     = localStorage.getItem("session_id") || "default-user";
let currentAudio  = null;

/* ── DOM refs ───────────────────────────────────────────────────── */
const recordBtn    = document.getElementById("record-btn");
const recordHint   = document.getElementById("record-hint");
const chatArea     = document.getElementById("chat-area");
const emptyState   = document.getElementById("empty-state");
const sessionBadge = document.getElementById("session-badge");
const audioUpload  = document.getElementById("audio-upload");

/* ── File upload fallback ───────────────────────────────────────── */
audioUpload.addEventListener("change", async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  recordBtn.classList.add("processing");
  recordBtn.textContent  = "⟳";
  recordHint.textContent = "Processing uploaded file…";
  const thinkingEl = addThinking();
  try {
    const formData = new FormData();
    formData.append("audio",      file, file.name);
    formData.append("session_id", sessionId);
    const res  = await fetch("/api/voice", { method: "POST", body: formData });
    const data = await res.json();
    thinkingEl.remove();
    if (!res.ok) { showError(data.detail || "Server error."); return; }
    if (data.transcript)   addUserMessage(data.transcript);
    addAgentMessage(data.response_text, data.agent_name, data.audio_base64);
    setAgentFlow(data.agent_name);
    if (data.audio_base64) playAudio(data.audio_base64);
  } catch (err) {
    thinkingEl.remove();
    showError("Upload failed: " + err.message);
  } finally {
    recordBtn.classList.remove("processing");
    recordBtn.textContent  = "🎙";
    recordHint.textContent = "Hold to speak · Space bar shortcut";
    audioUpload.value = "";
  }
});

/* ── Session ────────────────────────────────────────────────────── */
sessionBadge.textContent = "Session: " + sessionId.slice(0, 8);
sessionBadge.title = "Click to start a new session";
sessionBadge.addEventListener("click", async () => {
  const res  = await fetch("/api/session/new");
  const data = await res.json();
  sessionId  = data.session_id;
  localStorage.setItem("session_id", sessionId);
  sessionBadge.textContent = "Session: " + sessionId.slice(0, 8);
  chatArea.innerHTML = "";
  chatArea.appendChild(emptyState);
  emptyState.style.display = "flex";
});

/* ── Recording ──────────────────────────────────────────────────── */
recordBtn.addEventListener("mousedown",  startRecording);
recordBtn.addEventListener("touchstart", startRecording, { passive: true });
recordBtn.addEventListener("mouseup",    stopRecording);
recordBtn.addEventListener("mouseleave", () => { if (isRecording) stopRecording(); });
recordBtn.addEventListener("touchend",   stopRecording);

// Spacebar shortcut
document.addEventListener("keydown", (e) => {
  if (e.code === "Space" && !e.repeat && !isRecording) {
    e.preventDefault();
    startRecording();
  }
});
document.addEventListener("keyup", (e) => {
  if (e.code === "Space" && isRecording) {
    e.preventDefault();
    stopRecording();
  }
});

async function startRecording() {
  if (isRecording || recordBtn.classList.contains("processing")) return;

  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    showError("Microphone API not available. Make sure you are using http://localhost:8000 (not 127.0.0.1).");
    return;
  }

  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    audioChunks  = [];
    mediaRecorder = new MediaRecorder(stream);

    mediaRecorder.ondataavailable = (e) => {
      if (e.data.size > 0) audioChunks.push(e.data);
    };

    mediaRecorder.start(100); // collect every 100ms
    isRecording = true;
    recordBtn.classList.add("recording");
    recordBtn.textContent  = "⏹";
    recordHint.textContent = "Recording… release to send";
    recordHint.classList.add("active");

    setAgentFlow(null); // reset flow
  } catch (err) {
    if (err.name === "NotAllowedError" || err.name === "PermissionDeniedError") {
      showError("Microphone blocked. Go to System Settings → Privacy & Security → Microphone and enable your browser, then refresh.");
    } else if (err.name === "NotFoundError") {
      showError("No microphone found. Please connect a microphone and try again.");
    } else if (err.name === "NotReadableError") {
      showError("Microphone is in use by another app. Close other apps using the mic and try again.");
    } else {
      showError("Microphone error: " + err.message);
    }
  }
}

function stopRecording() {
  if (!isRecording || !mediaRecorder) return;
  isRecording = false;

  mediaRecorder.stop();
  mediaRecorder.stream.getTracks().forEach(t => t.stop());

  mediaRecorder.onstop = () => {
    const mimeType  = mediaRecorder.mimeType || "audio/webm";
    const audioBlob = new Blob(audioChunks, { type: mimeType });
    sendAudio(audioBlob, mimeType);
  };

  recordBtn.classList.remove("recording");
  recordBtn.classList.add("processing");
  recordBtn.textContent  = "⟳";
  recordHint.textContent = "Processing…";
  recordHint.classList.remove("active");
}

/* ── Send to API ────────────────────────────────────────────────── */
async function sendAudio(blob, mimeType) {
  const ext      = mimeType.includes("ogg") ? "ogg" : "webm";
  const formData = new FormData();
  formData.append("audio",      blob, `recording.${ext}`);
  formData.append("session_id", sessionId);

  // Optimistically show a thinking message
  const thinkingEl = addThinking();

  try {
    const res  = await fetch("/api/voice", { method: "POST", body: formData });
    const data = await res.json();

    thinkingEl.remove();

    if (!res.ok) {
      showError(data.detail || "Server error. Please try again.");
      return;
    }

    // Show user bubble
    if (data.transcript) addUserMessage(data.transcript);

    // Show agent bubble + play audio
    addAgentMessage(data.response_text, data.agent_name, data.audio_base64);
    setAgentFlow(data.agent_name);

    // Auto-play response
    if (data.audio_base64) playAudio(data.audio_base64);

  } catch (err) {
    thinkingEl.remove();
    showError("Network error. Is the server running?");
  } finally {
    recordBtn.classList.remove("processing");
    recordBtn.textContent  = "🎙";
    recordHint.textContent = "Hold to speak · Space bar shortcut";
  }
}

/* ── UI builders ────────────────────────────────────────────────── */
function hideEmpty() {
  emptyState.style.display = "none";
}

function addUserMessage(text) {
  hideEmpty();
  const div = document.createElement("div");
  div.className = "message user";
  div.innerHTML = `
    <div class="message-label">You</div>
    <div class="bubble">${escHtml(text)}</div>
  `;
  chatArea.appendChild(div);
  scrollBottom();
}

function addAgentMessage(text, agentName, audioB64) {
  hideEmpty();
  const tagClass = agentNameToClass(agentName);
  const div = document.createElement("div");
  div.className = "message agent";

  const msgId = "msg-" + Date.now();
  div.innerHTML = `
    <div class="message-label">
      <span class="agent-tag ${tagClass}">${escHtml(agentName)}</span>
    </div>
    <div class="bubble">${escHtml(text)}</div>
    ${audioB64 ? `
    <button class="play-btn" id="${msgId}" onclick="replayAudio('${msgId}', '${audioB64}')">
      ▶ Replay
    </button>` : ""}
  `;
  chatArea.appendChild(div);
  scrollBottom();
}

function addThinking() {
  const div = document.createElement("div");
  div.className = "thinking";
  div.innerHTML = `
    <div class="dots"><span></span><span></span><span></span></div>
    <span>Agent is thinking…</span>
  `;
  chatArea.appendChild(div);
  scrollBottom();
  return div;
}

function showError(msg) {
  hideEmpty();
  const div = document.createElement("div");
  div.className = "message agent";
  div.innerHTML = `<div class="bubble" style="color:#ff4d6d;border-color:#ff4d6d30;">⚠ ${escHtml(msg)}</div>`;
  chatArea.appendChild(div);
  scrollBottom();

  recordBtn.classList.remove("processing");
  recordBtn.textContent  = "🎙";
  recordHint.textContent = "Hold to speak · Space bar shortcut";
}

/* ── Agent flow indicator ───────────────────────────────────────── */
function setAgentFlow(activeAgent) {
  const chips = document.querySelectorAll(".agent-chip");
  chips.forEach(chip => {
    const name = chip.dataset.agent;
    if (!activeAgent) {
      chip.classList.remove("active", "inactive");
    } else if (agentNameToClass(activeAgent) === name) {
      chip.classList.add("active");
      chip.classList.remove("inactive");
    } else {
      chip.classList.add("inactive");
      chip.classList.remove("active");
    }
  });
}

/* ── Audio playback ─────────────────────────────────────────────── */
function playAudio(base64mp3) {
  if (currentAudio) { currentAudio.pause(); currentAudio = null; }
  const audio = new Audio("data:audio/mp3;base64," + base64mp3);
  currentAudio = audio;
  audio.play().catch(() => {});
}

function replayAudio(btnId, base64mp3) {
  const btn = document.getElementById(btnId);
  if (!btn) return;
  btn.classList.add("playing");
  btn.textContent = "⏸ Playing";
  playAudio(base64mp3);
  currentAudio.onended = () => {
    btn.classList.remove("playing");
    btn.innerHTML = "▶ Replay";
  };
}

/* ── Helpers ────────────────────────────────────────────────────── */
function escHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function scrollBottom() {
  chatArea.scrollTop = chatArea.scrollHeight;
}

function agentNameToClass(name) {
  if (!name) return "general";
  const n = name.toLowerCase();
  if (n.includes("research")) return "research";
  if (n.includes("code"))     return "code";
  return "general";
}
