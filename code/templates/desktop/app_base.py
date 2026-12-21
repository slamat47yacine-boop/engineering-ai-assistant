import sys
from pathlib import Path

import customtkinter as ctk
import requests

API_URL = "http://127.0.0.1:8000"

# Fallback directly to SQLite when the API server is offline
DB_DIR = Path(__file__).resolve().parent.parent / "database"
sys.path.insert(0, str(DB_DIR))
import db_base  # noqa: E402

db_base.init_db()

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class AISystemDesktop(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("AI-System Desktop")
        self.geometry("820x560")
        self.minsize(700, 480)
        self.use_api = False

        # Header
        header = ctk.CTkFrame(self, corner_radius=12)
        header.pack(fill="x", padx=16, pady=(16, 8))

        ctk.CTkLabel(
            header,
            text="AI-System Desktop",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(side="left", padx=16, pady=12)

        self.status_label = ctk.CTkLabel(
            header,
            text="Checking...",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#fbbf24",
        )
        self.status_label.pack(side="right", padx=16, pady=12)

        # KPI Row
        kpi_frame = ctk.CTkFrame(self, fg_color="transparent")
        kpi_frame.pack(fill="x", padx=16, pady=6)
        kpi_frame.grid_columnconfigure((0, 1, 2), weight=1)

        self.kpi_count = self._make_kpi(kpi_frame, 0, "Total Items", "0", "#ffffff")
        self.kpi_cats = self._make_kpi(kpi_frame, 1, "Categories", "0", "#818cf8")
        self.kpi_sum = self._make_kpi(kpi_frame, 2, "Total Value", "0.00", "#34d399")

        # Add Form
        form = ctk.CTkFrame(self, corner_radius=12)
        form.pack(fill="x", padx=16, pady=8)

        self.name_entry = ctk.CTkEntry(form, placeholder_text="Item name (e.g. Inverter 15kW)")
        self.name_entry.pack(side="left", expand=True, fill="x", padx=(12, 6), pady=12)

        self.cat_entry = ctk.CTkEntry(form, placeholder_text="Category", width=130)
        self.cat_entry.insert(0, "hardware")
        self.cat_entry.pack(side="left", padx=6, pady=12)

        self.val_entry = ctk.CTkEntry(form, placeholder_text="Value", width=90)
        self.val_entry.insert(0, "10")
        self.val_entry.pack(side="left", padx=6, pady=12)

        ctk.CTkButton(form, text="Add Item", width=100, command=self.add_item).pack(
            side="left", padx=(6, 12), pady=12
        )

        # Toolbar
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=16, pady=(4, 0))
        ctk.CTkLabel(
            toolbar,
            text="Recorded Data",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(side="left")
        ctk.CTkButton(toolbar, text="Refresh", width=80, command=self.refresh).pack(side="right")

        # Scrollable Items List
        self.list_frame = ctk.CTkScrollableFrame(self, corner_radius=12)
        self.list_frame.pack(fill="both", expand=True, padx=16, pady=(6, 16))

        self.refresh()

    def _make_kpi(self, parent, col, title, value, color):
        card = ctk.CTkFrame(parent, corner_radius=12)
        card.grid(row=0, column=col, sticky="ew", padx=4)
        ctk.CTkLabel(card, text=title, text_color="#94a3b8", font=ctk.CTkFont(size=12)).pack(
            anchor="w", padx=14, pady=(10, 0)
        )
        lbl = ctk.CTkLabel(
            card, text=value, text_color=color, font=ctk.CTkFont(size=24, weight="bold")
        )
        lbl.pack(anchor="w", padx=14, pady=(0, 10))
        return lbl

    def check_api(self):
        try:
            r = requests.get(f"{API_URL}/health", timeout=1.0)
            self.use_api = r.status_code == 200
        except Exception:
            self.use_api = False

        if self.use_api:
            self.status_label.configure(text="FastAPI Online", text_color="#34d399")
        else:
            self.status_label.configure(text="SQLite Direct (Offline API)", text_color="#fbbf24")

    def fetch_items(self):
        if self.use_api:
            try:
                return requests.get(f"{API_URL}/items", timeout=2).json().get("items", [])
            except Exception:
                pass
        return db_base.list_items()

    def add_item(self):
        name = self.name_entry.get().strip()
        cat = self.cat_entry.get().strip() or "general"
        try:
            val = float(self.val_entry.get().strip() or "0")
        except ValueError:
            val = 0.0
        if not name:
            return

        if self.use_api:
            requests.post(
                f"{API_URL}/items",
                json={"name": name, "category": cat, "value": val},
                timeout=2,
            )
        else:
            db_base.add_item(name, cat, val)

        self.name_entry.delete(0, "end")
        self.refresh()

    def delete_item(self, item_id):
        if self.use_api:
            requests.delete(f"{API_URL}/items/{item_id}", timeout=2)
        else:
            db_base.delete_item(item_id)
        self.refresh()

    def refresh(self):
        self.check_api()
        items = self.fetch_items()

        self.kpi_count.configure(text=str(len(items)))
        self.kpi_cats.configure(text=str(len({i["category"] for i in items})))
        self.kpi_sum.configure(text=f"{sum(float(i['value']) for i in items):.2f}")

        for widget in self.list_frame.winfo_children():
            widget.destroy()

        if not items:
            ctk.CTkLabel(self.list_frame, text="No items yet.", text_color="#64748b").pack(pady=24)
            return

        for item in items:
            row = ctk.CTkFrame(self.list_frame, corner_radius=8)
            row.pack(fill="x", padx=6, pady=4)

            ctk.CTkLabel(row, text=f"#{item['id']}", width=45, text_color="#94a3b8").pack(
                side="left", padx=8, pady=8
            )
            ctk.CTkLabel(
                row, text=item["name"], font=ctk.CTkFont(weight="bold"), anchor="w"
            ).pack(side="left", expand=True, fill="x", padx=6, pady=8)
            ctk.CTkLabel(row, text=item["category"], width=110, text_color="#818cf8").pack(
                side="left", padx=6, pady=8
            )
            ctk.CTkLabel(
                row, text=f"{float(item['value']):.2f}", width=80, text_color="#34d399"
            ).pack(side="left", padx=6, pady=8)
            ctk.CTkButton(
                row,
                text="Delete",
                width=65,
                fg_color="#be123c",
                hover_color="#e11d48",
                command=lambda i_id=item["id"]: self.delete_item(i_id),
            ).pack(side="right", padx=8, pady=8)


if __name__ == "__main__":
    app = AISystemDesktop()
    app.mainloop()
