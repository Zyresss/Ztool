import ctypes
import os
import subprocess
import sys

from ztool.config import IS_FROZEN


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except OSError:
        return False


def run_as_admin(*arguments: str) -> bool:
    """Start another ztool with admin rights; False if the user refused the prompt."""
    # When packaged, sys.executable is ztool.exe itself; otherwise it is Python.
    # The path must be absolute: elevated programs start in another folder.
    script = [] if IS_FROZEN else [os.path.abspath(sys.argv[0])]
    params = subprocess.list2cmdline([*script, *arguments])
    # ShellExecuteW reports success with a value greater than 32.
    return ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, None, 1) > 32
