/* Phase 4 Step 2: charts, GIS map, notifications, users, audit logs. */

async function loadExtra() {
  try {
    const events = asList(await api("/api/events?per_page=100"), "events");

    const severity = { info: 0, warning: 0, critical: 0 };
    const modules = {};
    events.forEach((e) => {
      if (severity[e.severity] !== undefined) severity[e.severity] += 1;
      modules[e.module] = (modules[e.module] || 0) + 1;
    });

    if (window.Chart && document.getElementById("severity-chart")) {
      new Chart(document.getElementById("severity-chart"), {
        type: "doughnut",
        data: {
          labels: ["Info", "Warning", "Critical"],
          datasets: [{
            data: [severity.info, severity.warning, severity.critical],
            backgroundColor: ["#36BFFA", "#FFB547", "#FF4D5A"],
            borderWidth: 0
          }]
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { labels: { color: "#91A0B5" } } } }
      });
      new Chart(document.getElementById("module-chart"), {
        type: "bar",
        data: {
          labels: Object.keys(modules),
          datasets: [{
            label: "Events",
            data: Object.values(modules),
            backgroundColor: "#36BFFA",
            borderRadius: 6
          }]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            x: { ticks: { color: "#91A0B5" }, grid: { display: false } },
            y: { ticks: { color: "#91A0B5", stepSize: 1 }, grid: { color: "rgba(145,160,181,.15)" } }
          }
        }
      });
    }

    if (!window.L && document.getElementById("gis-map")) {
      document.getElementById("gis-map").innerHTML =
        '<p class="muted" style="padding:1rem">Map library could not load. ' +
        '<a href="https://www.openstreetmap.org/?mlat=28.367&mlon=79.4304#map=12/28.367/79.4304" target="_blank" rel="noopener">Open demo location in OpenStreetMap</a></p>';
    }
    if (window.L && document.getElementById("gis-map")) {
      const map = L.map("gis-map").setView([28.367, 79.4304], 12);
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors"
      }).addTo(map);
      L.marker([28.367, 79.4304], { icon: L.divIcon({ className: 'demo-pin', html: '<span></span>', iconSize: [22, 22], iconAnchor: [11, 11] }) }).addTo(map)
        .bindPopup("<b>Demo location, Bareilly</b><br>Simulated node position.")
        .openPopup();
      setTimeout(() => map.invalidateSize(), 300);
    }

    const notes = asList(await api("/api/notifications"), "items");
    document.getElementById("notifications-list").innerHTML = notes.length
      ? notes.map((n) => `<div class="row searchable">
          <div><strong>${esc(n.title)}</strong><br>
          <span class="muted">${esc(n.body || "")}</span><br>
          <span class="badge ${n.status === "read" ? "success" : "warning"}">${esc(n.status)}</span>
          <span class="badge">${esc(n.channel)}</span></div>
          ${n.status !== "read" ? `<div class="actions"><button class="btn" data-read="${n.id}">Mark read</button></div>` : ""}
        </div>`).join("")
      : `<p class="muted">No notifications yet.</p>`;

    const users = asList(await api("/api/users"), "items");
    document.getElementById("users-list").innerHTML = users.length
      ? users.map((u) => `<div class="row searchable">
          <div><strong>${esc(u.full_name)}</strong><br>
          <span class="muted">${esc(u.email)}</span></div>
          <span class="badge accent">${esc(u.role_display_name || u.role)}</span>
        </div>`).join("")
      : `<p class="muted">No users yet.</p>`;

    const logs = asList(await api("/api/audit-logs"), "items");
    document.getElementById("audit-list").innerHTML = logs.length
      ? logs.map((log) => `<div class="row searchable">
          <div><strong>${esc(log.action)}</strong><br>
          <span class="muted">${esc(log.entity_type || "")} ${esc(log.entity_id || "")} · ${esc(log.created_at || "")}</span></div>
        </div>`).join("")
      : `<p class="muted">No audit entries yet.</p>`;
  } catch (e) {
    showError(e.message);
  }
}

if (document.getElementById("notifications-list")) {
  loadExtra();
  document.getElementById("notifications-list").addEventListener("click", async (event) => {
    const btn = event.target.closest("[data-read]");
    if (!btn) return;
    try {
      await api(`/api/notifications/${btn.dataset.read}/read`, { method: "PATCH", body: "{}" });
      loadExtra();
    } catch (e) { showError(e.message); }
  });
}



/* Phase 4 Step 3: Hindi/English toggle and change password. */
const I18N = {
  en: {
    overview: "Overview", vehicles: "Vehicles", events: "Events",
    devices: "IoT Devices", notifications: "Notifications",
    users: "Users & Roles", audit: "Audit Logs",
    settings: "Settings", modules: "10 Modules"
  },
  hi: {
    overview: "अवलोकन", vehicles: "वाहन", events: "घटनाएँ",
    devices: "IoT उपकरण", notifications: "सूचनाएँ",
    users: "उपयोगकर्ता और भूमिकाएँ", audit: "ऑडिट लॉग",
    settings: "सेटिंग्स", modules: "10 मॉड्यूल"
  }
};
let currentLang = "en";

const langBtn = document.getElementById("lang-btn");
if (langBtn) {
  langBtn.addEventListener("click", () => {
    currentLang = currentLang === "en" ? "hi" : "en";
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.dataset.i18n;
      if (I18N[currentLang][key]) el.textContent = I18N[currentLang][key];
    });
    const active = document.querySelector(".nav-btn.active");
    if (active) document.getElementById("page-title").textContent = active.textContent;
    langBtn.textContent = currentLang === "en" ? "हिंदी" : "English";
    document.documentElement.lang = currentLang;
  });
}

const passwordForm = document.getElementById("password-form");
if (passwordForm) {
  passwordForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = document.getElementById("settings-message");
    try {
      await api("/api/auth/change-password", {
        method: "POST",
        body: JSON.stringify({
          current_password: document.getElementById("current-password").value,
          new_password: document.getElementById("new-password").value
        })
      });
      message.textContent = "Password changed successfully.";
      passwordForm.reset();
    } catch (e) {
      message.textContent = e.message;
    }
  });
}

/* Phase 5: real-time live feed. */
(function initLiveFeed() {
  const statusEl = document.getElementById("live-status");
  const feedEl = document.getElementById("live-feed");
  const simulateBtn = document.getElementById("simulate-btn");
  if (!statusEl || !feedEl) return;

  function addFeedItem(event) {
    const row = document.createElement("div");
    row.className = "row";
    const title = document.createElement("strong");
    title.textContent = event.title || event.event_type || "Event";
    const meta = document.createElement("div");
    meta.className = "muted";
    meta.textContent =
      (event.module || "") + " | " + (event.severity || "") +
      " | source: " + (event.source_type || "") +
      " | review: " + (event.review_status || "pending");
    row.appendChild(title);
    row.appendChild(meta);
    feedEl.prepend(row);
  }

  if (window.io) {
    const socket = io();
    socket.on("connect", () => { statusEl.textContent = "connected"; });
    socket.on("disconnect", () => { statusEl.textContent = "disconnected"; });
    socket.on("connection_status", (data) => {
      statusEl.textContent = data.status + " as " + data.user;
    });
    socket.on("event_created", addFeedItem);
  } else {
    statusEl.textContent = "library unavailable";
  }

  if (simulateBtn) {
    simulateBtn.addEventListener("click", async () => {
      simulateBtn.disabled = true;
      try {
        await api("/api/simulations/event", { method: "POST", body: "{}" });
      } catch (e) {
        statusEl.textContent = e.message;
      } finally {
        simulateBtn.disabled = false;
      }
    });
  }
})();

/* Phase 6: AI image analysis upload. */
(function initAiAnalysis() {
  const form = document.getElementById("ai-form");
  if (!form) return;
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = document.getElementById("ai-message");
    const fileInput = document.getElementById("ai-image");
    if (!fileInput.files.length) return;
    message.textContent = "Analyzing image on this computer...";
    try {
      const csrf = await api("/api/auth/csrf");
      const formData = new FormData();
      formData.append("image", fileInput.files[0]);
      const response = await fetch("/api/ai/analyze", {
        method: "POST",
        headers: { "X-CSRFToken": csrf.csrf_token },
        body: formData
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Analysis failed.");
      document.getElementById("ai-result").hidden = false;
      document.getElementById("ai-title").textContent = data.title;
      document.getElementById("ai-annotated").src = data.annotated_url;
      const list = document.getElementById("ai-detections");
      list.innerHTML = "";
      data.detections.forEach((item) => {
        const row = document.createElement("div");
        row.className = "row";
        row.textContent =
          item.class_name + " | confidence " + item.confidence.toFixed(2);
        list.appendChild(row);
      });
      (data.alerts || []).forEach((alert) => {
        const row = document.createElement("div");
        row.className = "row";
        row.textContent = "ALERT: " + alert.title + " (" + alert.severity + ")";
        list.appendChild(row);
      });
      message.textContent =
        "Done. Event #" + data.event_id + " saved for human review.";
    } catch (e) {
      message.textContent = e.message;
    }
  });
})();

/* Phase 6: ANPR plate reader upload. */
(function initAnpr() {
  const form = document.getElementById("anpr-form");
  if (!form) return;
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = document.getElementById("anpr-message");
    const resultBox = document.getElementById("anpr-result");
    const fileInput = document.getElementById("anpr-image");
    if (!fileInput.files.length) return;
    message.textContent = "Reading plate with OCR... first run may take a minute.";
    resultBox.innerHTML = "";
    try {
      const csrf = await api("/api/auth/csrf");
      const formData = new FormData();
      formData.append("image", fileInput.files[0]);
      const response = await fetch("/api/ai/anpr", {
        method: "POST",
        headers: { "X-CSRFToken": csrf.csrf_token },
        body: formData
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "ANPR failed.");
      const rows = [];
      rows.push("Plate: " + (data.plate || "not read"));
      rows.push("Indian format valid: " + (data.format_valid ? "yes" : "no"));
      if (data.mock_vahan) {
        rows.push(
          "Mock vehicle: " + data.mock_vahan.category + ", " +
          data.mock_vahan.colour + ", " + data.mock_vahan.fuel_type +
          " (demonstration data only)"
        );
      }
      rows.forEach((text) => {
        const row = document.createElement("div");
        row.className = "row";
        row.textContent = text;
        resultBox.appendChild(row);
      });
      message.textContent =
        "Done. Event #" + data.event_id + " saved for human verification.";
    } catch (e) {
      message.textContent = e.message;
    }
  });
})();


/* Phase 7: simulated IoT control. */
(function initIot() {
  const stateEl = document.getElementById("iot-state");
  const messageEl = document.getElementById("iot-message");
  if (!stateEl) return;

  function showState(state) {
    stateEl.textContent =
      "Water " + state.water_level_percent + "% | Glare LDR " +
      state.glare_ldr + " | Blind-spot " + state.blindspot_distance_cm +
      " cm | Bollard " + state.bollard + " | Toll barrier " +
      state.toll_barrier + " | Signal " + state.signal_mode +
      " | Mode " + state.mode;
  }

  api("/api/iot/state").then(showState).catch(() => {});

  document.querySelectorAll("[data-sensor]").forEach((button) => {
    button.addEventListener("click", async () => {
      const input = document.getElementById(button.dataset.input);
      try {
        const data = await api("/api/iot/sensor", {
          method: "POST",
          body: JSON.stringify({
            sensor: button.dataset.sensor,
            value: Number(input.value)
          })
        });
        showState(data.state);
        messageEl.textContent = data.alert_event_id
          ? "Alert event #" + data.alert_event_id + " created (simulated)."
          : "Reading saved. No threshold crossed.";
      } catch (e) {
        messageEl.textContent = e.message;
      }
    });
  });

  document.querySelectorAll("[data-device]").forEach((button) => {
    button.addEventListener("click", async () => {
      try {
        const data = await api("/api/iot/actuator", {
          method: "POST",
          body: JSON.stringify({
            device: button.dataset.device,
            action: button.dataset.action,
            vehicle_present: document.getElementById("iot-vehicle").checked
          })
        });
        showState(data.state);
        messageEl.textContent =
          button.dataset.device + " -> " + button.dataset.action + " done.";
      } catch (e) {
        messageEl.textContent = e.message;
      }
    });
  });
})();

/* Phase 8: command centre. */
(function initCommand() {
  const suspectForm = document.getElementById("suspect-form");
  if (!suspectForm) return;
  let alertId = null;
  const suspectMessage = document.getElementById("suspect-message");

  suspectForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      const data = await api("/api/command/suspect-alerts", {
        method: "POST",
        body: JSON.stringify({
          plate: document.getElementById("suspect-plate").value,
          colour: document.getElementById("suspect-colour").value,
          category: document.getElementById("suspect-category").value,
          radius_km: Number(document.getElementById("suspect-radius").value)
        })
      });
      alertId = data.id;
      suspectMessage.textContent =
        "Alert #" + alertId + " created. Simulated nodes notified within radius.";
    } catch (e) {
      suspectMessage.textContent = e.message;
    }
  });

  document.getElementById("suspect-sighting").addEventListener("click", async () => {
    if (!alertId) {
      suspectMessage.textContent = "Create an alert first.";
      return;
    }
    try {
      await api("/api/command/suspect-alerts/" + alertId + "/sighting", {
        method: "POST", body: "{}"
      });
      suspectMessage.textContent = "Simulated sighting recorded for alert #" + alertId;
    } catch (e) {
      suspectMessage.textContent = e.message;
    }
  });

  document.getElementById("suspect-clear").addEventListener("click", async () => {
    if (!alertId) {
      suspectMessage.textContent = "Create an alert first.";
      return;
    }
    try {
      await api("/api/command/suspect-alerts/" + alertId + "/all-clear", {
        method: "POST", body: "{}"
      });
      suspectMessage.textContent = "All clear. Alert #" + alertId + " closed.";
      alertId = null;
    } catch (e) {
      suspectMessage.textContent = e.message;
    }
  });

  document.getElementById("grievance-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = document.getElementById("grievance-message");
    try {
      const data = await api("/api/command/grievances", {
        method: "POST",
        body: JSON.stringify({
          title: document.getElementById("grievance-title").value,
          location: document.getElementById("grievance-location").value,
          description: document.getElementById("grievance-description").value
        })
      });
      message.textContent = "Grievance #" + data.id + " submitted for review.";
    } catch (e) {
      message.textContent = e.message;
    }
  });

  document.getElementById("analytics-btn").addEventListener("click", async () => {
    const box = document.getElementById("analytics-result");
    try {
      const data = await api("/api/command/analytics");
      box.innerHTML = "";
      [
        "Road Safety Score: " + data.road_safety_score + " / 100",
        "Total events: " + data.total_events,
        "Open critical: " + data.open_critical,
        "Open warning: " + data.open_warning,
        "Pending review: " + data.pending_review,
        "By source: " + JSON.stringify(data.by_source),
        "Formula: " + data.score_formula
      ].forEach((text) => {
        const row = document.createElement("div");
        row.className = "row";
        row.textContent = text;
        box.appendChild(row);
      });
    } catch (e) {
      box.textContent = e.message;
    }
  });
})();

/* Step 2: video analysis upload. */
(function initVideo() {
  const form = document.getElementById("video-form");
  if (!form) return;
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = document.getElementById("video-message");
    const result = document.getElementById("video-result");
    const file = document.getElementById("video-file").files[0];
    if (!file) return;
    message.textContent = "Analyzing video frames. Please wait...";
    result.innerHTML = "";
    try {
      const csrf = await api("/api/auth/csrf");
      const body = new FormData();
      body.append("video", file);
      const response = await fetch("/api/ai/analyze-video", {
        method: "POST",
        headers: { "X-CSRFToken": csrf.csrf_token },
        body
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Video analysis failed.");
      message.textContent = data.title;
      [
        "Frames analyzed: " + data.frames_analyzed,
        "Maximum vehicles: " + data.summary.vehicles,
        "Maximum persons: " + data.summary.persons,
        "Maximum animals: " + data.summary.animals,
        "Event #" + data.event_id + " saved for human review."
      ].forEach((text) => {
        const row = document.createElement("div");
        row.className = "row";
        row.textContent = text;
        result.appendChild(row);
      });
      (data.alerts || []).forEach((alert) => {
        const row = document.createElement("div");
        row.className = "row";
        row.textContent = "ALERT: " + alert.title;
        result.appendChild(row);
      });
    } catch (e) {
      message.textContent = e.message;
    }
  });
})();
