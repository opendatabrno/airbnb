"""Stáhne příjmy statutárního města Brna z místních poplatků z výkazu FIN 2-12 M (Monitor státní pokladny, MF).

Zdroj: https://monitor.statnipokladna.gov.cz/data/extrakty/csv/FinM/{rok}_{mesic}_Data_CSUIS_FINM.zip
Licence: otevřená data MF, s uvedením zdroje.

Ukládá do data/surova/mf/brno_{rok}.csv řádky Brna (IČO 44992785) s rozpočtovými položkami 13xx
(místní a správní poplatky): schválený rozpočet, rozpočet po změnách, skutečnost od počátku roku.
Za každý rok bere poslední zveřejněný měsíc (u uzavřených let prosinec).

Uzavřené roky se stahují jen jednou (archiv má ~20 MB); znovu se stahuje běžný a předchozí rok.
Volba --vse stáhne znovu všechno.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import sys
import tempfile
import urllib.error
import zipfile
from pathlib import Path

from spolecne import SUROVA, stahni, zapis_csv

URL = "https://monitor.statnipokladna.gov.cz/data/extrakty/csv/FinM/{rok}_{mesic:02d}_Data_CSUIS_FINM.zip"
ICO_BRNO = "44992785"
OD_ROKU = 2012


def stahni_rok(rok: int, mesice: range) -> tuple[int, bytes] | None:
    for m in mesice:
        try:
            return m, stahni(URL.format(rok=rok, mesic=m), pokusy=2, timeout=600)
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
    return None


def radky_brna(obsah: bytes, rok: int, mesic: int) -> list[dict]:
    with tempfile.TemporaryDirectory() as tmp:
        cesta = Path(tmp) / "f.zip"
        cesta.write_bytes(obsah)
        with zipfile.ZipFile(cesta) as z:
            jmeno = next(n for n in z.namelist() if Path(n).name.upper().startswith("FINM201"))
            with z.open(jmeno) as f:
                vystup = []
                for radek in io.TextIOWrapper(f, encoding="utf-8", errors="replace"):
                    if ICO_BRNO not in radek:
                        continue
                    p = [x.strip() for x in radek.split(";")]
                    # 0 výkaz, 1 tabulka, 2 období, 3 účetní jednotka, 4 IČO, 5 kraj, 6 NUTS,
                    # 7 typ položky, 8 paragraf, 9 položka, 10 schválený, 11 po změnách, 12 skutečnost
                    if len(p) < 13 or p[4].lstrip("0") != ICO_BRNO or not p[9].startswith("13"):
                        continue
                    vystup.append({"rok": rok, "mesic": mesic, "paragraf": p[8], "polozka": p[9],
                                   "schvaleny": p[10], "po_zmenach": p[11], "skutecnost": p[12]})
    vystup.sort(key=lambda r: (r["polozka"], r["paragraf"]))
    return vystup


def main() -> int:
    vse = "--vse" in sys.argv
    cil = SUROVA / "mf"
    dnes = dt.date.today()
    for rok in range(OD_ROKU, dnes.year + 1):
        soubor = cil / f"brno_{rok}.csv"
        if soubor.exists() and not vse and rok < dnes.year - 1:
            continue
        # běžný rok: zkus od posledního možného měsíce; data vycházejí se zpožděním ~2 měsíce
        mesice = range(12, 0, -1) if rok < dnes.year else range(dnes.month, 0, -1)
        nalez = stahni_rok(rok, mesice)
        if nalez is None:
            print(f"{rok}: žádný zveřejněný měsíc")
            continue
        mesic, obsah = nalez
        radky = radky_brna(obsah, rok, mesic)
        if not radky:
            print(f"{rok}: v archivu chybí Brno", file=sys.stderr)
            return 1
        zapis_csv(soubor, radky, list(radky[0].keys()))
        print(f"{rok}: měsíc {mesic}, {len(radky)} řádků")
    return 0


if __name__ == "__main__":
    sys.exit(main())
