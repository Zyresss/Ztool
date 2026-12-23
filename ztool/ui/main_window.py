import tkinter as tk
from tkinter import messagebox, ttk

from ztool import __version__
from ztool.config import APP_ICON
from ztool.icons import choose_icon_value, icon_png
from ztool.models import ProjectEntry
from ztool.registry_service import RegistryService
from ztool.security import run_as_admin
from ztool.storage import ProjectRepository
from ztool.ui.dialogs import AddProjectDialog


class ZtoolApp(tk.Tk):
    def __init__(self, repository: ProjectRepository, registry: RegistryService):
        super().__init__() # we do not want to pass any args to tk.Tk, so we ignore type checking here
        self.repository = repository
        self.registry = registry
        self.projects = self.repository.load()

        self._icon_images: dict[str, tk.PhotoImage] = {} # Tk drops images that nothing references

        self.title(f"ztool {__version__}")
        self.iconbitmap(default=str(APP_ICON))
        self.geometry("860x600")
        self.minsize(520, 320)
        self._configure_style()
        self._build_ui()
        self._refresh_tree()

    def start(self, remove_legacy_flag: str) -> None:
        """Startup work that may show messages, run once the window is visible."""
        self._sync_registry_entries()
        self._offer_legacy_cleanup(remove_legacy_flag)

    def _configure_style(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background="white", fieldbackground="white", foreground="black", rowheight=22)

    def _build_ui(self) -> None:
        top = ttk.Frame(self, padding=8, relief="raised")
        top.pack(fill="x")
        ttk.Label(top, text="Tool Chest", font=("Segoe UI", 9, "bold")).pack(anchor="w")

        actions = ttk.Frame(top)
        actions.pack(anchor="w", pady=2)
        ttk.Button(actions, text="Create Project", command=self._open_add_dialog).pack(
            side="left", padx=2
        )
        ttk.Button(actions, text="Edit Project", command=self._edit_selected).pack(
            side="left", padx=2
        )
        ttk.Button(actions, text="Destroy Project", command=self._delete_selected).pack(
            side="left", padx=2
        )

        filter_bar = ttk.Frame(self, padding=8, relief="sunken")
        filter_bar.pack(fill="x", side="bottom")
        ttk.Label(filter_bar, text="Filter").pack(side="left")
        self.filter_var = tk.StringVar()
        self.filter_var.trace_add("write", self._on_filter_change)
        ttk.Entry(filter_bar, textvariable=self.filter_var).pack(
            side="left", fill="x", expand=True, padx=6
        )

        main = ttk.Frame(self, padding=8)
        main.pack(fill="both", expand=True)
        ttk.Label(main, text="Projects").pack(anchor="w")

        # Column "#0" is the only one that can show an image next to its text.
        columns = ("path", "icon")
        self.tree = ttk.Treeview(
            main, columns=columns, show="tree headings", selectmode="browse"
        )
        self.tree.heading("#0", text="Project Name")
        self.tree.heading("path", text="Executable Path")
        self.tree.heading("icon", text="Icon")
        self.tree.column("#0", width=200, stretch=False)
        self.tree.column("path", width=470, stretch=True)
        self.tree.column("icon", width=170, stretch=True)

        scrollbar = ttk.Scrollbar(main, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", self._on_double_click)
        self.tree.bind("<Return>", lambda _event: self._edit_selected())
        self.tree.bind("<Delete>", lambda _event: self._delete_selected())

    def _open_add_dialog(self) -> None:
        AddProjectDialog(self, self._create_project)

    def _on_double_click(self, event: tk.Event) -> None:
        if self.tree.identify_row(event.y):
            self._edit_selected()

    def _edit_selected(self) -> None:
        project = self._selected_project()
        if project is None:
            messagebox.showwarning("Select project", "Please select a project to edit.")
            return

        AddProjectDialog(
            self,
            lambda name, path, icon: self._update_project(project, name, path, icon),
            project,
        )

    def _selected_project(self) -> ProjectEntry | None:
        selected = self.tree.selection()
        return self.projects[int(selected[0])] if selected else None

    def _create_project(self, name: str, path: str, icon: str) -> bool:
        projects = [*self.projects, ProjectEntry(name=name, path=path, icon=icon)]
        if self._is_duplicate(name) or not self._store(projects):
            return False

        messagebox.showinfo("Success", f"Project '{name}' added to context menu.")
        return True

    def _update_project(self, project: ProjectEntry, name: str, path: str, icon: str) -> bool:
        updated = ProjectEntry(name=name, path=path, icon=icon)
        projects = [updated if item is project else item for item in self.projects]
        return not self._is_duplicate(name, ignore=project) and self._store(projects)

    def _delete_selected(self) -> None:
        project = self._selected_project()
        if project is None:
            messagebox.showwarning("Select project", "Please select a project to remove.")
            return

        if messagebox.askyesno(
            "Confirm", f"Delete '{project.name}' from ztool and context menu?"
        ):
            self._store([item for item in self.projects if item is not project])

    def _is_duplicate(self, name: str, ignore: ProjectEntry | None = None) -> bool:
        # Registry keys ignore case, so "Zed" and "ZED" would be the same entry.
        for project in self.projects:
            if project is not ignore and project.name.lower() == name.lower():
                messagebox.showerror("Duplicate name", "Project name already exists.")
                return True
        return False

    def _store(self, projects: list[ProjectEntry]) -> bool:
        """Save the new list, then bring the context menu in line with it."""
        try:
            self.repository.save(projects)
        except OSError as exc:
            messagebox.showerror("Save Error", f"Could not save the project list:\n{exc}")
            return False

        self.projects = projects
        self._refresh_tree()
        self._sync_registry_entries()
        return True

    def _on_filter_change(self, *_args) -> None:
        self._refresh_tree()

    def _refresh_tree(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)

        needle = self.filter_var.get().strip().lower()
        for index, project in enumerate(self.projects):
            haystack = f"{project.name} {project.path} {project.icon}".lower()
            if needle and needle not in haystack:
                continue
            self.tree.insert(
                "",
                "end",
                iid=str(index),
                text=f" {project.name}",
                image=self._icon_image(project),
                values=(project.path, project.icon or "(auto: exe icon)"),
            )

    def _icon_image(self, project: ProjectEntry) -> tk.PhotoImage | str:
        """The same icon Explorer will show for this project in the menu."""
        icon_value = choose_icon_value(project.path, project.icon)
        if icon_value not in self._icon_images:
            data = icon_png(icon_value)
            if data is None:
                return ""
            self._icon_images[icon_value] = tk.PhotoImage(master=self, data=data)
        return self._icon_images[icon_value]

    def _sync_registry_entries(self) -> None:
        try:
            failed = self.registry.sync(self.projects)
        except OSError as exc:
            messagebox.showerror("Registry Error", str(exc))
            return

        if failed:
            names = ", ".join(failed)
            messagebox.showwarning(
                "Registry sync warning",
                f"Some projects are not in the context menu: {names}\n\n"
                "Check that their application still exists, or edit the project.",
            )

    def _offer_legacy_cleanup(self, remove_legacy_flag: str) -> None:
        if not self.registry.has_legacy_menu():
            return

        if messagebox.askyesno(
            "Old ztool menu found",
            "An older ztool version added its menu for all users of this computer. "
            "Until it is removed, deleted projects can still appear on right-click.\n\n"
            "Remove the old menu now? Windows will ask for administrator permission. "
            "Your projects are kept.",
        ):
            run_as_admin(remove_legacy_flag)
