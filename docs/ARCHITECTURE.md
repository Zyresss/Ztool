# ztool Architecture

## Module Layout
- `main.py`: thin entry point.
- `ztool/app.py`: startup flow and command line switches (`--uninstall`, `--remove-legacy-menu`).
- `ztool/security.py`: elevation helper, only used to remove the menu of versions before 1.0.
- `ztool/config.py`: constants and paths.
- `ztool/models.py`: data model (`ProjectEntry`).
- `ztool/storage.py`: JSON persistence (`ProjectRepository`).
- `ztool/registry_service.py`: Windows context-menu integration (`RegistryService`) and input validation.
- `ztool/icons.py`: icon selection, and icon drawing for the project list.
- `ztool/ui/dialogs.py`: add/edit project dialog (`AddProjectDialog`).
- `ztool/ui/main_window.py`: main GUI (`ZtoolApp`).
- `assets/ztool.ico`: app and menu icon, drawn by `tools/make_icon.py`.
- `tests/`: unit tests (`python -m unittest`).
- `build.ps1`: tests, then builds `dist/ztool.exe`.

## Class Diagram
```mermaid
classDiagram
    class ProjectEntry {
        +str name
        +str path
        +str icon
    }

    class ProjectRepository {
        -Path data_file
        +load() list~ProjectEntry~
        +save(projects) void
    }

    class RegistryTarget {
        +int hkey
        +str base_path
        +str argument_token
    }

    class RegistryService {
        +TARGETS list~RegistryTarget~
        +list~RegistryTarget~ LEGACY_TARGETS
        +sync(projects) list~str~
        +remove_all() void
        +has_legacy_menu() bool
        +remove_legacy_menu() void
    }

    class AddProjectDialog {
        +_save() void
        +_browse_exe() void
        +_browse_icon() void
    }

    class ZtoolApp {
        -ProjectRepository repository
        -RegistryService registry
        -list~ProjectEntry~ projects
        +start(remove_legacy_flag) void
        +_create_project(name, path, icon) bool
        +_update_project(project, name, path, icon) bool
        +_delete_selected() void
        +_refresh_tree() void
    }

    ProjectRepository --> ProjectEntry
    RegistryService --> RegistryTarget
    ZtoolApp --> ProjectRepository
    ZtoolApp --> RegistryService
    ZtoolApp --> ProjectEntry
    ZtoolApp --> AddProjectDialog
```

## Registry
- The menu is written under `HKEY_CURRENT_USER\Software\Classes`, so no admin rights are needed.
- Every change saves the JSON file, then `sync()` rebuilds the whole `Ztool` menu from it. With no projects, the menu is removed.
- Folder background uses `%V`; files and folders use `%1`; drives use `%1.` because the `\` of `D:\` would escape the closing quote.
- Versions before 1.0 wrote to `HKEY_LOCAL_MACHINE`. If that menu is found, ztool offers to remove it (one admin prompt).

## Data Location
- Packaged: `%APPDATA%\ztool\ztool_projects.json`. A list found next to `ztool.exe` is imported on first run.
- From source: `ztool_projects.json` in the project folder.
- An unreadable JSON list is copied to `ztool_projects.json.bak` before starting empty.

## Icon Handling
- The `Ztool` parent menu and each submenu entry always have an `Icon`.
- Order: custom icon, then `<app.exe>,0`, then a generic Windows icon (console icon for `.bat`/`.cmd`).
- A file is only used if Windows can really read an icon from it. Valid sources are `.ico`, `.exe`, and `.dll`.
- Packaged, `ztool.ico` is copied to the data folder so the menu keeps its icon when `ztool.exe` is moved.
