"""Standard dialogs for WinRice application."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from pathlib import Path
from tkinter import ttk


class NetworkSyncDialog(tk.Toplevel):
    """Dialog for syncing profiles from a network location."""

    def __init__(self, parent: tk.Widget, on_sync: Callable[[Path], None]):
        super().__init__(parent)

        self.title("Network Sync")
        self.geometry("450x150")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.on_sync = on_sync

        self._create_widgets()
        self._center_on_parent(parent)

    def _create_widgets(self) -> None:
        frame = ttk.Frame(self, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            frame,
            text="Enter the network path to sync profiles from:",
        ).pack(anchor="w")

        self.path_var = tk.StringVar()
        path_frame = ttk.Frame(frame)
        path_frame.pack(fill=tk.X, pady=10)

        self.path_entry = ttk.Entry(path_frame, textvariable=self.path_var, width=40)
        self.path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        ttk.Button(path_frame, text="Browse...", command=self._browse).pack(
            side=tk.LEFT, padx=(5, 0)
        )

        # Example
        ttk.Label(
            frame,
            text="Example: \\\\server\\share\\profiles",
            font=("Segoe UI", 8),
            foreground="gray",
        ).pack(anchor="w")

        # Buttons
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X, pady=(10, 0))

        ttk.Button(btn_frame, text="Sync", command=self._do_sync).pack(side=tk.RIGHT)
        ttk.Button(btn_frame, text="Cancel", command=self.destroy).pack(side=tk.RIGHT, padx=(0, 5))

    def _browse(self) -> None:
        from tkinter import filedialog

        path = filedialog.askdirectory()
        if path:
            self.path_var.set(path)

    def _do_sync(self) -> None:
        path = self.path_var.get().strip()
        if path:
            self.on_sync(Path(path))
            self.destroy()

    def _center_on_parent(self, parent: tk.Widget) -> None:
        self.update_idletasks()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        px = parent.winfo_x()
        py = parent.winfo_y()
        w = self.winfo_width()
        h = self.winfo_height()
        x = px + (pw - w) // 2
        y = py + (ph - h) // 2
        self.geometry(f"+{x}+{y}")


class ProgressDialog(tk.Toplevel):
    """Dialog showing operation progress."""

    def __init__(
        self,
        parent: tk.Widget,
        title: str = "Progress",
        message: str = "Please wait...",
    ):
        super().__init__(parent)

        self.title(title)
        self.geometry("350x120")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self._create_widgets(message)
        self._center_on_parent(parent)

    def _create_widgets(self, message: str) -> None:
        frame = ttk.Frame(self, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        self.message_var = tk.StringVar(value=message)
        ttk.Label(frame, textvariable=self.message_var).pack(anchor="w")

        self.progress = ttk.Progressbar(frame, mode="indeterminate", length=300)
        self.progress.pack(pady=15)
        self.progress.start(10)

        self.status_var = tk.StringVar()
        ttk.Label(frame, textvariable=self.status_var, foreground="gray").pack(anchor="w")

    def update_message(self, message: str) -> None:
        self.message_var.set(message)
        self.update()

    def update_status(self, status: str) -> None:
        self.status_var.set(status)
        self.update()

    def set_determinate(self, value: float, maximum: float = 100) -> None:
        self.progress.stop()
        self.progress.configure(mode="determinate", maximum=maximum, value=value)

    def _center_on_parent(self, parent: tk.Widget) -> None:
        self.update_idletasks()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        px = parent.winfo_x()
        py = parent.winfo_y()
        w = self.winfo_width()
        h = self.winfo_height()
        x = px + (pw - w) // 2
        y = py + (ph - h) // 2
        self.geometry(f"+{x}+{y}")


class ResultsDialog(tk.Toplevel):
    """Dialog showing operation results."""

    def __init__(
        self,
        parent: tk.Widget,
        title: str,
        results: list[tuple[str, bool, str]],
    ):
        """
        Args:
            parent: Parent widget
            title: Dialog title
            results: List of (name, success, message) tuples
        """
        super().__init__(parent)

        self.title(title)
        self.geometry("500x400")
        self.transient(parent)
        self.grab_set()

        self._create_widgets(results)
        self._center_on_parent(parent)

    def _create_widgets(self, results: list[tuple[str, bool, str]]) -> None:
        frame = ttk.Frame(self, padding=10)
        frame.pack(fill=tk.BOTH, expand=True)

        # Summary
        success_count = sum(1 for _, s, _ in results if s)
        fail_count = len(results) - success_count

        summary = f"Completed: {success_count} succeeded, {fail_count} failed"
        ttk.Label(frame, text=summary, font=("Segoe UI", 10, "bold")).pack(anchor="w")

        # Results tree
        tree_frame = ttk.Frame(frame)
        tree_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        columns = ("Setting", "Status", "Message")
        tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=15)

        tree.heading("Setting", text="Setting")
        tree.heading("Status", text="Status")
        tree.heading("Message", text="Message")

        tree.column("Setting", width=150)
        tree.column("Status", width=80)
        tree.column("Message", width=200)

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)

        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        for name, success, message in results:
            status = "OK" if success else "FAILED"
            tree.insert("", tk.END, values=(name, status, message))

        # Close button
        ttk.Button(frame, text="Close", command=self.destroy).pack(anchor="e")

    def _center_on_parent(self, parent: tk.Widget) -> None:
        self.update_idletasks()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        px = parent.winfo_x()
        py = parent.winfo_y()
        w = self.winfo_width()
        h = self.winfo_height()
        x = px + (pw - w) // 2
        y = py + (ph - h) // 2
        self.geometry(f"+{x}+{y}")


class SettingDetailsDialog(tk.Toplevel):
    """Dialog showing details about a setting."""

    def __init__(
        self,
        parent: tk.Widget,
        setting_name: str,
        description: str,
        registry_info: str | None = None,
    ):
        super().__init__(parent)

        self.title(f"Setting: {setting_name}")
        self.geometry("400x250")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self._create_widgets(setting_name, description, registry_info)
        self._center_on_parent(parent)

    def _create_widgets(
        self,
        setting_name: str,
        description: str,
        registry_info: str | None,
    ) -> None:
        frame = ttk.Frame(self, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            frame,
            text=setting_name,
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="w")

        ttk.Separator(frame, orient="horizontal").pack(fill=tk.X, pady=10)

        ttk.Label(frame, text="Description:", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        ttk.Label(frame, text=description, wraplength=350).pack(anchor="w", pady=(0, 10))

        if registry_info:
            ttk.Label(frame, text="Registry:", font=("Segoe UI", 9, "bold")).pack(anchor="w")
            ttk.Label(
                frame,
                text=registry_info,
                font=("Consolas", 8),
                foreground="gray",
            ).pack(anchor="w")

        ttk.Button(frame, text="Close", command=self.destroy).pack(anchor="e", pady=(20, 0))

    def _center_on_parent(self, parent: tk.Widget) -> None:
        self.update_idletasks()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        px = parent.winfo_x()
        py = parent.winfo_y()
        w = self.winfo_width()
        h = self.winfo_height()
        x = px + (pw - w) // 2
        y = py + (ph - h) // 2
        self.geometry(f"+{x}+{y}")
