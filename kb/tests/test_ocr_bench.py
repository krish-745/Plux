"""The OCR scorer measures reading, not Markdown style."""
import pytest

pytest.importorskip("rapidfuzz")
from kb.eval.ocr_bench import cer, norm, word_f1  # noqa: E402

TABLE_REF = "| Padding ($p$) | Output Size |\n| --- | --- |\n| 0 | $2 \\times 2$ |\n"
TABLE_HYP = "| Padding ($p$) | Output Size  |\n|---------------|:------------:|\n| 0             | $2 \\times 2$ |\n"


def test_table_divider_width_does_not_count():
    assert word_f1(TABLE_REF, TABLE_HYP) == 1.0
    assert cer(TABLE_REF, TABLE_HYP) == 0.0


def test_heading_level_and_space_before_punctuation_do_not_count():
    assert norm("# Master Theorem\nthe value of $f(n)$.") == norm("### Master Theorem\nthe value of  $f(n)$ .")


def test_figure_captions_are_dropped():
    hyp = "Real text\n\n> **Figure:** A circular logo.\n>\n> Logo: IIT Patna\n\nMore text"
    assert norm(hyp) == "real text more text"


def test_bullets_leaders_blanks_and_escapes_do_not_count():
    ref = "Q1. Questions... 0.5x6= 3 Marks\na) The ___ concept\nuses $passwd"
    hyp = "- Q1. Questions.....0.5x6= 3 Marks\n- a) The \\_\\_\\_\\_\\_ concept\n- uses \\$passwd"
    assert norm(ref) == norm(hyp)


def test_latex_and_plain_math_match():
    assert norm("(5×5×1)×16 = 400") == norm("$(5 \\times 5 \\times 1) \\times 16 = 400$")
    assert norm("$$x = 1$$ at $t=0$, cos α") == norm("$x = 1$ at t=0, $\\cos \\alpha$".replace("\\cos ", "cos "))
    assert norm("tangent 'F<sup>u</sup>'") == norm("tangent 'F^u'")
    assert norm("$$\\boxed{\\bar{P} = \\text{Eqm}}$$") == norm("$\\bar{P} = Eqm$")
    assert norm("“evoked set”") == norm('"evoked set"')


def test_latex_names_are_not_mangled():
    assert "\\times" not in norm("$a \\times b$")
    assert "\\topology" in norm("\\topology")        # \to inside a longer command stays


def test_real_reading_errors_still_count():
    assert word_f1("integral of x squared", "lntegral of x2 squared") < 1.0
    assert cer("x^2 dx", "x2 dx") > 0.0


def test_dashes_inside_text_are_kept():
    assert "a---b" in norm("a---b and x - y")


def test_horizontal_rules_and_dollar_signs_do_not_count():
    assert norm("A\n\n---\n\nB") == norm("A\n\nB")
    assert norm("tangent '$F^u$'") == norm("tangent 'F<sup>u</sup>'")


def test_comparisons_in_code_are_not_html():
    code = "lda(x, subset=Year<2005)\nLine2: subset(Smarket,Year==2005)\nif (a > b)"
    assert "line2" in norm(code)
    assert norm("<b>bold</b> text") == "bold text"


def test_code_fences_and_latex_environments_do_not_count():
    assert norm("```c\nint x;\n```") == norm("```\nint x;\n```")
    ref = "$M_{AB} = \\mathbf{i} \\bullet \\mathbf{M}_A$"
    hyp = "$$\\begin{aligned} M_{AB} &= \\mathbf{i} \\cdot \\mathbf{M}_A \\\\ \\end{aligned}$$"
    assert norm(ref) == norm(hyp)
