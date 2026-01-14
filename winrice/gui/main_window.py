"""Main window for WinRice application.

Provides the primary GUI interface with profile selection and settings tabs.
"""

from __future__ import annotations

import logging
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from typing import Any

from winrice.core.models import Profile
from winrice.core.profile_manager import ProfileManager
from winrice.gui.widgets import SettingsPanel, create_all_panels
from winrice.lib.elevation import is_admin

logger = logging.getLogger(__name__)


class WinRiceApp(tk.Tk):
    """Main application window."""

    def __init__(self):
        super().__init__()

        self.title("WinRice - Windows 11 Customization")
        self.geometry("900x700")
        self.minsize(800, 600)

        # State
        self.profile_manager = ProfileManager()
        self.current_profile: Profile | None = None
        self.modified = False
        self.panels: dict[str, SettingsPanel] = {}

        # Setup UI
        self._create_styles()
        self._create_menu()
        self._create_toolbar()
        self._create_main_content()
        self._create_statusbar()

        # Load profiles
        self._refresh_profile_list()

        # Check admin status
        self._update_admin_status()

        # Bind close event
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _create_styles(self) -> None:
        """Configure ttk styles."""
        style = ttk.Style()

        # Use a modern theme if available
        available_themes = style.theme_names()
        if "vista" in available_themes:
            style.theme_use("vista")
        elif "clam" in available_themes:
            style.theme_use("clam")

        # Custom styles
        style.configure("Title.TLabel", font=("Segoe UI", 12, "bold"))
        style.configure("Status.TLabel", font=("Segoe UI", 9))
        style.configure("Admin.TLabel", foreground="green")
        style.configure("NoAdmin.TLabel", foreground="red")

    def _create_menu(self) -> None:
        """Create the menu bar."""
        menubar = tk.Menu(self)
        self.config(menu=menubar)

        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="New Profile", command=self._new_profile)
        file_menu.add_command(label="Import Profile...", command=self._import_profile)
        file_menu.add_command(label="Export Profile...", command=self._export_profile)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self._on_close)

        # Profile menu
        profile_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Profile", menu=profile_menu)
        profile_menu.add_command(label="Save", command=self._save_profile)
        profile_menu.add_command(label="Save As...", command=self._save_profile_as)
        profile_menu.add_command(label="Duplicate", command=self._duplicate_profile)
        profile_menu.add_separator()
        profile_menu.add_command(label="Apply to System", command=self._apply_profile)

        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self._show_about)

    def _create_toolbar(self) -> None:
        """Create the toolbar."""
        toolbar = ttk.Frame(self, padding=5)
        toolbar.pack(fill=tk.X)

        # Profile selector
        ttk.Label(toolbar, text="Profile:").pack(side=tk.LEFT, padx=(0, 5))

        self.profile_var = tk.StringVar()
        self.profile_combo = ttk.Combobox(
            toolbar,
            textvariable=self.profile_var,
            state="readonly",
            width=30,
        )
        self.profile_combo.pack(side=tk.LEFT, padx=(0, 10))
        self.profile_combo.bind("<<ComboboxSelected>>", self._on_profile_selected)

        # Buttons
        ttk.Button(toolbar, text="Refresh", command=self._refresh_profile_list).pack(
            side=tk.LEFT, padx=2
        )
        ttk.Button(toolbar, text="Save", command=self._save_profile).pack(side=tk.LEFT, padx=2)

        # Apply button (prominent)
        self.apply_btn = ttk.Button(
            toolbar,
            text="Apply to System",
            command=self._apply_profile,
        )
        self.apply_btn.pack(side=tk.RIGHT, padx=2)

    def _create_main_content(self) -> None:
        """Create the main content area with tabs."""
        # Main container
        main_frame = ttk.Frame(self, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Left panel: Profile info
        left_frame = ttk.LabelFrame(main_frame, text="Profile Info", padding=10)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        ttk.Label(left_frame, text="Name:").grid(row=0, column=0, sticky="w", pady=2)
        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(left_frame, textvariable=self.name_var, width=25)
        self.name_entry.grid(row=0, column=1, sticky="w", pady=2)
        self.name_var.trace_add("write", lambda *_: self._mark_modified())

        ttk.Label(left_frame, text="Description:").grid(row=1, column=0, sticky="nw", pady=2)
        self.desc_text = tk.Text(left_frame, width=25, height=4, wrap=tk.WORD)
        self.desc_text.grid(row=1, column=1, sticky="w", pady=2)
        self.desc_text.bind("<KeyRelease>", lambda e: self._mark_modified())

        # Right panel: Settings tabs
        right_frame = ttk.Frame(main_frame)
        right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Notebook for settings categories
        self.notebook = ttk.Notebook(right_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # Create settings panels
        self.panels = create_all_panels(self.notebook, self._on_setting_changed)

        # Add panels to notebook
        tab_names = {
            "power": "Power",
            "privacy": "Privacy",
            "gaming": "Gaming",
            "streaming": "Streaming",
            "services": "Services",
            "network": "Network",
            "display": "Display",
            "taskbar": "Taskbar",
            "explorer": "Explorer",
        }

        for key, panel in self.panels.items():
            display_name = tab_names.get(key, key.title())
            # Wrap panel in scrollable frame for long content
            scroll_frame = self._create_scrollable_tab(panel)
            self.notebook.add(scroll_frame, text=display_name)

    def _create_scrollable_tab(self, panel: SettingsPanel) -> ttk.Frame:
        """Wrap a panel in a scrollable frame."""
        container = ttk.Frame(self.notebook)

        canvas = tk.Canvas(container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        panel.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        canvas.create_window((0, 0), window=panel, anchor="nw")

        panel.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

        # Mouse wheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        return container

    def _create_statusbar(self) -> None:
        """Create the status bar."""
        statusbar = ttk.Frame(self, padding=(10, 5))
        statusbar.pack(fill=tk.X, side=tk.BOTTOM)

        # Admin status
        self.admin_label = ttk.Label(statusbar, text="", style="Status.TLabel")
        self.admin_label.pack(side=tk.LEFT)

        # Modified indicator
        self.modified_label = ttk.Label(statusbar, text="", style="Status.TLabel")
        self.modified_label.pack(side=tk.RIGHT)

    def _update_admin_status(self) -> None:
        """Update the admin status indicator."""
        if is_admin():
            self.admin_label.configure(
                text="Running as Administrator",
                style="Admin.TLabel",
            )
        else:
            self.admin_label.configure(
                text="Not running as Administrator (some features disabled)",
                style="NoAdmin.TLabel",
            )

    def _refresh_profile_list(self) -> None:
        """Refresh the list of available profiles."""
        profiles = self.profile_manager.list_profiles()
        self._profiles = {name: path for name, path, _ in profiles}

        self.profile_combo["values"] = list(self._profiles.keys())

        if profiles and not self.current_profile:
            self.profile_combo.current(0)
            self._on_profile_selected(None)

    def _on_profile_selected(self, event) -> None:
        """Handle profile selection from dropdown."""
        if self.modified and not messagebox.askyesno(
            "Unsaved Changes",
            "You have unsaved changes. Discard them?",
        ):
            return

        name = self.profile_var.get()
        if name in self._profiles:
            self._load_profile(self._profiles[name])

    def _load_profile(self, path: Path) -> None:
        """Load a profile and update the UI."""
        try:
            self.current_profile = self.profile_manager.load_profile(path)
            self._update_ui_from_profile()
            self.modified = False
            self._update_modified_indicator()
            logger.info(f"Loaded profile: {self.current_profile.name}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load profile:\n{e}")
            logger.exception(f"Failed to load profile: {path}")

    def _update_ui_from_profile(self) -> None:
        """Update all UI elements from the current profile."""
        if not self.current_profile:
            return

        # Update name and description
        self.name_var.set(self.current_profile.name)
        self.desc_text.delete("1.0", tk.END)
        self.desc_text.insert("1.0", self.current_profile.description)

        # Update settings panels
        profile_dict = self.current_profile.to_ini_dict()
        for key, panel in self.panels.items():
            if key in profile_dict:
                panel.set_values(profile_dict[key])

    def _on_setting_changed(self, name: str, value: Any) -> None:
        """Handle when a setting is changed in the UI."""
        self._mark_modified()
        logger.debug(f"Setting changed: {name} = {value}")

    def _mark_modified(self) -> None:
        """Mark the current profile as modified."""
        self.modified = True
        self._update_modified_indicator()

    def _update_modified_indicator(self) -> None:
        """Update the modified status indicator."""
        if self.modified:
            self.modified_label.configure(text="Modified *")
        else:
            self.modified_label.configure(text="")

    def _save_profile(self) -> None:
        """Save the current profile."""
        if not self.current_profile:
            return self._save_profile_as()

        self._update_profile_from_ui()

        try:
            name = self.profile_var.get()
            path = self._profiles.get(name)
            saved_path = self.profile_manager.save_profile(self.current_profile, path)
            self.modified = False
            self._update_modified_indicator()
            messagebox.showinfo("Saved", f"Profile saved to:\n{saved_path}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save profile:\n{e}")

    def _save_profile_as(self) -> None:
        """Save the current profile with a new name."""
        from tkinter import filedialog

        path = filedialog.asksaveasfilename(
            defaultextension=".ini",
            filetypes=[("INI files", "*.ini"), ("All files", "*.*")],
            initialdir=self.profile_manager.user_dir,
        )
        if path:
            self._update_profile_from_ui()
            try:
                self.profile_manager.save_profile(self.current_profile, Path(path))
                self.modified = False
                self._update_modified_indicator()
                self._refresh_profile_list()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save profile:\n{e}")

    def _update_profile_from_ui(self) -> None:
        """Update the current profile from UI values."""
        if not self.current_profile:
            self.current_profile = Profile(name="New Profile")

        self.current_profile.name = self.name_var.get()
        self.current_profile.description = self.desc_text.get("1.0", tk.END).strip()

        # Get values from panels and update profile
        for key, panel in self.panels.items():
            values = panel.get_values()
            category_settings = getattr(self.current_profile, key)
            for name, value in values.items():
                if hasattr(category_settings, name):
                    setattr(category_settings, name, value)

    def _apply_profile(self) -> None:
        """Apply the current profile to the system."""
        if not is_admin():
            messagebox.showwarning(
                "Administrator Required",
                "You must run WinRice as Administrator to apply system changes.",
            )
            return

        if not self.current_profile:
            messagebox.showwarning("No Profile", "Please select a profile first.")
            return

        if not messagebox.askyesno(
            "Apply Profile",
            f"Apply profile '{self.current_profile.name}' to this system?\n\n"
            "This will modify system settings.",
        ):
            return

        try:
            from winrice.system.settings import apply_all_settings, get_results_summary

            self._update_profile_from_ui()
            profile_dict = self.current_profile.to_ini_dict()

            results = apply_all_settings(profile_dict)
            success, failed = get_results_summary(results)

            if failed == 0:
                messagebox.showinfo(
                    "Success",
                    f"Applied {success} settings successfully!",
                )
            else:
                messagebox.showwarning(
                    "Partial Success",
                    f"Applied {success} settings.\n{failed} settings failed.\n\n"
                    "Check the log for details.",
                )
        except Exception as e:
            messagebox.showerror("Error", f"Failed to apply profile:\n{e}")
            logger.exception("Failed to apply profile")

    def _new_profile(self) -> None:
        """Create a new empty profile."""
        if self.modified and not messagebox.askyesno(
            "Unsaved Changes",
            "You have unsaved changes. Discard them?",
        ):
            return

        self.current_profile = Profile(name="New Profile", description="")
        self._update_ui_from_profile()
        self.modified = True
        self._update_modified_indicator()

    def _duplicate_profile(self) -> None:
        """Duplicate the current profile."""
        if not self.current_profile:
            return

        from tkinter import simpledialog

        new_name = simpledialog.askstring(
            "Duplicate Profile",
            "Enter name for the new profile:",
            initialvalue=f"{self.current_profile.name} (Copy)",
        )
        if new_name:
            self._update_profile_from_ui()
            self.current_profile.name = new_name
            try:
                self.profile_manager.save_profile(self.current_profile)
                self._refresh_profile_list()
                self.profile_var.set(new_name)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to duplicate:\n{e}")

    def _import_profile(self) -> None:
        """Import a profile from file."""
        from tkinter import filedialog

        path = filedialog.askopenfilename(
            filetypes=[("INI files", "*.ini"), ("All files", "*.*")],
        )
        if path:
            try:
                self.profile_manager.import_profile(Path(path))
                self._refresh_profile_list()
                messagebox.showinfo("Imported", "Profile imported successfully!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to import:\n{e}")

    def _export_profile(self) -> None:
        """Export the current profile."""
        if not self.current_profile:
            return

        from tkinter import filedialog

        path = filedialog.asksaveasfilename(
            defaultextension=".ini",
            filetypes=[("INI files", "*.ini"), ("All files", "*.*")],
            initialfile=f"{self.current_profile.name}.ini",
        )
        if path:
            self._update_profile_from_ui()
            try:
                self.profile_manager.save_profile(self.current_profile, Path(path))
                messagebox.showinfo("Exported", f"Profile exported to:\n{path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export:\n{e}")

    def _show_about(self) -> None:
        """Show the about dialog."""
        messagebox.showinfo(
            "About WinRice",
            "WinRice - Windows 11 Customization Tool\n\n"
            "Version 1.0.0\n\n"
            "Customize Windows 11 settings with preset profiles\n"
            "for gaming, streaming, development, and more.",
        )

    def _on_close(self) -> None:
        """Handle window close event."""
        if self.modified:
            result = messagebox.askyesnocancel(
                "Unsaved Changes",
                "You have unsaved changes. Save before exiting?",
            )
            if result is None:  # Cancel
                return
            if result:  # Yes
                self._save_profile()

        self.destroy()
