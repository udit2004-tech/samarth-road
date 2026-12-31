const $ = (id) => document.getElementById(id);
let csrfToken = "";

async function getCsrf() {
  const r = await fetch("/api/auth/csrf");
  const data = await r.json();
  csrfToken = data.csrf_token || data.token || "";
  return csrfToken;
}

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (options.method && options.method !== "GET") {
    if (!csrfToken) await getCsrf();
    headers["X-CSRFToken"] = csrfToken;
  }
  const r = await fetch(path, { ...options, headers });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error || ("Request failed: " + r.status));
  return data;
}

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[c]));
}

function asList(data, key) {
  if (Array.isArray(data)) return data;
  return data.items || data[key] || data.results || [];
}

function showError(message) {
  const box = $("page-error");
  if (!box) return;
  box.textContent = message;
  box.hidden = !message;
}

/* ---------- Login page ---------- */
const loginForm = $("login-form");
if (loginForm) {
  getCsrf().catch(() => {});
  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const error = $("login-error");
    error.hidden = true;
    $("login-button").disabled = true;
    try {
      await api("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email: $("login-email").value.trim(),
          password: $("login-password").value,
          remember: $("login-remember").checked
        })
      });
      window.location.href = "/dashboard";
    } catch (e) {
      error.textContent = e.message;
      error.hidden = false;
      $("login-button").disabled = false;
    }
  });
}

/* ---------- Dashboard ---------- */
const MODULES = [
  ["ANPR & FASTag Toll", "Planned — Phase 6/8"],
  ["Two-Wheeler Compliance", "Planned — Phase 6/8"],
  ["Side-Lane Bollard", "Planned — Phase 7/8"],
  ["Overloading Detection", "Planned — Phase 6/7"],
  ["Fake Plate Detection", "Planned — Phase 6/8"],
  ["Emergency Green Corridor", "Planned — Phase 6/8"],
  ["Night Glare Detection", "Planned — Phase 6/7"],
  ["Stray Animal Detection", "Planned — Phase 6/8"],
  ["Waterlogging & Blind Spot", "Planned — Phase 7/8"],
  ["Hit-and-Run Alert", "Planned — Phase 8"]
];

function eventRow(e, withActions) {
  const sev = e.severity === "critical" ? "critical" : (e.severity === "warning" ? "warning" : "accent");
  const actions = withActions && e.review_status === "pending"
    ? `<div class="actions">
         <button class="btn" data-review="confirmed" data-id="${e.id}">Confirm</button>
         <button class="btn danger" data-review="dismissed" data-id="${e.id}">Dismiss</button>
       </div>` : "";
  return `<div class="row searchable">
    <div><strong>${esc(e.title)}</strong><br>
      <span class="muted">${esc(e.module)} · ${esc(e.location_name || "")}</span><br>
      <span class="badge ${sev}">${esc(e.severity)}</span>
      <span class="badge">${esc(e.source_type)}</span>
      <span class="badge">${esc(e.review_status)}</span>
    </div>${actions}</div>`;
}

async function loadDashboard() {
  showError("");
  try {
    const me = await api("/api/auth/me");
    const user = me.user || me;
    $("user-line").textContent = `${user.full_name || ""} · ${user.role_display_name || user.role || ""}`;

    const s = await api("/api/dashboard/summary");
    const pick = (...keys) => keys.map((k) => s[k]).find((v) => v !== undefined) ?? 0;
    const cards = [
      ["Vehicles", pick("vehicles", "total_vehicles", "vehicle_count")],
      ["Open events", pick("open_events", "events_open")],
      ["Critical open", pick("critical_open_events", "critical_events")],
      ["Pending review", pick("pending_review", "pending_reviews")],
      ["Devices online", pick("devices_online", "online_devices")],
      ["Devices offline", pick("devices_offline", "offline_devices")]
    ];
    $("summary-cards").innerHTML = cards.map(([label, value]) =>
      `<div class="card"><div class="value">${esc(value)}</div><div class="label">${esc(label)}</div></div>`
    ).join("");
    const recent = s.recent_events || [];
    $("recent-events").innerHTML = recent.length
      ? recent.map((e) => eventRow(e, false)).join("")
      : `<p class="muted">No events yet.</p>`;

    const vehicles = asList(await api("/api/vehicles?per_page=50"), "vehicles");
    $("vehicles-list").innerHTML = vehicles.length ? vehicles.map((v) =>
      `<div class="row searchable"><div><strong>${esc(v.registration_number)}</strong><br>
       <span class="muted">${esc(v.category)} · ${esc(v.colour || "")}</span></div>
       <span class="badge accent">${esc(v.data_source || "demo")}</span></div>`
    ).join("") : `<p class="muted">No vehicles yet. Add one above.</p>`;

    const events = asList(await api("/api/events?per_page=50"), "events");
    $("events-list").innerHTML = events.length
      ? events.map((e) => eventRow(e, true)).join("")
      : `<p class="muted">No events yet.</p>`;

    const devices = asList(await api("/api/devices?per_page=50"), "devices");
    $("devices-list").innerHTML = devices.length ? devices.map((d) =>
      `<div class="row searchable"><div><strong>${esc(d.name)}</strong><br>
       <span class="muted">${esc(d.device_code)} · ${esc(d.device_type)} · ${esc(d.location_name || "")}</span></div>
       <span class="badge ${d.status === "online" ? "success" : "warning"}">${esc(d.status)}</span></div>`
    ).join("") : `<p class="muted">No devices yet. Add one above.</p>`;

    $("modules-grid").innerHTML = MODULES.map(([name, status]) =>
      `<div class="card"><h3>${esc(name)}</h3><span class="badge warning">${esc(status)}</span>
       <p class="muted">Backend events, review and audit are ready. This module UI arrives in its phase — no fake controls.</p></div>`
    ).join("");
  } catch (e) {
    showError(e.message);
  }
}

if ($("summary-cards")) {
  loadDashboard();

  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      document.querySelectorAll(".section").forEach((s) => s.classList.remove("active"));
      $("section-" + btn.dataset.section).classList.add("active");
      $("page-title").textContent = btn.textContent;
    });
  });

  $("refresh-btn").addEventListener("click", loadDashboard);

  $("theme-btn").addEventListener("click", () => {
    const html = document.documentElement;
    const next = html.dataset.theme === "dark" ? "light" : "dark";
    html.dataset.theme = next;
    $("theme-btn").textContent = next === "dark" ? "Light theme" : "Dark theme";
  });

  $("global-search").addEventListener("input", (event) => {
    const q = event.target.value.toLowerCase();
    document.querySelectorAll(".section.active .searchable").forEach((row) => {
      row.style.display = row.textContent.toLowerCase().includes(q) ? "" : "none";
    });
  });

  $("logout-btn").addEventListener("click", async () => {
    try { await api("/api/auth/logout", { method: "POST", body: "{}" }); } catch (e) {}
    window.location.href = "/login";
  });

  $("vehicle-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await api("/api/vehicles", {
        method: "POST",
        body: JSON.stringify({
          registration_number: $("vehicle-registration").value.trim(),
          category: $("vehicle-category").value,
          colour: $("vehicle-colour").value.trim(),
          data_source: "demo"
        })
      });
      event.target.reset();
      loadDashboard();
    } catch (e) { showError(e.message); }
  });

  $("device-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await api("/api/devices", {
        method: "POST",
        body: JSON.stringify({
          device_code: $("device-code").value.trim(),
          name: $("device-name").value.trim(),
          device_type: $("device-type").value,
          status: "offline",
          location_name: "Demo location, Bareilly"
        })
      });
      event.target.reset();
      loadDashboard();
    } catch (e) { showError(e.message); }
  });

  $("events-list").addEventListener("click", async (event) => {
    const btn = event.target.closest("[data-review]");
    if (!btn) return;
    try {
      await api(`/api/events/${btn.dataset.id}/review`, {
        method: "PATCH",
        body: JSON.stringify({ review_status: btn.dataset.review })
      });
      loadDashboard();
    } catch (e) { showError(e.message); }
  });
}
