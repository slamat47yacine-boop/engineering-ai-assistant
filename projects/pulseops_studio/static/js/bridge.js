// Bridge DSL live client runtime
window.bridge = {
  async api(path, opts = {}) {
    const res = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      ...opts,
    });
    return res.json();
  },
  toast(msg, level = "info") {
    const el = document.createElement("div");
    el.className = "fixed bottom-5 right-5 px-4 py-2 rounded-lg text-white text-sm shadow-lg z-50";
    el.style.background = level === "danger" ? "var(--c-danger)" :
                          level === "warn" ? "var(--c-warn)" :
                          level === "success" ? "var(--c-success)" : "var(--c-primary)";
    el.textContent = msg;
    document.body.appendChild(el);
    setTimeout(() => el.remove(), 2500);
  },
  async hydrate() {
    // Hydrate KPIs
    for (const el of document.querySelectorAll("[id^='kpi_'][data-table]")) {
      const tbl = el.dataset.table;
      if (!tbl) continue;
      try {
        const res = await this.api(`/api/${tbl}`);
        if (res.ok && Array.isArray(res.data)) el.textContent = res.data.length;
      } catch (e) { el.textContent = "0"; }
    }
    // Hydrate Tables
    for (const el of document.querySelectorAll("[id^='tbl_'][data-table]")) {
      const tbl = el.dataset.table;
      if (!tbl) continue;
      try {
        const res = await this.api(`/api/${tbl}`);
        const rows = (res.ok && Array.isArray(res.data)) ? res.data : [];
        if (!rows.length) {
          el.innerHTML = `<p class="text-xs opacity-70">No rows in <b>${tbl}</b> yet — add via <a href="/docs" class="underline">/docs</a>.</p>`;
          continue;
        }
        const cols = Object.keys(rows[0]);
        const head = cols.map(c => `<th class="text-left px-3 py-2 text-xs uppercase border-b" style="border-color:var(--c-border);color:var(--c-muted)">${c}</th>`).join("") + `<th class="text-right px-3 py-2 text-xs uppercase border-b" style="border-color:var(--c-border);color:var(--c-muted)">Actions</th>`;
        const body = rows.map(r => `<tr class="border-b" style="border-color:var(--c-border)">${cols.map(c => `<td class="px-3 py-2">${r[c] ?? ""}</td>`).join("")}<td class="px-3 py-2 text-right">${r.id !== undefined ? `<button onclick="bridge.deleteRow('${tbl}', ${r.id})" class="px-2 py-1 rounded text-xs text-white hover:opacity-80 transition" style="background:var(--c-danger);">Delete</button>` : ""}</td></tr>`).join("");
        el.innerHTML = `<table class="w-full border-collapse"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
      } catch (e) { el.textContent = "Failed to load " + tbl; }
    }
    // Hydrate Charts
    if (window.Chart) {
      for (const cv of document.querySelectorAll("canvas[id^='ch_'][data-table]")) {
        const tbl = cv.dataset.table;
        const type = cv.dataset.type || "bar";
        try {
          const res = await this.api(`/api/${tbl}`);
          const rows = (res.ok && Array.isArray(res.data)) ? res.data : [];
          new Chart(cv, {
            type,
            data: {
              labels: rows.length ? rows.map((r, i) => r.name || r.title || `#${i+1}`) : ["No data"],
              datasets: [{
                label: tbl,
                data: rows.length ? rows.map(r => Number(r.budget || r.amount || 1)) : [0],
                backgroundColor: ["#6366f1", "#22d3ee", "#f59e0b", "#22c55e", "#ef4444", "#a855f7"],
                borderWidth: 0
              }]
            },
            options: { responsive: true, plugins: { legend: { display: type === "doughnut" } } }
          });
        } catch (e) {}
      }
    }
  }
  async submitForm(e, table, modalId) {
    e.preventDefault();
    const form = e.target;
    const data = Object.fromEntries(new FormData(form).entries());
    // Convert numeric fields automatically
    for (const k of Object.keys(data)) {
      if (data[k] !== "" && !isNaN(data[k]) && (k.endsWith("_id") || k === "budget" || k === "amount")) {
        data[k] = Number(data[k]);
      }
    }
    try {
      const res = await this.api(`/api/${table}`, { method: "POST", body: JSON.stringify(data) });
      if (res.ok === false) {
        this.toast(res.error || "Save failed", "danger");
        return;
      }
      form.reset();
      if (modalId) this.closeModal(modalId);
      this.toast(`Saved to ${table}`, "success");
      this.hydrate();
    } catch (err) {
      this.toast("Network error saving record", "danger");
    }
  },
  openModal(id) {
    const el = document.getElementById(id);
    if (el) el.classList.remove("hidden");
  },
  closeModal(id) {
    const el = document.getElementById(id);
    if (el) el.classList.add("hidden");
  },
  async exportCSV(table) {
    const res = await this.api(`/api/${table}`);
    const rows = (res.ok && Array.isArray(res.data)) ? res.data : [];
    if (!rows.length) return this.toast(`No data in ${table}`, "warn");
    const cols = Object.keys(rows[0]);
    const csv = [cols.join(","), ...rows.map(r => cols.map(c => JSON.stringify(r[c] ?? "")).join(","))].join("
");
    const blob = new Blob([csv], { type: "text/csv" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${table}.csv`;
    a.click();
    this.toast(`Exported ${table}.csv`, "success");
  },
  async deleteRow(table, id) {
    if (!confirm(`Delete row #${id} from ${table}?`)) return;
    await this.api(`/api/${table}/${id}`, { method: "DELETE" });
    this.toast("Deleted", "warn");
    this.hydrate();
  },
  filterTable(inputId, tableDivId) {
    const q = (document.getElementById(inputId)?.value || "").toLowerCase();
    const rows = document.querySelectorAll(`#${tableDivId} tbody tr`);
    rows.forEach(tr => {
      tr.style.display = tr.textContent.toLowerCase().includes(q) ? "" : "none";
    });
  }
};
document.addEventListener("DOMContentLoaded", () => window.bridge.hydrate());
