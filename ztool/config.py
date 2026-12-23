import os
import sys
from pathlib import Path

APP_NAME = "ztool"
PARENT_MENU_NAME = "Ztool"
DATA_FILE_NAME = "ztool_projects.json"

# True when running as the packaged ztool.exe (PyInstaller).
IS_FROZEN = bool(getattr(sys, "frozen", False))

# Bundled read-only files. When packaged this is a temp folder that is deleted
# on exit, so nothing that must survive may be written or referenced there.
BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = BASE_DIR / "assets"
APP_ICON = ASSETS_DIR / "ztool.ico"

if IS_FROZEN:
    DATA_DIR = Path(os.environ.get("APPDATA") or Path.home()) / APP_NAME
else:
    DATA_DIR = BASE_DIR

DATA_FILE = DATA_DIR / DATA_FILE_NAME
