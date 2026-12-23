from dataclasses import dataclass


@dataclass
class ProjectEntry:
    name: str
    path: str
    icon: str = ""

