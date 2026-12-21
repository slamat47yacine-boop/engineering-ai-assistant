"""Generate runnable Web + FastAPI + SQLite project from Bridge AST (M3.5: live UI components)."""
from __future__ import annotations
import re
from typing import Dict, List
from orders.bridge.bridge_ast import Script
from orders.bridge.builtins import resolve_template, render_theme_css
from orders.bridge.gen.db import generate_db_files, parse_db_lines

def _extract_quoted(line: str) -> str:
    m = re.search(r'"([^"]*)"', line)
    return m.group(1) if m else ""

def _extract_bind_table(line: str) -> str:
    m = re.search(r'bind\s*=\s*DB\s*\.\s*([a-zA-Z0-9_]+)', line)
    return m.group(1) if m else ""

def _extract_id(line: str) -> str:
    m = re.search(r'define\s+[a-z]+\s+([a-zA-Z0-9_-]+)', line)
    return m.group(1) if m else ""

def _parse_interacts(statements: List[str]) -> Dict[str, str]:
    """Extract simple interact bindings -> inline HTML event attributes."""
    handlers: Dict[str, str] = {}
    for raw in statements:
        line = raw.strip()
        if not line.startswith("interact "):
            continue
        # Remove spaces around punctuation caused by parser join
        compact = re.sub(r"\s*([.=(){}])\s*", r"\1", line)

        # export csv DB.<table>
        m = re.search(r"interact\s+\{?([a-zA-Z0-9_-]+)\}?\s+with\s+export\s+csv\s+DB\.([a-zA-Z0-9_]+)", compact)
        if m:
            handlers[m.group(1)] = f"onclick=\"bridge.exportCSV('{m.group(2)}')\""
            continue

        # open modal {m_id}
        m = re.search(r"interact\s+\{?([a-zA-Z0-9_-]+)\}?\s+with\s+open\s+\{?([a-zA-Z0-9_-]+)\}?", compact)
        if m:
            handlers[m.group(1)] = f"onclick=\"bridge.openModal('{m.group(2)}')\""
            continue

        # close modal {m_id}
        m = re.search(r"interact\s+\{?([a-zA-Z0-9_-]+)\}?\s+with\s+close\s+\{?([a-zA-Z0-9_-]+)\}?", compact)
        if m:
            handlers[m.group(1)] = f"onclick=\"bridge.closeModal('{m.group(2)}')\""
            continue

        # filter {t_id} ... contains {in_id}
        m = re.search(r"interact\s+\{?([a-zA-Z0-9_-]+)\}?.*filter\s+\{?([a-zA-Z0-9_-]+)\}?", compact)
        if m:
            handlers[m.group(1)] = f"oninput=\"bridge.filterTable('{m.group(1)}', 'tbl_{m.group(2)}')\""
            continue
    return handlers

def _render_statement(line: str, handlers: Dict[str, str] | None = None) -> str:
    handlers = handlers or {}
    stripped = line.strip()
    if not stripped or stripped.startswith(("interact ", "end", "col ", "action ", "opt ")):
        return ""
    if not stripped.startswith("define "):
        return ""

    parts = stripped.split()
    kind = parts[1] if len(parts) > 1 else ""
    cid = _extract_id(stripped)
    label = _extract_quoted(stripped) or cid
    table = _extract_bind_table(stripped)

    if kind == "kpi":
        return f'''
      <div class="p-5 rounded-xl border shadow-sm" style="background:var(--c-surface); border-color:var(--c-border);">
        <p class="text-xs uppercase tracking-wider mb-1" style="color:var(--c-muted);">{label}</p>
        <p id="kpi_{cid}" data-table="{table}" class="text-3xl font-bold" style="color:var(--c-primary);">--</p>
      </div>'''

    if kind == "button":
        bg = "var(--c-danger)" if "danger" in parts else "var(--c-accent)" if "accent" in parts else "var(--c-primary)"
        return f'''
      <button id="{cid}" {handlers.get(cid, f"onclick=\"bridge.toast('Clicked {label}', 'info')\"")}
        class="px-4 py-2 rounded-lg text-sm font-medium text-white shadow hover:opacity-90 transition w-fit"
        style="background:{bg};">{label}</button>'''

    if kind == "input":
        return f'''
      <input id="{cid}" type="text" placeholder="{label}"
        {handlers.get(cid, "")} class="px-3 py-2 rounded-lg border text-sm w-full outline-none"
        style="background:var(--c-bg); border-color:var(--c-border); color:var(--c-text);" />'''

    if kind == "table":
        return f'''
      <div class="rounded-xl border overflow-hidden shadow-sm" style="background:var(--c-surface); border-color:var(--c-border);">
        <div class="px-4 py-3 border-b flex items-center justify-between" style="border-color:var(--c-border);">
          <h3 class="font-semibold text-sm">{label}</h3>
          <span class="text-xs px-2 py-0.5 rounded" style="background:var(--c-bg); color:var(--c-muted);">{table or "local"}</span>
        </div>
        <div id="tbl_{cid}" data-table="{table}" class="overflow-x-auto p-3 text-sm" style="color:var(--c-muted);">
          Loading {table}...
        </div>
      </div>'''

    if kind == "chart":
        ctype = "doughnut" if "doughnut" in stripped else "line" if "line" in stripped else "bar"
        return f'''
      <div class="p-4 rounded-xl border shadow-sm" style="background:var(--c-surface); border-color:var(--c-border);">
        <h3 class="font-semibold text-sm mb-3">{label}</h3>
        <canvas id="ch_{cid}" data-table="{table}" data-type="{ctype}" height="140"></canvas>
      </div>'''

    if kind == "label":
        return f'      <h3 id="{cid}" class="text-lg font-semibold mt-2">{label}</h3>'

    if kind == "modal":
        return f'''
      <div id="{cid}" class="hidden fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
        <div class="w-full max-w-md p-6 rounded-2xl border shadow-2xl" style="background:var(--c-surface); border-color:var(--c-border);">
          <div class="flex items-center justify-between mb-4">
            <h3 class="font-semibold text-base">{label}</h3>
            <button type="button" onclick="bridge.closeModal('{cid}')" class="text-sm opacity-70 hover:opacity-100">✕</button>
          </div>
          <form onsubmit="bridge.submitForm(event, '{table or "projects"}', '{cid}')" class="space-y-3">
            <input name="name" required placeholder="Name"
              class="w-full px-3 py-2 rounded-lg border text-sm outline-none"
              style="background:var(--c-bg); border-color:var(--c-border); color:var(--c-text);" />
            <input name="client_id" type="number" value="1" placeholder="Client ID"
              class="w-full px-3 py-2 rounded-lg border text-sm outline-none"
              style="background:var(--c-bg); border-color:var(--c-border); color:var(--c-text);" />
            <input name="budget" type="number" step="0.01" placeholder="Budget"
              class="w-full px-3 py-2 rounded-lg border text-sm outline-none"
              style="background:var(--c-bg); border-color:var(--c-border); color:var(--c-text);" />
            <div class="flex justify-end gap-2 pt-2">
              <button type="button" onclick="bridge.closeModal('{cid}')"
                class="px-4 py-2 rounded-lg text-sm border" style="border-color:var(--c-border);">Cancel</button>
              <button type="submit"
                class="px-4 py-2 rounded-lg text-sm font-medium text-white" style="background:var(--c-primary);">Save</button>
            </div>
          </form>
        </div>
      </div>'''

    if kind in ("card", "form"):
        return f'''
      <div id="{cid}" class="p-4 rounded-xl border" style="background:var(--c-surface); border-color:var(--c-border);">
        <p class="font-semibold text-sm mb-1">{label}</p>
        <p class="text-xs" style="color:var(--c-muted);">{kind} container</p>
      </div>'''

    return ""

def generate_web_project(script: Script) -> Dict[str, str]:
    files: Dict[str, str] = {}
    tpl = resolve_template(script.default_tpl)
    title = script.project or "Bridge App"
    home_page = script.pages[0].name if script.pages else "home"

    table_names: List[str] = []
    if script.db:
        files.update(generate_db_files(script.db.lines))
        table_names = [t.name for t in parse_db_lines(script.db.lines)]

    files["static/css/theme.css"] = render_theme_css(tpl)

    files["static/js/bridge.js"] = """// Bridge DSL live client runtime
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
    const csv = [cols.join(","), ...rows.map(r => cols.map(c => JSON.stringify(r[c] ?? "")).join(","))].join("\n");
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
"""

    nav_links = "\n".join(
        f'        <a href="/pages/{pg.name}.html" class="block px-3 py-2 rounded-lg text-sm hover:opacity-80 transition" '
        f'style="color: var(--c-text)">{pg.name.capitalize()}</a>'
        for pg in script.pages
    )

    for pg in script.pages:
        handlers = _parse_interacts(pg.statements)
        blocks = [h for line in pg.statements if (h := _render_statement(line, handlers))]
        components_html = "\n".join(blocks) or '      <p style="color:var(--c-muted)">Empty page.</p>'

        files[f"pages/{pg.name}.html"] = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title} — {pg.name.capitalize()}</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <link rel="stylesheet" href="/static/css/theme.css" />
</head>
<body class="min-h-screen flex" style="background:var(--c-bg); color:var(--c-text); font-family:var(--font-body);">
  <aside class="w-56 p-4 border-r shrink-0" style="background:var(--c-surface); border-color:var(--c-border);">
    <h1 class="text-lg font-bold mb-6" style="color:var(--c-primary); font-family:var(--font-heading);">{title}</h1>
    <nav class="space-y-1">
{nav_links}
    </nav>
    <div class="mt-8 pt-4 border-t text-xs" style="border-color:var(--c-border); color:var(--c-muted);">
      <a href="/docs" class="underline">API Docs (/docs)</a>
    </div>
  </aside>
  <main class="flex-1 p-8 max-w-6xl">
    <h2 class="text-2xl font-semibold mb-6" style="font-family:var(--font-heading);">{pg.name.capitalize()}</h2>
    <div class="grid gap-4">
{components_html}
    </div>
  </main>
  <script src="/static/js/bridge.js"></script>
</body>
</html>
"""

    files["index.html"] = f"""<!DOCTYPE html>
<html>
<head><meta http-equiv="refresh" content="0; url=/pages/{home_page}.html" /></head>
<body>Redirecting to <a href="/pages/{home_page}.html">{home_page}</a>...</body>
</html>
"""

    router_imports = "\n".join(f"from server.routes.{t} import router as {t}_router" for t in table_names)
    router_includes = "\n".join(f"app.include_router({t}_router)" for t in table_names)
    init_db_block = """
def init_db():
    schema = Path("db/schema.sql")
    if schema.exists():
        Path("db").mkdir(exist_ok=True)
        with sqlite3.connect("db/app.db") as conn:
            conn.executescript(schema.read_text(encoding="utf-8"))
""" if script.db else "def init_db(): pass\n"

    files["server/main.py"] = f"""from pathlib import Path
import sqlite3
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
{router_imports}

app = FastAPI(title="{title}")
{init_db_block}
@app.on_event("startup")
def on_startup():
    init_db()

{router_includes}

app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/pages", StaticFiles(directory="pages"), name="pages")

@app.get("/")
def root():
    return FileResponse("index.html")
"""

    files["requirements.txt"] = "fastapi\nuvicorn\npydantic\n"
    files["run.sh"] = f"""#!/usr/bin/env bash
set -e
uvicorn server.main:app --host 127.0.0.1 --port {script.port} --reload
"""
    return files
