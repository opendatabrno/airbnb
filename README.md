# Krátkodobé ubytování v Brně

Otevřená data a web o krátkodobém ubytování přes online platformy (Airbnb, Booking, Expedia, Tripadvisor) v Brně:
kolik nabídek se pronajímá, jak jsou obsazené a za kolik, kolik nocí v nich hosté stráví ve srovnání s hotely
a kolik město vybere na poplatku z pobytu.

- **Web:** https://opendatabrno.github.io/airbnb/
- **Na data.brno.cz:** stránka [Krátkodobé ubytování v Brně](https://data.brno.cz/pages/airbnb~76f96b63c48543afae139a03cd134fea) web vkládá přes iframe (`?vlozeni=1`).

Otevřená data (Eurostat, ČSÚ, MF) se stahují automaticky jednou měsíčně a web se sám přestaví. Data AirDNA se doplňují ručně, postup je [níže](#měsíční-aktualizace-airdna-ručně).

## Web (`web/`)

Statická stránka bez knihoven a bez sestavování: `index.html`, `styl.css` a `app.js`, grafy kreslí `app.js` jako SVG.
Data čte z `web/data/data.json`, který spolu s tabulkami ke stažení připraví `web.py` z `vystup/`. Složka `web/data/` se necommituje,
GitHub Pages si ji vytvoří při nasazení.

Kapitoly: kolik nabídek se pronajímá, obsazenost a ceny, jaké nabídky to jsou, platformy a hotely, Brno a další města,
poplatek z pobytu a data ke stažení. Úvodní věty kapitol se počítají z dat, takže se při aktualizaci přepíšou samy.

- `?vlozeni=1` skryje hlavičku a metodiku (na data.brno.cz jsou v samostatných kartách). Stránka posílá rodičovskému oknu svou výšku (`postMessage`, typ `airbnb-brno-vyska`).
- Tmavý režim se řídí nastavením systému.
- Ke stažení jsou jen tabulky z `vystup/`. Surové exporty AirDNA ani jednotlivé nabídky na web nejdou.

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
| `airdna_brno_mesicne.csv` | Brno: aktivní nabídky, nabídky s rezervací, rezervované noci, obsazenost, průměrná cena za noc a průměrné měsíční tržby nabídky; od 12/2023 | AirDNA, ruční export |
| `airdna_podle_loznic_mesicne.csv` | totéž podle počtu ložnic (aktivní nabídky, cena za noc, tržby) | AirDNA, ruční export |
| `airdna_struktura.csv` | podíl nabídek podle kanálu, typu ubytování a počtu dní v roce, kdy jsou nabízené (jeden stav) | AirDNA, opsáno ze stránky |
| `metadata.json` | popis, zdroj, licence a datum aktualizace zdroje ke každému souboru | – |

Všechny soubory jsou CSV v UTF-8, oddělovač čárka, desetinná tečka.

### Na co dát pozor

- **Platformy a HUZ se mohou překrývat.** Penzion nabízený i přes Booking je v obou řadách, proto výstup uvádí poměr („přenocování přes platformy na 100 přenocování v HUZ“), ne podíl na součtu.
- **Eurostat** dostává data přímo od čtyř platforem (Airbnb, Booking, Expedia Group, Tripadvisor). Ubytování nabízené jinde (vlastní web, jiné portály) v řadě není.
- **Pronajaté noci** (`pronajate_noci`) počítají noci, kdy bylo ubytování obsazené. **Přenocování** (`prenocovani`) počítá osobonoci, takže dva hosté na jednu noc znamenají dvě přenocování.
- **Poplatek z pobytu** je od roku 2020 rozpočtová položka 1342. Do roku 2019 se sčítají položky 1342 (poplatek za lázeňský nebo rekreační pobyt) a 1345 (poplatek z ubytovací kapacity). Od roku 2020 je položka 1345 poplatek za komunální odpad, proto se nebere. U neuzavřeného roku je uvedena skutečnost od počátku roku (sloupec `data_za_mesic`).
- **AirDNA** jsou odhady komerční firmy z veřejně viditelných nabídek, ne oficiální statistika. V repu jsou jen souhrny za celý trh Brno. Jednotlivé nabídky ani jejich polohy sem nepatří (`.gitignore` blokuje `data/airdna/`). **Aktivní nabídka** je ta, která měla v daném měsíci aspoň jednu rezervaci. Částky jsou v Kč tak, jak je AirDNA exportuje. Dlaždice přímo v aplikaci AirDNA počítá z dolarů dnešním kurzem, takže meziroční změny ceny a tržeb se mohou o pár procent lišit od čísel na webu.

## Jak to funguje

```
zdroje/eurostat.py  ─┐
zdroje/csu.py       ─┼─► data/surova/ ─► zpracuj.py ─► vystup/ ─► kontrola.py ─► commit
zdroje/mf.py        ─┤
data/airdna/ (ručně)┘                                       └─► web.py ─► web/data/ (GitHub Pages: web/)
```

- `zdroje/*.py` – jen standardní knihovna Pythonu (3.12+), žádné závislosti. Eurostat a ČSÚ se stahují pokaždé celé znovu, aby se promítly zpětné revize. U MF (archiv ~20 MB na rok) se znovu stahuje jen běžný a předchozí rok, `python zdroje/mf.py --vse` stáhne všechny.
- `zpracuj.py` – sjednotí zdroje do tabulek ve `vystup/` a zapíše `metadata.json`. Soubory přepisuje, jen když se obsah změní.
- `kontrola.py` – návaznost řad, věrohodné rozsahy, stáří dat, metadata. Při chybě skončí s kódem 1.
- `zdroje/airdna.py` – načte ruční exporty z `data/airdna/RRRR-MM/`, připojí je k historii ve `vystup/` a ponechá jen souhrny za trh Brno.
- `web.py` – připraví data pro web (`web/data/`), viz [Web](#web-web).

### GitHub Actions

- **Aktualizace dat** (`.github/workflows/aktualizace.yml`) běží 12. den v měsíci a jde spustit i ručně. Stáhne zdroje, zpracuje je, zkontroluje, a pokud se data změnila, commitne je. Při chybě založí issue.
- **GitHub Pages** (`.github/workflows/pages.yml`) po úspěšné aktualizaci nebo změně ve `web/` přestaví web. V nastavení repa je potřeba zapnout Pages se zdrojem „GitHub Actions“.

### Místně

```
python zdroje/eurostat.py
python zdroje/csu.py
python zdroje/mf.py
python zpracuj.py
python kontrola.py
python web.py
python -m http.server 8000 --directory web   # pak http://localhost:8000
```

## Měsíční aktualizace AirDNA (ručně)

AirDNA nemá veřejné API, takže jednou měsíčně (po 10. dni, kdy AirDNA doplní předchozí měsíc) je potřeba:

1. Přihlásit se na [app.airdna.co](https://app.airdna.co/data/cz/34968/overview) (trh Brno) a vpravo nahoře mít měnu **CZK**.
2. Na kartách trhu stáhnout tlačítkem **Export** tyto grafy (období „Last 3 years“):
   - *Listings*: Supply Growth Over Time, Supply Growth by Bedroom Count
   - *Occupancy*: Occupancy Over Time, Booking Demand
   - *Revenue*: Listing Revenue by Month, Revenue by Bedroom Count
   - *Rates*: Average Daily Rate, Average Daily Rate by Bedroom
3. Uložit všech 8 CSV beze změny názvu do nové složky `data/airdna/RRRR-MM/` (např. `data/airdna/2027-01/`). Složka zůstává jen na disku.
4. Spustit `python zpracuj.py` a `python kontrola.py`, zkontrolovat web (`python web.py` a místní server, viz výše) a commitnout změny ve `vystup/` (případně `vstupy/`). Po pushnutí se web přestaví sám.

Exporty sahají jen 3 roky zpět. Nové měsíce se proto přidávají k historii, která už je ve `vystup/`, a novější export přepíše stejný měsíc. Rozložení podle kanálu, typu a dostupnosti grafy na kartě *Listings* exportovat neumějí. Občas stačí opsat procenta do `vstupy/airdna_struktura.json` a změnit `stav_k`.

Když data AirDNA nikdo 100 dní neobnoví, `kontrola.py` selže a automatická aktualizace založí issue s připomínkou.

## Zdroje a licence

| Zdroj | API | Licence |
|---|---|---|
| Eurostat – Short-stay accommodation offered via online platforms | `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{sada}` | CC BY 4.0, © Evropská unie |
| ČSÚ – DataStat | `https://data.csu.gov.cz/api/dotaz/v1/data/vybery/{vyber}?format=CSV` | otevřená data ČSÚ, uveďte zdroj |
| AirDNA – trh Brno (id 34968) | žádné, ruční export z app.airdna.co | © AirDNA, souhrnné údaje |
| MF ČR – Monitor státní pokladny | `https://monitor.statnipokladna.gov.cz/data/extrakty/csv/FinM/{rok}_{mesic}_Data_CSUIS_FINM.zip` | otevřená data MF, uveďte zdroj |

Kód je pod licencí MIT (`LICENSE`). Data ve `vystup/` přebírají licence svých zdrojů, při použití uveďte zdroj podle `metadata.json`.
