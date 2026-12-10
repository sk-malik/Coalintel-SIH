// CoalIntel AI -- frontend logic. No build step: plain fetch() calls to the
// FastAPI backend served from the same origin.

const state = {
  loggedIn: false,
  username: null,
  documents: [],       // cached list from /api/documents -- powers the table,
                        // dashboard mine count, and search
  documentSort: { key: null, dir: 1 },
  charts: {},           // keyed by canvas id, so we can destroy() before redrawing
};

// ---------- small helpers ----------

async function apiFetch(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch (_) {}
    throw new Error(detail);
  }
  return res;
}

function destroyChart(id) {
  if (state.charts[id]) {
    state.charts[id].destroy();
    delete state.charts[id];
  }
}

function safeCreateChart(canvasId, config) {
  const canvas = document.getElementById(canvasId);
  if (typeof Chart === "undefined") {
    console.error("Chart.js did not load from the CDN -- check your internet connection.");
    canvas.parentElement.innerHTML =
      '<p class="text-xs text-red-500 p-4">Chart.js failed to load (check your internet connection).</p>';
    return null;
  }
  try {
    return new Chart(canvas, config);
  } catch (err) {
    console.error(`Chart render failed for #${canvasId}:`, err);
    canvas.parentElement.innerHTML =
      `<p class="text-xs text-red-500 p-4">Chart failed to render: ${err.message}</p>`;
    return null;
  }
}

function fmtPercent(x) {
  return `${Math.round(x * 100)}%`;
}

const CATEGORY_BADGE_CLASS = {
  "Production Report": "badge-production",
  "Safety Report": "badge-safety",
  "Environmental Report": "badge-environmental",
  "Geological Report": "badge-geological",
  "Exploration Report": "badge-exploration",
  "Equipment Report": "badge-equipment",
  "Mine Development": "badge-mine-development",
  "Other Mining Documents": "badge-other",
};

function categoryBadge(category) {
  const cls = CATEGORY_BADGE_CLASS[category] || "badge-other";
  return `<span class="badge ${cls}">${category}</span>`;
}

// ---------- toast notifications ----------

function toast(message, type = "info", duration = 3500) {
  const stack = document.getElementById("toast-stack");
  const el = document.createElement("div");
  el.className = `toast toast-${type}`;
  el.textContent = message;
  stack.appendChild(el);
  setTimeout(() => {
    el.classList.add("toast-leaving");
    setTimeout(() => el.remove(), 200);
  }, duration);
}

// ---------- login / logout ----------

const loginScreen = document.getElementById("login-screen");
const appShell = document.getElementById("app-shell");

document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const username = document.getElementById("login-username").value.trim();
  const password = document.getElementById("login-password").value;
  const errorEl = document.getElementById("login-error");
  errorEl.classList.add("hidden");

  try {
    const res = await apiFetch("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
    const data = await res.json();
    state.loggedIn = true;
    state.username = data.username;
    document.getElementById("user-name-label").textContent = data.username;
    document.getElementById("user-avatar").textContent = data.username[0].toUpperCase();
    document.getElementById("topbar-username").textContent = data.username;
    document.getElementById("topbar-avatar").textContent = data.username[0].toUpperCase();

    loginScreen.classList.add("hidden");
    appShell.classList.remove("hidden");

    await loadDocuments(); // populates state.documents for the mine count + search
    switchView("dashboard");
    toast(`Welcome back, ${data.username}`, "success");
  } catch (err) {
    errorEl.textContent = err.message || "Login failed.";
    errorEl.classList.remove("hidden");
  }
});

function doLogout() {
  state.loggedIn = false;
  appShell.classList.add("hidden");
  loginScreen.classList.remove("hidden");
  document.getElementById("profile-dropdown").classList.add("hidden");
}

document.getElementById("logout-btn").addEventListener("click", doLogout);
document.getElementById("profile-logout-btn").addEventListener("click", doLogout);

// ---------- navigation ----------

const viewLoaders = {
  dashboard: loadDashboard,
  documents: () => renderDocumentsTable(),
  query: () => {},
  reports: loadReportsMineOptions,
  analytics: loadAnalyticsView,
};

function switchView(view) {
  document.querySelectorAll("[data-panel]").forEach((el) => {
    el.classList.toggle("hidden", el.dataset.panel !== view);
  });
  document.querySelectorAll(".nav-link").forEach((el) => {
    el.classList.toggle("active-nav", el.dataset.view === view);
  });
  const loader = viewLoaders[view];
  if (loader) loader();
}

document.getElementById("sidebar-nav").addEventListener("click", (e) => {
  const btn = e.target.closest(".nav-link");
  if (btn) switchView(btn.dataset.view);
});

document.querySelectorAll(".action-card[data-view]").forEach((btn) => {
  btn.addEventListener("click", () => switchView(btn.dataset.view));
});

// ---------- topbar: search ----------

const topbarSearchInput = document.getElementById("topbar-search-input");

topbarSearchInput.addEventListener("input", () => {
  const activePanel = document.querySelector('[data-panel="documents"]');
  if (!activePanel.classList.contains("hidden")) {
    renderDocumentsTable();
  }
});

topbarSearchInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && topbarSearchInput.value.trim()) {
    switchView("documents");
    renderDocumentsTable();
  }
});

// ---------- topbar: profile dropdown ----------

const profileBtn = document.getElementById("profile-btn");
const profileDropdown = document.getElementById("profile-dropdown");

profileBtn.addEventListener("click", (e) => {
  e.stopPropagation();
  profileDropdown.classList.toggle("hidden");
});

document.addEventListener("click", () => {
  profileDropdown.classList.add("hidden");
});

// ---------- documents: upload ----------

const dropzone = document.getElementById("dropzone");
const fileInput = document.getElementById("file-input");
const processingQueue = document.getElementById("processing-queue");

document.getElementById("browse-btn").addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", () => {
  [...fileInput.files].forEach(uploadFile);
  fileInput.value = "";
});

["dragenter", "dragover"].forEach((evt) =>
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.classList.add("dropzone-active");
  })
);
["dragleave", "drop"].forEach((evt) =>
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.classList.remove("dropzone-active");
  })
);
dropzone.addEventListener("drop", (e) => {
  [...e.dataTransfer.files].forEach(uploadFile);
});

const PROCESSING_STEPS = ["Extracting text", "Classifying document", "Saving record"];

async function uploadFile(file) {
  const rowId = `upload-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
  const row = document.createElement("div");
  row.id = rowId;
  row.className = "processing-row";
  row.innerHTML = `
    <div class="flex items-center justify-between text-xs">
      <span class="font-medium truncate">${file.name}</span>
      <span class="step-label text-slate-500">${PROCESSING_STEPS[0]}...</span>
    </div>
    <div class="progress-track"><div class="progress-fill"></div></div>
  `;
  processingQueue.prepend(row);

  let stepIndex = 0;
  const stepLabel = row.querySelector(".step-label");
  const fill = row.querySelector(".progress-fill");
  const tick = setInterval(() => {
    stepIndex = Math.min(stepIndex + 1, PROCESSING_STEPS.length - 1);
    stepLabel.textContent = `${PROCESSING_STEPS[stepIndex]}...`;
    fill.style.width = `${((stepIndex + 1) / (PROCESSING_STEPS.length + 1)) * 100}%`;
  }, 500);

  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await fetch("/api/documents/upload", { method: "POST", body: formData });
    clearInterval(tick);
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.detail || "Upload failed");
    }
    const data = await res.json();
    fill.style.width = "100%";
    fill.classList.add("progress-done");
    stepLabel.textContent = `Completed - ${data.category} (${fmtPercent(data.confidence)})`;
    stepLabel.classList.remove("text-slate-500");
    stepLabel.classList.add("text-emerald-400", "font-semibold");

    await loadDocuments();
    if (!document.querySelector('[data-panel="dashboard"]').classList.contains("hidden")) {
      loadDashboard();
    }
    toast(`${file.name} classified as ${data.category}`, "success");
  } catch (err) {
    clearInterval(tick);
    stepLabel.textContent = `Failed: ${err.message}`;
    stepLabel.classList.add("text-red-400", "font-semibold");
    fill.classList.add("progress-error");
    toast(`${file.name}: ${err.message}`, "error", 5000);
  }
}

// ---------- documents: list table (cache + render + search + sort) ----------

async function loadDocuments() {
  const res = await apiFetch("/api/documents");
  const data = await res.json();
  state.documents = data.documents;
  renderDocumentsTable();
}

function sortDocuments(list) {
  const { key, dir } = state.documentSort;
  if (!key) return list;
  const getVal = (d) => {
    switch (key) {
      case "mine": return (d.extracted_fields || {}).Mine || "";
      case "year": return (d.extracted_fields || {}).Year || "";
      case "production": return parseFloat(((d.extracted_fields || {}).Production || "0").replace(/,/g, "")) || 0;
      default: return d[key];
    }
  };
  return [...list].sort((a, b) => {
    const av = getVal(a), bv = getVal(b);
    if (typeof av === "number" && typeof bv === "number") return (av - bv) * dir;
    return String(av).localeCompare(String(bv)) * dir;
  });
}

function renderDocumentsTable() {
  const tbody = document.getElementById("documents-tbody");
  const emptyMsg = document.getElementById("documents-empty");
  tbody.innerHTML = "";

  const query = topbarSearchInput.value.trim().toLowerCase();
  let list = state.documents;
  if (query) {
    list = list.filter((d) => {
      const f = d.extracted_fields || {};
      return (
        d.filename.toLowerCase().includes(query) ||
        d.category.toLowerCase().includes(query) ||
        (f.Mine || "").toLowerCase().includes(query)
      );
    });
  }
  list = sortDocuments(list);

  document.getElementById("documents-count-title").textContent = `Processed Documents (${state.documents.length})`;

  if (list.length === 0) {
    emptyMsg.textContent = query ? `No documents match "${query}".` : "No documents uploaded yet.";
    emptyMsg.classList.remove("hidden");
    return;
  }
  emptyMsg.classList.add("hidden");

  for (const d of list) {
    const f = d.extracted_fields || {};
    const tr = document.createElement("tr");
    tr.className = "border-b";
    tr.style.borderColor = "var(--border-subtle)";
    tr.innerHTML = `
      <td class="py-2 pr-4 max-w-[160px] truncate" title="${d.filename}">${d.filename}</td>
      <td class="py-2 pr-4">${categoryBadge(d.category)}</td>
      <td class="py-2 pr-4">${fmtPercent(d.confidence)}</td>
      <td class="py-2 pr-4">${f.Mine || "-"}</td>
      <td class="py-2 pr-4">${f.Year || "-"}</td>
      <td class="py-2 pr-4">${f.Production || "-"}</td>
      <td class="py-2 pr-4">${d.source_page || "-"}</td>
      <td class="py-2 pr-4 text-slate-500">${new Date(d.upload_time).toLocaleString()}</td>
    `;
    tr.addEventListener("click", () => openDocumentModal(d));
    tbody.appendChild(tr);
  }
}

// ---------- document detail modal ----------

const docModalBackdrop = document.getElementById("doc-modal-backdrop");

function openDocumentModal(doc) {
  const f = doc.extracted_fields || {};
  document.getElementById("doc-modal-filename").textContent = doc.filename;
  document.getElementById("doc-modal-meta").textContent =
    `${doc.category} - ${fmtPercent(doc.confidence)} confidence - uploaded ${new Date(doc.upload_time).toLocaleString()}`;

  const fieldsEl = document.getElementById("doc-modal-fields");
  const fieldEntries = [
    ["Mine", f.Mine], ["Year", f.Year], ["Production", f.Production], ["Area", f.Area],
    ["Source", doc.source_page], ["File Type", doc.file_type.toUpperCase()],
  ];
  fieldsEl.innerHTML = fieldEntries.map(([label, value]) => `
    <div class="field-box">
      <p class="field-label">${label}</p>
      <p class="field-value">${value || "-"}</p>
    </div>
  `).join("");

  document.getElementById("doc-modal-text").textContent =
    doc.extracted_text && doc.extracted_text.trim() ? doc.extracted_text : "No extracted text available for this document.";

  docModalBackdrop.classList.remove("hidden");
}

function closeDocumentModal() {
  docModalBackdrop.classList.add("hidden");
}

document.getElementById("doc-modal-close").addEventListener("click", closeDocumentModal);
docModalBackdrop.addEventListener("click", (e) => {
  if (e.target === docModalBackdrop) closeDocumentModal();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") closeDocumentModal();
});

document.querySelectorAll('#documents-table thead th[data-sort]').forEach((th) => {
  th.addEventListener("click", () => {
    const key = th.dataset.sort;
    if (state.documentSort.key === key) {
      state.documentSort.dir *= -1;
    } else {
      state.documentSort = { key, dir: 1 };
    }
    renderDocumentsTable();
  });
});

// ---------- dashboard ----------

async function loadDashboard() {
  const res = await apiFetch("/api/analytics");
  const data = await res.json();

  document.getElementById("stat-total-docs").textContent = data.total_documents;
  document.getElementById("stat-avg-confidence").textContent = `${data.avg_extraction_confidence}%`;
  document.getElementById("stat-categories").textContent = Object.keys(data.category_distribution).length;

  const mines = new Set(
    state.documents.map((d) => (d.extracted_fields || {}).Mine).filter(Boolean)
  );
  document.getElementById("stat-mines").textContent = mines.size;

  destroyChart("productionTrendChart");
  state.charts["productionTrendChart"] = safeCreateChart("productionTrendChart", {
    type: "line",
    data: {
      labels: data.production_trend.map((p) => p.year),
      datasets: [{
        label: "Production",
        data: data.production_trend.map((p) => p.production),
        borderColor: "#f59e0b",
        backgroundColor: "rgba(245,158,11,0.12)",
        tension: 0.3,
        fill: true,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: "#64748b" }, grid: { color: "#e2e8f0" } },
        y: { ticks: { color: "#64748b" }, grid: { color: "#e2e8f0" } },
      },
    },
  });

  destroyChart("docTypeChart");
  const typeEntries = Object.entries(data.file_type_distribution);
  // one fixed colour per file type, so a type keeps its colour as uploads change
  const FILE_TYPE_COLORS = {
    PDF: "#f59e0b", Excel: "#10b981", Images: "#f43f5e",
    Word: "#8b5cf6", Other: "#0ea5e9", Others: "#0ea5e9",
  };
  const typeColors = typeEntries.map(([label]) => FILE_TYPE_COLORS[label] || "#64748b");
  state.charts["docTypeChart"] = safeCreateChart("docTypeChart", {
    type: "doughnut",
    data: {
      labels: typeEntries.map(([k]) => k),
      datasets: [{
        data: typeEntries.map(([, v]) => v),
        backgroundColor: typeColors,
        borderColor: "#ffffff",
        borderWidth: 3,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      cutout: "66%",
      plugins: { legend: { display: false } },
    },
  });

  // Total document count shown in the middle of the donut
  const totalTypeCount = typeEntries.reduce((sum, [, v]) => sum + v, 0);
  document.getElementById("docType-total").textContent = totalTypeCount;

  // Legend beside the donut: colour swatch, type name, share of documents
  const legendEl = document.getElementById("docType-legend");
  legendEl.innerHTML = typeEntries.map(([label, count], i) => `
    <div class="legend-row">
      <span class="label"><span class="dot" style="background:${typeColors[i]}"></span>${label}</span>
      <span class="value">${Math.round((count / (totalTypeCount || 1)) * 100)}%</span>
    </div>
  `).join("");
}

// ---------- AI query ----------

document.getElementById("query-btn").addEventListener("click", runQuery);
document.getElementById("query-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter") runQuery();
});

async function runQuery() {
  const question = document.getElementById("query-input").value.trim();
  if (!question) return;

  const queryBtn = document.getElementById("query-btn");
  queryBtn.disabled = true;
  queryBtn.textContent = "Thinking...";

  try {
    const res = await apiFetch("/api/query", {
      method: "POST",
      body: JSON.stringify({ question }),
    });
    const data = await res.json();

  document.getElementById("query-response").classList.remove("hidden");
  document.getElementById("query-answer").textContent = data.answer;

  const sourceCount = (data.sources || []).length;
  const verifiedBadge = document.getElementById("query-verified-badge");
  verifiedBadge.textContent = sourceCount > 0 ? `Verified from ${sourceCount} document${sourceCount > 1 ? "s" : ""}` : "No matching documents";

  const tableWrap = document.getElementById("query-table-wrap");
  const tbody = document.getElementById("query-trend-tbody");
  tbody.innerHTML = "";
  if (data.trend && data.trend.length > 0) {
    tableWrap.classList.remove("hidden");
    data.trend.forEach((p) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td>${p.year}</td><td>${p.production.toLocaleString("en-US")}</td>`;
      tbody.appendChild(tr);
    });
  } else {
    tableWrap.classList.add("hidden");
  }

  const trendWrap = document.getElementById("query-trend-wrap");
  destroyChart("queryTrendChart");
  if (data.trend && data.trend.length > 0) {
    trendWrap.classList.remove("hidden");
    state.charts["queryTrendChart"] = safeCreateChart("queryTrendChart", {
      type: "line",
      data: {
        labels: data.trend.map((p) => p.year),
        datasets: [{
          label: "Production (Tonnes)",
          data: data.trend.map((p) => p.production),
          borderColor: "#2dd4bf",
          borderWidth: 2.5,
          tension: 0.35,
          fill: true,
          // teal gradient that fades out towards the x-axis
          backgroundColor: (context) => {
            const { chart } = context;
            const { ctx, chartArea } = chart;
            if (!chartArea) return "rgba(20,184,166,0.12)";
            const gradient = ctx.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
            gradient.addColorStop(0, "rgba(20,184,166,0.28)");
            gradient.addColorStop(1, "rgba(20,184,166,0.02)");
            return gradient;
          },
          pointRadius: 4,
          pointHoverRadius: 6,
          pointBackgroundColor: "#99f6e4",
          pointBorderColor: "#0f766e",
          pointBorderWidth: 2,
        }],
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { ticks: { color: "#64748b" }, grid: { color: "#f1f5f9" } },
          y: {
            title: { display: true, text: "Production (Tonnes)", color: "#64748b", font: { size: 11 } },
            ticks: { color: "#64748b" },
            grid: { color: "#f1f5f9" },
          },
        },
      },
    });
  } else {
    trendWrap.classList.add("hidden");
  }

  const insightsWrap = document.getElementById("query-insights-wrap");
  const insightsList = document.getElementById("query-insights");
  insightsList.innerHTML = "";
  if (data.insights && data.insights.length > 0) {
    insightsWrap.classList.remove("hidden");
    data.insights.forEach((i) => {
      const li = document.createElement("li");
      li.textContent = i;
      insightsList.appendChild(li);
    });
  } else {
    insightsWrap.classList.add("hidden");
  }

  const sourcesWrap = document.getElementById("query-sources");
  sourcesWrap.innerHTML = "";
  (data.sources || []).forEach((s) => {
    const pill = document.createElement("span");
    pill.className = "source-pill";
    pill.textContent = `${s.filename}${s.page ? " - " + s.page : ""}`;
    sourcesWrap.appendChild(pill);
  });
  } catch (err) {
    toast(`Query failed: ${err.message}`, "error", 5000);
  } finally {
    queryBtn.disabled = false;
    queryBtn.textContent = "Ask AI";
  }
}

// ---------- reports ----------

async function loadReportsMineOptions() {
  const mines = [...new Set(
    state.documents.map((d) => (d.extracted_fields || {}).Mine).filter(Boolean)
  )];

  const select = document.getElementById("report-mine");
  select.innerHTML = '<option value="">All Mines</option>';
  mines.forEach((m) => {
    const opt = document.createElement("option");
    opt.value = m;
    opt.textContent = m;
    select.appendChild(opt);
  });
  updateReportPreview();
}

// Live-updates the illustrated report preview card as the form changes --
// purely cosmetic, reflects the current form selections.
function updateReportPreview() {
  const type = document.getElementById("report-type").value;
  const mine = document.getElementById("report-mine").value;
  const from = document.getElementById("report-from").value;
  const to = document.getElementById("report-to").value;

  document.getElementById("rp-type").textContent = type;
  document.getElementById("rp-mine").textContent = mine || "All Mines";
  document.getElementById("rp-period").textContent =
    (from || to) ? `${from || "…"} - ${to || "…"}` : "All available periods";
}

["report-type", "report-mine", "report-from", "report-to"].forEach((id) => {
  document.getElementById(id).addEventListener("input", updateReportPreview);
  document.getElementById(id).addEventListener("change", updateReportPreview);
});

document.getElementById("generate-report-btn").addEventListener("click", async () => {
  const statusEl = document.getElementById("report-status");
  statusEl.classList.remove("hidden", "text-red-400", "text-emerald-400");
  statusEl.textContent = "Generating report...";

  const payload = {
    report_type: document.getElementById("report-type").value,
    mine: document.getElementById("report-mine").value || null,
    period_from: document.getElementById("report-from").value ? Number(document.getElementById("report-from").value) : null,
    period_to: document.getElementById("report-to").value ? Number(document.getElementById("report-to").value) : null,
    format: document.querySelector('input[name="report-format"]:checked').value,
    sections: {
      summary: document.getElementById("sec-summary").checked,
      tables: document.getElementById("sec-tables").checked,
      insights: document.getElementById("sec-insights").checked,
      sources: document.getElementById("sec-sources").checked,
    },
  };

  try {
    const res = await fetch("/api/reports/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error("Report generation failed");

    const blob = await res.blob();
    const disposition = res.headers.get("Content-Disposition") || "";
    const match = disposition.match(/filename="(.+)"/);
    const filename = match ? match[1] : `report.${payload.format}`;

    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);

    statusEl.textContent = "Report generated successfully - download started.";
    statusEl.classList.add("text-emerald-400");
    toast("Report ready - download started", "success");
  } catch (err) {
    statusEl.textContent = err.message || "Something went wrong generating the report.";
    statusEl.classList.add("text-red-400");
    toast(err.message || "Report generation failed", "error", 5000);
  }
});

// ---------- analytics view ----------

async function loadAnalyticsView() {
  const res = await apiFetch("/api/analytics");
  const data = await res.json();

  destroyChart("categoryChart");
  const entries = Object.entries(data.category_distribution || {});
  state.charts["categoryChart"] = safeCreateChart("categoryChart", {
    type: "bar",
    data: {
      labels: entries.map(([k]) => k),
      datasets: [{
        label: "Documents",
        data: entries.map(([, v]) => v),
        backgroundColor: "#f59e0b",
        borderRadius: 6,
        maxBarThickness: 28,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false }, tooltip: { callbacks: { label: ctx => ` ${ctx.raw} documents` } } },
      indexAxis: "y",
      scales: {
        x: { beginAtZero: true, ticks: { color: "#64748b", precision: 0 }, grid: { color: "#f1f5f9" } },
        y: { ticks: { color: "#334155", font: { size: 11 } }, grid: { display: false } },
      },
    },
  });

  const yearCounts = {};
  state.documents.forEach((d) => {
    const year = (d.extracted_fields || {}).Year;
    if (year) yearCounts[year] = (yearCounts[year] || 0) + 1;
  });
  const years = Object.keys(yearCounts).sort();

  destroyChart("yearCountChart");
  state.charts["yearCountChart"] = safeCreateChart("yearCountChart", {
    type: "bar",
    data: {
      labels: years,
      datasets: [{
        label: "Documents",
        data: years.map((y) => yearCounts[y]),
        backgroundColor: "#14b8a6",
        borderRadius: 6,
        maxBarThickness: 34,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false }, tooltip: { callbacks: { label: ctx => ` ${ctx.raw} documents` } } },
      scales: {
        x: { ticks: { color: "#334155" }, grid: { display: false } },
        y: { beginAtZero: true, ticks: { color: "#64748b", precision: 0 }, grid: { color: "#f1f5f9" } },
      },
    },
  });

  const miniStatsEl = document.getElementById("analytics-mini-stats");
  const categories = entries.sort((a,b) => b[1] - a[1]);
  const total = data.total_documents || state.documents.length || 0;
  const topCategory = categories[0];
  const coverageYears = years.length;
  miniStatsEl.innerHTML = `
    <div class="metric-card">
      <div class="metric-icon blue">◈</div>
      <div><p class="metric-value">${total}</p><p class="metric-label">Indexed records</p></div>
    </div>
    <div class="metric-card">
      <div class="metric-icon teal">↗</div>
      <div><p class="metric-value">${data.avg_extraction_confidence || 0}%</p><p class="metric-label">Average extraction quality</p></div>
    </div>
    <div class="metric-card">
      <div class="metric-icon amber">▦</div>
      <div><p class="metric-value">${coverageYears}</p><p class="metric-label">Reporting years covered</p></div>
    </div>
  `;

  const insightsEl = document.getElementById("analytics-quick-insights");
  const insights = [];
  if (topCategory) insights.push({ title: "Largest document stream", text: `${topCategory[0]} accounts for ${topCategory[1]} of ${total} indexed records.` });
  if (years.length) {
    const busiest = years.reduce((a,b) => yearCounts[a] >= yearCounts[b] ? a : b);
    insights.push({ title: "Highest record coverage", text: `${busiest} contains the largest number of records with an extracted year.` });
  }
  const lowConfCount = state.documents.filter((d) => Number(d.confidence) < 0.5).length;
  if (lowConfCount) insights.push({ title: "Review queue", text: `${lowConfCount} record${lowConfCount > 1 ? "s" : ""} have extraction confidence below 50% and may need manual verification.` });
  if (!insights.length) insights.push({ title: "Ready for analysis", text: "Upload mining records to populate operational analytics." });
  insightsEl.innerHTML = insights.map(i => `<div class="insight-row"><span class="insight-mark">✓</span><div><strong>${i.title}</strong><p>${i.text}</p></div></div>`).join("");

  const qualityEl = document.getElementById("analytics-quality");
  const avg = Number(data.avg_extraction_confidence || 0);
  const low = lowConfCount;
  const qualityClass = avg >= 85 ? "quality-good" : avg >= 65 ? "quality-watch" : "quality-review";
  qualityEl.innerHTML = `
    <div class="quality-score ${qualityClass}"><span>${Math.round(avg)}%</span><small>average confidence</small></div>
    <div class="quality-bar"><span style="width:${Math.min(avg,100)}%"></span></div>
    <div class="quality-meta"><span>Records needing review</span><strong>${low}</strong></div>
  `;
}

