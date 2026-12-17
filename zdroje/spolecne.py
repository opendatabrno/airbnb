"""Společné funkce pro stahování zdrojů (jen standardní knihovna)."""
from __future__ import annotations

import csv
import io
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

KOREN = Path(__file__).resolve().parent.parent
SUROVA = KOREN / "data" / "surova"
UA = "opendatabrno-airbnb/1.0 (+https://github.com/opendatabrno/airbnb)"


def stahni(url: str, pokusy: int = 4, timeout: int = 180) -> bytes:
    """Stáhne URL, při chybě sítě nebo 5xx to zkusí znovu."""
    posledni: Exception | None = None
    for i in range(pokusy):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code < 500:
                raise
            posledni = e
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            posledni = e
        time.sleep(5 * (i + 1))
    raise RuntimeError(f"Stažení selhalo: {url}: {posledni}")


def jsonstat_na_radky(d: dict) -> list[dict]:
    """Převede JSON-stat 2.0 (Eurostat, ČSÚ) na seznam řádků {dimenze: kód, ..., 'hodnota': x}."""
    ids, size = d["id"], d["size"]
    kody = []
    for dim in ids:
        idx = d["dimension"][dim]["category"]["index"]
        if isinstance(idx, list):
            kody.append(idx)
        else:
            kody.append([k for k, _ in sorted(idx.items(), key=lambda kv: kv[1])])
    hodnoty = d["value"]
    polozky = hodnoty.items() if isinstance(hodnoty, dict) else enumerate(hodnoty)
    stridy = [1] * len(size)
    for i in range(len(size) - 2, -1, -1):
        stridy[i] = stridy[i + 1] * size[i + 1]
    radky = []
    for k, v in polozky:
        if v is None:
            continue
        k = int(k)
        r = {dim: kody[i][(k // stridy[i]) % size[i]] for i, dim in enumerate(ids)}
        r["hodnota"] = v
        radky.append(r)
    return radky


def zapis_csv(cesta: Path, radky: list[dict], sloupce: list[str]) -> None:
    cesta.parent.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=sloupce, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(radky)
    novy = buf.getvalue()
    if cesta.exists() and cesta.read_text(encoding="utf-8") == novy:
        return
    cesta.write_text(novy, encoding="utf-8")


def zapis_json(cesta: Path, obsah) -> None:
    cesta.parent.mkdir(parents=True, exist_ok=True)
    novy = json.dumps(obsah, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    if cesta.exists() and cesta.read_text(encoding="utf-8") == novy:
        return
    cesta.write_text(novy, encoding="utf-8")
