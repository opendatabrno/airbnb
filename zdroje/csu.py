"""Stáhne návštěvnost hromadných ubytovacích zařízení (HUZ: hotely, penziony, kempy…) z DataStat ČSÚ.

Sada CRU02KR – Návštěvnost HUZ v krajských městech:
  výběr CRU02KRT3 = roční řada od 2012, CRU02KRT1 = měsíční řada od 1/2025.
API: https://data.csu.gov.cz/api/dotaz/v1/ (bez klíče). Licence: otevřená data ČSÚ, s uvedením zdroje.

Ukládá do data/surova/csu/ jen řádky za Brno (kód obce 582786), s kódy i názvy.
"""
from __future__ import annotations

import csv
import io
import sys

from spolecne import SUROVA, stahni, zapis_csv, zapis_json

API = "https://data.csu.gov.cz/api/dotaz/v1/data/vybery/"
BRNO = "582786"

VYBERY = {
    "huz_brno_rocne": ("CRU02KRT3", "CasR"),
    "huz_brno_mesicne": ("CRU02KRT1", "CasM"),
}


def main() -> int:
    cil = SUROVA / "csu"
    meta = {}
    for nazev, (vyber, casdim) in VYBERY.items():
        url = f"{API}{vyber}?format=CSV&kodZvlast=true&rozsah=CELY_VYBER"
        text = stahni(url).decode("utf-8-sig")
        r = list(csv.DictReader(io.StringIO(text)))
        if not r or "UZ0KRAJME" not in r[0]:
            print(f"{vyber}: neočekávaná struktura: {text[:300]}", file=sys.stderr)
            return 1
        brno = [{
            "obdobi": x[casdim],
            "ukazatel_kod": x["IndicatorType"],
            "ukazatel": x["Ukazatel"].strip(),
            "rezidence_kod": x["UZEMIZ2REZ"],
            "rezidence": x["Rezidence"],
            "kategorie": x["Kategorie ubytovacího zařízení"],
            "hodnota": x["Hodnota"],
            "jednotka": x["MJ_TEXT"],
        } for x in r if x["UZ0KRAJME"] == BRNO]
        if not brno:
            print(f"{vyber}: chybí Brno", file=sys.stderr)
            return 1
        brno.sort(key=lambda x: (x["obdobi"], x["ukazatel_kod"], x["rezidence_kod"]))
        zapis_csv(cil / f"{nazev}.csv", brno, list(brno[0].keys()))
        obdobi = sorted({x["obdobi"] for x in brno})
        meta[nazev] = {"vyber": vyber, "url": url, "radku": len(brno), "od": obdobi[0], "do": obdobi[-1]}
        print(f"{vyber}: Brno {len(brno)} řádků, {obdobi[0]}–{obdobi[-1]}")
    zapis_json(cil / "metadata.json", meta)
    return 0


if __name__ == "__main__":
    sys.exit(main())
