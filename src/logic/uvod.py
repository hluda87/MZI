"""Úvodní text výstupu – shrnutí požadavku. Jen z faktů (název projektu,
požadavek doslova, počty), nic se nevymýšlí. Stejná logika jako v PWA
(sestavUvod v pwa/index.html)."""


def _mnozne(pocet: int, jedna: str, dve_ctyri: str, pet_vic: str) -> str:
    """Tvar podle počtu: 1 / 2–4 / 0 a 5+."""
    if pocet == 1:
        return jedna
    if 2 <= pocet <= 4:
        return dve_ctyri
    return pet_vic


def sestav_uvod(
    nazev_projektu: str,
    pozadavek_text: str,
    pocet_podminek: int,
    pocet_zdroju: int,
    pocet_kolizi: int,
    pocet_chybejicich: int,
) -> list[str]:
    """Tři odstavce úvodu: projekt + požadavek, počty, věta o zdrojích."""
    predlozka = "z" if pocet_zdroju == 1 else "ze"
    return [
        f"Tento přehled vznikl na základě projektu „{nazev_projektu}“ "
        f"a požadavku „{pozadavek_text}“.",
        f"Obsahuje {pocet_podminek} "
        f"{_mnozne(pocet_podminek, 'technickou podmínku', 'technické podmínky', 'technických podmínek')} "
        f"{predlozka} {pocet_zdroju} "
        # Po předložce „ze" (genitiv) je i u 2–4 genitiv plurálu.
        f"{_mnozne(pocet_zdroju, 'zdroje', 'zdrojů', 'zdrojů')}, "
        f"{pocet_kolizi} "
        f"{_mnozne(pocet_kolizi, 'kolizi', 'kolize', 'kolizí')} "
        f"s jinými standardy a {pocet_chybejicich} "
        f"{_mnozne(pocet_chybejicich, 'chybějící náležitost', 'chybějící náležitosti', 'chybějících náležitostí')} "
        f"vstupní dokumentace.",
        "Každá podmínka je doslovná věta ze zdroje s uvedením dokumentu, "
        "kapitoly a strany; nic není doplněno odhadem.",
    ]
