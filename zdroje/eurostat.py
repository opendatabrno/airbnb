"""Stáhne statistiky Eurostatu o ubytování přes online platformy (Airbnb, Booking, Expedia, Tripadvisor).

Licence dat: CC BY 4.0, (c) Evropská unie, Eurostat.
API: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{sada}

Ukládá do data/surova/eurostat/{sada}.csv (dlouhý formát, kódy dimenzí) a číselníky.
Stahuje vždy celé řady znovu, takže se promítnou i zpětné revize.
"""
from __future__ import annotations

import json
import sys
from urllib.parse import urlencode

from spolecne import SUROVA, jsonstat_na_radky, stahni, zapis_csv, zapis_json

API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"

# sada -> filtr (seznam dvojic, kvůli opakovaným parametrům)
SADY = {
    # roční, podle měst (Brno = CZ002C); bereme všechna města kvůli srovnání
    "tour_ce_oarc": [],
    # měsíční, NUTS 2 (Jihovýchod = CZ06) a celá ČR
    "tour_ce_omn12": [("geo", "CZ"), ("geo", "CZ06")],
    # roční, NUTS 3 (Jihomoravský kraj = CZ064)
    "tour_ce_oan3": [("geo", "CZ"), ("geo", "CZ06"), ("geo", "CZ064")],
}


def main() -> int:
    cil = SUROVA / "eurostat"
    meta = {}
    for sada, filtr in SADY.items():
        url = API + sada + "?" + urlencode([("lang", "en"), *filtr])
        d = json.loads(stahni(url))
        if "error" in d:
            print(f"{sada}: chyba API {d['error']}", file=sys.stderr)
            return 1
        radky = jsonstat_na_radky(d)
        dims = [x for x in d["id"] if x != "freq"]
        radky.sort(key=lambda r: tuple(str(r[k]) for k in dims))
        zapis_csv(cil / f"{sada}.csv", radky, dims + ["hodnota"])
        # číselníky dimenzí (kromě času)
        for dim in dims:
            if dim == "time":
                continue
            lab = d["dimension"][dim]["category"].get("label", {})
            zapis_csv(cil / "ciselniky" / f"{sada}_{dim}.csv",
                      [{"kod": k, "nazev": v} for k, v in sorted(lab.items())], ["kod", "nazev"])
        meta[sada] = {"nazev": d.get("label"), "aktualizace_zdroje": d.get("updated"),
                      "url": url, "radku": len(radky)}
        print(f"{sada}: {len(radky)} hodnot, zdroj aktualizován {d.get('updated')}")
    zapis_json(cil / "metadata.json", meta)
    return 0


if __name__ == "__main__":
    sys.exit(main())
