import customtkinter as ctk
import tkinter.ttk as ttk
import tkinter.font as tkfont
import tkinter as tk
from tkinter import filedialog, messagebox
import os
from PIL import Image, ImageTk

def get_icon_path(filename):
    return os.path.join(os.path.dirname(__file__), "icons", filename)

class ChromeProfilesApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Chrome Profiles Manager - IDE Style")
        self._setup_window()

        # Columns without "Last Used"
        self.columns = ("No", "Profile Name", "Folder", "Type")
        self.col_widths = [50, 200, 400, 100]  # Fixed widths

        self.checked_state = {}
        self.checked_state_by_id = {}
        self.all_data = []

        # Load icons
        self._load_images()

        # Layout
        self._create_top_toolbar()
        self._create_main_content()
        self._setup_treeview_style()
        self._create_context_menu()

    # ----------------- Window Setup -----------------
    def _setup_window(self):
        self.geometry("1200x700")
        self.minsize(900, 500)
        self.state('zoomed')
        self.configure(bg="#FFFFFF")  # White main background

    # ----------------- Load Images -----------------
    def _load_images(self):
        self.run_icon = ctk.CTkImage(light_image=Image.open(get_icon_path("run.png")), size=(20, 20))
        self.stop_icon = ctk.CTkImage(light_image=Image.open(get_icon_path("stop.png")), size=(20, 20))
        self.unchecked_icon = ImageTk.PhotoImage(Image.open(get_icon_path("uncheck.png")).resize((20, 20), Image.Resampling.LANCZOS))
        self.checked_icon = ImageTk.PhotoImage(Image.open(get_icon_path("checked.png")).resize((20, 20), Image.Resampling.LANCZOS))

    # ----------------- Top Toolbar -----------------
    def _create_top_toolbar(self):
        self.toolbar_frame = ctk.CTkFrame(self, height=50, fg_color="#FFFFFF")
        self.toolbar_frame.pack(side="top", fill="x")

        self.run_button = ctk.CTkButton(
            self.toolbar_frame, text="Run", width=100, height=32,
            fg_color="#2563eb", hover_color="#1e40af",
            font=ctk.CTkFont(size=14, weight="bold"), image=self.run_icon, compound="left",
            command=self.run_selected
        )
        self.run_button.pack(side="left", padx=10, pady=8)

        self.stop_button = ctk.CTkButton(
            self.toolbar_frame, text="Stop", width=100, height=32,
            fg_color="#ef4444", hover_color="#b91c1c",
            font=ctk.CTkFont(size=14, weight="bold"), image=self.stop_icon, compound="left",
            command=self.stop_action
        )
        self.stop_button.pack(side="left", padx=10, pady=8)

        self.select_folder_button = ctk.CTkButton(
            self.toolbar_frame, text="Select Folder", width=150, height=32,
            fg_color="#10b981", hover_color="#047857",
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.select_folder
        )
        self.select_folder_button.pack(side="left", padx=10, pady=8)

    # ----------------- Main Content -----------------
    def _create_main_content(self):
        self.main_content = ctk.CTkFrame(self, fg_color="#FFFFFF")
        self.main_content.pack(side="top", fill="both", expand=True)

        # Treeview
        self.tree = ttk.Treeview(self.main_content, columns=self.columns, show="tree headings", selectmode="browse")
        vsb = ctk.CTkScrollbar(self.main_content, orientation="vertical", command=self.tree.yview)
        hsb = ctk.CTkScrollbar(self.main_content, orientation="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.main_content.grid_rowconfigure(0, weight=1)
        self.main_content.grid_columnconfigure(0, weight=1)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        # Fixed-width columns
        for col, width in zip(self.columns, self.col_widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=width, anchor="w", stretch=False)  # Disable stretching

        self.tree.heading("#0", text="Select", anchor="center")
        self.tree.column("#0", width=70, anchor="center", stretch=False)

        # Row colors
        self.tree.tag_configure("oddrow", background="#FFFFFF")
        self.tree.tag_configure("evenrow", background="#F3F3F3")
        self.tree.bind("<Button-1>", self.on_tree_click)
        self.tree.bind("<Button-3>", self.on_right_click)

    # ----------------- Treeview Style -----------------
    def _setup_treeview_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        arial_font = tkfont.Font(family="Arial", size=12)
        style.configure(
            "Treeview",
            rowheight=28,
            font=arial_font,
            background="#FFFFFF",
            foreground="#000000",
            fieldbackground="#FFFFFF"
        )
        style.configure(
            "Treeview.Heading",
            font=arial_font,
            background="#C0C0C0",  # Header color
            foreground="#000000",  # Header text color
            relief="flat",
            borderwidth=0,
        )
        style.map("Treeview.Heading",
                  background=[("active", "#A9A9A9")],
                  foreground=[("active", "#000000")])

    # ----------------- Folder & Profile Logic -----------------
    def select_folder(self):
        folder_path = filedialog.askdirectory(title="Select Chrome Profiles Folder")
        if not folder_path:
            return
        self.load_profiles(folder_path)

    def load_profiles(self, folder_path):
        profile_names = [d for d in os.listdir(folder_path) if os.path.isdir(os.path.join(folder_path, d))]
        self.all_data = []
        self.checked_state.clear()
        self.checked_state_by_id.clear()
        self.tree.delete(*self.tree.get_children())

        for i, name in enumerate(profile_names):
            row = [str(i+1), name, folder_path, "Chrome"]
            self.all_data.append(row)
            tag = "evenrow" if i % 2 == 0 else "oddrow"
            item_id = self.tree.insert("", "end", text="", image=self.unchecked_icon, values=row, tags=(tag,))
            self.checked_state[item_id] = False
            self.checked_state_by_id[name] = False

    # ----------------- Treeview Events -----------------
    def on_tree_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region == "tree":
            item = self.tree.identify_row(event.y)
            if not item:
                return
            new_state = not self.checked_state.get(item, False)
            self.checked_state[item] = new_state
            profile_name = self.tree.item(item, "values")[1]
            self.checked_state_by_id[profile_name] = new_state
            if new_state:
                self.tree.item(item, image=self.checked_icon)
            else:
                self.tree.item(item, image=self.unchecked_icon)

    # ----------------- Context Menu -----------------
    def _create_context_menu(self):
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Run Selected", command=self.run_selected)
        self.context_menu.add_command(label="Select All", command=self.select_all)
        self.context_menu.add_command(label="Unselect All", command=self.unselect_all)

    def on_right_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region in ("cell", "tree"):
            self.context_menu.post(event.x_root, event.y_root)

    # ----------------- Actions -----------------
    def select_all(self):
        for item in self.tree.get_children():
            self.checked_state[item] = True
            profile_name = self.tree.item(item, "values")[1]
            self.checked_state_by_id[profile_name] = True
            self.tree.item(item, image=self.checked_icon)

    def unselect_all(self):
        for item in self.tree.get_children():
            self.checked_state[item] = False
            profile_name = self.tree.item(item, "values")[1]
            self.checked_state_by_id[profile_name] = False
            self.tree.item(item, image=self.unchecked_icon)

    def run_selected(self):
        checked_profiles = [name for name, checked in self.checked_state_by_id.items() if checked]
        if not checked_profiles:
            messagebox.showinfo("Run", "No profiles selected.")
            return
        messagebox.showinfo("Run", f"Running profiles: {', '.join(checked_profiles)}")

    def stop_action(self):
        messagebox.showinfo("Stop", "Stop action triggered.")

if __name__ == "__main__":
    app = ChromeProfilesApp()
    app.mainloop()
