import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Callable

from ztool.icons import has_icon
from ztool.models import ProjectEntry
from ztool.registry_service import validate_project


class AddProjectDialog(tk.Toplevel):
    """Form to create a project, or to edit one when `project` is given.

    `callback(name, path, icon)` returns True once the project is stored; until
    then the dialog stays open so nothing typed is lost.
    """

    def __init__(
        self,
        parent: tk.Misc,
        callback: Callable[[str, str, str], bool],
        project: ProjectEntry | None = None,
    ):
        super().__init__(parent)
        self.callback = callback
        self.title("Edit ztool Project" if project else "New ztool Project")
        self.geometry(f"480x200+{parent.winfo_rootx() + 60}+{parent.winfo_rooty() + 60}")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.name_var = tk.StringVar(value=project.name if project else "")
        self.path_var = tk.StringVar(value=project.path if project else "")
        self.icon_var = tk.StringVar(value=project.icon if project else "")

        frame = ttk.Frame(self, padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Project Name").grid(row=0, column=0, sticky="w", pady=4)
        name_entry = ttk.Entry(frame, textvariable=self.name_var)
        name_entry.grid(row=0, column=1, columnspan=2, sticky="ew", pady=4)

        ttk.Label(frame, text="Application Path").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(frame, textvariable=self.path_var).grid(row=1, column=1, sticky="ew", pady=4)
        ttk.Button(frame, text="...", width=4, command=self._browse_exe).grid(
            row=1, column=2, padx=4
        )

        ttk.Label(frame, text="Icon Path (optional)").grid(row=2, column=0, sticky="w", pady=4)
        ttk.Entry(frame, textvariable=self.icon_var).grid(row=2, column=1, sticky="ew", pady=4)
        ttk.Button(frame, text="...", width=4, command=self._browse_icon).grid(
            row=2, column=2, padx=4
        )

        frame.columnconfigure(1, weight=1)

        actions = ttk.Frame(frame)
        actions.grid(row=3, column=0, columnspan=3, pady=16)
        ttk.Button(actions, text="Save", command=self._save).pack(side="left", padx=8)
        ttk.Button(actions, text="Cancel", command=self.destroy).pack(side="left", padx=8)

        self.bind("<Return>", lambda _event: self._save())
        self.bind("<Escape>", lambda _event: self.destroy())
        name_entry.focus_set()

    def _browse_exe(self) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            filetypes=[("Applications", "*.exe *.com *.bat *.cmd"), ("All Files", "*.*")],
        )
        if path:
            self.path_var.set(path)
            if not self.name_var.get().strip():
                self.name_var.set(Path(path).stem)

    def _browse_icon(self) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            filetypes=[
                ("Icon sources", "*.ico *.exe *.dll"),
                ("Icon Files", "*.ico"),
                ("Executables", "*.exe"),
                ("DLL", "*.dll"),
            ],
        )
        if path:
            self.icon_var.set(path)

    def _save(self) -> None:
        name = self.name_var.get().strip()
        # Explorer's "Copy as path" adds quotes around the path.
        path = self.path_var.get().strip().strip('"')
        icon = self.icon_var.get().strip().strip('"')

        problem = validate_project(name, path)
        if not problem and icon and not has_icon(icon):
            problem = "Icon Path must be an .ico, .exe or .dll file that contains an icon."
        if problem:
            messagebox.showerror("Invalid input", problem, parent=self)
            return

        if self.callback(name, path, icon):
            self.destroy()
