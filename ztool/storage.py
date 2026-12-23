import json
import os
import shutil
from dataclasses import asdict
from pathlib import Path

from ztool.models import ProjectEntry


class ProjectRepository:
    def __init__(self, data_file: Path):
        self.data_file = data_file

    def load(self) -> list[ProjectEntry]:
        if not self.data_file.exists():
            return []

        # An unreadable file (OSError) is raised to the caller: treating it as
        # "no projects" would wipe the menu and then overwrite the file.
        try:
            raw = json.loads(self.data_file.read_text(encoding="utf-8-sig"))
        except ValueError:
            self._backup_corrupt_file()
            return []

        if not isinstance(raw, list): # this function is really just for type checking, but it also serves as a sanity check for the data structure. If the root element isn't a list, then something is very wrong with the data and we should just return an empty list instead of trying to parse it.
            self._backup_corrupt_file()
            return []

        projects: list[ProjectEntry] = [] # its has 3 fields, 
        for item in raw:
            if not isinstance(item, dict):
                continue

            name = str(item.get("name") or "").strip()
            path = str(item.get("path") or "").strip()
            icon = str(item.get("icon") or "").strip()

            if name and path:
                projects.append(ProjectEntry(name=name, path=path, icon=icon))

        return projects

    def save(self, projects: list[ProjectEntry]) -> None:
        payload = [asdict(project) for project in projects]
        self.data_file.parent.mkdir(parents=True, exist_ok=True)

        # Write to a side file first so a crash never leaves a half-written list.
        temp_file = self.data_file.with_name(self.data_file.name + ".tmp")
        temp_file.write_text(
            json.dumps(payload, indent=4, ensure_ascii=False),
            encoding="utf-8",
        )
        os.replace(temp_file, self.data_file)

    def _backup_corrupt_file(self) -> None:
        shutil.copy2(self.data_file, self.data_file.with_name(self.data_file.name + ".bak"))
