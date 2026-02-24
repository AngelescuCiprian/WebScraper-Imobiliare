"""
Scraper multi-pagina pentru imobiliare.ro
==========================================
Instalare:
    pip install playwright
    playwright install chromium

Rulare:
    python scraper_imobiliare.py
"""

import re
import json
import time
from playwright.sync_api import sync_playwright

# ─── SETARI ────────────────────────────────────────────
ORAS   = "gaesti"   # orasul cautat
PAGINI = 3             # cate pagini sa parcurga (fiecare are ~20 anunturi)
# ───────────────────────────────────────────────────────


def extrage_anunturi(html: str) -> list:
    """Extrage anunturile dintr-un HTML de pagina."""
    pattern = re.compile(
        r'data-cy="listing-information-link".*?x-on:click\.prevent="[^"]*?JSON\.parse\(\'(.*?)\'\)',
        re.DOTALL
    )
    matches = pattern.findall(html)
    anunturi = []
    vazute = set()

    for raw in matches:
        try:
            decoded = raw.encode().decode("unicode_escape")
        except Exception:
            decoded = raw

        def get(key, tip="str"):
            if tip == "num":
                m = re.search(rf'"{key}"\s*:\s*(\d+)', decoded)
            else:
                m = re.search(rf'"{key}"\s*:\s*"([^"]*)"', decoded)
            return m.group(1) if m else "N/A"

        url_id = get("propertyUrlId")

        # Sarim peste duplicate
        if url_id in vazute or url_id == "N/A":
            continue
        vazute.add(url_id)

        pret      = get("price", "num")
        suprafata = get("propertySurface", "num")
        titlu     = get("item_name")
        zona      = get("propertyArea")
        oras      = get("propertyCity")

        try:
            pret_mp = int(int(pret) / int(suprafata))
        except Exception:
            pret_mp = "N/A"

        anunturi.append({
            "titlu":        titlu,
            "pret_eur":     pret,
            "suprafata_mp": suprafata,
            "pret_pe_mp":   pret_mp,
            "zona":         zona,
            "oras":         oras,
            "link":         f"https://www.imobiliare.ro/oferta/{url_id}",
        })

    return anunturi


def afiseaza_si_salveaza(anunturi: list):
    """Afiseaza rezultatele in consola si le salveaza in JSON."""
    print(f"\n{'='*55}")
    print(f"  TOTAL ANUNTURI COLECTATE: {len(anunturi)}")
    print(f"{'='*55}")

    for i, a in enumerate(anunturi, 1):
        pret = a["pret_eur"]
        print(f"\n  [{i}] {a['titlu']}")
        if pret != "N/A":
            print(f"       Pret:      {int(pret):>10,} EUR")
        print(f"       Suprafata: {a['suprafata_mp']} mp")
        print(f"       Pret/mp:   {a['pret_pe_mp']} EUR/mp")
        print(f"       Zona:      {a['zona']}, {a['oras']}")
        print(f"       Link:      {a['link']}")

    with open("anunturi.json", "w", encoding="utf-8") as f:
        json.dump(anunturi, f, ensure_ascii=False, indent=2)

    print(f"\n  Rezultate salvate in 'anunturi.json'\n")


def main():
    toate_anunturile = []

    with sync_playwright() as p:
        print("Deschid browser-ul...")
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
        )

        for nr_pagina in range(1, PAGINI + 1):
            url = f"https://www.imobiliare.ro/vanzare-apartamente/{ORAS}?pagina={nr_pagina}"
            print(f"\nPagina {nr_pagina}/{PAGINI}: {url}")

            page.goto(url, wait_until="networkidle", timeout=60000)
            html = page.content()

            anunturi_pagina = extrage_anunturi(html)
            toate_anunturile.extend(anunturi_pagina)
            print(f"  -> {len(anunturi_pagina)} anunturi gasite")

            # Pauza intre pagini ca sa nu suprasoliciti serverul
            if nr_pagina < PAGINI:
                time.sleep(2)

        browser.close()

    afiseaza_si_salveaza(toate_anunturile)


if __name__ == "__main__":
    main()