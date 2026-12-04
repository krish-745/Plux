"""The seed loss guard permits only resource removals covered by rights review."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import load_pg
from load_pg import resource_rights_violations, reviewed_resource_exceptions, seed_content_gaps


class SeedRightsExportTests(unittest.TestCase):
    def test_reviewed_resource_exceptions_are_narrow(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            (path / 'cs').mkdir()
            (path / 'cs/kg_resources.json').write_text(json.dumps([
                {'id': 'held', 'summary': 'old'}, {'id': 'reference', 'summary': 'old'},
                {'id': 'unreviewed', 'summary': 'old'},
            ]), encoding='utf-8')
            rows = [{'id': 'reference', 'summary': None, 'sha256': None, 'solution_sha256': None}]
            gaps = seed_content_gaps('cs', 'kg_resources', rows, path,
                                     removed_resources={'held'}, reference_resources={'reference'})
            self.assertEqual(gaps, [('unreviewed', 'summary')])
            gaps = seed_content_gaps('cs', 'kg_resources', [], path,
                                     removed_resources={'held'}, reference_resources={'reference'})
            self.assertEqual(gaps, [('reference', 'summary'), ('unreviewed', 'summary')])

    def test_actual_rights_decisions_are_validated(self):
        removed, references = reviewed_resource_exceptions('cs')
        self.assertEqual(len(removed), 106)
        self.assertEqual(len(references), 34)
        self.assertFalse(removed & references)

    def test_held_rows_and_reference_payloads_are_rejected(self):
        rows = [{'id': 'held'}, {'id': 'reference', 'summary': 'restricted'},
                {'id': 'safe', 'summary': 'usable'}]
        self.assertEqual(resource_rights_violations(rows, {'held'}, {'reference'}), ['held', 'reference'])
        self.assertEqual(resource_rights_violations([{'id': 'reference', 'summary': None}], set(), {'reference'}), [])

    def test_missing_policy_cannot_bypass_proprietary_validation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            resource_dir = root / 'cs' / 'ext' / 'resources'
            resource_dir.mkdir(parents=True)
            (resource_dir / 'course.json').write_text(json.dumps({
                'course': {'id': 'course'},
                'resources': [{'id': 'resource', 'licence': 'proprietary'}],
            }), encoding='utf-8')
            with patch.object(load_pg, 'HERE', root):
                with self.assertRaisesRegex(ValueError, 'missing resource rights decision'):
                    reviewed_resource_exceptions('cs')


if __name__ == '__main__':
    unittest.main()
