import shutil
import sys
from pathlib import Path
from tkinter import messagebox

from ztool.config import (
    APP_ICON,
    APP_NAME,
    DATA_DIR,
    DATA_FILE,
    DATA_FILE_NAME,
    IS_FROZEN,
)
from ztool.registry_service import RegistryService
from ztool.storage import ProjectRepository
from ztool.ui.main_window import ZtoolApp

# Command line switches (see README).
UNINSTALL_FLAG = "--uninstall"
REMOVE_LEGACY_FLAG = "--remove-legacy-menu"


def _prepare_data_dir() -> str:
    """Create the packaged app's data folder and return the icon for the Ztool menu."""
    if not IS_FROZEN:
        return f"{APP_ICON},0"

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # First run: pick up a project list left next to ztool.exe.
    old_data_file = Path(sys.executable).with_name(DATA_FILE_NAME)
    if old_data_file.exists() and not DATA_FILE.exists():
        shutil.copy2(old_data_file, DATA_FILE)

    # Explorer needs the icon after ztool closes, when bundled files are gone.
    menu_icon = DATA_DIR / APP_ICON.name
    shutil.copyfile(APP_ICON, menu_icon)
    return f"{menu_icon},0"


def run() -> None:
    if UNINSTALL_FLAG in sys.argv:
        RegistryService().remove_all()
        return
    if REMOVE_LEGACY_FLAG in sys.argv:
        RegistryService().remove_legacy_menu()
        return

    try:
        registry = RegistryService(_prepare_data_dir())
        app = ZtoolApp(ProjectRepository(DATA_FILE), registry)
    except OSError as exc:
        messagebox.showerror(APP_NAME, f"ztool could not start:\n{exc}")
        return
    app.update() # draw the window first, so startup messages appear on top of it
    app.start(REMOVE_LEGACY_FLAG)
    app.mainloop()
