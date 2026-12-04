import json
import tempfile
import unittest
from pathlib import Path

from support_data.loader import ROOT, load_campus_example, load_contacts, load_howtos, load_support_tables


class ContactTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "campus.json"
        self.row = {"category": "help", "office": "Office", "scope": "campus",
                    "phone": None, "email": "office@example.org", "source": "https://example.org/contact-source",
                    "hours": None, "verified_on": "2026-12-04", "verified_by": "human"}

    def load(self, row):
        self.path.write_text(json.dumps([row]), encoding="utf-8")
        return load_contacts(campus=self.path)

    def test_valid_local_contact_and_national(self):
        self.assertNotIn(ROOT, self.path.parents)
        self.assertIn(self.row, self.load(self.row))
        self.assertEqual(len(load_contacts()), 9)

    def test_missing_source_or_verified_on_is_rejected(self):
        for key in ("source", "verified_on"):
            with self.subTest(key=key):
                row = dict(self.row)
                row.pop(key)
                with self.assertRaises(ValueError):
                    self.load(row)

    def test_campus_source_must_be_an_https_url(self):
        row = dict(self.row, source="private document")
        self.path.write_text(json.dumps([row]), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "HTTPS source URL"):
            load_contacts(campus=self.path)

    def test_campus_contact_cannot_be_loaded_as_national(self):
        self.path.write_text(json.dumps([self.row]), encoding="utf-8")
        with self.assertRaises(ValueError):
            load_contacts(national=self.path)

    def test_campus_source_review_does_not_claim_human_confirmation(self):
        row = dict(self.row, verified_by="source_review", verification_basis="Matched to the supplied source")
        self.assertIn(row, self.load(row))

    def test_national_contacts_still_require_human_confirmation(self):
        row = dict(self.row, scope="national", verified_by="source_review",
                   verification_basis="Matched to the supplied source")
        self.path.write_text(json.dumps([row]), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "human verification"):
            load_contacts(national=self.path)

    def test_example_loads_only_as_unverified_placeholders(self):
        example = load_campus_example()
        self.assertEqual(len(example), 1)
        self.assertIsNone(example[0]["phone"])
        self.assertIsNone(example[0]["verified_on"])
        self.assertIsNone(example[0]["verified_by"])
        self.assertIn("example.invalid", example[0]["email"])
        with self.assertRaises(ValueError):
            load_contacts(campus=ROOT / "campus.example.json")

    def test_released_candidate_was_removed_from_pending(self):
        pending = ROOT / "national.pending.json"
        self.assertEqual(json.loads(pending.read_text(encoding="utf-8")), [])

    def test_national_contact_requires_https_source(self):
        row = dict(self.row, scope="national", source="unattributed")
        self.path.write_text(json.dumps([row]), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "HTTPS source"):
            load_contacts(national=self.path)

    def test_guides_have_required_fields(self):
        guides = load_howtos()
        self.assertEqual(len({row["id"] for row in guides}), len(guides))
        self.assertGreaterEqual(len(guides), 22)
        for row in guides:
            for field in ("task", "consult", "documents", "steps", "template", "pitfalls"):
                self.assertTrue(row[field], (row["id"], field))

    def test_support_tables_have_expected_names_and_rows(self):
        tables = load_support_tables()
        self.assertEqual(set(tables), {"support_contacts", "campus_howtos"})
        self.assertTrue(all(row["scope"] == "national" for row in tables["support_contacts"]))
        self.assertEqual(len(tables["campus_howtos"]), 22)

    def test_private_campus_path_is_ignored_and_outside_api_build_context(self):
        gitignore = (ROOT.parent / ".gitignore").read_text(encoding="utf-8").splitlines()
        dockerignore = (ROOT.parent / "prototype/api/Dockerfile.dockerignore").read_text(encoding="utf-8")
        docker_rules = dockerignore.splitlines()
        self.assertIn(".t209-local/", gitignore)
        self.assertIn("**", docker_rules)
        self.assertIn("!support_data/**", docker_rules)
        self.assertFalse(any(line.startswith("!.t209-local") for line in docker_rules))


if __name__ == "__main__":
    unittest.main()
