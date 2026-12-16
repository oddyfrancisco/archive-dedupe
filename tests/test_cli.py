import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from dedupe.cli import human_bytes, main, scan


class ScanTest(unittest.TestCase):
    def test_groups_identical_files_above_threshold(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a.bin').write_bytes(b'x' * 4096)
            (root / 'b.bin').write_bytes(b'x' * 4096)
            (root / 'small.bin').write_bytes(b'x' * 2048)
            (root / 'unique.bin').write_bytes(b'y' * 5000)
            report = scan([root], min_bytes=4096)
        self.assertEqual(report.scanned_files, 3)
        self.assertEqual(len(report.groups), 1)
        self.assertEqual(report.groups[0].count, 2)
        self.assertEqual(report.reclaimable_bytes, 4096)
        self.assertEqual(report.errors, [])

    def test_missing_path_records_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / 'missing'
            report = scan([missing])
        self.assertEqual(report.scanned_files, 0)
        self.assertEqual(report.groups, [])
        self.assertTrue(report.errors)

    def test_empty_directory_reports_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = scan([Path(tmp)], min_bytes=1)
        self.assertEqual(report.scanned_files, 0)
        self.assertEqual(report.reclaimable_bytes, 0)
        self.assertEqual(report.errors, [])


class CliTest(unittest.TestCase):
    def test_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'one.bin').write_bytes(b'z' * 4096)
            (root / 'two.bin').write_bytes(b'z' * 4096)
            output = StringIO()
            with redirect_stdout(output):
                code = main([str(root), '--min-bytes', '4096', '--json'])
            payload = json.loads(output.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(payload['duplicate_files'], 1)
        self.assertEqual(payload['reclaimable_bytes'], 4096)

    def test_human_bytes(self):
        self.assertEqual(human_bytes(0), '0 B')
        self.assertEqual(human_bytes(1536), '1.5 KiB')


if __name__ == '__main__':
    unittest.main()
