"""AirDNA: z ručně stažených exportů (data/airdna/RRRR-MM/*.csv, mimo git) sestaví souhrnné tabulky ve vystup/.

AirDNA nemá veřejné API. Jednou měsíčně stáhne člověk s přístupem exporty grafů trhu Brno
(app.airdna.co, měna CZK, viz README) do nové složky data/airdna/RRRR-MM/ a spustí zpracuj.py.
Exporty sahají jen 3 roky zpět, proto se nové měsíce přidávají k historii, která už je ve vystup/
(novější export přepíše stejný měsíc). Bez složky data/airdna/ se tabulky jen přepíšou ze stávajících
hodnot, takže automatická aktualizace v GitHub Actions nic neztratí.

Do repa jdou jen souhrny za celý trh (průměry a počty), nikdy jednotlivé nabídky.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

KOREN = Path(__file__).resolve().parent.parent
EXPORTY = KOREN / "data" / "airdna"
VSTUPY = KOREN / "vstupy"
VYSTUP = KOREN / "vystup"

LOZNICE = {"1 bedroom": "1", "2 bedroom": "2", "3 bedroom": "3", "4 bedroom": "4",
           "5 bedroom": "5", "6+ bedroom": "6+"}
# předpona názvu exportu -> sloupce
BRNO = {
    "supply_growth_over_time": {"Active Listings": "aktivni_nabidky"},
    "occupancy": {"Occupancy": "obsazenost_pct"},
    "rateByDailyAverage": {"Daily Rate": "prumerna_cena_noc_kc"},
    "revenueAverage": {"Revenue": "prumerne_trzby_nabidky_kc"},
    "occupancyDemand": {"Listing Days Booked": "rezervovane_noci", "Booked Listings": "nabidky_s_rezervaci"},
}
PODLE_LOZNIC = {
    "occupancyBedrooms": "aktivni_nabidky",  # v AirDNA „Supply Growth by Bedroom Count“
    "rateByBedroom": "prumerna_cena_noc_kc",
    "revenueByBedroom": "prumerne_trzby_nabidky_kc",
}
SL_BRNO = ["mesic", "aktivni_nabidky", "nabidky_s_rezervaci", "rezervovane_noci", "obsazenost_pct",
           "prumerna_cena_noc_kc", "prumerne_trzby_nabidky_kc"]
SL_LOZ = ["mesic", "loznice", "aktivni_nabidky", "prumerna_cena_noc_kc", "prumerne_trzby_nabidky_kc"]
NEPENEZNI = {"aktivni_nabidky", "nabidky_s_rezervaci", "rezervovane_noci", "obsazenost_pct"}

ZDROJ = {"zdroj": "AirDNA (app.airdna.co), trh Brno",
         "licence": "© AirDNA, souhrnné údaje zveřejněné se svolením; pro další užití ověřte podmínky AirDNA",
         "poznamka": "Odhady AirDNA z veřejně viditelných nabídek Airbnb a Vrbo a dat Booking.com, ne oficiální "
                     "statistika. Aktivní nabídka = aspoň jedna rezervace v daném měsíci. Částky v Kč."}


def _predpona(soubor: Path) -> str:
    return soubor.stem.split("_last")[0]


def _cti(cesta: Path) -> list[dict]:
    with open(cesta, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _hodnota(x: str | None, sloupec: str) -> str:
    """Prázdno a u peněz i nula (= v kategorii nic není) jako prázdná hodnota."""
    if x in (None, ""):
        return ""
    f = float(x)
    if f == 0 and sloupec not in NEPENEZNI:
        return ""
    return str(int(f)) if f.is_integer() else str(round(f, 2))


def _sloz(stavajici: Path, klic) -> dict:
    return {klic(r): r for r in _cti(stavajici)} if stavajici.exists() else {}


def airdna(zapis_csv) -> dict:
    brno = _sloz(VYSTUP / "airdna_brno_mesicne.csv", lambda r: r["mesic"])
    loz = _sloz(VYSTUP / "airdna_podle_loznic_mesicne.csv", lambda r: (r["mesic"], r["loznice"]))

    slozky = sorted(p for p in EXPORTY.glob("*") if p.is_dir()) if EXPORTY.exists() else []
    for slozka in slozky:  # starší první, novější přepisují
        for soubor in slozka.glob("*.csv"):
            pred = _predpona(soubor)
            if pred in BRNO:
                for r in _cti(soubor):
                    mesic = r["Date"][:7]
                    radek = brno.setdefault(mesic, {"mesic": mesic})
                    for src, cil in BRNO[pred].items():
                        radek[cil] = _hodnota(r.get(src), cil)
            elif pred in PODLE_LOZNIC:
                cil = PODLE_LOZNIC[pred]
                for r in _cti(soubor):
                    mesic = r["Date"][:7]
                    for src, kod in LOZNICE.items():
                        radek = loz.setdefault((mesic, kod), {"mesic": mesic, "loznice": kod})
                        radek[cil] = _hodnota(r.get(src), cil)

    meta = {}
    if brno:
        zapis_csv(VYSTUP / "airdna_brno_mesicne.csv", [brno[k] for k in sorted(brno)], SL_BRNO)
        meta["airdna_brno_mesicne.csv"] = {
            **ZDROJ, "popis": "Brno: aktivní nabídky krátkodobého pronájmu, obsazenost, průměrná cena za noc "
                              "a průměrné měsíční tržby jedné nabídky, měsíčně."}
    if loz:
        poradi = list(LOZNICE.values())
        zapis_csv(VYSTUP / "airdna_podle_loznic_mesicne.csv",
                  [loz[k] for k in sorted(loz, key=lambda k: (k[0], poradi.index(k[1])))], SL_LOZ)
        meta["airdna_podle_loznic_mesicne.csv"] = {
            **ZDROJ, "popis": "Brno: aktivní nabídky, průměrná cena za noc a průměrné měsíční tržby podle počtu "
                              "ložnic (1 = včetně garsoniér), měsíčně."}

    struktura = VSTUPY / "airdna_struktura.json"
    if struktura.exists():
        s = json.loads(struktura.read_text(encoding="utf-8"))
        radky = [{"stav_k": s["stav_k"], "clenen": cl["nazev"], "kategorie": k, "podil_pct": v}
                 for cl in s["cleneni"] for k, v in cl["podily"].items()]
        zapis_csv(VYSTUP / "airdna_struktura.csv", radky, ["stav_k", "clenen", "kategorie", "podil_pct"])
        meta["airdna_struktura.csv"] = {
            **ZDROJ, "popis": "Brno: podíl nabídek podle kanálu, typu ubytování a počtu dní v roce, kdy jsou "
                              "nabízené. " + s["zaklad"]}
    return meta
