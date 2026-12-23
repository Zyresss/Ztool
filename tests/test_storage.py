import tempfile
import unittest
from pathlib import Path

from ztool.models import ProjectEntry
from ztool.storage import ProjectRepository


class ProjectRepositoryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "sub" / "projects.json"
        self.repository = ProjectRepository(self.file)

    def write(self, text, encoding="utf-8"):
        self.file.parent.mkdir()
        self.file.write_text(text, encoding=encoding)

    def test_missing_file_is_empty(self):
        self.assertEqual(self.repository.load(), [])

    def test_round_trip(self):
        projects = [ProjectEntry("Éditeur", "C:/a.exe", "C:/a.ico"), ProjectEntry("007", "C:/b.exe")]
        self.repository.save(projects)
        self.assertEqual(self.repository.load(), projects)

    def test_file_with_bom(self):
        self.write('[{"name": "a", "path": "b"}]', "utf-8-sig")
        self.assertEqual(self.repository.load(), [ProjectEntry("a", "b")])

    def test_bad_items_are_skipped(self):
        self.write('[1, {"name": "x"}, {"name": "a", "path": "b", "icon": null}]')
        self.assertEqual(self.repository.load(), [ProjectEntry("a", "b")])

    def test_corrupt_file_is_backed_up(self):
        for text in ("{not json", '{"name": "a"}'):
            with self.subTest(text=text):
                self.file.parent.mkdir(exist_ok=True)
                self.file.write_text(text, encoding="utf-8")
                self.assertEqual(self.repository.load(), [])
                backup = self.file.with_name(self.file.name + ".bak")
                self.assertEqual(backup.read_text(encoding="utf-8"), text)


if __name__ == "__main__":
    unittest.main()
