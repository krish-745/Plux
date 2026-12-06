import json
import tempfile
import unittest
from pathlib import Path

from external_text import json_posts, notebook_text, strip_html


class ExternalTextTests(unittest.TestCase):
    def test_html_removes_script_style_nav_and_collapses_text(self):
        value = strip_html("<nav>skip nav</nav><p>Hello   world</p><script>secret()</script><style>.x{}</style>")
        self.assertEqual(value, "Hello world")

    def test_notebook_keeps_markdown_and_fenced_code_but_not_outputs(self):
        value = notebook_text({"cells": [
            {"cell_type": "markdown", "source": ["Useful ", "note"]},
            {"cell_type": "code", "source": ["print(1)"], "outputs": [{"text": "DROP"}]},
        ]})
        self.assertIn("Useful note", value)
        self.assertIn("```text\nprint(1)\n```", value)
        self.assertNotIn("DROP", value)

    def test_json_post_extracts_title_body_and_answer_bodies(self):
        posts = list(json_posts({"title": "Q", "body_md": "<p>question</p>", "answer": [{"body_md": "<b>answer</b>"}]}))
        self.assertEqual(posts, [{"title": "Q", "body": "<p>question</p>", "answers": ["answer"]}])

    def test_html_char_references_are_decoded(self):
        self.assertEqual(strip_html("<p>A &amp; B</p>"), "A & B")


if __name__ == "__main__":
    unittest.main()
