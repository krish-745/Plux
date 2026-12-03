import importlib.util, unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("ia", Path(__file__).parent / "inventory_apply.py")
ia = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ia)


class BadlyNamed(unittest.TestCase):
    def test_code_in_folder_is_enough(self):
        self.assertFalse(ia.badly_named("Old Question Papers/B.Tech/CS/CS -201/2014 (E.S.).pdf", "old:CS201"))

    def test_paired_code_counts(self):
        self.assertFalse(ia.badly_named("academic_Structured_Scraped_Data/B.Tech/ME/ME1102_ME1202/PYQ/x.pdf", "ME1202"))

    def test_missing_or_wrong_code(self):
        self.assertTrue(ia.badly_named("academic Scraped Files/1770837914209-Lathe and Milling.pdf", "ME1201"))
        self.assertTrue(ia.badly_named("B.Tech/CE/CE2101 - Geomatics/x.pdf", "EC2101"))

    def test_noise_in_name(self):
        self.assertTrue(ia.badly_named("B.Tech/CS/CS1201 - Data Structure/LECTURE_SLIDE/Dr.Someone_Slide17.pdf", "CS1201"))

    def test_new_name(self):
        r = {"course": "old:ME231", "kind": "pyq", "exam": "MSE", "year": "2023", "topic": "Heat & Mass transfer"}
        self.assertEqual(ia.new_name(r, ".pdf"), "ME231_pyq_MSE_2023_heat-mass-transfer.pdf")


if __name__ == "__main__":
    unittest.main()
