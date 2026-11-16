from check_trees import band
from prep_trees import block

TEXT = """Course Name Dynamics
Course Number ME2900
L-T-P-C 3-1-0-4
Course Content Kinematics of particles
Course Number            ME4900
Course Credit                  L-T-P-C : 3-0-0-3
Course Title                    Tribology
Course Content Friction and wear
Course Number ME4901
Course Title Industrial Automation
Course Number ME4901
Course Title Nonlinear Dynamics
"""


def test_both_page_layouts_split_at_the_next_course():
    assert block(TEXT, "ME2900").startswith("Course Name Dynamics") and "Tribology" not in block(TEXT, "ME2900")
    assert "Friction and wear" in block(TEXT, "ME4900") and "Automation" not in block(TEXT, "ME4900")


def test_a_code_with_two_pages_gets_both():
    two = block(TEXT, "ME4901")
    assert "Industrial Automation" in two and "Nonlinear Dynamics" in two and "===" in two


def test_bands_follow_credits_and_lab_weight():
    assert band({"ltpc": "3-0-0-3"}) == (20, 30)
    assert band({"ltpc": "3-1-2-5"}) == (28, 42)
    assert band({"ltpc": "1-0-3-2.5"}) == (12, 20)
