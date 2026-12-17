# Krátkodobé ubytování v Brně

Otevřená data a web o ubytování přes online platformy (Airbnb, Booking, Expedia, Tripadvisor) v Brně,
srovnané s hotely a dalšími hromadnými ubytovacími zařízeními a s poplatkem z pobytu.
Data se stahují automaticky jednou měsíčně (GitHub Actions) a web se sám přestaví.

Navazuje na stránku [Airbnb na data.brno.cz](https://data.brno.cz/pages/airbnb~76f96b63c48543afae139a03cd134fea).

## Výstupy (`vystup/`)

| Soubor | Obsah | Zdroj |
|---|---|---|
| `platformy_brno_rocne.csv` | Brno: pobyty, přenocování (domácí / zahraniční), pronajaté noci, průměrná délka pobytu; od 2018 | Eurostat `tour_ce_oarc` |
| `platformy_mesta_rocne.csv` | přenocování přes platformy ve 12 městech střední Evropy, index 2019 = 100 | Eurostat `tour_ce_oarc` |
| `platformy_jihovychod_mesicne.csv` | přenocování přes platformy v regionu Jihovýchod po měsících (Brno samo měsíčně není) | Eurostat `tour_ce_omn12` |
| `huz_brno_rocne.csv` | Brno: hosté a přenocování v hromadných ubytovacích zařízeních (HUZ), od 2012 | ČSÚ DataStat `CRU02KR` (výběr `CRU02KRT3`) |
| `huz_brno_mesicne.csv` | totéž měsíčně, od 1/2025 | ČSÚ DataStat `CRU02KR` (výběr `CRU02KRT1`) |
| `platformy_vs_huz_rocne.csv` | přenocování přes platformy vedle přenocování v HUZ a jejich poměr | Eurostat + ČSÚ |
| `poplatek_z_pobytu.csv` | příjem města z poplatku z pobytu v Kč, od 2012 | MF, výkaz FIN 2-12 M |
| `metadata.json` | popis, zdroj, licence a datum aktualizace zdroje ke každému souboru | – |

Všechny soubory jsou CSV v UTF-8, oddělovač čárka, desetinná tečka.

### Na co dát pozor

- **Platformy a HUZ se mohou překrývat.** Penzion nabízený i přes Booking je v obou řadách, proto výstup uvádí poměr („přenocování přes platformy na 100 přenocování v HUZ“), ne podíl na součtu.
- **Eurostat** dostává data přímo od čtyř platforem (Airbnb, Booking, Expedia Group, Tripadvisor). Ubytování nabízené jinde (vlastní web, jiné portály) v řadě není.
- **Pronajaté noci** (`pronajate_noci`) počítají noci, kdy bylo ubytování obsazené. **Přenocování** (`prenocovani`) počítá osobonoci, takže dva hosté na jednu noc znamenají dvě přenocování.
- **Poplatek z pobytu** je od roku 2020 rozpočtová položka 1342. Do roku 2019 se sčítají položky 1342 (poplatek za lázeňský nebo rekreační pobyt) a 1345 (poplatek z ubytovací kapacity). Od roku 2020 je položka 1345 poplatek za komunální odpad, proto se nebere. U neuzavřeného roku je uvedena skutečnost od počátku roku (sloupec `data_za_mesic`).
- **AirDNA** (odhady obsazenosti a tržeb jednotlivých inzerátů, dnešní zdroj Infogramu na data.brno.cz) zatím v repu není. Surová data AirDNA do veřejného repa nepatří (`.gitignore` blokuje `data/airdna/`), do `vystup/` půjdou jen agregace.

## Jak to funguje

```
zdroje/eurostat.py  ─┐
zdroje/csu.py       ─┼─► data/surova/ ─► zpracuj.py ─► vystup/ ─► kontrola.py ─► commit
zdroje/mf.py        ─┘                                       └─► web.py ─► _site/ (GitHub Pages)
```

- `zdroje/*.py` – jen standardní knihovna Pythonu (3.12+), žádné závislosti. Eurostat a ČSÚ se stahují pokaždé celé znovu, aby se promítly zpětné revize. U MF (archiv ~20 MB na rok) se znovu stahuje jen běžný a předchozí rok, `python zdroje/mf.py --vse` stáhne všechny.
- `zpracuj.py` – sjednotí zdroje do tabulek ve `vystup/` a zapíše `metadata.json`. Soubory přepisuje, jen když se obsah změní.
- `kontrola.py` – návaznost řad, věrohodné rozsahy, stáří dat, metadata. Při chybě skončí s kódem 1.
- `web.py` – statický web `_site/index.html` s grafy, tabulkami a daty ke stažení.

### GitHub Actions

- **Aktualizace dat** (`.github/workflows/aktualizace.yml`) běží 12. den v měsíci a jde spustit i ručně. Stáhne zdroje, zpracuje je, zkontroluje, a pokud se data změnila, commitne je. Při chybě založí issue.
- **GitHub Pages** (`.github/workflows/pages.yml`) po úspěšné aktualizaci nebo změně `web.py` přestaví web. V nastavení repa je potřeba zapnout Pages se zdrojem „GitHub Actions“.

### Místně

```
python zdroje/eurostat.py
python zdroje/csu.py
python zdroje/mf.py
python zpracuj.py
python kontrola.py
python web.py        # pak otevřít _site/index.html
```

## Zdroje a licence

| Zdroj | API | Licence |
|---|---|---|
| Eurostat – Short-stay accommodation offered via online platforms | `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{sada}` | CC BY 4.0, © Evropská unie |
| ČSÚ – DataStat | `https://data.csu.gov.cz/api/dotaz/v1/data/vybery/{vyber}?format=CSV` | otevřená data ČSÚ, uveďte zdroj |
| MF ČR – Monitor státní pokladny | `https://monitor.statnipokladna.gov.cz/data/extrakty/csv/FinM/{rok}_{mesic}_Data_CSUIS_FINM.zip` | otevřená data MF, uveďte zdroj |

Kód je pod licencí MIT (`LICENSE`). Data ve `vystup/` přebírají licence svých zdrojů, při použití uveďte zdroj podle `metadata.json`.
