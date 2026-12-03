"""Run: python -m unittest pipeline/test_scrub_text.py"""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from scrub_text import INST_TAIL, SPACED_CODE  # noqa: E402


class SpacedCode(unittest.TestCase):
    def test_spaced_and_hyphenated_codes_are_joined(self):
        join = lambda s: SPACED_CODE.sub(lambda m: m[1] + m[2], s)
        self.assertEqual(join("ME 9999, CS-1999, EE _9901"), "ME9999, CS1999, EE9901")

    def test_other_text_is_left_alone(self):
        for s in ("cs 2014", "AB 1234", "in 2019", "ME 12", "XME 9999"):
            self.assertFalse(SPACED_CODE.search(s), s)


class InstituteTail(unittest.TestCase):
    def test_glued_capitals_go_spaced_words_stay(self):
        self.assertEqual(INST_TAIL.sub("[institute]", "[institute]XQZTA  x"), "[institute]  x")
        self.assertEqual(INST_TAIL.sub("[institute]", "[institute] DEPARTMENT OF"), "[institute] DEPARTMENT OF")


if __name__ == "__main__":
    unittest.main()
