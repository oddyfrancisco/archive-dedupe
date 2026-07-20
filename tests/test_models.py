import unittest
from pathlib import Path

from dedupe.models import DedupeReport, DuplicateGroup


class DuplicateGroupTest(unittest.TestCase):
    def test_reclaimable_bytes_counts_copies(self):
        group = DuplicateGroup(size=1024, digest='a' * 64, files=(Path('a'), Path('b'), Path('c')))
        self.assertEqual(group.count, 3)
        self.assertEqual(group.reclaimable_bytes, 2048)

    def test_to_dict_lists_files(self):
        group = DuplicateGroup(size=10, digest='d', files=(Path('x'), Path('y')))
        self.assertEqual(group.to_dict()['files'], ['x', 'y'])


class DedupeReportTest(unittest.TestCase):
    def test_totals(self):
        group = DuplicateGroup(size=1024, digest='abc', files=(Path('a'), Path('b')))
        report = DedupeReport(scanned_files=4, total_bytes=4096, groups=[group])
        self.assertEqual(report.reclaimable_bytes, 1024)
        self.assertEqual(report.duplicate_files, 1)
        self.assertEqual(report.to_dict()['duplicate_files'], 1)


if __name__ == '__main__':
    unittest.main()
