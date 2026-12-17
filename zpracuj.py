"""Ze surových dat (data/surova/) sestaví publikované tabulky ve vystup/ a vystup/metadata.json."""
from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

KOREN = Path(__file__).resolve().parent
sys.path.insert(0, str(KOREN / "zdroje"))
from spolecne import SUROVA, zapis_csv, zapis_json  # noqa: E402
from airdna import airdna  # noqa: E402

VYSTUP = KOREN / "vystup"
BRNO_EU = "CZ002C"
# města pro srovnání (kódy Eurostat Urban Audit)
MESTA = ["CZ002C", "CZ001C", "CZ003C", "SK001C", "AT002C", "AT003C", "PL003C",
         "PL004C", "PL005C", "SI001C", "HU005C", "DE008C"]
NAZVY_MEST = {"CZ001C": "Praha", "CZ002C": "Brno", "CZ003C": "Ostrava", "SK001C": "Bratislava",
              "AT002C": "Graz", "AT003C": "Linz", "PL003C": "Krakov", "PL004C": "Vratislav",
              "PL005C": "Poznaň", "SI001C": "Lublaň", "HU005C": "Debrecín", "DE008C": "Lipsko"}

EUROSTAT = {"zdroj": "Eurostat", "licence": "CC BY 4.0, © Evropská unie",
            "poznamka": "Ubytování nabízené přes platformy Airbnb, Booking, Expedia a Tripadvisor "
                        "(data předávaná platformami Eurostatu)."}
CSU = {"zdroj": "ČSÚ, DataStat, sada CRU02KR", "licence": "otevřená data ČSÚ, uveďte zdroj",
       "poznamka": "Hromadná ubytovací zařízení (hotely, penziony, kempy, ubytovny…)."}
MF = {"zdroj": "MF ČR, Monitor státní pokladny, výkaz FIN 2-12 M", "licence": "otevřená data MF, uveďte zdroj"}


def cti(cesta: Path) -> list[dict]:
    with open(cesta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def cislo(x: str) -> float:
    return float(x.replace(",", ".")) if x not in ("", None) else float("nan")


def cele(x: float) -> int | str:
    return "" if x != x else int(round(x))


def platformy() -> tuple[dict, dict]:
    eu = SUROVA / "eurostat"
    r = cti(eu / "tour_ce_oarc.csv")
    h = defaultdict(dict)  # (mesto, rok) -> {indikator_rezidence: hodnota}
    for x in r:
        if x["cities"] in MESTA:
            h[(x["cities"], x["time"])][f'{x["indic_to"]}_{x["c_resid"]}'] = cislo(x["hodnota"])

    # Brno ročně
    brno = []
    for (m, rok), v in sorted(h.items()):
        if m != BRNO_EU:
            continue
        sty, ngt = v.get("STY_TOTAL", float("nan")), v.get("NGT_SP_TOTAL", float("nan"))
        brno.append({"rok": rok, "pobyty": cele(sty), "prenocovani": cele(ngt),
                     "prenocovani_domaci": cele(v.get("NGT_SP_DOM", float("nan"))),
                     "prenocovani_zahranicni": cele(v.get("NGT_SP_FOR", float("nan"))),
                     "pronajate_noci": cele(v.get("LSTY_TOTAL", float("nan"))),
                     "prumerna_delka_pobytu": round(ngt / sty, 2) if sty == sty and sty else ""})
    zapis_csv(VYSTUP / "platformy_brno_rocne.csv", brno, list(brno[0].keys()))

    # srovnání měst: přenocování a index 2019 = 100
    mesta = []
    for m in MESTA:
        zaklad = h.get((m, "2019"), {}).get("NGT_SP_TOTAL")
        for (mm, rok), v in sorted(h.items()):
            if mm != m or "NGT_SP_TOTAL" not in v:
                continue
            ngt = v["NGT_SP_TOTAL"]
            mesta.append({"mesto_kod": m, "mesto": NAZVY_MEST[m], "rok": rok, "prenocovani": cele(ngt),
                          "index_2019": round(100 * ngt / zaklad, 1) if zaklad else ""})
    zapis_csv(VYSTUP / "platformy_mesta_rocne.csv", mesta, list(mesta[0].keys()))

    # Jihovýchod měsíčně (Brno samo měsíčně Eurostat nevydává)
    r = cti(eu / "tour_ce_omn12.csv")
    mes = defaultdict(dict)
    for x in r:
        if x["geo"] == "CZ06" and x["indic_to"] == "NGT_SP" and x["month"] != "TOTAL":
            mes[(x["time"], x["month"][1:])][x["c_resid"]] = cislo(x["hodnota"])
    jv = [{"mesic": f"{rok}-{m}", "prenocovani": cele(v.get("TOTAL", float("nan"))),
           "prenocovani_domaci": cele(v.get("DOM", float("nan"))),
           "prenocovani_zahranicni": cele(v.get("FOR", float("nan")))}
          for (rok, m), v in sorted(mes.items())]
    zapis_csv(VYSTUP / "platformy_jihovychod_mesicne.csv", jv, list(jv[0].keys()))

    meta = json.loads((eu / "metadata.json").read_text(encoding="utf-8"))
    return ({r["rok"]: r for r in brno}, {
        "platformy_brno_rocne.csv": {**EUROSTAT, "popis": "Brno: pobyty, přenocování (domácí/zahraniční hosté) "
                                     "a pronajaté noci v ubytování přes online platformy, ročně.",
                                     "sada": "tour_ce_oarc", "aktualizace_zdroje": meta["tour_ce_oarc"]["aktualizace_zdroje"]},
        "platformy_mesta_rocne.csv": {**EUROSTAT, "popis": "Přenocování přes online platformy ve srovnatelných "
                                      "městech střední Evropy, index 2019 = 100.",
                                      "sada": "tour_ce_oarc", "aktualizace_zdroje": meta["tour_ce_oarc"]["aktualizace_zdroje"]},
        "platformy_jihovychod_mesicne.csv": {**EUROSTAT, "popis": "Přenocování přes online platformy v regionu "
                                             "soudržnosti Jihovýchod (JMK + Vysočina) po měsících; pro Brno samotné "
                                             "měsíční data nejsou.", "sada": "tour_ce_omn12",
                                             "aktualizace_zdroje": meta["tour_ce_omn12"]["aktualizace_zdroje"]},
    })


def huz() -> tuple[dict, dict]:
    vysledky = {}
    for nazev, sloupec in (("huz_brno_rocne", "rok"), ("huz_brno_mesicne", "mesic")):
        h = defaultdict(dict)
        for x in cti(SUROVA / "csu" / f"{nazev}.csv"):
            h[x["obdobi"]][f'{x["ukazatel_kod"]}_{x["rezidence_kod"]}'] = cislo(x["hodnota"])
        radky = [{sloupec: o, "hoste": cele(v.get("2654_0", float("nan"))),
                  "prenocovani": cele(v.get("2655_0", float("nan"))),
                  "prenocovani_rezidenti": cele(v.get("2655_203", float("nan"))),
                  "prenocovani_nerezidenti": cele(v.get("2655_17", float("nan"))),
                  "prumerny_pocet_prenocovani": round(v["5443_0"], 2) if "5443_0" in v else ""}
                 for o, v in sorted(h.items())]
        zapis_csv(VYSTUP / f"{nazev}.csv", radky, list(radky[0].keys()))
        vysledky[nazev] = radky
    meta = {
        "huz_brno_rocne.csv": {**CSU, "popis": "Brno: hosté a přenocování v hromadných ubytovacích zařízeních, ročně.",
                               "vyber": "CRU02KRT3"},
        "huz_brno_mesicne.csv": {**CSU, "popis": "Brno: hosté a přenocování v hromadných ubytovacích zařízeních, "
                                 "měsíčně (od 2025).", "vyber": "CRU02KRT1"},
    }
    return {r["rok"]: r for r in vysledky["huz_brno_rocne"]}, meta


def srovnani(plat: dict, huz_r: dict) -> dict:
    radky = []
    for rok in sorted(set(plat) & set(huz_r)):
        p, h = plat[rok]["prenocovani"], huz_r[rok]["prenocovani"]
        if p == "" or h == "":
            continue
        radky.append({"rok": rok, "prenocovani_platformy": p, "prenocovani_huz": h,
                      "platformy_na_100_huz": round(100 * p / h, 1)})
    zapis_csv(VYSTUP / "platformy_vs_huz_rocne.csv", radky, list(radky[0].keys()))
    return {"platformy_vs_huz_rocne.csv": {
        "zdroj": "Eurostat (tour_ce_oarc) a ČSÚ (CRU02KR)", "licence": "CC BY 4.0 / otevřená data ČSÚ",
        "popis": "Brno: přenocování přes online platformy vedle přenocování v hromadných ubytovacích zařízeních.",
        "poznamka": "Soubory se mohou částečně překrývat (penzion nabízený i přes Booking je v obou), "
                    "proto poměr, ne podíl na součtu."}}


def poplatek() -> dict:
    """Poplatek z pobytu: od 2020 položka 1342; do 2019 poplatek za lázeňský/rekreační pobyt (1342)
    + poplatek z ubytovací kapacity (1345). Pozor: od 2020 je 1345 poplatek za komunální odpad."""
    radky = []
    for soubor in sorted((SUROVA / "mf").glob("brno_*.csv")):
        r = cti(soubor)
        if not r:
            continue
        rok, mesic = int(r[0]["rok"]), int(r[0]["mesic"])
        polozky = ("1342",) if rok >= 2020 else ("1342", "1345")
        vyber = [x for x in r if x["polozka"] in polozky]
        sk = sum(cislo(x["skutecnost"]) for x in vyber)
        rozp = sum(cislo(x["po_zmenach"]) for x in vyber)
        radky.append({"rok": rok, "data_za_mesic": mesic, "uplny_rok": "ano" if mesic == 12 else "ne",
                      "skutecnost_kc": round(sk), "rozpocet_po_zmenach_kc": round(rozp),
                      "polozky": "+".join(polozky)})
    if not radky:
        return {}
    zapis_csv(VYSTUP / "poplatek_z_pobytu.csv", radky, list(radky[0].keys()))
    return {"poplatek_z_pobytu.csv": {**MF, "popis": "Příjem statutárního města Brna z poplatku z pobytu "
                                      "(do 2019 lázeňský/rekreační poplatek + poplatek z ubytovací kapacity), Kč.",
                                      "poznamka": "U neuzavřeného roku je skutečnost od počátku roku do uvedeného měsíce."}}


def main() -> int:
    VYSTUP.mkdir(exist_ok=True)
    plat, m1 = platformy()
    huz_r, m2 = huz()
    m3 = srovnani(plat, huz_r)
    m4 = poplatek()
    m5 = airdna(zapis_csv)
    meta = {**m1, **m2, **m3, **m4, **m5}
    zapis_json(VYSTUP / "metadata.json", meta)
    print("vystup/:", ", ".join(sorted(meta)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
