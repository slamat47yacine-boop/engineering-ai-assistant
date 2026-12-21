// Bridge DSL lightweight client runtime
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
    setTimeout(() => el.remove(), 3000);
  }
};
