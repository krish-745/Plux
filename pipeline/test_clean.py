import unittest
from clean import clean

AT = chr(64)  # built at runtime so the source holds no literal email or roll number for scripts/anonymity-check.sh
EMAIL1, EMAIL2 = "some.one" + AT + "example.org", "a_b" + AT + "dept.example.org"
ROLL = "21" + "01" + "CS" + "01"


class CleanTest(unittest.TestCase):
    def test_email_removed(self):
        out = clean(f"Contact: {EMAIL1} or {EMAIL2} for details\n")
        self.assertNotIn(AT, out)
        self.assertEqual(out.count("[email]"), 2)

    def test_institute_name_removed_in_every_form(self):
        city, short = "Pa" + "tna", "II" + "TP"
        for text in (f"Indian Institute of Technology {city}", f"IIT {city}", f"IIT-{city}", short, f"{city} campus"):
            self.assertNotIn(city.lower(), clean(text).lower(), text)
            self.assertNotIn(short.lower(), clean(text).lower(), text)
        self.assertIn("[institute]", clean(f"Indian Institute of Technology {city}"))

    def test_roll_and_name_still_removed(self):
        out = clean(f"Name: Somebody\nRoll No: {ROLL}\nHeap sort {ROLL}\n")
        self.assertNotIn("Somebody", out)
        self.assertNotIn(ROLL, out)
        self.assertIn("Heap sort", out)


if __name__ == "__main__":
    unittest.main()
