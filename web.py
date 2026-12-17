"""Připraví data pro statický web ve web/ (GitHub Pages, vkládá se do data.brno.cz).

Web samotný (web/index.html, styl.css, app.js) je ručně psaný. Tento skript jen zapíše web/data/data.json
se všemi čísly pro grafy a dlaždice a zkopíruje tabulky z vystup/ do web/data/ ke stažení.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import shutil
import sys
from pathlib import Path

KOREN = Path(__file__).resolve().parent
VYSTUP = KOREN / "vystup"
WEB_DATA = KOREN / "web" / "data"
sys.path.insert(0, str(KOREN / "zdroje"))
from spolecne import zapis_json  # noqa: E402


def cti(nazev: str) -> list[dict]:
    with open(VYSTUP / nazev, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def n(x: str):
    if x in ("", None):
        return None
    f = float(x)
    return int(f) if f.is_integer() else round(f, 2)


def airdna() -> dict:
    ad = cti("airdna_brno_mesicne.csv")
    loz = cti("airdna_podle_loznic_mesicne.csv")
    st = cti("airdna_struktura.csv")
    posl = ad[-1]["mesic"]

    def ttm(rr: list[dict]) -> dict:
        f = lambda k: [float(x[k]) for x in rr]
        noci, cena = f("rezervovane_noci"), f("prumerna_cena_noc_kc")
        return {"trzby": round(sum(f("prumerne_trzby_nabidky_kc"))),
                "obsazenost": round(sum(f("obsazenost_pct")) / len(rr), 1),
                "cena": round(sum(a * b for a, b in zip(noci, cena)) / sum(noci)),
                "noci": round(sum(noci))}

    rok_zpet = next((r for r in ad if r["mesic"] == f"{int(posl[:4]) - 1}{posl[4:]}"), None)
    struktura: dict = {}
    for r in st:
        struktura.setdefault(r["clenen"], []).append([r["kategorie"], n(r["podil_pct"])])
    return {
        "mesice": [r["mesic"] for r in ad],
        "nabidky": [n(r["aktivni_nabidky"]) for r in ad],
        "obsazenost": [n(r["obsazenost_pct"]) for r in ad],
        "cena": [n(r["prumerna_cena_noc_kc"]) for r in ad],
        "trzby": [n(r["prumerne_trzby_nabidky_kc"]) for r in ad],
        "posledni_mesic": posl,
        "obdobi_od": ad[-12]["mesic"],
        "nabidky_rok_zpet": n(rok_zpet["aktivni_nabidky"]) if rok_zpet else None,
        "ttm": ttm(ad[-12:]),
        "ttm_lon": ttm(ad[-24:-12]) if len(ad) >= 24 else None,
        "loznice": [[r["loznice"], n(r["aktivni_nabidky"]) or 0] for r in loz if r["mesic"] == posl],
        "struktura": struktura,
        "struktura_stav": st[0]["stav_k"] if st else None,
    }


def otevrena() -> dict:
    plat = cti("platformy_brno_rocne.csv")
    huz = cti("huz_brno_rocne.csv")
    mesta = cti("platformy_mesta_rocne.csv")
    pop = cti("poplatek_z_pobytu.csv")
    pomer = cti("platformy_vs_huz_rocne.csv")
    m: dict = {}
    for r in mesta:
        if r["index_2019"]:
            m.setdefault(r["mesto"], []).append([int(r["rok"]), n(r["index_2019"])])
    rok_m = max(int(r["rok"]) for r in mesta)
    return {
        "platformy": [[int(r["rok"]), n(r["prenocovani"])] for r in plat],
        "platformy_zahranicni": [[int(r["rok"]), n(r["prenocovani_zahranicni"])] for r in plat],
        "huz": [[int(r["rok"]), n(r["prenocovani"])] for r in huz],
        "pomer": [[int(r["rok"]), n(r["platformy_na_100_huz"])] for r in pomer],
        "mesta": m,
        "mesta_rok": rok_m,
        "poplatek": [[int(r["rok"]), n(r["skutecnost_kc"]), r["uplny_rok"] == "ano", int(r["data_za_mesic"])]
                     for r in pop],
    }


def main() -> None:
    meta = json.loads((VYSTUP / "metadata.json").read_text(encoding="utf-8"))
    dnes = dt.date.today()
    data = {
        "aktualizace": f"{dnes.day}. {dnes.month}. {dnes.year}",
        "airdna": airdna(),
        **otevrena(),
        "soubory": [{"nazev": k, "popis": v["popis"], "zdroj": v["zdroj"], "licence": v["licence"]}
                    for k, v in sorted(meta.items())],
    }
    WEB_DATA.mkdir(parents=True, exist_ok=True)
    # beze změny dat se nemění ani datum, takže automatická aktualizace nic necommitne
    cesta = WEB_DATA / "data.json"
    if cesta.exists():
        stary = json.loads(cesta.read_text(encoding="utf-8"))
        if {**stary, "aktualizace": None} == {**data, "aktualizace": None}:
            data["aktualizace"] = stary["aktualizace"]
    zapis_json(cesta, data)
    for f in VYSTUP.iterdir():
        cil = WEB_DATA / f.name
        if not cil.exists() or cil.read_bytes() != f.read_bytes():
            shutil.copy2(f, cil)
    print(f"web/data/: data.json + {sum(1 for _ in VYSTUP.iterdir())} souborů")


if __name__ == "__main__":
    main()
