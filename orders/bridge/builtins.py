"""Built-in templates & type mappings for Bridge DSL."""
from __future__ import annotations

SQLITE_TYPES = {
    "int": "INTEGER",
    "float": "REAL",
    "text": "TEXT",
    "bool": "INTEGER",
    "datetime": "TEXT",
}

PY_TYPES = {
    "int": "int",
    "float": "float",
    "text": "str",
    "bool": "bool",
    "datetime": "str",
}

BUILTIN_TEMPLATES = {
    1: {
        "name": "Midnight",
        "mode": "dark",
        "colors": {
            "primary": "#6366f1", "accent": "#22d3ee", "bg": "#0f172a",
            "surface": "#1e293b", "text": "#e2e8f0", "muted": "#94a3b8",
            "border": "#334155", "success": "#22c55e", "warn": "#f59e0b",
            "danger": "#ef4444", "info": "#38bdf8",
        },
        "font": {"heading": "Inter", "body": "Inter", "mono": "JetBrains Mono", "base": 14},
        "radius": {"sm": 4, "md": 8, "lg": 16},
        "space": 4,
        "layout": "sidebar+topbar",
    },
    2: {
        "name": "Daylight",
        "mode": "light",
        "colors": {
            "primary": "#2563eb", "accent": "#f97316", "bg": "#f8fafc",
            "surface": "#ffffff", "text": "#0f172a", "muted": "#64748b",
            "border": "#e2e8f0", "success": "#16a34a", "warn": "#d97306",
            "danger": "#dc2626", "info": "#0284c7",
        },
        "font": {"heading": "Poppins", "body": "Inter", "mono": "Fira Code", "base": 15},
        "radius": {"sm": 6, "md": 12, "lg": 20},
        "space": 4,
        "layout": "topbar",
    },
    3: {
        "name": "Terminal Ops",
        "mode": "dark",
        "colors": {
            "primary": "#22c55e", "accent": "#eab308", "bg": "#050805",
            "surface": "#0d140d", "text": "#d1fae5", "muted": "#6b8f71",
            "border": "#1f3a22", "success": "#22c55e", "warn": "#eab308",
            "danger": "#f43f5e", "info": "#06b6d4",
        },
        "font": {"heading": "JetBrains Mono", "body": "JetBrains Mono", "mono": "JetBrains Mono", "base": 13},
        "radius": {"sm": 0, "md": 2, "lg": 4},
        "space": 4,
        "layout": "sidebar+topbar",
    },
}

def resolve_template(num: int | None) -> dict:
    return BUILTIN_TEMPLATES.get(num or 1, BUILTIN_TEMPLATES[1])

def render_theme_css(tpl: dict) -> str:
    lines = [":root {"]
    for k, v in tpl["colors"].items():
        lines.append(f"  --c-{k}: {v};")
    for k, v in tpl["radius"].items():
        lines.append(f"  --r-{k}: {v}px;")
    lines.append(f"  --sp: {tpl['space']}px;")
    lines.append(f"  --font-heading: '{tpl['font']['heading']}', sans-serif;")
    lines.append(f"  --font-body: '{tpl['font']['body']}', sans-serif;")
    lines.append(f"  --font-mono: '{tpl['font']['mono']}', monospace;")
    lines.append("}")
    return "\n".join(lines) + "\n"
