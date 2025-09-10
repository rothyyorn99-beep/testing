import customtkinter as ctk
import tkinter.ttk as ttk
import tkinter.font as tkfont
import tkinter as tk
from tkinter import filedialog, messagebox
import os
import json
from PIL import Image, ImageTk
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options

# ----------------------------
# Load global configuration
# ----------------------------
CONFIG_PATH = "config.json"
config_data = {}

def load_config(path=CONFIG_PATH):
    global config_data
    if os.path.exists(path):
        with open(path, "r") as f:
            config_data = json.load(f)
    else:
        config_data = {
            "thread_delay": 5,
            "max_concurrent": 3,
            "chromedriver_path": ""
        }
    return config_data

load_config()

CHROMEDRIVER_PATH = config_data.get("chromedriver_path")
MAX_CONCURRENT = config_data.get("max_concurrent", 3)
THREAD_DELAY = config_data.get("thread_delay", 5)

semaphore = threading.Semaphore(MAX_CONCURRENT)
print_lock = threading.Lock()


# ----------------------------
# Helper Functions
# ----------------------------
def get_icon_path(filename):
    return os.path.join(os.path.dirname(__file__), "icons", filename)

def load_features_from_json(path="features.json"):
    if not os.path.exists(path):
        return {}
    with open(path, "r") as f:
        data = json.load(f)
    return data.get("features", {})


# ----------------------------
# Main Application
# ----------------------------
class ChromeProfilesApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self._setup_main_window()
        self._build_menubar()

        self.checked_state = {}
        self.checked_state_by_id = {}
        self.features_by_profile = {}
        self.all_data = []

        self.BASE_PROFILE_DIR = None

        self.features_by_category = load_features_from_json()
        self.all_features = [feat for feats in self.features_by_category.values() for feat in feats]

        self._load_icons()
        self._build_toolbar()
        self._build_main_treeview()
        self._setup_treeview_style()
        self._create_context_menu()

        self.running_drivers = []
        self.driver_lock = threading.Lock()
        self.stop_event = threading.Event()

        self.itemid_to_profile = {}

    # ----------------------------
    # GUI Setup
    # ----------------------------
    def _setup_main_window(self):
        self.title("Chrome Profiles Manager - IDE Style")
        self.geometry("1200x700")
        self.minsize(900, 500)
        self.state('zoomed')
        self.configure(bg="#FFFFFF")

    def _build_menubar(self):
        menubar = tk.Menu(self)
        self.config(menu=menubar)

        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Open Folder", command=self.select_folder_and_load_profiles)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.quit)

        # Settings menu
        settings_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Settings", menu=settings_menu)
        settings_menu.add_command(label="Config", command=self.open_config_popup)

        settings_menu.add_command(label="Preferences", command=self.open_preferences)
        settings_menu.add_separator()
        settings_menu.add_command(label="About", command=self.open_about)

    def open_preferences(self):
        messagebox.showinfo("Preferences", "Preferences dialog not implemented yet.")

    def open_about(self):
        messagebox.showinfo("About", "Chrome Profiles Manager\nVersion 1.0\nPowered by CustomTkinter & Selenium.")
    def open_config_popup(self):
        popup = ctk.CTkToplevel(self)
        popup.title("Update Config")
        popup.geometry("400x250")
        popup.grab_set()

        # Labels and entries
        ctk.CTkLabel(popup, text="Thread Delay (seconds):").pack(pady=(10, 0), anchor="w", padx=10)
        thread_delay_var = tk.StringVar(value=str(config_data.get("thread_delay", 5)))
        thread_delay_entry = ctk.CTkEntry(popup, textvariable=thread_delay_var)
        thread_delay_entry.pack(pady=5, padx=10, fill="x")

        ctk.CTkLabel(popup, text="Max Concurrent:").pack(pady=(10, 0), anchor="w", padx=10)
        max_concurrent_var = tk.StringVar(value=str(config_data.get("max_concurrent", 3)))
        max_concurrent_entry = ctk.CTkEntry(popup, textvariable=max_concurrent_var)
        max_concurrent_entry.pack(pady=5, padx=10, fill="x")

        ctk.CTkLabel(popup, text="ChromeDriver Path:").pack(pady=(10, 0), anchor="w", padx=10)
        chromedriver_var = tk.StringVar(value=config_data.get("chromedriver_path", ""))
        chromedriver_entry = ctk.CTkEntry(popup, textvariable=chromedriver_var)
        chromedriver_entry.pack(pady=5, padx=10, fill="x")

        def save_config():
            try:
                config_data["thread_delay"] = int(thread_delay_var.get())
                config_data["max_concurrent"] = int(max_concurrent_var.get())
            except ValueError:
                messagebox.showerror("Invalid input", "Thread Delay and Max Concurrent must be integers!")
                return

            config_data["chromedriver_path"] = chromedriver_var.get()

            with open(CONFIG_PATH, "w") as f:
                json.dump(config_data, f, indent=4)

            # Update runtime variables
            global THREAD_DELAY, MAX_CONCURRENT, CHROMEDRIVER_PATH, semaphore
            THREAD_DELAY = config_data["thread_delay"]
            MAX_CONCURRENT = config_data["max_concurrent"]
            CHROMEDRIVER_PATH = config_data["chromedriver_path"]
            semaphore = threading.Semaphore(MAX_CONCURRENT)

            messagebox.showinfo("Config", "Configuration updated successfully!")
            popup.destroy()

        ctk.CTkButton(popup, text="Save", command=save_config).pack(pady=15)

    def _load_icons(self):
        self.run_icon = ctk.CTkImage(
            light_image=Image.open(get_icon_path("run.png")),
            size=(20, 20)
        )
        self.stop_icon = ctk.CTkImage(
            light_image=Image.open(get_icon_path("stop.png")),
            size=(20, 20)
        )

        self.unchecked_icon = ImageTk.PhotoImage(
            Image.open(get_icon_path("uncheck.png")).resize((20, 20), Image.Resampling.LANCZOS)
        )
        self.checked_icon = ImageTk.PhotoImage(
            Image.open(get_icon_path("checked.png")).resize((20, 20), Image.Resampling.LANCZOS)
        )

    def _build_toolbar(self):
        toolbar = ctk.CTkFrame(self, height=50, fg_color="#FFFFFF")
        toolbar.pack(side="top", fill="x")

        self.run_button = ctk.CTkButton(
            toolbar, text="Run", width=100, height=32,
            fg_color="#2563eb", hover_color="#1e40af",
            font=ctk.CTkFont(size=14, weight="bold"), image=self.run_icon, compound="left",
            command=self.run_selected_profile
        )
        self.run_button.pack(side="left", padx=10, pady=8)

        self.stop_button = ctk.CTkButton(
            toolbar, text="Stop", width=100, height=32,
            fg_color="#ef4444", hover_color="#b91c1c",
            font=ctk.CTkFont(size=14, weight="bold"), image=self.stop_icon, compound="left",
            command=self.stop_action
        )
        self.stop_button.pack(side="left", padx=10, pady=8)

    # ----------------------------
    # Treeview
    # ----------------------------
    def _build_main_treeview(self):
        main_frame = ctk.CTkFrame(self, fg_color="#FFFFFF")
        main_frame.pack(side="top", fill="both", expand=True)

        self.columns = ("No", "Profile Name", "Folder", "Type", "Status", "Feature")
        self.col_widths = [50, 200, 300, 100, 150, 300]

        self.tree = ttk.Treeview(main_frame, columns=self.columns, show="tree headings", selectmode="extended")

        vsb = ctk.CTkScrollbar(main_frame, orientation="vertical", command=self.tree.yview)
        hsb = ctk.CTkScrollbar(main_frame, orientation="horizontal", command=self.tree.xview)

        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        main_frame.grid_rowconfigure(0, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        self.tree.heading("#0", text="Select", anchor="center")
        self.tree.column("#0", width=70, anchor="center", stretch=False)

        for col, width in zip(self.columns, self.col_widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=width, anchor="w", stretch=(col == "Feature"))

        self.tree.tag_configure("oddrow", background="#FFFFFF")
        self.tree.tag_configure("evenrow", background="#F3F3F3")

        self.tree.bind("<Button-1>", self._on_tree_click)
        self.tree.bind("<Button-3>", self._on_right_click)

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
            background="#C0C0C0",
            foreground="#FFFFFF",
            relief="flat",
            borderwidth=0,
        )
        style.map("Treeview.Heading",
                  background=[("active", "#C0C0C0")],
                  foreground=[("active", "#FFFFFF")])

    def _create_context_menu(self):
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Assign Feature to Selected", command=self.assign_feature_to_selected)
        self.context_menu.add_command(label="Assign Feature to Checked", command=self.assign_feature_to_checked)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Select All", command=self.select_all_profiles)
        self.context_menu.add_command(label="Unselect All", command=self.unselect_all_profiles)

    # ----------------------------
    # Folder and Profiles
    # ----------------------------
    def select_folder_and_load_profiles(self):
        folder_path = filedialog.askdirectory(title="Select Chrome Profiles Folder")
        if folder_path:
            self.BASE_PROFILE_DIR = folder_path
            self.load_profiles_from_folder(folder_path)

    def load_profiles_from_folder(self, folder_path):
        profile_names = [d for d in os.listdir(folder_path) if os.path.isdir(os.path.join(folder_path, d))]
        self.all_data.clear()
        self.checked_state.clear()
        self.checked_state_by_id.clear()
        self.features_by_profile.clear()
        self.tree.delete(*self.tree.get_children())
        self.itemid_to_profile.clear()

        for i, name in enumerate(profile_names):
            row = [str(i + 1), name, folder_path, "Chrome", "", ""]
            self.all_data.append(row)
            tag = "evenrow" if i % 2 == 0 else "oddrow"
            item_id = self.tree.insert("", "end", text="", image=self.unchecked_icon, values=row, tags=(tag,))
            self.checked_state[item_id] = False
            self.checked_state_by_id[name] = False
            self.features_by_profile[name] = []
            self.itemid_to_profile[item_id] = name

    # ----------------------------
    # Treeview Click & Checkbox
    # ----------------------------
    def _on_tree_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        column = self.tree.identify_column(event.x)
        if region == "tree" and column == "#0":
            item = self.tree.identify_row(event.y)
            if not item:
                return
            new_state = not self.checked_state.get(item, False)
            self._set_checked_state(item, new_state)

    def _set_checked_state(self, item, state: bool):
        self.checked_state[item] = state
        profile_name = self.tree.item(item, "values")[1]
        self.checked_state_by_id[profile_name] = state
        self.tree.item(item, image=self.checked_icon if state else self.unchecked_icon)

    def _on_right_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region in ("cell", "tree"):
            self.context_menu.post(event.x_root, event.y_root)

    def select_all_profiles(self):
        for item in self.checked_state.keys():
            self._set_checked_state(item, True)

    def unselect_all_profiles(self):
        for item in self.checked_state.keys():
            self._set_checked_state(item, False)

    # ----------------------------
    # Features Assignment
    # ----------------------------
    def assign_feature_to_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Assign Feature", "No profile selected.")
            return
        profile_name = self.tree.item(selected[0], "values")[1]
        self._open_feature_assignment_popup([profile_name], [selected[0]])

    def assign_feature_to_checked(self):
        checked_items = [item for item, checked in self.checked_state.items() if checked]
        if not checked_items:
            messagebox.showinfo("Assign Feature", "No checked profiles.")
            return
        profile_names = [self.tree.item(i, "values")[1] for i in checked_items]
        self._open_feature_assignment_popup(profile_names, checked_items)

    def _open_feature_assignment_popup(self, profile_names, tree_items):
        popup = ctk.CTkToplevel(self)
        popup.title("Assign Features")
        popup.geometry("400x400")
        popup.grab_set()

        label = ctk.CTkLabel(popup, text="Select features to assign", font=ctk.CTkFont(size=14, weight="bold"))
        label.pack(pady=10)

        feature_vars = {}
        frame = ctk.CTkScrollableFrame(popup)
        frame.pack(expand=True, fill="both", padx=10, pady=10)

        for cat, feats in self.features_by_category.items():
            cat_label = ctk.CTkLabel(frame, text=cat, font=ctk.CTkFont(size=13, weight="bold"))
            cat_label.pack(anchor="w", pady=(5, 0))
            for feat in feats:
                var = tk.BooleanVar(value=False)
                cb = ctk.CTkCheckBox(frame, text=feat, variable=var)
                cb.pack(anchor="w", padx=15)
                feature_vars[feat] = var

        def assign_and_close():
            selected_features = [f for f, v in feature_vars.items() if v.get()]
            if not selected_features:
                messagebox.showinfo("Assign Features", "No features selected.")
                return
            for profile_name, item in zip(profile_names, tree_items):
                self.features_by_profile[profile_name] = selected_features
                current_values = list(self.tree.item(item, "values"))
                current_values[-1] = ", ".join(selected_features)
                self.tree.item(item, values=current_values)
            popup.destroy()

        btn_assign = ctk.CTkButton(popup, text="Assign", command=assign_and_close)
        btn_assign.pack(pady=10)

    # ----------------------------
    # Update Status
    # ----------------------------
    def update_status(self, profile_name, status_text):
        item_id = None
        for iid, pname in self.itemid_to_profile.items():
            if pname == profile_name:
                item_id = iid
                break
        if not item_id:
            return

        def update_ui():
            current_values = list(self.tree.item(item_id, "values"))
            current_values[4] = status_text
            self.tree.item(item_id, values=current_values)

        self.after(0, update_ui)

    # ----------------------------
    # Launch Chrome
    # ----------------------------
    def launch_chrome(self, profile_name, remote_port):
        profile_path = Path(self.BASE_PROFILE_DIR) / profile_name
        profile_path.mkdir(parents=True, exist_ok=True)

        options = Options()
        options.add_argument(f"--user-data-dir={profile_path}")
        options.add_argument(f"--profile-directory={profile_name}")
        options.add_argument(f"--remote-debugging-port={remote_port}")
        options.add_argument("--disable-notifications")
        options.add_argument("--disable-blink-features=AutomationControlled")

        with semaphore:
            if self.stop_event.is_set():
                with print_lock:
                    print(f"[STOPPED] Launch aborted: {profile_name}")
                self.update_status(profile_name, "Stopped")
                return

            with print_lock:
                print(f"[WORKING] Launching Chrome: {profile_name}")
            self.update_status(profile_name, "Working")

            try:
                driver = webdriver.Chrome(service=Service(CHROMEDRIVER_PATH), options=options)
                with self.driver_lock:
                    self.running_drivers.append(driver)

                self.update_status(profile_name, "Running")
                time.sleep(THREAD_DELAY)  # Use delay from JSON

                with self.driver_lock:
                    if driver in self.running_drivers:
                        self.running_drivers.remove(driver)
                driver.quit()

                self.update_status(profile_name, "Done")
                with print_lock:
                    print(f"[DONE] Closed Chrome: {profile_name}")

            except Exception as e:
                self.update_status(profile_name, f"Error: {e}")
                with print_lock:
                    print(f"[ERROR] {profile_name}: {e}")

    # ----------------------------
    # Run & Stop
    # ----------------------------
    def run_selected_profile(self):
        checked_items = [item for item, checked in self.checked_state.items() if checked]
        if not checked_items:
            messagebox.showinfo("Run", "No profile checked.")
            return

        if self.stop_event.is_set():
            self.stop_event.clear()

        def worker():
            with ThreadPoolExecutor(max_workers=MAX_CONCURRENT) as executor:
                futures = []
                port_base = 9222
                for i, item in enumerate(checked_items):
                    profile_name = self.tree.item(item, "values")[1]
                    remote_port = port_base + i
                    futures.append(executor.submit(self.launch_chrome, profile_name, remote_port))
                for future in futures:
                    future.result()

        threading.Thread(target=worker, daemon=True).start()

    def stop_action(self):
        self.stop_event.set()
        with self.driver_lock:
            for driver in self.running_drivers:
                try:
                    driver.quit()
                except Exception:
                    pass
            self.running_drivers.clear()
        for profile_name in self.checked_state_by_id:
            self.update_status(profile_name, "Stopped")


# ----------------------------
# Run the App
# ----------------------------
if __name__ == "__main__":
    app = ChromeProfilesApp()
    app.mainloop()
