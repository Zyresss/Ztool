import tempfile
import unittest
import winreg
from pathlib import Path

from ztool.config import APP_ICON
from ztool.icons import CONSOLE_ICON, GENERIC_APP_ICON, choose_icon_value, icon_png
from ztool.models import ProjectEntry
from ztool.registry_service import RegistryService, validate_project

# Tests write to a private key, never to the real context menu.
TEST_ROOT = r"Software\ztool_tests"
HKCU = winreg.HKEY_CURRENT_USER
EXPLORER = r"C:\Windows\explorer.exe"


def value(path, name=""):
    with winreg.OpenKey(HKCU, f"{TEST_ROOT}\\{path}") as key:
        return winreg.QueryValueEx(key, name)[0]


class RegistryServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = RegistryService("C:\\menu.ico,0", TEST_ROOT)
        self.addCleanup(RegistryService._delete_tree, HKCU, TEST_ROOT)

    def entries(self, base):
        return RegistryService._subkeys(HKCU, f"{TEST_ROOT}\\{base}\\Ztool\\shell")

    def test_sync_writes_every_target(self):
        self.assertEqual(self.service.sync([ProjectEntry("A & B", "C:/Windows/explorer.exe")]), [])
        for base, token in (
            (r"*\shell", "%1"),
            (r"Directory\shell", "%1"),
            (r"Directory\Background\shell", "%V"),
            (r"Drive\shell", "%1."),
        ):
            with self.subTest(base=base):
                menu = f"{base}\\Ztool"
                self.assertEqual(value(menu, "Icon"), "C:\\menu.ico,0")
                self.assertEqual(value(menu, "SubCommands"), "")
                app = f"{menu}\\shell\\A & B"
                self.assertEqual(value(app, "MUIVerb"), "A && B")
                self.assertEqual(value(app, "Icon"), f"{EXPLORER},0")
                self.assertEqual(value(f"{app}\\command"), f'"{EXPLORER}" "{token}"')

    def test_sync_removes_stale_entries_and_reports_missing_apps(self):
        self.service.sync([ProjectEntry("old", EXPLORER)])
        failed = self.service.sync(
            [ProjectEntry("gone", "C:/nope.exe"), ProjectEntry("new", EXPLORER)]
        )
        self.assertEqual(failed, ["gone"])
        self.assertEqual(self.entries(r"*\shell"), ["new"])

    def test_no_projects_leaves_no_menu(self):
        self.service.sync([ProjectEntry("old", EXPLORER)])
        self.service.sync([])
        self.assertEqual(RegistryService._subkeys(HKCU, f"{TEST_ROOT}\\*\\shell"), [])

    def test_remove_all(self):
        self.service.sync([ProjectEntry("old", EXPLORER)])
        self.service.remove_all()
        self.assertEqual(RegistryService._subkeys(HKCU, f"{TEST_ROOT}\\Drive\\shell"), [])


class ValidationTests(unittest.TestCase):
    def test_validation(self):
        self.assertIsNone(validate_project("ok", EXPLORER))
        for name, path in (
            ("", EXPLORER), ("a\\b", EXPLORER), ("@a", EXPLORER), ("x" * 101, EXPLORER),
            ("a", ""), ("a", "C:/nope.exe"), ("a", str(APP_ICON)),
        ):
            with self.subTest(name=name, path=path):
                self.assertIsNotNone(validate_project(name, path))


class IconTests(unittest.TestCase):
    def test_icon_choice(self):
        with tempfile.TemporaryDirectory() as folder:
            fake = Path(folder) / "fake.ico"
            fake.write_text("not an icon")
            script = Path(folder) / "run.bat"
            script.write_text("")
            empty_exe = Path(folder) / "empty.exe"
            empty_exe.write_text("")
            icon = str(APP_ICON)
            for exe, custom, expected in (
                (EXPLORER, "", f"{EXPLORER},0"),
                (EXPLORER, icon, f"{icon},0"),
                (EXPLORER, str(fake), f"{EXPLORER},0"),
                (EXPLORER, "C:/nope.ico", f"{EXPLORER},0"),
                (str(script), "", CONSOLE_ICON),
                (str(empty_exe), "", GENERIC_APP_ICON),
            ):
                with self.subTest(exe=exe, custom=custom):
                    self.assertEqual(choose_icon_value(exe, custom), expected)

    def test_icons_can_be_drawn(self):
        for icon in (f"{APP_ICON},0", f"{EXPLORER},0", CONSOLE_ICON, GENERIC_APP_ICON):
            with self.subTest(icon=icon):
                self.assertTrue(icon_png(icon))
        self.assertIsNone(icon_png("C:\\nope.exe,0"))


if __name__ == "__main__":
    unittest.main()
