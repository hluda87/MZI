"""Unit testy pro src/logic/ – Fáze 1."""
import unittest

from src.logic.models import Project, Pozadavek
from src.logic.validation import validate_pozadavek, validate_project_file


class TestValidation(unittest.TestCase):
    def test_pozadavek_ok(self):
        self.assertEqual(
            validate_pozadavek("  výsadba stromořadí  "), "výsadba stromořadí"
        )

    def test_pozadavek_prazdny(self):
        with self.assertRaises(ValueError):
            validate_pozadavek("   ")

    def test_pozadavek_moc_dlouhy(self):
        with self.assertRaises(ValueError):
            validate_pozadavek("x" * 2001)

    def test_soubor_ok(self):
        self.assertEqual(validate_project_file("projekt.PDF"), ".pdf")
        self.assertEqual(validate_project_file("projekt.docx"), ".docx")
        self.assertEqual(validate_project_file("projekt.txt"), ".txt")

    def test_soubor_spatny(self):
        with self.assertRaises(ValueError):
            validate_project_file("projekt.exe")
        with self.assertRaises(ValueError):
            validate_project_file("projekt")


class TestModels(unittest.TestCase):
    def test_project_to_dict(self):
        p = Project(nazev="Ukázka")
        d = p.to_dict()
        self.assertEqual(d["nazev"], "Ukázka")
        self.assertTrue(d["id"])
        self.assertTrue(d["nahran_at"])

    def test_pozadavek_to_dict(self):
        q = Pozadavek(project_id="abc", text="výsadba")
        self.assertEqual(q.to_dict()["text"], "výsadba")


if __name__ == "__main__":
    unittest.main()
