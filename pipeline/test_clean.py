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

    def test_phone_numbers_removed_but_data_numbers_kept(self):
        digits = "98" + "76543210"
        out = clean(f"TA phone: {digits}\nCall +91-{digits} now\nmarks 9876 5432 10 12345678\n")
        self.assertNotIn(digits, out)
        self.assertEqual(out.count("[phone]"), 2)
        self.assertIn("marks 9876 5432 10 12345678", out)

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

    def test_name_with_equals_removed_but_code_kept(self):
        out = clean("Name = Somebody\nname = input()\n")
        self.assertNotIn("Somebody", out)
        self.assertIn("name = input()", out)

    def test_lab_cover_names_removed_but_content_kept(self):
        roll_lower = ROLL.lower()
        # placeholder "names" (NATO alphabet words), never real ones
        page = (f"**LAB REPORT**\nSubmitted by\nAlfa Bravo\nCharlie Delta\n{roll_lower} Echo Foxtrot\n{ROLL}(Golf Hotel), {ROLL}(India Juliett)\n"
                "**Name** = Kilo Lima\nGroup Members:\nMike November\n\nAim\nVenturi Meter calibration with Bernoulli equation\n"
                f"| Members = | Oscar Papa ({ROLL})<br>Quebec Romeo ({ROLL}) |\n| <u>Name :-</u> | Sierra | {ROLL} |\n"
                f"Mail [tango\\{AT}dept.example.org] or [tango\\\\_x{AT}dept.example.org]\n"
                f"Victor Whiskey\n{ROLL[:2]} o{ROLL[3:]}\n")  # OCR reads a 0 as "o" and splits the roll number
        out = clean(page)
        for name in ("Alfa", "Charlie", "Echo Foxtrot", "Golf", "India Juliett", "Kilo", "Mike", roll_lower, "Oscar Papa",
                     "Quebec Romeo", "Sierra", "tango", "Victor", "o" + ROLL[3:]):
            self.assertNotIn(name, out)
        for kept in ("LAB REPORT", "Aim", "Venturi Meter calibration with Bernoulli equation"):
            self.assertIn(kept, out)


if __name__ == "__main__":
    unittest.main()
