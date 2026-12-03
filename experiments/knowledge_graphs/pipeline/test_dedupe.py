import unittest
from dedupe_notes import find_duplicates

BODY = " ".join(f"word{i}" for i in range(40))  # 40 distinct words, above the 25-word minimum
OTHER = " ".join(f"other{i}" for i in range(40))


class DedupeTest(unittest.TestCase):
    def test_keeps_the_longest_copy_and_ignores_different_notes(self):
        text = {"n_a": "#### " + BODY, "n_b": "##### " + BODY + " extra1 extra2 extra3", "n_c": OTHER}
        clusters, drop_of = find_duplicates(text, list(text), 0.8)
        self.assertEqual(drop_of, {"n_a": "n_b"})
        self.assertEqual(clusters[0][0], "n_b")

    def test_short_notes_never_match(self):
        text = {"n_a": "heap sort", "n_b": "heap sort"}
        self.assertEqual(find_duplicates(text, list(text))[1], {})


if __name__ == "__main__":
    unittest.main()
