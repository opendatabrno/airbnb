"""Kontrola publikovaných tabulek ve vystup/. Selže (exit 1), když něco nesedí – workflow pak založí issue."""
from __future__ import annotations

import csv
import datetime as dt
import json
import sys
from pathlib import Path

VYSTUP = Path(__file__).resolve().parent / "vystup"
chyby: list[str] = []


def cti(nazev: str) -> list[dict]:
    cesta = VYSTUP / nazev
    if not cesta.exists():
        chyby.append(f"chybí {nazev}")
        return []
    with open(cesta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def over(podminka: bool, zprava: str) -> None:
    if not podminka:
        chyby.append(zprava)


def rada_bez_der(roky: list[int], nazev: str) -> None:
    if roky:
        over(roky == list(range(roky[0], roky[-1] + 1)), f"{nazev}: díra v řadě let {roky}")


def main() -> int:
    rok_ted = dt.date.today().year

    p = cti("platformy_brno_rocne.csv")
    roky = [int(x["rok"]) for x in p]
    rada_bez_der(roky, "platformy_brno_rocne")
    over(bool(roky) and roky[0] <= 2018, "platformy: řada má začínat nejpozději 2018")
    over(bool(roky) and roky[-1] >= rok_ted - 2, f"platformy: poslední rok {roky[-1] if roky else '-'} je starý")
    for x in p:
        n = int(x["prenocovani"])
        over(50_000 < n < 5_000_000, f"platformy {x['rok']}: nepravděpodobný počet přenocování {n}")
        if x["prenocovani_domaci"] and x["prenocovani_zahranicni"]:
            soucet = int(x["prenocovani_domaci"]) + int(x["prenocovani_zahranicni"])
            over(abs(soucet - n) <= 0.02 * n, f"platformy {x['rok']}: domácí + zahraniční ≠ celkem")

    h = cti("huz_brno_rocne.csv")
    roky = [int(x["rok"]) for x in h]
    rada_bez_der(roky, "huz_brno_rocne")
    over(bool(roky) and roky[0] <= 2012, "HUZ: řada má začínat 2012")
    for x in h:
        n = int(x["prenocovani"])
        over(300_000 < n < 10_000_000, f"HUZ {x['rok']}: nepravděpodobný počet přenocování {n}")

    m = cti("huz_brno_mesicne.csv")
    mes = [x["mesic"] for x in m]
    over(mes == sorted(mes) and len(mes) == len(set(mes)), "HUZ měsíčně: duplicitní nebo neseřazené měsíce")
    if mes:
        posl = dt.date.fromisoformat(mes[-1] + "-01")
        over((dt.date.today() - posl).days < 150, f"HUZ měsíčně: poslední měsíc {mes[-1]} je starý")

    pop = cti("poplatek_z_pobytu.csv")
    roky = [int(x["rok"]) for x in pop]
    rada_bez_der(roky, "poplatek_z_pobytu")
    over(bool(roky) and roky[-1] >= rok_ted - 2, f"poplatek: poslední rok {roky[-1] if roky else '-'} je starý")
    for x in pop:
        kc = int(x["skutecnost_kc"])
        over(0 < kc < 1_000_000_000, f"poplatek {x['rok']}: nepravděpodobná částka {kc}")

    ad = cti("airdna_brno_mesicne.csv")
    mes = [x["mesic"] for x in ad]
    over(mes == sorted(mes) and len(mes) == len(set(mes)), "AirDNA: duplicitní nebo neseřazené měsíce")
    if mes:
        posl = dt.date.fromisoformat(mes[-1] + "-01")
        over((dt.date.today() - posl).days < 100,
             f"AirDNA: poslední měsíc {mes[-1]} je starý – stáhněte nové exporty (README, AirDNA)")
        prvni = dt.date.fromisoformat(mes[0] + "-01")
        ocek = (posl.year - prvni.year) * 12 + posl.month - prvni.month + 1
        over(len(mes) == ocek, "AirDNA: díra v řadě měsíců")
    for x in ad:
        if x["prumerna_cena_noc_kc"]:
            c = float(x["prumerna_cena_noc_kc"])
            over(500 < c < 10_000, f"AirDNA {x['mesic']}: cena za noc {c} – export není v Kč?")
        if x["obsazenost_pct"]:
            over(0 < float(x["obsazenost_pct"]) <= 100, f"AirDNA {x['mesic']}: obsazenost mimo 0–100 %")
        if x["aktivni_nabidky"]:
            over(100 < int(x["aktivni_nabidky"]) < 10_000, f"AirDNA {x['mesic']}: nepravděpodobný počet nabídek")

    meta = json.loads((VYSTUP / "metadata.json").read_text(encoding="utf-8")) if (VYSTUP / "metadata.json").exists() else {}
    for soubor in VYSTUP.glob("*.csv"):
        over(soubor.name in meta, f"{soubor.name}: chybí v metadata.json")

    if chyby:
        print("KONTROLA SELHALA:")
        for c in chyby:
            print(" -", c)
        return 1
    print("Kontrola v pořádku.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
