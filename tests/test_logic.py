"""Unit testy pro src/logic/ – Fáze 1 + Fáze 2 (podmínky, kolize)
+ Fáze 3 (obecný splitter, více zdrojů, PDF extrakce, obrázky, historie)."""
import os
import tempfile
import unittest
from pathlib import Path

from src.logic.chybejici_dokumentace import SEZNAM, najdi_chybejici
from src.logic.models import Project, Pozadavek, TechnickaPodminka
from src.logic.podminky import (
    prirad_podminky,
    rozdel_na_kapitoly_obecne,
    tokenizuj,
    vytahni_podminky,
    vytahni_podminky_ze_zdroju,
    zkontroluj_kolize,
)
from src.logic.uvod import sestav_uvod
from src.logic.validation import validate_pozadavek, validate_project_file
from src.services import storage
from src.services.export_docx import export_docx
from src.services.export_pdf import _export_pdf_fallback
from src.services.knowledge_base import nacti_obrazky
from src.services.text_extract import extract_text, spoj_texty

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

# Vzor ve stylu HDV: obsah bez kódů, číslované nadpisy v těle.
VZOR_HDV = """Standardy hospodaření se srážkovými vodami
\f
obsah
Preambule
1
Účel dokumentu
2
1 Střechy s retenční vrstvou
3
2 Vsakovací zařízení
5
\f
Definice základních pojmů
\f
Preambule
Tento dokument stanovuje zásady. Voda musí být vsakována přednostně na pozemku.
\f
1 Střechy s retenční vrstvou
Střecha s retenční vrstvou musí mít odvodnění dimenzované na návrhový déšť.
2 Vsakovací zařízení
Vsakovací zařízení nesmí být umístěno blíže než 2 m od základů stavby. Tento odstavec je popisný.
"""

# Vzor ve stylu manuálu: číslovaná věta nesmí být zaměněna za nadpis.
VZOR_MANUAL = """Manuál kvality
\f
obsah
Úvod
6
1. Obecné parametry
8
\f
Úvod
Kvalitní materiál je první krok. Výsadbový materiál musí být zdravý.
\f
Obecné parametry
4.2 Koruna nesmí být založena pouze na jednoletých výhonech. Výjimku
mohou tvořit některé druhy.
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

    def _neutralni(self, text):
        # Kapitola bez kmenů kolizí (výchozí „...výsadbu" by sama
        # splňovala stranu B páru 1 přes „vysa").
        return self._podminka(text, kapitola="T.1 Testovací kapitola")

    def test_par2_korenovy_prostor_site(self):
        a = self._neutralni("Kořenový prostor stromu musí být dostatečný.")
        # Pozor: „sítí" (2. pád) kmen „site" nemá, jen 1./4. pád „sítě".
        b = self._neutralni(
            "Vedení inženýrské sítě prochází pozemkem.")
        kolize = zkontroluj_kolize([a, b])
        self.assertEqual(len(kolize), 1)
        self.assertIn("Kořenový prostor", kolize[0].nazev)

    def test_par2_korenovy_prostor_zpevnene_plochy(self):
        a = self._neutralni("Kořenový prostor stromu musí být dostatečný.")
        b = self._neutralni("Zpevněné plochy omezují růst kořenů.")
        kolize = zkontroluj_kolize([a, b])
        self.assertEqual(len(kolize), 1)
        self.assertIn("Kořenový prostor", kolize[0].nazev)

    def test_par3_vsakovani_zaklady(self):
        a = self._neutralni(
            "Vsakování srážkové vody se navrhuje v blízkosti stromů.")
        b = self._neutralni("Základy stavby musí být chráněny před vodou.")
        kolize = zkontroluj_kolize([a, b])
        self.assertEqual(len(kolize), 1)
        self.assertIn("Vsakování", kolize[0].nazev)

    def test_par3_vsakovani_podsklepeni(self):
        a = self._neutralni(
            "Vsakování srážkové vody se navrhuje v blízkosti stromů.")
        b = self._neutralni("Podsklepení objektu je v dosahu vsaku.")
        kolize = zkontroluj_kolize([a, b])
        self.assertEqual(len(kolize), 1)
        self.assertIn("Vsakování", kolize[0].nazev)

    def test_par3_podstatne_nespusti_kolizi(self):
        # Regrese: 4znakový kmen „pods" seděl i na „podstatně".
        a = self._neutralni(
            "Vsakování srážkové vody se navrhuje v blízkosti stromů.")
        b = self._neutralni(
            "Kořeny se šíří podstatně snadněji do hloubky.")
        self.assertEqual(zkontroluj_kolize([a, b]), [])

    def test_par4_ochrana_pri_stavebnich_pracich(self):
        a = self._neutralni(
            "Ochrana stromů při stavebních pracích musí být zajištěna.")
        b = self._neutralni(
            "Stavební činnost probíhá v zóně kořenového prostoru.")
        kolize = zkontroluj_kolize([a, b])
        self.assertEqual(len(kolize), 1)
        self.assertIn("Ochrana stromů", kolize[0].nazev)

    def test_stejna_podminka_kolizi_netvori(self):
        a = self._neutralni(
            "V ochranném pásmu inženýrských sítí je výsadba omezena.")
        self.assertEqual(zkontroluj_kolize([a]), [])


class TestObecnySplitter(unittest.TestCase):
    def test_hdv_vzor_tri_podminky(self):
        podminky = vytahni_podminky(VZOR_HDV, zdroj_dokument="HDV 2022")
        self.assertEqual(len(podminky), 3)
        self.assertEqual(
            sorted(p.kapitola for p in podminky),
            ["1 Střechy s retenční vrstvou",
             "2 Vsakovací zařízení", "Preambule"],
        )
        self.assertTrue(all(p.zdroj_dokument == "HDV 2022" for p in podminky))
        self.assertTrue(any("vsakována" in p.text for p in podminky))
        self.assertTrue(any("nesmí být umístěno" in p.text for p in podminky))

    def test_manual_cislovana_veta_neni_nadpis(self):
        podminky = vytahni_podminky(VZOR_MANUAL, zdroj_dokument="Manuál")
        texty = [p.text for p in podminky]
        self.assertIn(
            "4.2 Koruna nesmí být založena pouze na jednoletých výhonech.",
            texty,
        )
        self.assertIn("Výsadbový materiál musí být zdravý.", texty)
        self.assertEqual(len(podminky), 2)
        self.assertFalse(any(p.kapitola.startswith("4.2") for p in podminky))

    def test_rozdel_na_kapitoly_obecne_bez_obsahu(self):
        self.assertEqual(rozdel_na_kapitoly_obecne("Jen text bez obsahu."), [])

    def test_cely_dokument_kdyz_neni_obsah_ani_nadpis(self):
        podminky = vytahni_podminky(
            "Stromy musí být vysazovány do prokořenitelného prostoru.",
            zdroj_dokument="Volný text",
        )
        self.assertEqual(len(podminky), 1)
        self.assertEqual(podminky[0].kapitola, "Celý dokument")


class TestViceZdroju(unittest.TestCase):
    def test_dedup_stejne_vety_ve_dvou_zdrojich(self):
        veta = "Stromy musí být vysazovány do prokořenitelného prostoru."
        podminky = vytahni_podminky_ze_zdroju([
            ("Zdroj A", veta),
            ("Zdroj B", veta + " Jiná věta musí být také splněna."),
        ])
        self.assertEqual(len(podminky), 2)
        self.assertEqual(podminky[0].zdroj_dokument, "Zdroj A")

    def test_prazdny_zdroj_se_preskoci(self):
        podminky = vytahni_podminky_ze_zdroju([
            ("Prázdný", ""),
            ("Plný", "Stromy musí být vysazovány do prokořenitelného prostoru."),
        ])
        self.assertEqual(len(podminky), 1)
        self.assertEqual(podminky[0].zdroj_dokument, "Plný")


class TestExtractPdf(unittest.TestCase):
    def test_litomerice_pdf_pres_pymupdf(self):
        cesta = (
            Path(__file__).resolve().parents[1] / "data" / "uploads"
            / "Revitalizace-Lodniho-namesti-Litomerice-Sury-2022.pdf"
        )
        if not cesta.exists():
            self.skipTest("testovací PDF není v repozitáři")
        text = extract_text(cesta)
        self.assertIn("Litoměřice", text)
        self.assertIn("\f", text)
        self.assertEqual(text.count("\f") + 1, 64)
        self.assertGreater(len(text), 10000)


class TestExportyObrazky(unittest.TestCase):
    def _projekt_pozadavek(self):
        projekt = Project(nazev="Test")
        pozadavek = Pozadavek(project_id=projekt.id, text="výsadba")
        podminky = vytahni_podminky(VZOROVY_STANDARD)
        top, _ = prirad_podminky(podminky, "Výsadba stromů", "")
        return projekt, pozadavek, top

    def test_docx_s_obrazky(self):
        obrazky = nacti_obrazky()
        self.assertEqual(len(obrazky), 4)
        projekt, pozadavek, top = self._projekt_pozadavek()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "test.docx"
            export_docx(
                projekt, pozadavek, podminky=top, kolize=[],
                target=target, celkem_podminek=5,
                obrazky=obrazky,
                pocty_zdroju=[("Městský standard (IPR 2022)", 5)],
            )
            from docx import Document

            doc = Document(str(target))
            self.assertEqual(len(doc.inline_shapes), 4)
            text = "\n".join(p.text for p in doc.paragraphs)
            self.assertIn("Obrázky", text)
            self.assertIn("CC BY", text)

    def test_pdf_fallback_s_obrazky(self):
        obrazky = nacti_obrazky()
        projekt, pozadavek, top = self._projekt_pozadavek()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "test.pdf"
            _export_pdf_fallback(
                projekt, pozadavek, top, [], 5, target,
                pocty_zdroju=[("Městský standard (IPR 2022)", 5)],
                obrazky=obrazky,
            )
            data = target.read_bytes()
            self.assertTrue(data.startswith(b"%PDF-1.4"))
            self.assertIn(b"DCTDecode", data)
            self.assertIn(b"/XObject", data)
            import pymupdf

            doc = pymupdf.open(str(target))
            self.assertGreaterEqual(doc.page_count, 5)
            obrazku_celkem = sum(
                len(stranka.get_images()) for stranka in doc
            )
            self.assertEqual(obrazku_celkem, 4)
            doc.close()


class TestHistorie(unittest.TestCase):
    def test_zapis_a_nacteni(self):
        with tempfile.TemporaryDirectory() as tmp:
            puvodni = storage.HISTORIE_FILE
            storage.HISTORIE_FILE = Path(tmp) / "historie.json"
            try:
                storage.pridej_do_historie({
                    "projekt": "Test", "pozadavek": "výsadba",
                    "datum": "2026-11-28T00:00:00+00:00",
                    "podminky": 3, "kolize": 1,
                })
                polozky = storage.nacti_historii()
                self.assertEqual(len(polozky), 1)
                self.assertEqual(polozky[0]["projekt"], "Test")
                self.assertEqual(polozky[0]["podminky"], 3)
            finally:
                storage.HISTORIE_FILE = puvodni


class TestSpojTexty(unittest.TestCase):
    def test_jeden_soubor(self):
        vysledek = spoj_texty([("a.txt", "text A")])
        self.assertEqual(vysledek, "===== a.txt =====\n\ntext A")

    def test_dva_soubory_maji_obe_hlavicky_a_oba_texty(self):
        vysledek = spoj_texty([("a.txt", "text A"), ("b.txt", "text B")])
        self.assertIn("===== a.txt =====", vysledek)
        self.assertIn("===== b.txt =====", vysledek)
        self.assertIn("text A", vysledek)
        self.assertIn("text B", vysledek)
        self.assertLess(vysledek.index("text A"), vysledek.index("text B"))

    def test_prazdny_text_ma_poznamku(self):
        vysledek = spoj_texty([("a.pdf", "")])
        self.assertIn("===== a.pdf =====", vysledek)
        self.assertIn("nepodařilo vytáhnout", vysledek)


class TestChybejiciDokumentace(unittest.TestCase):
    def test_seznam_ma_13_polozek(self):
        self.assertEqual(len(SEZNAM), 13)

    def test_pokryta_polozka_zalivka(self):
        text = ("Po výsadbě je nutná pravidelná zálivka, "
                "v prvním roce alespoň dvakrát týdně.")
        chybejici = najdi_chybejici(text, [])
        nazvy = [p.nazev for p in chybejici]
        self.assertNotIn("Zálivka / závlaha po výsadbě", nazvy)

    def test_chybejici_polozka_s_citaci(self):
        podminky = [
            TechnickaPodminka(
                text="Strom musí být po výsadbě kotven třemi kůly.",
                zdroj_dokument="Městský standard (IPR 2022)",
                kapitola="C.2 Kotvení stromů",
                zdroj_strana=12,
            ),
            TechnickaPodminka(
                text="Kotvení se odstraní po zakořenění stromu.",
                zdroj_dokument="Městský standard (IPR 2022)",
                kapitola="C.2 Kotvení stromů",
                zdroj_strana=13,
            ),
            TechnickaPodminka(
                text="Něco jiného musí být hotové včas.",
                zdroj_dokument="Městský standard (IPR 2022)",
                kapitola="A.1 Úvod",
                zdroj_strana=3,
            ),
        ]
        chybejici = najdi_chybejici("Projekt řeší výsadbu na náměstí.", podminky)
        kotveni = [p for p in chybejici if p.nazev == "Kotvení stromu"]
        self.assertEqual(len(kotveni), 1)
        self.assertEqual(kotveni[0].co_doplnit,
                         "Doplnit způsob a materiál kotvení.")
        self.assertEqual(len(kotveni[0].citace), 2)
        self.assertEqual(kotveni[0].citace[0].text,
                         "Strom musí být po výsadbě kotven třemi kůly.")
        self.assertEqual(kotveni[0].citace[0].dokument,
                         "Městský standard (IPR 2022)")
        self.assertEqual(kotveni[0].citace[0].kapitola, "C.2 Kotvení stromů")
        self.assertEqual(kotveni[0].citace[0].strana, 12)

    def test_chybejici_bez_citace_uvede_zdroj(self):
        chybejici = najdi_chybejici("Projekt řeší výsadbu na náměstí.", [])
        kotveni = [p for p in chybejici if p.nazev == "Kotvení stromu"]
        self.assertEqual(len(kotveni), 1)
        self.assertEqual(kotveni[0].citace, [])
        self.assertEqual(kotveni[0].zdroje, ["Městský standard (IPR 2022)"])

    def test_citace_radi_konkretnost_pred_poradim(self):
        # "uvažovat" (kmen "uvaz") je dřív ve zdrojích, ale věta
        # o kotvení (delší kmen "kotven") musí být citována první.
        podminky = [
            TechnickaPodminka(
                text="V případě konfliktu je nutné uvažovat o změně "
                     "umístění.",
                zdroj_dokument="Městský standard (IPR 2022)",
                kapitola="A.2 Limity",
                zdroj_strana=12,
            ),
            TechnickaPodminka(
                text="Strom musí být po výsadbě kotven třemi kůly.",
                zdroj_dokument="Městský standard (IPR 2022)",
                kapitola="C.2 Kotvení stromů",
                zdroj_strana=13,
            ),
        ]
        chybejici = najdi_chybejici("Projekt řeší výsadbu na náměstí.",
                                    podminky)
        kotveni = [p for p in chybejici if p.nazev == "Kotvení stromu"]
        self.assertEqual(len(kotveni[0].citace), 2)
        self.assertEqual(kotveni[0].citace[0].text,
                         "Strom musí být po výsadbě kotven třemi kůly.")

    def test_prazdny_text_chybi_vse(self):
        chybejici = najdi_chybejici("", [])
        self.assertEqual(len(chybejici), 13)
        self.assertEqual([p.nazev for p in chybejici],
                         [p["nazev"] for p in SEZNAM])

    def test_kmenova_tolerance_sklonovani(self):
        text = ("Do výsadbové jámy se dá substrát a strom se zajistí "
                "kotvením ze tří kůlů.")
        chybejici = najdi_chybejici(text, [])
        nazvy = [p.nazev for p in chybejici]
        self.assertNotIn("Substrát / zemina", nazvy)
        self.assertNotIn("Kotvení stromu", nazvy)


class TestUvod(unittest.TestCase):
    def test_uvod_litomerice(self):
        uvod = sestav_uvod(
            "Revitalizace-Lodniho-namesti-Litomerice-Sury-2022.pdf",
            "Výsadba stromů na Lodním náměstí v Litoměřicích",
            20, 4, 4, 0,
        )
        self.assertEqual(len(uvod), 3)
        self.assertIn("Revitalizace-Lodniho-namesti-Litomerice-Sury-2022.pdf", uvod[0])
        self.assertIn("Výsadba stromů na Lodním náměstí v Litoměřicích", uvod[0])
        self.assertEqual(
            uvod[1],
            "Obsahuje 20 technických podmínek ze 4 zdrojů, 4 kolize "
            "s jinými standardy a 0 chybějících náležitostí vstupní "
            "dokumentace.",
        )
        self.assertIn("nic není doplněno odhadem", uvod[2])

    def test_uvod_maly_text_deset_chybejicich(self):
        uvod = sestav_uvod("mzi-maly.txt", "Výsadba stromů na náměstí", 20, 4, 4, 10)
        self.assertIn("10 chybějících náležitostí", uvod[1])

    def test_uvod_mnozne_tvary(self):
        self.assertIn(
            "1 technickou podmínku z 1 zdroje, 1 kolizi s jinými "
            "standardy a 1 chybějící náležitost",
            sestav_uvod("P", "R", 1, 1, 1, 1)[1],
        )
        self.assertIn(
            "2 technické podmínky ze 2 zdrojů, 2 kolize s jinými "
            "standardy a 2 chybějící náležitosti",
            sestav_uvod("P", "R", 2, 2, 2, 2)[1],
        )
        self.assertIn(
            "5 technických podmínek ze 5 zdrojů, 5 kolizí s jinými "
            "standardy a 5 chybějících náležitostí",
            sestav_uvod("P", "R", 5, 5, 5, 5)[1],
        )
        self.assertIn(
            "0 technických podmínek ze 0 zdrojů, 0 kolizí s jinými "
            "standardy a 0 chybějících náležitostí",
            sestav_uvod("P", "R", 0, 0, 0, 0)[1],
        )

    def test_uvod_v_docx(self):
        projekt = Project(nazev="Test")
        pozadavek = Pozadavek(project_id=projekt.id, text="výsadba")
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "test.docx"
            export_docx(
                projekt, pozadavek, podminky=[], kolize=[],
                target=target, celkem_podminek=0,
                pocty_zdroju=[("Městský standard (IPR 2022)", 5)],
            )
            from docx import Document

            doc = Document(str(target))
            text = "\n".join(p.text for p in doc.paragraphs)
            self.assertIn("Úvod", text)
            self.assertIn("Tento přehled vznikl na základě projektu „Test“", text)
            self.assertLess(text.index("Úvod"), text.index("Shrnutí"))

    def test_uvod_v_pdf_radky(self):
        from src.services.export_pdf import _radky_obsahu

        projekt = Project(nazev="Test")
        pozadavek = Pozadavek(project_id=projekt.id, text="výsadba")
        radky = _radky_obsahu(projekt, pozadavek, [], [], 0)
        self.assertIn(("Uvod", True), radky)
        text = " ".join(t for t, _ in radky)
        self.assertIn("Tento prehled vznikl na zaklade projektu", text)
        self.assertLess(
            [t for t, _ in radky].index("Uvod"),
            [t for t, _ in radky].index("Shrnuti"),
        )


if __name__ == "__main__":
    unittest.main()
