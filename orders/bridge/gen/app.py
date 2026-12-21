import os
import re
from pathlib import Path
from typing import Dict, List


def _extract_id(line: str) -> str:
    m = re.search(r"\{([a-zA-Z0-9_-]+)\}", line)
    return m.group(1) if m else "widget"


def _extract_label(line: str, fallback: str) -> str:
    m = re.search(r'"([^"]+)"', line)
    return m.group(1) if m else fallback.replace("_", " ").title()


def _render_widget(line: str, indent: str = "        ") -> str:
    parts = line.strip().split()
    if not parts or parts[0] != "define":
        return ""
    kind = parts[1] if len(parts) > 1 else ""
    cid = _extract_id(line)
    label = _extract_label(line, cid)

    if kind == "kpi":
        return (
            f"{indent}f_{cid} = ctk.CTkFrame(parent, corner_radius=12)\n"
            f"{indent}f_{cid}.pack(fill='x', padx=16, pady=8)\n"
            f"{indent}ctk.CTkLabel(f_{cid}, text='{label}', text_color='#94a3b8', font=('Segoe UI', 12)).pack(anchor='w', padx=14, pady=(10, 0))\n"
            f"{indent}ctk.CTkLabel(f_{cid}, text='--', font=('Segoe UI', 24, 'bold'), text_color='#6366f1').pack(anchor='w', padx=14, pady=(0, 10))\n"
        )
    if kind == "button":
        return (
            f"{indent}ctk.CTkButton(parent, text='{label}', corner_radius=8, "
            f"command=lambda: print('Clicked {cid}')).pack(anchor='w', padx=16, pady=6)\n"
        )
    if kind == "input":
        return (
            f"{indent}ctk.CTkEntry(parent, placeholder_text='{label}', width=320).pack(anchor='w', padx=16, pady=6)\n"
        )
    if kind in ("table", "chart", "card", "form", "modal"):
        return (
            f"{indent}box_{cid} = ctk.CTkFrame(parent, corner_radius=12)\n"
            f"{indent}box_{cid}.pack(fill='both', expand=True, padx=16, pady=8)\n"
            f"{indent}ctk.CTkLabel(box_{cid}, text='{label} ({kind})', font=('Segoe UI', 13, 'bold')).pack(anchor='w', padx=14, pady=12)\n"
        )
    return ""


def generate_app(script, out_dir: Path) -> List[str]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    created: List[str] = []

    app_name = getattr(script, "name", None) or "MRLL Desktop App"
    pages = getattr(script, "pages", []) or []

    # Build page methods
    nav_buttons = []
    page_methods = []
    first_page = "home"

    for i, pg in enumerate(pages):
        pid = getattr(pg, "name", f"page_{i}")
        ptitle = pid.replace("_", " ").title()
        if i == 0:
            first_page = pid
        nav_buttons.append(
            f"        ctk.CTkButton(self.sidebar, text='{ptitle}', anchor='w', fg_color='transparent', "
            f"hover_color='#1e293b', command=lambda: self.show_page('{pid}')).pack(fill='x', padx=12, pady=4)"
        )
        widgets = [_render_widget(stmt) for stmt in getattr(pg, "statements", [])]
        widgets_code = "\n".join(w for w in widgets if w) or "        ctk.CTkLabel(parent, text='Empty page').pack(padx=16, pady=16)\n"
        page_methods.append(
            f"    def build_{pid}(self, parent):\n"
            f"        ctk.CTkLabel(parent, text='{ptitle}', font=('Segoe UI', 22, 'bold')).pack(anchor='w', padx=16, pady=(16, 8))\n"
            f"{widgets_code}"
        )

    main_py = f'''import customtkinter as ctk

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("{app_name}")
        self.geometry("1024x680")
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar = ctk.CTkFrame(self, width=220, corner_radius=0, fg_color="#0f172a")
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        ctk.CTkLabel(
            self.sidebar, text="{app_name}", font=("Segoe UI", 18, "bold"), text_color="#6366f1"
        ).pack(padx=16, pady=(24, 16), anchor="w")

{chr(10).join(nav_buttons)}

        # Content area
        self.container = ctk.CTkScrollableFrame(self, corner_radius=0, fg_color="#020617")
        self.container.grid(row=0, column=1, sticky="nsew")

        self.show_page("{first_page}")

    def show_page(self, name: str):
        for widget in self.container.winfo_children():
            widget.destroy()
        builder = getattr(self, f"build_{{name}}", None)
        if builder:
            builder(self.container)

{chr(10).join(page_methods)}

if __name__ == "__main__":
    app = App()
    app.mainloop()
'''

    (out_dir / "main.py").write_text(main_py, encoding="utf-8")
    created.append("main.py")

    (out_dir / "requirements.txt").write_text("customtkinter>=5.2.0\n", encoding="utf-8")
    created.append("requirements.txt")

    run_sh = out_dir / "run.sh"
    run_sh.write_text("#!/usr/bin/env bash\npython3 main.py\n", encoding="utf-8")
    os.chmod(run_sh, 0o755)
    created.append("run.sh")

    return created
