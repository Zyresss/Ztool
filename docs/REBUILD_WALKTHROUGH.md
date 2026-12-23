# Rebuild ztool From Scratch (Full Walkthrough)

## Goal
Build a Windows app that lets you register custom "Open with `<your app>`" entries inside a `Ztool` right-click submenu for:
- files
- folders
- folder background (inside a folder / desktop background)

This guide explains what to learn, what files to create first, and how to implement each part.

## 1. What You Need To Learn
Focus on these topics in order:

1. Python basics
- functions, classes, exceptions
- typing hints
- file I/O and JSON

2. Tkinter GUI
- `Tk`, `Toplevel`, `ttk.Frame`, `ttk.Button`, `ttk.Treeview`
- `StringVar`, dialogs (`filedialog`, `messagebox`)

3. Windows registry in Python
- module: `winreg`
- creating keys, setting values, deleting keys
- paths under `HKEY_CLASSES_ROOT`

4. Windows elevation (admin rights)
- module: `ctypes`
- `ShellExecuteW(..., "runas", ...)`

5. Project structure and separation of concerns
- config
- models
- services (registry + storage)
- UI layer
- app bootstrap

## 2. Packages / Dependencies
For the current architecture, you only need:

- Python 3.11+ (recommended)
- Standard library modules:
  - `tkinter`
  - `winreg`
  - `ctypes`
  - `json`
  - `pathlib`
  - `dataclasses`
  - `subprocess`
  - `os`

No third-party package is required.

Optional later:
- `pyinstaller` (to ship as `.exe`)
- `ruff` / `black` (lint + formatting)
- `pytest` (tests)

## 3. Suggested Creation Order (Important)
Create files in this sequence:

1. `main.py`
2. `ztool/__init__.py`
3. `ztool/config.py`
4. `ztool/models.py`
5. `ztool/storage.py`
6. `ztool/security.py`
7. `ztool/registry_service.py`
8. `ztool/ui/__init__.py`
9. `ztool/ui/dialogs.py`
10. `ztool/ui/main_window.py`
11. `ztool/app.py`
12. `docs/ARCHITECTURE.md`

Why this order:
- you define data/contracts first (`models`, `config`)
- then core services (`storage`, `registry`, `security`)
- then UI that consumes those services
- then app bootstrap

## 4. Folder Structure
```text
ztool/
├── main.py
├── ztool_projects.json
├── docs/
│   ├── ARCHITECTURE.md
│   └── REBUILD_WALKTHROUGH.md
└── ztool/
    ├── __init__.py
    ├── app.py
    ├── config.py
    ├── models.py
    ├── registry_service.py
    ├── security.py
    ├── storage.py
    └── ui/
        ├── __init__.py
        ├── dialogs.py
        └── main_window.py
```

## 5. Step-by-Step Build Plan

### Step 1: Entry point (`main.py`)
Keep it tiny:
- import `run` from `ztool.app`
- call `run()` in `if __name__ == "__main__":`

Reason: your main file should stay clean and stable.

### Step 2: Configuration (`ztool/config.py`)
Define constants:
- app/menu name (`Ztool`)
- data file path (`ztool_projects.json`)

Reason: avoid hardcoded strings all over the app.

### Step 3: Data model (`ztool/models.py`)
Create `ProjectEntry` dataclass:
- `name: str`
- `path: str`
- `icon: str = ""`

Reason: one standard object shape across app/storage/UI.

### Step 4: Persistence (`ztool/storage.py`)
Create `ProjectRepository`:
- `load() -> list[ProjectEntry]`
- `save(projects: list[ProjectEntry]) -> None`

Handle:
- missing file
- invalid JSON
- bad items

Reason: one place for JSON logic.

### Step 5: Admin logic (`ztool/security.py`)
Create:
- `is_admin() -> bool`
- `relaunch_as_admin() -> None`

Reason: registry writes require admin rights.

### Step 6: Registry service (`ztool/registry_service.py`)
Create `RegistryService` with:
- targets:
  - `*\shell` (files)
  - `Directory\shell` (folder item)
  - `Directory\Background\shell` (inside folder background)
- methods:
  - `add_project(name, exe_path, icon_path)`
  - `remove_project(name)`

Critical details:
- use `%1` for file/folder item
- use `%V` for folder background
- always set `Icon`
- fallback icon to `"<exe_path>,0"` when custom icon missing/invalid

### Step 7: Add dialog UI (`ztool/ui/dialogs.py`)
Create `AddProjectDialog` (`Toplevel`) with fields:
- project name
- exe path
- icon path (optional)

Actions:
- browse exe
- browse icon
- validate required fields
- callback to main window

### Step 8: Main UI (`ztool/ui/main_window.py`)
Create `ZtoolApp(Tk)`:
- load projects from repository
- show projects in `ttk.Treeview`
- buttons:
  - Create Project
  - Destroy Project
- filtering textbox
- create/delete handlers that call registry + repository

Add startup sync:
- iterate saved projects
- call `registry.add_project(...)` to heal missing/old registry data

### Step 9: App bootstrap (`ztool/app.py`)
`run()` should:
1. check admin
2. relaunch as admin if needed
3. initialize `ProjectRepository` + `RegistryService`
4. start `ZtoolApp.mainloop()`

### Step 10: Architecture docs (`docs/ARCHITECTURE.md`)
Include:
- module responsibilities
- class diagram (Mermaid)
- icon behavior notes

## 6. Testing Checklist (Manual)
After building:

1. Run app as admin (`python main.py`)
2. Add one app with no custom icon
3. Add one app with `.ico`
4. Right-click:
- a file
- a folder
- folder background
5. Confirm:
- `Ztool` submenu appears
- each project entry appears
- icons are visible
- command opens selected target
6. Delete a project and verify it disappears from registry menu

## 7. Common Pitfalls
- Using `%1` for background target: should be `%V`
- Not quoting executable path in command string
- Writing icon path only when custom icon exists (causes blank icons)
- Building everything in one file (hard to maintain)
- Forgetting elevation: registry writes fail silently or partially

## 8. Stretch Improvements (After Rebuild)
1. Add edit/update project feature.
2. Add registry cleanup for empty parent keys.
3. Add unit tests for `storage.py`.
4. Add logging file for registry failures.
5. Package to executable with PyInstaller.
6. Add CI (lint + tests) before pushing to GitHub.

## 9. Learning Strategy
Best way to learn this project deeply:

1. Recreate it exactly with the file order above.
2. Run after each file group (don’t wait until the end).
3. Break one thing intentionally (e.g., icon fallback) and fix it.
4. Explain each module in your own words in README.
5. Add one new feature yourself (edit project) before shipping.

