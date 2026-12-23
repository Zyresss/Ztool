import ctypes
import os
import winreg
from dataclasses import dataclass

from ztool.config import PARENT_MENU_NAME
from ztool.icons import choose_icon_value
from ztool.models import ProjectEntry

CLASSES_ROOT = r"Software\Classes"
APP_EXTENSIONS = {".exe", ".com", ".bat", ".cmd"}
MAX_NAME_LENGTH = 100


@dataclass(frozen=True)
class RegistryTarget:
    hkey: int
    base_path: str
    argument_token: str


def validate_project(name: str, exe_path: str) -> str | None:
    """Return a message describing what is wrong, or None if the entry is usable."""
    if not name or not exe_path:
        return "Project Name and Application Path are required."
    if len(name) > MAX_NAME_LENGTH:
        return f"Project Name must be at most {MAX_NAME_LENGTH} characters."
    # The name is also the registry key name, where "\" would create nested keys.
    # A leading "@" makes Windows look the text up as a DLL resource.
    if "\\" in name or name.startswith("@") or not name.isprintable():
        return "Project Name cannot contain '\\' or start with '@'."
    if os.path.splitext(exe_path)[1].lower() not in APP_EXTENSIONS:
        return "Application Path must be an .exe, .com, .bat or .cmd file."
    if not os.path.isfile(exe_path):
        return f"Executable not found: {os.path.normpath(exe_path)}"
    return None


class RegistryService:
    # Per-user keys: no admin rights needed, other Windows accounts unaffected.
    TARGETS = [
        RegistryTarget(winreg.HKEY_CURRENT_USER, r"*\shell", "%1"),
        RegistryTarget(winreg.HKEY_CURRENT_USER, r"Directory\shell", "%1"),
        RegistryTarget(winreg.HKEY_CURRENT_USER, r"Directory\Background\shell", "%V"),
        # %1 is "D:\" here and its "\" would escape the closing quote, hence the dot.
        RegistryTarget(winreg.HKEY_CURRENT_USER, r"Drive\shell", "%1."),
    ]

    # Where versions before 1.0 wrote the menu, for all users (needs admin).
    LEGACY_TARGETS = [
        RegistryTarget(winreg.HKEY_LOCAL_MACHINE, r"*\shell", "%1"),
        RegistryTarget(winreg.HKEY_LOCAL_MACHINE, r"Directory\shell", "%1"),
        RegistryTarget(winreg.HKEY_LOCAL_MACHINE, r"Directory\Background\shell", "%V"),
    ]

    def __init__(self, menu_icon: str = "", classes_root: str = CLASSES_ROOT):
        self.menu_icon = menu_icon
        self.classes_root = classes_root

    def _parent_key(self, target: RegistryTarget) -> str:
        return f"{self.classes_root}\\{target.base_path}\\{PARENT_MENU_NAME}"

    def sync(self, projects: list[ProjectEntry]) -> list[str]:
        """Make the menu match `projects`; return the names that could not be added."""
        self._delete_menu(self.TARGETS)
        failed: list[str] = []
        for project in projects:
            try:
                self._write_project(project.name, project.path, project.icon)
            except (OSError, ValueError):
                failed.append(project.name)
        self._notify_shell()
        return failed

    def remove_all(self) -> None:
        self._delete_menu(self.TARGETS)
        self._notify_shell()

    def has_legacy_menu(self) -> bool:
        return any(
            self._key_exists(target.hkey, self._parent_key(target))
            for target in self.LEGACY_TARGETS
        )

    def remove_legacy_menu(self) -> None:
        self._delete_menu(self.LEGACY_TARGETS)
        self._notify_shell()

    def _write_project(self, name: str, exe_path: str, icon_path: str) -> None:
        problem = validate_project(name, exe_path)
        if problem:
            raise ValueError(problem)

        normalized_exe = os.path.normpath(exe_path)
        icon_value = choose_icon_value(normalized_exe, icon_path)

        for target in self.TARGETS:
            parent_key = self._parent_key(target)
            app_key = f"{parent_key}\\shell\\{name}"
            command = f'"{normalized_exe}" "{target.argument_token}"'

            try:
                with winreg.CreateKey(target.hkey, parent_key) as key:
                    winreg.SetValueEx(key, "MUIVerb", 0, winreg.REG_SZ, PARENT_MENU_NAME)
                    winreg.SetValueEx(key, "SubCommands", 0, winreg.REG_SZ, "")
                    if self.menu_icon:
                        winreg.SetValueEx(key, "Icon", 0, winreg.REG_SZ, self.menu_icon)

                with winreg.CreateKey(target.hkey, app_key) as key:
                    # A single "&" would be shown as a keyboard shortcut underline.
                    label = name.replace("&", "&&")
                    winreg.SetValueEx(key, "MUIVerb", 0, winreg.REG_SZ, label)
                    winreg.SetValueEx(key, "Icon", 0, winreg.REG_SZ, icon_value)

                with winreg.CreateKey(target.hkey, f"{app_key}\\command") as key:
                    winreg.SetValueEx(key, "", 0, winreg.REG_SZ, command)
            except OSError as exc:
                raise OSError(f"Registry write failed at {target.base_path}: {exc}") from exc

    def _delete_menu(self, targets: list[RegistryTarget]) -> None:
        for target in targets:
            self._delete_tree(target.hkey, self._parent_key(target))

    @staticmethod
    def _key_exists(hkey: int, path: str) -> bool:
        try:
            winreg.OpenKey(hkey, path).Close()
            return True
        except FileNotFoundError:
            return False

    @staticmethod
    def _subkeys(hkey: int, path: str) -> list[str]:
        try:
            with winreg.OpenKey(hkey, path) as key:
                return [winreg.EnumKey(key, i) for i in range(winreg.QueryInfoKey(key)[0])]
        except FileNotFoundError:
            return []

    @classmethod
    def _delete_tree(cls, hkey: int, path: str) -> None:
        for child in cls._subkeys(hkey, path):
            cls._delete_tree(hkey, f"{path}\\{child}")
        try:
            winreg.DeleteKey(hkey, path)
        except FileNotFoundError:
            pass

    @staticmethod
    def _notify_shell() -> None:
        """Tell Explorer to reload menus and icons (SHCNE_ASSOCCHANGED)."""
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)
