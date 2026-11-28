"""Unit testy pro src/logic/ – Fáze 1 + Fáze 2 (podmínky, kolize)."""
import unittest

from src.logic.models import Project, Pozadavek, TechnickaPodminka
from src.logic.podminky import (
    prirad_podminky,
    tokenizuj,
    vytahni_podminky,
    zkontroluj_kolize,
)
from src.logic.validation import validate_pozadavek, validate_project_file

# Vzorový text standardu: titul, obsah (TOC), kapitoly s holými kódy
# i s názvem v řádku, normativní i popisné věty.
VZOROVY_STANDARD = """Městský standard
plánování, výsadby a péče o uliční stromořadí
TECHNICKÉ A KVALITATIVNÍ POŽADAVKY
\f
obsah
C.1 Výsadba a dokončovací péče
C.1.1 Kvalitativní požadavky na výsadbový materiál
C.1.2 Požadavky na výsadbu stromů
\f
C.1
Výsadba a dokončovací péče
C.1.1
Kvalitativní požadavky na výsadbový materiál
Kontrola kvality výsadbového materiálu je povinným krokem. Při výsadbě nesmí být použit poškozený materiál. Průměr zemního balu musí odpovídat minimálně osminásobku průměru kmene.
C.1.2
Požadavky na výsadbu stromů
Stromy je nutné vysázet okamžitě po transportu. Hloubka výsadby stromu musí být v rovině s terénem. Tento odstavec je jen popisný text bez normativního slovesa a nemá se vytáhnout.
"""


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


class TestPodminky(unittest.TestCase):
    def test_vytahni_podminky_ze_vzoru(self):
        podminky = vytahni_podminky(VZOROVY_STANDARD)
        self.assertEqual(len(podminky), 5)
        kapitoly = {}
        for p in podminky:
            kapitoly[p.kapitola.split(" ")[0]] = (
                kapitoly.get(p.kapitola.split(" ")[0], 0) + 1
            )
        self.assertEqual(kapitoly, {"C.1.1": 3, "C.1.2": 2})
        for p in podminky:
            self.assertEqual(p.zdroj_dokument, "Městský standard (IPR 2022)")
            self.assertEqual(p.zdroj_strana, 3)
        self.assertFalse(any("popisný text" in p.text for p in podminky))

    def test_tokenizuj_kmeny(self):
        self.assertIn("vysa", tokenizuj("Výsadba stromů"))
        self.assertIn("stro", tokenizuj("Výsadba stromů"))
        self.assertNotIn("a", tokenizuj("Výsadba a stromy"))

    def test_prirad_vybere_vysadbu(self):
        podminky = vytahni_podminky(VZOROVY_STANDARD)
        top, vse = prirad_podminky(
            podminky,
            "Výsadba stromů na náměstí",
            "Projekt řeší výsadbu stromů, výsadbové jámy a kořenový krček sazenic.",
        )
        self.assertGreaterEqual(len(top), 3)
        self.assertTrue(top[0].kapitola.startswith("C.1.2"))
        self.assertTrue(all(p.skore >= 10.0 for p in top))
        self.assertTrue(top[0].shoda_slova)

    def test_prirad_nesouvisejici_pozadavek(self):
        podminky = vytahni_podminky(VZOROVY_STANDARD)
        top, vse = prirad_podminky(
            podminky, "Nákup kancelářského papíru a tonerů", ""
        )
        self.assertEqual(len(top), 0)
        self.assertEqual(len(vse), 0)


class TestKolize(unittest.TestCase):
    def _podminka(self, text, kapitola="C.1.2 Požadavky na výsadbu stromů"):
        return TechnickaPodminka(
            text=text, kapitola=kapitola,
            zdroj_dokument="Městský standard (IPR 2022)", zdroj_strana=32,
        )

    def test_kolize_se_spusti_kdyz_jsou_obe_strany(self):
        a = self._podminka(
            "V ochranném pásmu inženýrských sítí musí být dodržena "
            "ochranná vzdálenost.")
        b = self._podminka("Výsadba stromů musí probíhat podle projektu.")
        kolize = zkontroluj_kolize([a, b])
        self.assertEqual(len(kolize), 1)
        self.assertIn("Ochranné pásmo", kolize[0].nazev)
        self.assertEqual(kolize[0].zavaznost, "vysoká")

    def test_kolize_se_nespusti_kdyz_chybi_druha_strana(self):
        a = self._podminka(
            "V ochranném pásmu inženýrských sítí musí být dodržena "
            "ochranná vzdálenost.")
        self.assertEqual(zkontroluj_kolize([a]), [])
        self.assertEqual(zkontroluj_kolize([]), [])


if __name__ == "__main__":
    unittest.main()
