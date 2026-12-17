"""Sestaví statický web _site/ z tabulek ve vystup/ (GitHub Pages, vkládá se do data.brno.cz)."""
from __future__ import annotations

import csv
import datetime as dt
import html
import json
import shutil
from pathlib import Path

KOREN = Path(__file__).resolve().parent
VYSTUP = KOREN / "vystup"
SITE = KOREN / "_site"


def cti(nazev: str) -> list[dict]:
    with open(VYSTUP / nazev, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def n(x: str):
    if x in ("", None):
        return None
    f = float(x)
    return int(f) if f.is_integer() else f


def fmt(x: float, des: int = 0) -> str:
    s = f"{x:,.{des}f}".replace(",", " ").replace(".", ",")
    return s.replace(" ", " ")


def main() -> None:
    plat = cti("platformy_brno_rocne.csv")
    huz = cti("huz_brno_rocne.csv")
    mesta = cti("platformy_mesta_rocne.csv")
    jv = cti("platformy_jihovychod_mesicne.csv")
    pop = cti("poplatek_z_pobytu.csv")
    meta = json.loads((VYSTUP / "metadata.json").read_text(encoding="utf-8"))

    data = {
        "plat": [[int(r["rok"]), n(r["prenocovani"])] for r in plat],
        "huz": [[int(r["rok"]), n(r["prenocovani"])] for r in huz],
        "mesta": {},
        "jv": [[r["mesic"], n(r["prenocovani"])] for r in jv if r["prenocovani"]],
        "pop": [[int(r["rok"]), n(r["skutecnost_kc"]), r["uplny_rok"] == "ano", int(r["data_za_mesic"])] for r in pop],
    }
    # AirDNA (souhrny za trh Brno)
    ad = cti("airdna_brno_mesicne.csv")
    loz = cti("airdna_podle_loznic_mesicne.csv")
    st = cti("airdna_struktura.csv")
    data["ad"] = [[r["mesic"], n(r["aktivni_nabidky"]), n(r["obsazenost_pct"]), n(r["prumerna_cena_noc_kc"])] for r in ad]
    posl_m = ad[-1]["mesic"]
    data["loz"] = [[r["loznice"], n(r["aktivni_nabidky"])] for r in loz if r["mesic"] == posl_m]
    data["st"] = {}
    for r in st:
        data["st"].setdefault(r["clenen"], []).append([r["kategorie"], n(r["podil_pct"])])

    def ttm(rr):
        f = lambda k: [float(x[k]) for x in rr]
        noci, cena = f("rezervovane_noci"), f("prumerna_cena_noc_kc")
        return {"trzby": sum(f("prumerne_trzby_nabidky_kc")), "obsaz": sum(f("obsazenost_pct")) / len(rr),
                "cena": sum(a * b for a, b in zip(noci, cena)) / sum(noci)}
    ted, lon = ttm(ad[-12:]), ttm(ad[-24:-12]) if len(ad) >= 24 else None
    rok_zpet = next((r for r in ad if r["mesic"] == f"{int(posl_m[:4]) - 1}{posl_m[4:]}"), None)
    MES_CS = ["leden", "únor", "březen", "duben", "květen", "červen", "červenec", "srpen", "září", "říjen",
              "listopad", "prosinec"]
    MES_2 = ["lednu", "únoru", "březnu", "dubnu", "květnu", "červnu", "červenci", "srpnu", "září", "říjnu",
             "listopadu", "prosinci"]
    od_m = ad[-12]["mesic"]

    def zmena(a, b, pb=False):
        if b is None:
            return ""
        d = a - b if pb else 100 * (a / b - 1)
        return ("+" if d >= 0 else "−") + fmt(abs(d), 1 if pb else 0) + (" p. b." if pb else " %") + " meziročně"

    for r in mesta:
        if r["index_2019"]:
            data["mesta"].setdefault(r["mesto"], []).append([int(r["rok"]), n(r["index_2019"])])

    # hlavní čísla
    p_last, p_prev = plat[-1], plat[-2]
    rok_p = p_last["rok"]
    rust = 100 * (int(p_last["prenocovani"]) / int(p_prev["prenocovani"]) - 1)
    h_by = {r["rok"]: r for r in huz}
    pomer = 100 * int(p_last["prenocovani"]) / int(h_by[rok_p]["prenocovani"]) if rok_p in h_by else None
    zahr = 100 * int(p_last["prenocovani_zahranicni"]) / int(p_last["prenocovani"])
    pop_full = [r for r in pop if r["uplny_rok"] == "ano"]
    pop_last = pop_full[-1]
    pop_2019 = next((r for r in pop if r["rok"] == "2019"), None)
    rok_m = max(r["rok"] for r in mesta)
    idx = sorted(((float(r["index_2019"]), r["mesto"]) for r in mesta if r["rok"] == rok_m and r["index_2019"]), reverse=True)
    poradi = 1 + [m for _, m in idx].index("Brno")
    brno_idx = next(v for v, m in idx if m == "Brno")

    soubory = "".join(
        f'<li><a href="data/{html.escape(k)}" download>{html.escape(k)}</a> – {html.escape(v["popis"])} '
        f'<span class="zdroj">Zdroj: {html.escape(v["zdroj"])}, licence {html.escape(v["licence"])}.</span></li>'
        for k, v in sorted(meta.items()))

    stranka = SABLONA
    nahrady = {
        "{{DATA}}": json.dumps(data, ensure_ascii=False, separators=(",", ":")),
        "{{ROK_P}}": rok_p,
        "{{PLAT_N}}": fmt(int(p_last["prenocovani"]) / 1000) + " tis.",
        "{{PLAT_RUST}}": ("+" if rust >= 0 else "−") + fmt(abs(rust)) + " %",
        "{{POMER}}": fmt(pomer) if pomer else "–",
        "{{ZAHR}}": fmt(zahr),
        "{{POP_ROK}}": pop_last["rok"],
        "{{POP_N}}": fmt(int(pop_last["skutecnost_kc"]) / 1e6, 1) + " mil. Kč",
        "{{POP_2019}}": fmt(int(pop_2019["skutecnost_kc"]) / 1e6, 1) if pop_2019 else "–",
        "{{SOUBORY}}": soubory,
        "{{ROK_M}}": rok_m,
        "{{BRNO_IDX}}": fmt(brno_idx),
        "{{PORADI}}": f"{poradi}. z {len(idx)}",
        "{{SROVNANI}}": ("rostlo pomaleji než většina srovnávaných měst" if poradi > (len(idx) + 1) / 2 else
                         "rostlo rychleji než většina srovnávaných měst" if poradi < (len(idx) + 1) / 2 else
                         "rostlo zhruba jako střed srovnávaných měst"),
        "{{AD_NAB}}": fmt(int(ad[-1]["aktivni_nabidky"])),
        "{{AD_NAB_Z}}": zmena(int(ad[-1]["aktivni_nabidky"]), int(rok_zpet["aktivni_nabidky"]) if rok_zpet else None),
        "{{AD_MES}}": f"{MES_2[int(posl_m[5:]) - 1]} {posl_m[:4]}",
        "{{AD_OBD}}": f"{MES_CS[int(od_m[5:]) - 1]} {od_m[:4]} – {MES_CS[int(posl_m[5:]) - 1]} {posl_m[:4]}",
        "{{AD_OBS}}": fmt(ted["obsaz"]) + " %",
        "{{AD_OBS_Z}}": zmena(ted["obsaz"], lon["obsaz"] if lon else None, pb=True),
        "{{AD_CENA}}": fmt(round(ted["cena"], -1)) + " Kč",
        "{{AD_CENA_Z}}": zmena(ted["cena"], lon["cena"] if lon else None),
        "{{AD_TRZBY}}": fmt(round(ted["trzby"], -3) / 1000) + " tis. Kč",
        "{{AD_TRZBY_Z}}": zmena(ted["trzby"], lon["trzby"] if lon else None),
        "{{AD_STAV}}": ".".join(str(int(x)) for x in reversed(st[0]["stav_k"].split("-"))) if st else "",
        "{{AKTUALIZACE}}": f"{dt.date.today().day}. {dt.date.today().month}. {dt.date.today().year}",
    }
    for k, v in nahrady.items():
        stranka = stranka.replace(k, str(v))

    if SITE.exists():
        shutil.rmtree(SITE)
    (SITE / "data").mkdir(parents=True)
    for f in VYSTUP.iterdir():
        shutil.copy2(f, SITE / "data" / f.name)
    (SITE / "index.html").write_text(stranka, encoding="utf-8")
    print(f"_site/index.html ({len(stranka) // 1024} kB)")


SABLONA = r"""<!DOCTYPE html>
<html lang="cs">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Krátkodobé ubytování v Brně – Airbnb a další platformy v datech</title>
<meta name="description" content="Kolik nocí hosté v Brně stráví v bytech z Airbnb, Bookingu a dalších platforem, jak to roste ve srovnání s hotely a jinými městy a kolik město vybere na poplatku z pobytu. Otevřená data, aktualizovaná automaticky.">
<style>
:root{color-scheme:light;--surface:#fff;--surface-2:#f6f6f6;--text:#191919;--text-2:#5c5c5c;--grid:#e6e6e6;--axis:#bdbdbd;
--s1:#257de0;--s2:#f47230;--ctx:#c9c9c9;--part:#9dc8f7}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])){color-scheme:dark;--surface:#191919;--surface-2:#222;--text:#efefef;--text-2:#a6a6a6;--grid:#2f2f2f;--axis:#555;--s1:#338ced;--s2:#e76624;--ctx:#4a4a4a;--part:#1757ac}}
:root[data-theme="dark"]{color-scheme:dark;--surface:#191919;--surface-2:#222;--text:#efefef;--text-2:#a6a6a6;--grid:#2f2f2f;--axis:#555;--s1:#338ced;--s2:#e76624;--ctx:#4a4a4a;--part:#1757ac}
*{box-sizing:border-box}
body{margin:0;background:var(--surface);color:var(--text);font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:960px;margin:0 auto;padding:24px 16px 48px}
h1{font-size:1.9rem;line-height:1.2;margin:0 0 8px}
h2{font-size:1.25rem;margin:40px 0 4px}
p.uvod{color:var(--text-2);margin:0 0 24px;max-width:70ch}
.dlazdice{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:8px 0 8px}
.dlazdice div{background:var(--surface-2);border-radius:10px;padding:14px 16px}
.dlazdice b{display:block;font-size:1.7rem;line-height:1.2;font-variant-numeric:tabular-nums}
.dlazdice span{color:var(--text-2);font-size:.9rem}
h3{font-size:1rem;margin:20px 0 4px}
h4{font-size:.95rem;margin:0 0 6px;font-weight:600}
.dva{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:8px 28px}
.struktura{gap:20px 28px;margin-top:4px}
.pruh{display:grid;grid-template-columns:minmax(110px,40%) 1fr;align-items:center;gap:8px;font-size:.9rem;margin:5px 0}
.pruh span:first-child{color:var(--text-2)}
.pruh .b{display:flex;align-items:center;gap:6px;white-space:nowrap;font-variant-numeric:tabular-nums}
.pruh .b i{display:block;height:12px;background:var(--s1);border-radius:0 4px 4px 0;min-width:2px}
.popis{color:var(--text-2);margin:0 0 8px;max-width:70ch}
.graf{position:relative;width:100%}
.graf svg{display:block;width:100%;height:auto;overflow:visible}
.graf text{fill:var(--text-2);font-size:12px;font-variant-numeric:tabular-nums}
.graf .lab{fill:var(--text);font-weight:600}
.legenda{display:flex;flex-wrap:wrap;gap:16px;font-size:.9rem;color:var(--text-2);margin:4px 0}
.legenda i{display:inline-block;width:14px;height:3px;border-radius:2px;vertical-align:middle;margin-right:6px}
.tip{position:absolute;pointer-events:none;background:var(--surface);color:var(--text);border:1px solid var(--axis);border-radius:8px;
padding:6px 10px;font-size:.85rem;box-shadow:0 2px 10px rgba(0,0,0,.15);max-width:280px;opacity:0;transition:opacity .1s}
.tip .ctx{display:block;margin-top:4px;line-height:1.35}
.tip b{font-variant-numeric:tabular-nums}
details{margin:6px 0 0;font-size:.9rem}
summary{cursor:pointer;color:var(--text-2)}
table{border-collapse:collapse;margin:8px 0;font-variant-numeric:tabular-nums}
th,td{padding:3px 10px;border-bottom:1px solid var(--grid);text-align:right}
th:first-child,td:first-child{text-align:left}
.zdroj{color:var(--text-2);font-size:.85rem}
.pozn{color:var(--text-2);font-size:.85rem;margin-top:4px}
ul.data li{margin:6px 0}
a{color:var(--s1)}
footer{margin-top:40px;color:var(--text-2);font-size:.85rem;border-top:1px solid var(--grid);padding-top:12px}
</style>
</head>
<body>
<main>
<h1>Krátkodobé ubytování v Brně</h1>
<p class="uvod">Kolik nocí stráví hosté v Brně v ubytování nabízeném přes Airbnb, Booking, Expedii a Tripadvisor,
jak rychle to roste ve srovnání s hotely a jinými městy a kolik město vybere na poplatku z pobytu.
Stránka stojí na otevřených datech Eurostatu, ČSÚ a Ministerstva financí, která se aktualizují automaticky,
a na měsíčních odhadech firmy AirDNA o nabídkách v Brně.</p>

<div class="dlazdice">
 <div><b>{{PLAT_N}}</b><span>přenocování přes platformy v roce {{ROK_P}}</span></div>
 <div><b>{{PLAT_RUST}}</b><span>meziročně ({{ROK_P}} proti předchozímu roku)</span></div>
 <div><b>{{POMER}}</b><span>přenocování přes platformy na 100 přenocování v hotelech a dalších hromadných zařízeních ({{ROK_P}})</span></div>
 <div><b>{{POP_N}}</b><span>vybral poplatek z pobytu v roce {{POP_ROK}} (2019: {{POP_2019}} mil. Kč)</span></div>
</div>

<h2>Platformy rostou rychleji než hotely</h2>
<p class="popis">Přenocování hostů v Brně za rok. Platformy (Eurostat) od roku 2018, hromadná ubytovací zařízení – hotely,
penziony, ubytovny a kempy (ČSÚ) – od roku 2012. Obě řady se mohou částečně překrývat: penzion nabízený i přes Booking je v obou.
Ze všech přenocování přes platformy v roce {{ROK_P}} připadlo na zahraniční hosty {{ZAHR}} %.</p>
<div class="legenda"><span><i style="background:var(--s1)"></i>Online platformy</span><span><i style="background:var(--s2)"></i>Hotely a další hromadná zařízení</span></div>
<div class="graf" id="g-srovnani"></div>
<details><summary>Tabulka</summary><div id="t-srovnani"></div></details>

<h2>Nabídky v Brně podle AirDNA</h2>
<p class="popis">Kolik bytů a domů se v Brně krátkodobě pronajímá, jak jsou obsazené a za kolik. Čísla jsou odhady
analytické firmy AirDNA z nabídek na Airbnb, Vrbo a Booking.com, ne oficiální statistika. Za aktivní nabídku se
počítá ta, která měla v daném měsíci aspoň jednu rezervaci. Průměry za posledních 12 měsíců ({{AD_OBD}}).</p>
<div class="dlazdice">
 <div><b>{{AD_NAB}}</b><span>aktivních nabídek v {{AD_MES}}<br>{{AD_NAB_Z}}</span></div>
 <div><b>{{AD_OBS}}</b><span>průměrná obsazenost nabízených nocí<br>{{AD_OBS_Z}}</span></div>
 <div><b>{{AD_CENA}}</b><span>průměrná cena za noc<br>{{AD_CENA_Z}}</span></div>
 <div><b>{{AD_TRZBY}}</b><span>tržby průměrné nabídky za rok<br>{{AD_TRZBY_Z}}</span></div>
</div>
<h3>Aktivní nabídky</h3>
<div class="graf" id="g-ad-nab"></div>
<div class="dva">
 <div><h3>Obsazenost</h3><div class="graf" id="g-ad-obs"></div></div>
 <div><h3>Průměrná cena za noc</h3><div class="graf" id="g-ad-cena"></div></div>
</div>
<details><summary>Tabulka</summary><div id="t-ad"></div></details>
<h3>Jaké nabídky to jsou</h3>
<div class="dva struktura">
 <div><h4>Počet ložnic <span class="zdroj">(aktivní nabídky v {{AD_MES}})</span></h4><div id="s-loz"></div></div>
 <div><h4>Typ ubytování</h4><div id="s-typ"></div></div>
 <div><h4>Kolik dní v roce je nabídka volná k rezervaci</h4><div id="s-dny"></div></div>
 <div><h4>Kde je nabídka inzerovaná</h4><div id="s-kanal"></div></div>
</div>
<p class="pozn">Typ, dostupnost a kanál: nabídky s aspoň jednou rezervací za posledních 12 měsíců, stav k {{AD_STAV}}.
Ložnice: 1 = včetně garsoniér. Zdroj: © AirDNA, zveřejněno se svolením.</p>

<h2>Brno ve srovnání s dalšími městy</h2>
<p class="popis">Přenocování přes online platformy, index 2019 = 100 (rok před covidem). Šedě Praha, Ostrava a další
města střední Evropy, najetím myši zjistíte které. V roce {{ROK_M}} mělo Brno index {{BRNO_IDX}}, tedy {{PORADI}}:
od roku 2019 {{SROVNANI}}.</p>
<div class="graf" id="g-mesta"></div>
<details><summary>Tabulka</summary><div id="t-mesta"></div></details>

<h2>Sezóna: měsíční přenocování v regionu</h2>
<p class="popis">Pro Brno samotné vydává Eurostat jen roční čísla. Měsíční průběh je za region soudržnosti Jihovýchod
(Jihomoravský kraj a Vysočina), ve kterém Brno tvoří velkou část.</p>
<div class="graf" id="g-jv"></div>
<details><summary>Tabulka</summary><div id="t-jv"></div></details>

<h2>Poplatek z pobytu</h2>
<p class="popis">Kolik statutární město Brno vybralo na poplatku z pobytu (do roku 2019 poplatek za lázeňský nebo rekreační
pobyt a poplatek z ubytovací kapacity). Poplatek platí hosté hotelů i bytů z platforem. Světlý sloupec je neuzavřený rok.</p>
<div class="graf" id="g-pop"></div>
<details><summary>Tabulka</summary><div id="t-pop"></div></details>

<h2>Data ke stažení</h2>
<ul class="data">{{SOUBORY}}</ul>
<p class="pozn">Popis sloupců a metodika: <a href="https://github.com/opendatabrno/airbnb">github.com/opendatabrno/airbnb</a>.</p>

<footer>Aktualizováno {{AKTUALIZACE}}. Data: Eurostat (CC BY 4.0), ČSÚ, MF ČR – Monitor státní pokladny, © AirDNA. Zpracování: data.Brno.</footer>
</main>
<div class="tip" id="tip"></div>
<script>
const D = {{DATA}};
const mesTipG = v => ['led','úno','bře','dub','kvě','čvn','čvc','srp','zář','říj','lis','pro'][+v.slice(5)-1]+' '+v.slice(0,4);
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const nf = new Intl.NumberFormat('cs-CZ');
const tip = document.getElementById('tip');
const MES = ['led','úno','bře','dub','kvě','čvn','čvc','srp','zář','říj','lis','pro'];

function kratce(v){ if(v>=1e6) return nf.format(+(v/1e6).toFixed(1))+' mil.'; if(v>=1e3) return nf.format(Math.round(v/1e3))+' tis.'; return nf.format(v); }
// osa: krok 1/2/2,5/5 × 10^n, 3–6 dílků
function osa(v){ const hrubý=v/4, p=Math.pow(10,Math.floor(Math.log10(hrubý))); let krok=p;
  for(const k of [1,2,2.5,5,10]) if(k*p>=hrubý){ krok=k*p; break; }
  const n=Math.ceil(v/krok); return {max:n*krok, kroky:n}; }
function ukazTip(html, x, y, el){ tip.innerHTML=html; tip.style.opacity=1; const r=el.getBoundingClientRect(); const tw=tip.offsetWidth;
  let left=r.left+window.scrollX+x+14; if(left+tw>window.scrollX+document.documentElement.clientWidth-8) left=r.left+window.scrollX+x-tw-14; left=Math.max(window.scrollX+8,left);
  tip.style.left=left+'px'; tip.style.top=(r.top+window.scrollY+y-10)+'px'; }
function skryjTip(){ tip.style.opacity=0; }
const S = (tag, a={}) => { const e=document.createElementNS('http://www.w3.org/2000/svg',tag); for(const k in a) e.setAttribute(k,a[k]); return e; };

// spojnicový graf; series: [{name,color,points:[[x,y]],width,label}]
function cary(el, series, {format=kratce, osaY=null, ref=null, xs=null, xLab=x=>x, tipX=x=>x, vyska=300, vsechnyX=false}={}){
  const W=el.clientWidth||700, H=vyska, m={l:52,r:W<500?72:96,t:12,b:28};
  const all=series.flatMap(s=>s.points); const X=xs||[...new Set(all.map(p=>p[0]))].sort((a,b)=>a-b);
  const O=osa(Math.max(...all.map(p=>p[1]))*1.02), ymax=O.max;
  const x=v=>m.l+(X.indexOf(v))*(W-m.l-m.r)/(X.length-1), y=v=>m.t+(H-m.t-m.b)*(1-v/ymax);
  const svg=S('svg',{viewBox:`0 0 ${W} ${H}`,role:'img'});
  for(let i=0;i<=O.kroky;i++){ const v=ymax*i/O.kroky; svg.append(S('line',{x1:m.l,x2:W-m.r,y1:y(v),y2:y(v),stroke:css(i?'--grid':'--axis')}));
    const t=S('text',{x:m.l-8,y:y(v)+4,'text-anchor':'end'}); t.textContent=(osaY||format)(v); svg.append(t); }
  if(ref!==null){ svg.append(S('line',{x1:m.l,x2:W-m.r,y1:y(ref),y2:y(ref),stroke:css('--axis'),'stroke-dasharray':'4 4'})); }
  const krok=vsechnyX?1:Math.ceil(X.length/(W<500?5:10));
  X.forEach((v,i)=>{ const posl=i===X.length-1; if(!posl && (i%krok || X.length-1-i<krok*.6)) return; if(!xLab(v)) return; const t=S('text',{x:x(v),y:H-8,'text-anchor':'middle'}); t.textContent=xLab(v); svg.append(t); });
  for(const s of series){ const d=s.points.map((p,i)=>(i?'L':'M')+x(p[0]).toFixed(1)+','+y(p[1]).toFixed(1)).join('');
    svg.append(S('path',{d,fill:'none',stroke:s.color,'stroke-width':s.width||2,'stroke-linejoin':'round','stroke-linecap':'round'}));
    if(s.label){ const p=s.points[s.points.length-1]; const t=S('text',{x:x(p[0])+8,y:y(p[1])+4,class:'lab'}); t.textContent=s.label; svg.append(t); } }
  const cross=S('line',{y1:m.t,y2:H-m.b,stroke:css('--axis'),opacity:0}); svg.append(cross);
  const body=series.filter(s=>!s.ctx).map(s=>{ const c=S('circle',{r:4.5,fill:s.color,stroke:css('--surface'),'stroke-width':2,opacity:0}); svg.append(c); return c; });
  const hit=S('rect',{x:m.l-10,y:0,width:W-m.l-m.r+20,height:H,fill:'transparent'}); svg.append(hit);
  hit.addEventListener('pointermove',e=>{ const r=svg.getBoundingClientRect(); const px=(e.clientX-r.left)*W/r.width;
    const i=Math.max(0,Math.min(X.length-1,Math.round((px-m.l)/((W-m.l-m.r)/(X.length-1))))); const xv=X[i];
    cross.setAttribute('x1',x(xv)); cross.setAttribute('x2',x(xv)); cross.setAttribute('opacity',1);
    let radky=[]; series.filter(s=>!s.ctx).forEach((s,k)=>{ const p=s.points.find(p=>p[0]===xv); const c=body[k];
      if(p){ c.setAttribute('cx',x(xv)); c.setAttribute('cy',y(p[1])); c.setAttribute('opacity',1); radky.push(`<span style="color:${s.color}">●</span> ${s.name}: <b>${format(p[1],true)}</b>`);} else c.setAttribute('opacity',0); });
    const ctx=series.filter(s=>s.ctx).map(s=>[s.name,(s.points.find(p=>p[0]===xv)||[])[1]]).filter(a=>a[1]!=null).sort((a,b)=>b[1]-a[1]);
    if(ctx.length) radky.push('<span class="ctx" style="color:'+css('--text-2')+'">'+ctx.map(a=>a[0]+'&nbsp;'+format(a[1],true)).join(' · ')+'</span>');
    ukazTip(`<div>${tipX(xv)}</div>`+radky.join('<br>'), x(xv)*r.width/W, y(Math.max(...series.filter(s=>!s.ctx).map(s=>(s.points.find(p=>p[0]===xv)||[0,0])[1])))*r.height/H, svg); });
  hit.addEventListener('pointerleave',()=>{ cross.setAttribute('opacity',0); body.forEach(c=>c.setAttribute('opacity',0)); skryjTip(); });
  el.replaceChildren(svg);
}

// sloupcový graf; data: [[x, y, plny]]
function sloupce(el, data, {format=kratce, tipX=x=>x, vyska=260}={}){
  const W=el.clientWidth||700, H=vyska, m={l:58,r:12,t:12,b:28};
  const O=osa(Math.max(...data.map(d=>d[1]))*1.02), ymax=O.max, n=data.length, slot=(W-m.l-m.r)/n, bw=Math.min(36,slot-2);
  const y=v=>m.t+(H-m.t-m.b)*(1-v/ymax);
  const svg=S('svg',{viewBox:`0 0 ${W} ${H}`,role:'img'});
  for(let i=0;i<=O.kroky;i++){ const v=ymax*i/O.kroky; svg.append(S('line',{x1:m.l,x2:W-m.r,y1:y(v),y2:y(v),stroke:css(i?'--grid':'--axis')}));
    const t=S('text',{x:m.l-8,y:y(v)+4,'text-anchor':'end'}); t.textContent=format(v); svg.append(t); }
  const krok=Math.ceil(n/(W<500?6:14));
  data.forEach((d,i)=>{ const cx=m.l+slot*(i+.5), top=y(d[1]), h=y(0)-top, r=Math.min(4,bw/2,h);
    const p=S('path',{d:`M${cx-bw/2},${y(0)}V${top+r}Q${cx-bw/2},${top} ${cx-bw/2+r},${top}H${cx+bw/2-r}Q${cx+bw/2},${top} ${cx+bw/2},${top+r}V${y(0)}Z`,fill:d[2]===false?css('--part'):css('--s1')});
    svg.append(p);
    if(i===n-1||(i%krok===0&&n-1-i>=krok*.6)){ const t=S('text',{x:cx,y:H-8,'text-anchor':'middle'}); t.textContent=d[0]; svg.append(t); }
    const hit=S('rect',{x:cx-slot/2,y:m.t,width:slot,height:H-m.t-m.b,fill:'transparent'}); svg.append(hit);
    hit.addEventListener('pointermove',()=>{ const r=svg.getBoundingClientRect(); ukazTip(`<div>${tipX(d)}</div><b>${format(d[1],true)}</b>`, cx*r.width/W, top*r.height/H, svg); });
    hit.addEventListener('pointerleave',skryjTip); });
  el.replaceChildren(svg);
}

function tabulka(id, hlavicka, radky){ const t=document.createElement('table');
  t.innerHTML='<tr>'+hlavicka.map(h=>`<th>${h}</th>`).join('')+'</tr>'+radky.map(r=>'<tr>'+r.map(c=>`<td>${c??'–'}</td>`).join('')+'</tr>').join('');
  document.getElementById(id).replaceChildren(t); }

const celaCisla=(v,tip)=>tip?nf.format(Math.round(v)):kratce(v);
function kresli(){
  cary(document.getElementById('g-srovnani'), [
    {name:'Online platformy',color:css('--s1'),points:D.plat,label:'Platformy'},
    {name:'Hotely a další',color:css('--s2'),points:D.huz,label:'Hotely aj.'}], {format:celaCisla});
  const mesta=Object.entries(D.mesta);
  cary(document.getElementById('g-mesta'), [
    ...mesta.filter(([k])=>k!=='Brno').map(([k,p])=>({name:k,color:css('--ctx'),points:p,width:1.5,ctx:true})),
    {name:'Brno',color:css('--s1'),points:D.mesta['Brno'],label:'Brno',width:2.5}],
    {format:(v,t)=>t?nf.format(v):nf.format(Math.round(v)), ref:100});
  const jvx=D.jv.map(p=>p[0]);
  cary(document.getElementById('g-jv'), [{name:'Přenocování',color:css('--s1'),points:D.jv}],
    {xs:jvx, vsechnyX:true, format:celaCisla, xLab:v=>v.slice(5)==='01'&&(innerWidth>=600||+v.slice(0,4)%2===0)?v.slice(0,4):'',
     tipX:v=>MES[+v.slice(5)-1]+' '+v.slice(0,4), vyska:260});
  const adx=D.ad.map(p=>p[0]), mesLab=v=>v.slice(5)==='01'?v.slice(0,4):'', mesTip=v=>MES[+v.slice(5)-1]+' '+v.slice(0,4);
  cary(document.getElementById('g-ad-nab'), [{name:'Aktivní nabídky',color:css('--s1'),points:D.ad.map(p=>[p[0],p[1]])}],
    {xs:adx, vsechnyX:true, format:(v)=>nf.format(Math.round(v)), xLab:mesLab, tipX:mesTip, vyska:240});
  cary(document.getElementById('g-ad-obs'), [{name:'Obsazenost',color:css('--s1'),points:D.ad.map(p=>[p[0],p[2]])}],
    {xs:adx, vsechnyX:true, format:(v,t)=>(t?nf.format(v):nf.format(Math.round(v)))+' %', xLab:mesLab, tipX:mesTip, vyska:220});
  cary(document.getElementById('g-ad-cena'), [{name:'Cena za noc',color:css('--s1'),points:D.ad.map(p=>[p[0],p[3]])}],
    {xs:adx, vsechnyX:true, format:(v,t)=>nf.format(Math.round(v))+(t?' Kč':''), xLab:mesLab, tipX:mesTip, vyska:220});
  sloupce(document.getElementById('g-pop'), D.pop.map(p=>[p[0],p[1],p[2],p[3]]),
    {format:(v,t)=>t?nf.format(Math.round(v))+' Kč':(v>=1e6?nf.format(+(v/1e6).toFixed(0))+' mil.':nf.format(v)),
     tipX:d=>d[0]+(d[2]?'':` (leden–${MES[d[3]-1]})`)});
}
kresli();
function pruhy(id, polozky, jednotka){ const max=Math.max(...polozky.map(p=>p[1]));
  document.getElementById(id).innerHTML=polozky.map(([k,v])=>`<div class="pruh"><span>${k}</span><span class="b"><i style="width:${(62*v/max).toFixed(1)}%"></i>${jednotka(v)}</span></div>`).join(''); }
const soucetLoz=D.loz.reduce((a,p)=>a+p[1],0);
pruhy('s-loz', D.loz.filter(p=>p[1]>0).map(p=>[p[0]==='6+'?'6 a více':p[0]==='1'?'1 (vč. garsoniér)':p[0], p[1]]), v=>nf.format(v)+' ('+nf.format(+(100*v/soucetLoz).toFixed(v/soucetLoz<.01?1:0))+' %)');
const pct=v=>nf.format(v)+' %';
pruhy('s-typ', D.st.typ||[], pct); pruhy('s-dny', D.st.dny_nabizeni||[], pct); pruhy('s-kanal', D.st.kanal||[], pct);
tabulka('t-ad',['Měsíc','Aktivní nabídky','Obsazenost','Cena za noc'],D.ad.map(p=>[mesTipG(p[0]),nf.format(p[1]),nf.format(p[2])+' %',nf.format(Math.round(p[3]))+' Kč']));
const roky=[...new Set([...D.huz.map(p=>p[0]),...D.plat.map(p=>p[0])])].sort();
tabulka('t-srovnani',['Rok','Platformy','Hotely a další'],roky.map(r=>[r,...[D.plat,D.huz].map(s=>{const p=s.find(p=>p[0]===r);return p?nf.format(p[1]):null;})]));
const mr=[...new Set(Object.values(D.mesta).flat().map(p=>p[0]))].sort();
tabulka('t-mesta',['Město',...mr],Object.entries(D.mesta).map(([k,p])=>[k,...mr.map(r=>{const q=p.find(q=>q[0]===r);return q?nf.format(q[1]):null;})]));
tabulka('t-jv',['Měsíc','Přenocování'],D.jv.map(p=>[MES[+p[0].slice(5)-1]+' '+p[0].slice(0,4),nf.format(p[1])]));
tabulka('t-pop',['Rok','Kč','Poznámka'],D.pop.map(p=>[p[0],nf.format(p[1]),p[2]?'':'leden–'+MES[p[3]-1]]));
let sirka=innerWidth; addEventListener('resize',()=>{ if(innerWidth!==sirka){ sirka=innerWidth; kresli(); } });
matchMedia('(prefers-color-scheme: dark)').addEventListener('change',kresli);
// automatická výška při vložení iframem (stejný protokol jako atlas obcí)
function vyska(){ if(parent!==window) parent.postMessage({typ:'ods-atlas',vyska:document.documentElement.scrollHeight,adresa:location.pathname},'*'); }
addEventListener('load',vyska); new ResizeObserver(vyska).observe(document.body);
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
