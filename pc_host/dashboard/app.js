const qs = (sel) => document.querySelector(sel);

let lastPortsKey = "";
let cameraUrl = "";
let cameraImageOk = false;
let cameraProbeOk = false;
let cameraRetryTimer = null;

async function getJson(url) {
  const res = await fetch(url, { cache: "no-store" });
  const data = await res.json();
  if (!res.ok || data.ok === false) throw new Error(data.error || "istek hatasi");
  return data;
}

async function postJson(url, payload) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload || {}),
  });
  const data = await res.json();
  if (!res.ok || data.ok === false) throw new Error(data.error || "komut hatasi");
  return data;
}

function fmt(value, digits = 2) {
  return typeof value === "number" && !Number.isNaN(value) ? value.toFixed(digits) : "--";
}

function fmtDeg(value, digits = 1) {
  return typeof value === "number" && !Number.isNaN(value) ? `${value.toFixed(digits)} deg` : "--";
}

function ageText(ms) {
  if (typeof ms !== "number") return "telemetri yok";
  return ms < 1000 ? `${Math.round(ms)} ms` : `${(ms / 1000).toFixed(1)} s`;
}

function setLevel(el, level) {
  el.className = `status-card ${level || ""}`.trim();
}

function setError(text) {
  qs("#lastError").textContent = text || "";
}

function setProbe(text, ok = false) {
  cameraProbeOk = ok;
  qs("#cameraProbe").textContent = text;
  qs("#cameraProbe").className = ok ? "ok-text" : "";
}

function renderPorts(ports, selected) {
  const key = JSON.stringify((ports || []).map((p) => [p.device, p.description, p.is_teensy]));
  if (key === lastPortsKey) return;
  lastPortsKey = key;
  const select = qs("#portSelect");
  const current = select.value || selected || "";
  select.innerHTML = "";
  const auto = document.createElement("option");
  auto.value = "";
  auto.textContent = "Auto detect";
  select.appendChild(auto);
  for (const port of ports || []) {
    const opt = document.createElement("option");
    opt.value = port.device;
    opt.textContent = `${port.device} - ${port.description || "Serial"}`;
    select.appendChild(opt);
  }
  select.value = current;
}

function loadCameraImage(url) {
  const img = qs("#phoneStream");
  const overlay = qs("#cameraOverlay");
  if (!url) {
    img.removeAttribute("src");
    overlay.textContent = "kamera URL yok";
    overlay.hidden = false;
    cameraImageOk = false;
    return;
  }
  const sep = url.includes("?") ? "&" : "?";
  overlay.textContent = "baglaniyor...";
  overlay.hidden = false;
  img.src = `${url}${sep}_t=${Date.now()}`;
}

function ensureCameraEvents() {
  const img = qs("#phoneStream");
  if (img.dataset.bound) return;
  img.dataset.bound = "1";
  img.addEventListener("load", () => {
    cameraImageOk = true;
    qs("#cameraOverlay").hidden = true;
  });
  img.addEventListener("error", () => {
    cameraImageOk = false;
    qs("#cameraOverlay").textContent = "kamera goruntusu alinamadi";
    qs("#cameraOverlay").hidden = false;
  });
}

function setCameraUrl(url, reload = false) {
  if (!url) return;
  cameraUrl = url;
  qs("#cameraUrl").value = url;
  if (reload) loadCameraImage(url);
  if (!cameraRetryTimer) {
    cameraRetryTimer = setInterval(() => {
      if (!cameraImageOk && cameraUrl) loadCameraImage(cameraUrl);
    }, 10000);
  }
}

function renderJoints(tlm, tee = {}) {
  const joint = Array.isArray(tlm.joint_deg) ? tlm.joint_deg : [];
  const target = Array.isArray(tlm.target_deg)
    ? tlm.target_deg
    : Array.isArray(tee.targets_deg) ? tee.targets_deg : [];
  qs("#jointRows").innerHTML = ["J1", "J2", "J3", "J4"].map((name, i) => (
    `<tr><td>${name}</td><td>${fmt(joint[i], 2)} deg</td><td>${fmt(target[i], 2)} deg</td></tr>`
  )).join("");
}

function renderEvents(events) {
  qs("#eventCount").textContent = String((events || []).length);
  qs("#events").innerHTML = (events || []).slice(0, 12).map((event) => {
    const t = new Date(event.t_ms).toLocaleTimeString("tr-TR", {
      hour: "2-digit", minute: "2-digit", second: "2-digit",
    });
    return `<div class="event ${event.level}"><span>${t}</span><strong>${event.message}</strong></div>`;
  }).join("");
}

function renderState(state) {
  const running = Boolean(state.autonomy && state.autonomy.running);
  const tlm = state.telemetry || {};
  const demo = running ? ((state.autonomy && state.autonomy.telemetry) || {}) : {};
  const tee = demo.teensy || {};
  const hasTeensyPort = (state.ports || []).some((p) => p.is_teensy);
  const streamUrl = state.phone_stream_url || (state.camera && state.camera.stream_url) || "";

  setCameraUrl(streamUrl, !cameraUrl && Boolean(streamUrl));
  renderPorts(state.ports || [], state.port || "");

  qs("#teensyStatus").textContent = running ? "OTONOM KULLANIYOR" : state.connected ? state.port : hasTeensyPort ? "COM HAZIR" : "YOK";
  setLevel(qs("#teensyCard"), running || state.connected || hasTeensyPort ? "ok" : "warn");

  const cameraReady = Boolean(cameraUrl) && (cameraImageOk || cameraProbeOk);
  qs("#cameraStatus").textContent = cameraReady ? "HAZIR" : cameraUrl ? "TEST ET" : "URL YOK";
  setLevel(qs("#cameraCard"), cameraReady ? "ok" : "warn");

  qs("#autonomyStatus").textContent = running ? `CALISIYOR ${state.autonomy.pid}` : "DURDU";
  setLevel(qs("#autoCard"), running ? "ok" : "");

  const battery = state.battery || {};
  qs("#safetyStatus").textContent = battery.level === "critical" || battery.level === "shutdown" ? "GUC KRITIK" : "HOLD HAZIR";
  setLevel(qs("#safetyCard"), battery.level === "critical" || battery.level === "shutdown" ? "danger" : "ok");

  qs("#telemetryAge").textContent = ageText(state.telemetry_age_ms);
  qs("#motionState").textContent = state.connected ? (tlm.moving ? "hareket" : tlm.parked ? "park" : "hold") : running ? "otonomda" : "izlenmiyor";
  qs("#runMode").textContent = running ? (tee.mode || "otonom") : "hazir";

  qs("#pfCamera").className = `dot ${cameraReady ? "ok" : "warn"}`;
  qs("#pfTeensy").className = `dot ${hasTeensyPort || state.connected || running ? "ok" : "warn"}`;
  qs("#pfSafety").className = "dot ok";

  qs("#faceState").textContent = demo.state || "--";
  qs("#commandSent").textContent = tee.sent ? "GONDERILDI" : running ? "BEKLE" : "--";
  qs("#yawIntent").textContent = fmt(demo.yaw_intent, 3);
  qs("#distIntent").textContent = fmt(demo.distance_intent, 3);
  qs("#faceRatio").textContent = fmt(demo.face_height_ratio, 3);
  qs("#reachTargets").textContent = Array.isArray(tee.targets_deg)
    ? `${fmt(tee.targets_deg[1], 1)} / ${fmt(tee.targets_deg[2], 1)}`
    : "--";
  qs("#headRoll").textContent = fmtDeg(demo.head_roll_deg, 1);
  qs("#s1Servo").textContent = fmtDeg(tee.s1_servo_deg, 0);
  qs("#s1Sent").textContent = tee.s1_servo_sent ? "GONDERILDI" : running ? "BEKLE" : "--";

  qs("#autoLog").textContent = ((state.autonomy && state.autonomy.logs) || []).join("\n");
  renderJoints(tlm, tee);
  renderEvents(state.events || []);

  qs("#connectBtn").disabled = running;
  qs("#disconnectBtn").disabled = !state.connected || running;
  qs("#autoStartBtn").disabled = running || !cameraUrl;
  qs("#autoStopBtn").disabled = !running;
  qs("#autoHomeBtn").disabled = false;
  qs("#estopBtn").disabled = !(running || state.connected || hasTeensyPort);
}

async function refreshState() {
  try {
    renderState(await getJson("/api/state"));
  } catch (err) {
    setError(String(err.message || err));
  }
}

async function refreshPorts() {
  try {
    const data = await getJson("/api/ports");
    lastPortsKey = "";
    renderPorts(data.ports || [], qs("#portSelect").value);
  } catch (err) {
    setError(String(err.message || err));
  }
}

async function saveAndProbeCamera() {
  const url = qs("#cameraUrl").value.trim();
  setError("");
  setProbe("test ediliyor...");
  const data = await postJson("/api/camera", { url, probe: true });
  setCameraUrl(data.stream_url || url, true);
  if (data.probe && data.probe.ok) setProbe("backend erisimi tamam", true);
  else setProbe(`backend test hatasi: ${(data.probe && data.probe.error) || "bilinmiyor"}`, false);
  return Boolean(data.probe && data.probe.ok);
}

async function testCameraOnly() {
  const url = qs("#cameraUrl").value.trim();
  setError("");
  setProbe("test ediliyor...");
  const data = await postJson("/api/camera/test", { url });
  if (data.ok) setProbe("backend erisimi tamam", true);
  loadCameraImage(url);
}

qs("#refreshPorts").addEventListener("click", refreshPorts);
qs("#connectBtn").addEventListener("click", async () => {
  try {
    await postJson("/api/connect", { port: qs("#portSelect").value });
    await refreshState();
  } catch (err) {
    setError(String(err.message || err));
  }
});

qs("#disconnectBtn").addEventListener("click", async () => {
  try {
    await postJson("/api/disconnect", {});
    await refreshState();
  } catch (err) {
    setError(String(err.message || err));
  }
});

qs("#saveCameraBtn").addEventListener("click", async () => {
  try {
    await saveAndProbeCamera();
    await refreshState();
  } catch (err) {
    setProbe(String(err.message || err), false);
    setError(String(err.message || err));
  }
});

qs("#testCameraBtn").addEventListener("click", async () => {
  try {
    await testCameraOnly();
  } catch (err) {
    setProbe(String(err.message || err), false);
    setError(String(err.message || err));
  }
});

qs("#reloadCameraBtn").addEventListener("click", () => {
  cameraImageOk = false;
  loadCameraImage(qs("#cameraUrl").value.trim() || cameraUrl);
});

qs("#autoStartBtn").addEventListener("click", async () => {
  try {
    const ok = await saveAndProbeCamera();
    if (!ok) throw new Error("Kamera backend testinden gecmedi; IP/URL kontrol et.");
    await postJson("/api/autonomy/start", { port: qs("#portSelect").value || null });
    await refreshState();
  } catch (err) {
    setError(String(err.message || err));
  }
});

qs("#autoStopBtn").addEventListener("click", async () => {
  try {
    await postJson("/api/autonomy/stop", {});
    await refreshState();
  } catch (err) {
    setError(String(err.message || err));
  }
});

qs("#autoHomeBtn").addEventListener("click", async () => {
  try {
    qs("#autoHomeBtn").disabled = true;
    await postJson("/api/autonomy/auto_home", {});
    await refreshState();
  } catch (err) {
    setError(String(err.message || err));
  } finally {
    qs("#autoHomeBtn").disabled = false;
  }
});

qs("#estopBtn").addEventListener("click", async () => {
  try {
    await postJson("/api/command", { name: "estop" });
    await refreshState();
  } catch (err) {
    setError(String(err.message || err));
  }
});

ensureCameraEvents();
refreshPorts();
refreshState();
setInterval(refreshState, 500);
