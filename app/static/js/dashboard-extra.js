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
      L.marker([28.367, 79.4304]).addTo(map)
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

