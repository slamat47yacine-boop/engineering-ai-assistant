import customtkinter as ctk

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("MRLL Desktop App")
        self.geometry("1024x680")
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar = ctk.CTkFrame(self, width=220, corner_radius=0, fg_color="#0f172a")
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        ctk.CTkLabel(
            self.sidebar, text="MRLL Desktop App", font=("Segoe UI", 18, "bold"), text_color="#6366f1"
        ).pack(padx=16, pady=(24, 16), anchor="w")

        ctk.CTkButton(self.sidebar, text='Home', anchor='w', fg_color='transparent', hover_color='#1e293b', command=lambda: self.show_page('home')).pack(fill='x', padx=12, pady=4)
        ctk.CTkButton(self.sidebar, text='Projects', anchor='w', fg_color='transparent', hover_color='#1e293b', command=lambda: self.show_page('projects')).pack(fill='x', padx=12, pady=4)
        ctk.CTkButton(self.sidebar, text='Tasks', anchor='w', fg_color='transparent', hover_color='#1e293b', command=lambda: self.show_page('tasks')).pack(fill='x', padx=12, pady=4)
        ctk.CTkButton(self.sidebar, text='Settings', anchor='w', fg_color='transparent', hover_color='#1e293b', command=lambda: self.show_page('settings')).pack(fill='x', padx=12, pady=4)

        # Content area
        self.container = ctk.CTkScrollableFrame(self, corner_radius=0, fg_color="#020617")
        self.container.grid(row=0, column=1, sticky="nsew")

        self.show_page("home")

    def show_page(self, name: str):
        for widget in self.container.winfo_children():
            widget.destroy()
        builder = getattr(self, f"build_{name}", None)
        if builder:
            builder(self.container)

    def build_home(self, parent):
        ctk.CTkLabel(parent, text='Home', font=('Segoe UI', 22, 'bold')).pack(anchor='w', padx=16, pady=(16, 8))
        f_widget = ctk.CTkFrame(parent, corner_radius=12)
        f_widget.pack(fill='x', padx=16, pady=8)
        ctk.CTkLabel(f_widget, text='Widget', text_color='#94a3b8', font=('Segoe UI', 12)).pack(anchor='w', padx=14, pady=(10, 0))
        ctk.CTkLabel(f_widget, text='--', font=('Segoe UI', 24, 'bold'), text_color='#6366f1').pack(anchor='w', padx=14, pady=(0, 10))

        f_widget = ctk.CTkFrame(parent, corner_radius=12)
        f_widget.pack(fill='x', padx=16, pady=8)
        ctk.CTkLabel(f_widget, text='Widget', text_color='#94a3b8', font=('Segoe UI', 12)).pack(anchor='w', padx=14, pady=(10, 0))
        ctk.CTkLabel(f_widget, text='--', font=('Segoe UI', 24, 'bold'), text_color='#6366f1').pack(anchor='w', padx=14, pady=(0, 10))

        f_widget = ctk.CTkFrame(parent, corner_radius=12)
        f_widget.pack(fill='x', padx=16, pady=8)
        ctk.CTkLabel(f_widget, text='Widget', text_color='#94a3b8', font=('Segoe UI', 12)).pack(anchor='w', padx=14, pady=(10, 0))
        ctk.CTkLabel(f_widget, text='--', font=('Segoe UI', 24, 'bold'), text_color='#6366f1').pack(anchor='w', padx=14, pady=(0, 10))

        box_widget = ctk.CTkFrame(parent, corner_radius=12)
        box_widget.pack(fill='both', expand=True, padx=16, pady=8)
        ctk.CTkLabel(box_widget, text='Widget (chart)', font=('Segoe UI', 13, 'bold')).pack(anchor='w', padx=14, pady=12)

        box_widget = ctk.CTkFrame(parent, corner_radius=12)
        box_widget.pack(fill='both', expand=True, padx=16, pady=8)
        ctk.CTkLabel(box_widget, text='Widget (chart)', font=('Segoe UI', 13, 'bold')).pack(anchor='w', padx=14, pady=12)

        box_widget = ctk.CTkFrame(parent, corner_radius=12)
        box_widget.pack(fill='both', expand=True, padx=16, pady=8)
        ctk.CTkLabel(box_widget, text='Widget (table)', font=('Segoe UI', 13, 'bold')).pack(anchor='w', padx=14, pady=12)

    def build_projects(self, parent):
        ctk.CTkLabel(parent, text='Projects', font=('Segoe UI', 22, 'bold')).pack(anchor='w', padx=16, pady=(16, 8))
        ctk.CTkEntry(parent, placeholder_text='Widget', width=320).pack(anchor='w', padx=16, pady=6)

        ctk.CTkButton(parent, text='Widget', corner_radius=8, command=lambda: print('Clicked widget')).pack(anchor='w', padx=16, pady=6)

        box_widget = ctk.CTkFrame(parent, corner_radius=12)
        box_widget.pack(fill='both', expand=True, padx=16, pady=8)
        ctk.CTkLabel(box_widget, text='Widget (table)', font=('Segoe UI', 13, 'bold')).pack(anchor='w', padx=14, pady=12)

        box_widget = ctk.CTkFrame(parent, corner_radius=12)
        box_widget.pack(fill='both', expand=True, padx=16, pady=8)
        ctk.CTkLabel(box_widget, text='Widget (modal)', font=('Segoe UI', 13, 'bold')).pack(anchor='w', padx=14, pady=12)

        box_widget = ctk.CTkFrame(parent, corner_radius=12)
        box_widget.pack(fill='both', expand=True, padx=16, pady=8)
        ctk.CTkLabel(box_widget, text='Widget (form)', font=('Segoe UI', 13, 'bold')).pack(anchor='w', padx=14, pady=12)

        ctk.CTkEntry(parent, placeholder_text='Widget', width=320).pack(anchor='w', padx=16, pady=6)

        ctk.CTkEntry(parent, placeholder_text='Widget', width=320).pack(anchor='w', padx=16, pady=6)

        ctk.CTkButton(parent, text='Widget', corner_radius=8, command=lambda: print('Clicked widget')).pack(anchor='w', padx=16, pady=6)

        ctk.CTkButton(parent, text='Widget', corner_radius=8, command=lambda: print('Clicked widget')).pack(anchor='w', padx=16, pady=6)

    def build_tasks(self, parent):
        ctk.CTkLabel(parent, text='Tasks', font=('Segoe UI', 22, 'bold')).pack(anchor='w', padx=16, pady=(16, 8))
        ctk.CTkButton(parent, text='Widget', corner_radius=8, command=lambda: print('Clicked widget')).pack(anchor='w', padx=16, pady=6)

        box_widget = ctk.CTkFrame(parent, corner_radius=12)
        box_widget.pack(fill='both', expand=True, padx=16, pady=8)
        ctk.CTkLabel(box_widget, text='Widget (table)', font=('Segoe UI', 13, 'bold')).pack(anchor='w', padx=14, pady=12)

    def build_settings(self, parent):
        ctk.CTkLabel(parent, text='Settings', font=('Segoe UI', 22, 'bold')).pack(anchor='w', padx=16, pady=(16, 8))
        box_widget = ctk.CTkFrame(parent, corner_radius=12)
        box_widget.pack(fill='both', expand=True, padx=16, pady=8)
        ctk.CTkLabel(box_widget, text='Widget (card)', font=('Segoe UI', 13, 'bold')).pack(anchor='w', padx=14, pady=12)

        ctk.CTkButton(parent, text='Widget', corner_radius=8, command=lambda: print('Clicked widget')).pack(anchor='w', padx=16, pady=6)

        ctk.CTkButton(parent, text='Widget', corner_radius=8, command=lambda: print('Clicked widget')).pack(anchor='w', padx=16, pady=6)

        ctk.CTkButton(parent, text='Widget', corner_radius=8, command=lambda: print('Clicked widget')).pack(anchor='w', padx=16, pady=6)


if __name__ == "__main__":
    app = App()
    app.mainloop()
