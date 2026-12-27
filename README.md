# archive-dedupe

Find duplicate files under one or more roots. The scanner groups candidates by size, hashes only files that share a size, and reports the bytes you could reclaim.

## Quick start

```sh
python -m dedupe.cli ~/Downloads --min-bytes 4096
```

Sample output:

```text
Scanned 1842 files (3.4 GiB)
Duplicate groups: 3
Reclaimable: 612.8 MiB

612.8 MiB x 2  sha256:4f9a2c7d1b3e  reclaim 612.8 MiB
  /data/archives/release.tar
  /data/archives/release (1).tar
```

## How it works

1. Walk each input path and skip files below `--min-bytes`.
2. Group remaining files by exact size.
3. Hash same-size candidates with SHA-256 and keep matching digests.
4. Sort groups by reclaimable bytes and print text or JSON.

## Options

| Flag | Default | Purpose |
| --- | --- | --- |
| `--min-bytes` | `1` | Ignore files smaller than this many bytes. |
| `--json` | off | Emit a machine-readable report. |
| `--follow-symlinks` | off | Follow symlinks while walking directories. |
| `-h`, `--help` | n/a | Show usage and exit. |

## Output format

Text output starts with scanned file count and total bytes, then one block per duplicate group. JSON output includes `scanned_files`, `total_bytes`, `reclaimable_bytes`, `duplicate_files`, `groups`, and `errors`.

## Project layout

```text
dedupe/
  __init__.py
  cli.py
  models.py
tests/
  test_cli.py
  test_models.py
```

## Development and tests

```sh
git clone https://github.com/oddyfrancisco/archive-dedupe
cd archive-dedupe
python -m unittest discover -s tests
```

The package uses only the Python standard library. Python 3.10 or newer is required.

## Limitations and license

The scanner compares file contents, not metadata, and does not delete anything. Hard links can appear as duplicate paths. Permission errors are reported but do not stop the scan. Exit status is 0 on a clean scan and 1 when unreadable paths are recorded. Released under the MIT license.
