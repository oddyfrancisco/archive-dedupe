from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class DuplicateGroup:
    size: int
    digest: str
    files: tuple[Path, ...]

    @property
    def count(self) -> int:
        return len(self.files)

    @property
    def reclaimable_bytes(self) -> int:
        return self.size * max(0, self.count - 1)

    def to_dict(self) -> dict[str, Any]:
        return {
            'size': self.size,
            'digest': self.digest,
            'count': self.count,
            'reclaimable_bytes': self.reclaimable_bytes,
            'files': [str(path) for path in self.files],
        }


@dataclass
class DedupeReport:
    scanned_files: int = 0
    total_bytes: int = 0
    groups: list[DuplicateGroup] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def reclaimable_bytes(self) -> int:
        return sum(group.reclaimable_bytes for group in self.groups)

    @property
    def duplicate_files(self) -> int:
        return sum(group.count - 1 for group in self.groups)

    def to_dict(self) -> dict[str, Any]:
        return {
            'scanned_files': self.scanned_files,
            'total_bytes': self.total_bytes,
            'reclaimable_bytes': self.reclaimable_bytes,
            'duplicate_files': self.duplicate_files,
            'groups': [group.to_dict() for group in self.groups],
            'errors': list(self.errors),
        }
