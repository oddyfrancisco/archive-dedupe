from __future__ import annotations

import argparse
import hashlib
import json
import os
from collections import defaultdict
from pathlib import Path
from typing import Iterator, Sequence

from .models import DedupeReport, DuplicateGroup

CHUNK_SIZE = 1024 * 1024


def human_bytes(size: int) -> str:
    units = ('B', 'KiB', 'MiB', 'GiB', 'TiB')
    value = float(size)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            if unit == 'B':
                return f'{int(value)} {unit}'
            return f'{value:.1f} {unit}'
        value /= 1024
    return f'{size} B'


def walk_files(root: Path, follow_symlinks: bool, errors: list[str]) -> Iterator[Path]:
    if root.is_file():
        if root.is_symlink() and not follow_symlinks:
            return
        yield root
        return
    if not root.exists():
        errors.append(f'missing path: {root}')
        return
    if not root.is_dir():
        errors.append(f'not a regular file or directory: {root}')
        return

    def on_error(exc: OSError) -> None:
        errors.append(str(exc))

    for dirpath, dirnames, filenames in os.walk(root, followlinks=follow_symlinks, onerror=on_error):
        if not follow_symlinks:
            dirnames[:] = [name for name in dirnames if not (Path(dirpath) / name).is_symlink()]
        for name in filenames:
            path = Path(dirpath) / name
            if path.is_symlink() and not follow_symlinks:
                continue
            yield path


def hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        while chunk := handle.read(CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest()


def scan(paths: Sequence[Path], min_bytes: int = 1, follow_symlinks: bool = False) -> DedupeReport:
    report = DedupeReport()
    size_map: dict[int, list[Path]] = defaultdict(list)
    seen: set[Path] = set()
    for root in paths:
        for path in walk_files(root, follow_symlinks, report.errors):
            try:
                stat = path.stat()
            except OSError as exc:
                report.errors.append(f'{path}: {exc}')
                continue
            if stat.st_size < min_bytes:
                continue
            try:
                identity = path.resolve()
            except OSError:
                identity = path
            if identity in seen:
                continue
            seen.add(identity)
            report.scanned_files += 1
            report.total_bytes += stat.st_size
            size_map[stat.st_size].append(path)
    for size, candidates in size_map.items():
        if len(candidates) < 2:
            continue
        digest_map: dict[str, list[Path]] = defaultdict(list)
        for path in candidates:
            try:
                digest_map[hash_file(path)].append(path)
            except OSError as exc:
                report.errors.append(f'{path}: {exc}')
        for digest, files in digest_map.items():
            if len(files) > 1:
                report.groups.append(DuplicateGroup(size=size, digest=digest, files=tuple(sorted(files))))
    report.groups.sort(key=lambda group: (-group.reclaimable_bytes, str(group.files[0])))
    return report


def render_text(report: DedupeReport) -> str:
    lines = [f'Scanned {report.scanned_files} files ({human_bytes(report.total_bytes)})']
    if report.groups:
        lines.append(f'Duplicate groups: {len(report.groups)}')
        lines.append(f'Reclaimable: {human_bytes(report.reclaimable_bytes)}')
        for group in report.groups:
            lines.append('')
            header = f'{human_bytes(group.size)} x {group.count}  sha256:{group.digest[:12]}  reclaim {human_bytes(group.reclaimable_bytes)}'
            lines.append(header)
            for path in group.files:
                lines.append(f'  {path}')
    else:
        lines.append('No duplicate files found.')
    if report.errors:
        lines.append('')
        lines.append(f'Errors: {len(report.errors)}')
        for error in report.errors:
            lines.append(f'  {error}')
    return '\n'.join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='dedupe', description='Find duplicate files by size and SHA-256 content hash.')
    parser.add_argument('paths', nargs='+', type=Path, help='files or directories to scan')
    parser.add_argument('--min-bytes', type=int, default=1, help='ignore files smaller than this size')
    parser.add_argument('--json', action='store_true', dest='as_json', help='print a JSON report')
    parser.add_argument('--follow-symlinks', action='store_true', help='follow symbolic links while walking')
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.min_bytes < 0:
        parser.error('--min-bytes must be zero or greater')
    report = scan(args.paths, min_bytes=args.min_bytes, follow_symlinks=args.follow_symlinks)
    if args.as_json:
        print(json.dumps(report.to_dict(), indent=2, sort_keys=True))
    else:
        print(render_text(report))
    return 1 if report.errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
