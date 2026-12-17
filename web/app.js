/* Krátkodobé ubytování v Brně – grafy bez knihoven (SVG), data z data/data.json (vytváří web.py). */
"use strict";
const nf = new Intl.NumberFormat("cs-CZ");
const MES = ["leden", "únor", "březen", "duben", "květen", "červen", "červenec", "srpen", "září", "říjen", "listopad", "prosinec"];
const MES_V = ["lednu", "únoru", "březnu", "dubnu", "květnu", "červnu", "červenci", "srpnu", "září", "říjnu", "listopadu", "prosinci"];
const MES_K = ["led", "úno", "bře", "dub", "kvě", "čvn", "čvc", "srp", "zář", "říj", "lis", "pro"];
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const S = (tag, a = {}) => { const e = document.createElementNS("http://www.w3.org/2000/svg", tag); for (const k in a) e.setAttribute(k, a[k]); return e; };
const $ = id => document.getElementById(id);
let D;

const mesic = m => MES[+m.slice(5) - 1] + " " + m.slice(0, 4);
const mesicV = m => MES_V[+m.slice(5) - 1] + " " + m.slice(0, 4);
const mesicK = m => MES_K[+m.slice(5) - 1] + " " + m.slice(0, 4);
const des = (v, d = 1) => nf.format(+v.toFixed(d));
const tis = v => v >= 1e6 ? des(v / 1e6) + " mil." : v >= 1e4 ? nf.format(Math.round(v / 1e3)) + " tis." : nf.format(Math.round(v));
const zmena = (a, b) => { const d = 100 * (a / b - 1); return (d >= 0 ? "+" : "−") + nf.format(Math.abs(Math.round(d))) + " %"; };
const zmenaPb = (a, b) => { const d = a - b; return (d >= 0 ? "+" : "−") + des(Math.abs(d)) + " p. b."; };

/* ---------- tooltip ---------- */
const tip = () => $("tooltip");
function ukaz(html, x, y) {
  const t = tip(); t.innerHTML = html; t.hidden = false;
  const w = t.offsetWidth, h = t.offsetHeight, W = document.documentElement.clientWidth;
  let left = x + 16; if (left + w > W - 8) left = x - w - 16; left = Math.max(8, left);
  let top = y - h - 12; if (top < 8) top = y + 18;
  t.style.left = left + "px"; t.style.top = top + "px";
}
const skryj = () => { tip().hidden = true; };

/* ---------- osa: krok 1/2/2,5/5 × 10^n ---------- */
function osa(min, max, dilku = 4) {
  const hruby = (max - min) / dilku, p = Math.pow(10, Math.floor(Math.log10(hruby)));
  let krok = p; for (const k of [1, 2, 2.5, 5, 10]) if (k * p >= hruby) { krok = k * p; break; }
  const od = Math.floor(min / krok) * krok, po = Math.ceil(max / krok) * krok;
  return { od, po, krok };
}

/* ---------- spojnicový graf ----------
   series: [{name, color, points:[[x,y]], width, label, ctx}]; X je pořadová osa (roky nebo měsíce) */
function cary(el, series, o = {}) {
  const W = el.clientWidth || 640, uzky = W < 480, H = Math.round((o.vyska || 280) * (uzky ? .8 : 1));
  const m = { l: o.ml || 48, r: o.mr ? (uzky ? o.mr[0] : o.mr[1]) : series.some(s => s.label) ? (uzky ? 70 : 88) : 14, t: 14, b: 28 };
  const all = series.flatMap(s => s.points.filter(p => p[1] != null));
  const X = o.xs || [...new Set(all.map(p => p[0]))].sort((a, b) => a > b ? 1 : -1);
  const ys = all.map(p => p[1]);
  const A = osa(o.yMin ?? 0, Math.max(...ys) * 1.03, o.dilku || 4);
  const x = v => m.l + X.indexOf(v) * (W - m.l - m.r) / (X.length - 1);
  const y = v => m.t + (H - m.t - m.b) * (1 - (v - A.od) / (A.po - A.od));
  const fmtOsa = o.osa || tis, fmtTip = o.tip || (v => nf.format(Math.round(v)));
  const svg = S("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": o.popis || "" });
  for (let v = A.od; v <= A.po + 1e-9; v += A.krok) {
    svg.append(S("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), stroke: css(v === A.od ? "--osa" : "--grid") }));
    const t = S("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end" }); t.textContent = fmtOsa(v); svg.append(t);
  }
  if (o.ref != null) svg.append(S("line", { x1: m.l, x2: W - m.r, y1: y(o.ref), y2: y(o.ref), stroke: css("--osa"), "stroke-dasharray": "4 4" }));
  const xl = o.xLab || (v => v), krok = o.xKazdy ? 1 : Math.ceil(X.length / (uzky ? 5 : 10));
  X.forEach((v, i) => {
    const posl = i === X.length - 1;
    if (!o.xKazdy && !posl && (i % krok || X.length - 1 - i < krok * .6)) return;
    const s = xl(v, uzky); if (!s) return;
    const t = S("text", { x: x(v), y: H - 8, "text-anchor": "middle" }); t.textContent = s; svg.append(t);
  });
  for (const s of series) {
    const pts = s.points.filter(p => p[1] != null);
    const d = pts.map((p, i) => (i ? "L" : "M") + x(p[0]).toFixed(1) + "," + y(p[1]).toFixed(1)).join("");
    svg.append(S("path", { d, fill: "none", stroke: s.color, "stroke-width": s.width || 2, "stroke-linejoin": "round", "stroke-linecap": "round" }));
  }
  // popisky na konci čar, rozestrčené, aby se nepřekrývaly
  const labs = series.filter(s => s.label).map(s => { const pts = s.points.filter(p => p[1] != null), p = pts[pts.length - 1]; return { s, x: x(p[0]), y0: y(p[1]), y: y(p[1]) }; })
    .sort((a, b) => a.y0 - b.y0);
  const mezera = uzky ? 11 : 12.5;
  for (let i = 1; i < labs.length; i++) labs[i].y = Math.max(labs[i].y, labs[i - 1].y + mezera);
  const dole = H - m.b, pres = labs.length ? labs[labs.length - 1].y - dole : 0;
  if (pres > 0) { labs[labs.length - 1].y -= pres; for (let i = labs.length - 2; i >= 0; i--) labs[i].y = Math.min(labs[i].y, labs[i + 1].y - mezera); }
  for (const l of labs) {
    if (Math.abs(l.y - l.y0) > 3) svg.append(S("path", { d: `M${l.x + 2},${l.y0}L${l.x + 6},${l.y}`, stroke: css("--ctx"), fill: "none" }));
    const t = S("text", { x: l.x + 8, y: l.y + 4, class: l.s.ctx ? "lab-ctx" : "lab" }); t.textContent = l.s.label; svg.append(t);
  }
  const hlavni = series.filter(s => !s.ctx);
  const cross = S("line", { y1: m.t, y2: H - m.b, stroke: css("--osa"), opacity: 0 }); svg.append(cross);
  const body = hlavni.map(s => { const c = S("circle", { r: 4.5, fill: s.color, stroke: css("--bg"), "stroke-width": 2, opacity: 0 }); svg.append(c); return c; });
  const hit = S("rect", { x: m.l - 12, y: 0, width: W - m.l - m.r + 24, height: H, fill: "transparent" }); svg.append(hit);
  const pohyb = e => {
    const r = svg.getBoundingClientRect(), px = (e.clientX - r.left) * W / r.width;
    const i = Math.max(0, Math.min(X.length - 1, Math.round((px - m.l) / ((W - m.l - m.r) / (X.length - 1))))), xv = X[i];
    cross.setAttribute("x1", x(xv)); cross.setAttribute("x2", x(xv)); cross.setAttribute("opacity", 1);
    const radky = [];
    hlavni.forEach((s, k) => {
      const p = s.points.find(p => p[0] === xv), c = body[k];
      if (p && p[1] != null) { c.setAttribute("cx", x(xv)); c.setAttribute("cy", y(p[1])); c.setAttribute("opacity", 1);
        radky.push((hlavni.length > 1 ? `<span style="color:${s.color}">●</span> ${s.name}: ` : "") + `<b>${fmtTip(p[1])}</b>`); }
      else c.setAttribute("opacity", 0);
    });
    const ctx = series.filter(s => s.ctx).map(s => [s.name, (s.points.find(p => p[0] === xv) || [])[1]]).filter(a => a[1] != null).sort((a, b) => b[1] - a[1]);
    if (ctx.length) radky.push('<span class="ctx">' + ctx.map(a => a[0] + "&nbsp;" + fmtTip(a[1])).join(" · ") + "</span>");
    ukaz(`<div class="t-nad">${(o.tipX || (v => v))(xv)}</div>` + radky.join("<br>"), e.clientX, e.clientY);
  };
  hit.addEventListener("pointermove", pohyb);
  hit.addEventListener("pointerleave", () => { cross.setAttribute("opacity", 0); body.forEach(c => c.setAttribute("opacity", 0)); skryj(); });
  el.replaceChildren(svg);
}

/* ---------- sloupcový graf: data [[x, y, plny, popisTip]] ---------- */
function sloupce(el, data, o = {}) {
  const W = el.clientWidth || 640, uzky = W < 480, H = Math.round((o.vyska || 260) * (uzky ? .8 : 1)), m = { l: 56, r: 8, t: 14, b: 28 };
  const A = osa(0, Math.max(...data.map(d => d[1])) * 1.03), n = data.length, slot = (W - m.l - m.r) / n, bw = Math.min(34, slot - 3);
  const y = v => m.t + (H - m.t - m.b) * (1 - v / A.po);
  const svg = S("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": o.popis || "" });
  for (let v = 0; v <= A.po + 1e-9; v += A.krok) {
    svg.append(S("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), stroke: css(v ? "--grid" : "--osa") }));
    const t = S("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end" }); t.textContent = (o.osa || tis)(v); svg.append(t);
  }
  const krok = Math.ceil(n / (uzky ? 6 : 14));
  data.forEach((d, i) => {
    const cx = m.l + slot * (i + .5), top = y(d[1]), h = y(0) - top, r = Math.min(4, bw / 2, h);
    svg.append(S("path", { d: `M${cx - bw / 2},${y(0)}V${top + r}Q${cx - bw / 2},${top} ${cx - bw / 2 + r},${top}H${cx + bw / 2 - r}Q${cx + bw / 2},${top} ${cx + bw / 2},${top + r}V${y(0)}Z`,
      fill: css(d[2] === false ? "--cast" : "--s1") }));
    if (i === n - 1 || (i % krok === 0 && n - 1 - i >= krok * .6)) { const t = S("text", { x: cx, y: H - 8, "text-anchor": "middle" }); t.textContent = d[0]; svg.append(t); }
    const hit = S("rect", { x: cx - slot / 2, y: m.t, width: slot, height: H - m.t - m.b, fill: "transparent" }); svg.append(hit);
    hit.addEventListener("pointermove", e => ukaz(`<div class="t-nad">${d[3] || d[0]}</div><b>${(o.tip || nf.format)(d[1])}</b>`, e.clientX, e.clientY));
    hit.addEventListener("pointerleave", skryj);
  });
  el.replaceChildren(svg);
}

/* ---------- vodorovné pruhy s přímými popisky ---------- */
function pruhy(el, polozky, fmt) {
  const max = Math.max(...polozky.map(p => p[1]));
  el.innerHTML = polozky.map(([k, v]) =>
    `<div class="pruh"><span>${k}</span><span class="b"><i style="width:${(60 * v / max).toFixed(1)}%"></i>${fmt(v)}</span></div>`).join("");
}

function tabulka(el, hlavicka, radky) {
  el.innerHTML = "<table><thead><tr>" + hlavicka.map(h => `<th scope="col">${h}</th>`).join("") + "</tr></thead><tbody>" +
    radky.map(r => "<tr>" + r.map(c => `<td>${c ?? "–"}</td>`).join("") + "</tr>").join("") + "</tbody></table>";
}

/* ---------- texty ---------- */
function texty() {
  const a = D.airdna, n = a.nabidky, posl = a.posledni_mesic, t = a.ttm, l = a.ttm_lon;
  const pl = D.platformy, plP = pl[pl.length - 1], plPr = pl[pl.length - 2];
  const pop = D.poplatek.filter(p => p[2]), popP = pop[pop.length - 1], pop19 = D.poplatek.find(p => p[0] === 2019);
  const obdobi = `${mesic(a.obdobi_od)} – ${mesic(posl)}`;
  const ik = id => `<div class="ik"><svg><use href="#${id}"/></svg></div>`;
  $("dlazdice").innerHTML = [
    `${ik("i-dum")}<b>${nf.format(n[n.length - 1])}</b><span>aktivních nabídek v ${mesicV(posl)}</span>` +
      (a.nabidky_rok_zpet ? `<span class="zmena">${zmena(n[n.length - 1], a.nabidky_rok_zpet)} proti stejnému měsíci loni</span>` : "") + `<span class="zdroj-d">AirDNA</span>`,
    `${ik("i-postel")}<b>${nf.format(Math.round(t.cena / 10) * 10)} Kč</b><span>průměrná cena za noc za posledních 12 měsíců</span>` +
      (l ? `<span class="zmena">${zmena(t.cena, l.cena)} meziročně</span>` : "") + `<span class="zdroj-d">AirDNA</span>`,
    `${ik("i-lide")}<b>${tis(plP[1])}</b><span>přenocování přes platformy v roce ${plP[0]}</span>` +
      `<span class="zmena">${zmena(plP[1], plPr[1])} proti roku ${plPr[0]}</span><span class="zdroj-d">Eurostat</span>`,
    `${ik("i-mince")}<b>${des(popP[1] / 1e6)} mil. Kč</b><span>vybral poplatek z pobytu v roce ${popP[0]}</span>` +
      (pop19 ? `<span class="zmena">v roce 2019 to bylo ${des(pop19[1] / 1e6)} mil. Kč</span>` : "") + `<span class="zdroj-d">MF ČR</span>`,
  ].map(h => `<div>${h}</div>`).join("");

  const loz = a.loznice, soucet = loz.reduce((s, p) => s + p[1], 0), jedna = loz.find(p => p[0] === "1");
  $("perex-nabidky").innerHTML = `V ${mesicV(posl)} mělo v Brně aspoň jednu rezervaci <strong>${nf.format(n[n.length - 1])} nabídek</strong>` +
    (a.nabidky_rok_zpet ? `, o ${zmena(n[n.length - 1], a.nabidky_rok_zpet).replace("+", "")} víc než před rokem` : "") +
    ` a o ${zmena(n[n.length - 1], n[0]).replace("+", "")} víc než v ${mesicV(a.mesice[0])}. ` +
    (jedna ? `${nf.format(Math.round(100 * jedna[1] / soucet))} % z nich má jednu ložnici nebo jde o garsoniéru.` : "");
  $("pozn-loznice").textContent = `Aktivní nabídky v ${mesicV(posl)}. Ložnice: 1 = včetně garsoniér. Odhad AirDNA.`;

  // sezóna: průměr obsazenosti podle kalendářního měsíce
  const pm = Array.from({ length: 12 }, () => []);
  a.mesice.forEach((m, i) => a.obsazenost[i] != null && pm[+m.slice(5) - 1].push(a.obsazenost[i]));
  const prum = pm.map(v => v.length ? v.reduce((s, x) => s + x, 0) / v.length : null);
  const nej = prum.indexOf(Math.max(...prum.filter(v => v != null))), min = prum.indexOf(Math.min(...prum.filter(v => v != null)));
  $("perex-obsazenost").innerHTML = `Za posledních 12 měsíců (${obdobi}) byly nabídky obsazené v průměru <strong>${des(t.obsazenost, 0)} %</strong> nocí, kdy byly volné` +
    (l ? ` (${zmenaPb(t.obsazenost, l.obsazenost)} proti předchozím 12 měsícům)` : "") +
    `, a noc stála v průměru <strong>${nf.format(Math.round(t.cena / 10) * 10)} Kč</strong>` + (l ? ` (${zmena(t.cena, l.cena)})` : "") +
    `. Průměrná nabídka tak za rok utržila <strong>${tis(t.trzby)} Kč</strong>. Nejslabší měsíc bývá ${MES[min]}, nejsilnější ${MES[nej]}.`;

  const st = a.struktura, pod = (cl, k) => ((st[cl] || []).find(p => p[0] === k) || [])[1];
  const cely = pod("typ", "celý byt nebo dům"), celorocne = pod("dny_nabizeni", "271–365 dní"), jenAirbnb = pod("kanal", "jen Airbnb");
  $("perex-struktura").innerHTML = [
    cely != null ? `<strong>${nf.format(cely)} %</strong> nabídek je celý byt nebo dům, ne pokoj u hostitele.` : "",
    celorocne != null ? `<strong>${nf.format(celorocne)} %</strong> nabídek je volných k rezervaci víc než 270 dní v roce, tedy skoro celoročně. To odpovídá spíš bytům určeným k pronájmu než příležitostnému sdílení vlastního bydlení.` : "",
    jenAirbnb != null ? `${des(jenAirbnb, 0)} % nabídek je jen na Airbnb, ostatní i na Bookingu nebo jinde.` : "",
  ].join(" ");
  if (a.struktura_stav) { const [r, mm, dd] = a.struktura_stav.split("-"); $("pozn-struktura").textContent = `Nabídky s aspoň jednou rezervací za posledních 12 měsíců, stav k ${+dd}. ${+mm}. ${r}. Odhad AirDNA.`; }

  const huz = Object.fromEntries(D.huz), pomer = Object.fromEntries(D.pomer), zahr = Object.fromEntries(D.platformy_zahranicni);
  $("perex-hoste").innerHTML = `V roce ${plP[0]} strávili hosté v Brně v ubytování přes platformy <strong>${tis(plP[1])} nocí</strong>, ` +
    `v hotelech a dalších hromadných zařízeních ${tis(huz[plP[0]])} nocí. Na každých 100 přenocování v hotelech tak připadlo <strong>${des(pomer[plP[0]], 0)}</strong> přenocování přes platformy` +
    (pomer[2019] ? ` (v roce 2019 to bylo ${des(pomer[2019], 0)})` : "") + `. Zahraniční hosté tvoří ${des(100 * zahr[plP[0]] / plP[1], 0)} % přenocování přes platformy.`;

  const rok = D.mesta_rok, idx = Object.entries(D.mesta).map(([k, p]) => [k, (p.find(q => q[0] === rok) || [])[1]]).filter(a => a[1] != null).sort((a, b) => b[1] - a[1]);
  const por = 1 + idx.findIndex(a => a[0] === "Brno"), bi = idx[por - 1][1];
  const srov = por > (idx.length + 1) / 2 ? "pomaleji než většina" : por < (idx.length + 1) / 2 ? "rychleji než většina" : "zhruba jako střed";
  $("perex-mesta").innerHTML = `Přenocování přes platformy je v Brně na <strong>${nf.format(Math.round(bi))} %</strong> úrovně roku 2019. ` +
    `Mezi ${idx.length} srovnávanými městy je ${por}. a rostlo ${srov} z nich. Nejvyšší index má ${idx[0][0]} (${nf.format(Math.round(idx[0][1]))}).`;

  $("perex-poplatek").innerHTML = `V roce ${popP[0]} vybralo město na poplatku z pobytu <strong>${des(popP[1] / 1e6)} mil. Kč</strong>` +
    (pop19 ? `, ${des(popP[1] / pop19[1])}krát víc než v roce 2019` : "") + `. Poplatek platí hosté hotelů i bytů z platforem.`;

  $("soubory").innerHTML = D.soubory.map(s => `<li><a href="data/${s.nazev}" download><svg><use href="#i-stahnout"/></svg>${s.nazev}</a><p>${s.popis} <span class="mut">Zdroj: ${s.zdroj.split(",")[0].split(" (")[0]}.</span></p></li>`).join("");
  const popPosl = D.poplatek[D.poplatek.length - 1];
  $("stari-dat").textContent = `Data AirDNA do ${mesicK(posl).replace(" ", ". ")}, Eurostat a ČSÚ do roku ${plP[0]}, MF do roku ${popPosl[0]}. ` +
    `Otevřená data se aktualizují automaticky jednou měsíčně, data AirDNA ručně.`;
}

/* ---------- grafy ---------- */
function grafy() {
  const a = D.airdna, mx = a.mesice;
  const mesLab = v => v.slice(5) === "01" ? v.slice(0, 4) : "";
  cary($("g-nabidky"), [{ name: "Aktivní nabídky", color: css("--s1"), points: mx.map((m, i) => [m, a.nabidky[i]]), width: 2.5 }],
    { xs: mx, xKazdy: true, xLab: mesLab, tipX: mesic, osa: v => nf.format(v), tip: v => nf.format(v) + " nabídek", vyska: 270, popis: "Aktivní nabídky po měsících" });
  cary($("g-obsazenost"), [{ name: "Obsazenost", color: css("--s1"), points: mx.map((m, i) => [m, a.obsazenost[i]]) }],
    { xs: mx, xKazdy: true, xLab: mesLab, tipX: mesic, osa: v => nf.format(v) + " %", tip: v => des(v) + " %", vyska: 230, dilku: 4, popis: "Obsazenost po měsících" });
  cary($("g-cena"), [{ name: "Cena za noc", color: css("--s1"), points: mx.map((m, i) => [m, a.cena[i]]) }],
    { xs: mx, xKazdy: true, xLab: mesLab, tipX: mesic, osa: v => nf.format(v), tip: v => nf.format(Math.round(v)) + " Kč", vyska: 230, popis: "Průměrná cena za noc po měsících" });

  const loz = a.loznice.filter(p => p[1] > 0), soucet = a.loznice.reduce((s, p) => s + p[1], 0);
  pruhy($("s-loznice"), loz.map(p => [p[0] === "1" ? "1 (vč. garsoniér)" : p[0] === "6+" ? "6 a více" : p[0], p[1]]),
    v => nf.format(v) + " (" + des(100 * v / soucet, v / soucet < .01 ? 1 : 0) + " %)");
  const pct = v => nf.format(v) + " %";
  pruhy($("s-typ"), a.struktura.typ || [], pct);
  pruhy($("s-dny"), a.struktura.dny_nabizeni || [], pct);
  pruhy($("s-kanal"), a.struktura.kanal || [], pct);

  $("l-hoste").innerHTML = `<span><i style="background:${css("--s1")}"></i>Online platformy</span><span><i style="background:${css("--s2")}"></i>Hotely a další hromadná zařízení</span>`;
  cary($("g-hoste"), [
    { name: "Online platformy", color: css("--s1"), points: D.platformy, label: "Platformy", width: 2.5 },
    { name: "Hotely a další", color: css("--s2"), points: D.huz, label: "Hotely aj." }],
    { tip: v => nf.format(Math.round(v)), popis: "Přenocování přes platformy a v hotelech po letech" });

  const mesta = Object.entries(D.mesta);
  cary($("g-mesta"), [
    ...mesta.filter(([k]) => k !== "Brno").map(([k, p]) => ({ name: k, color: css("--ctx"), points: p, width: 1.5, ctx: true, label: k })),
    { name: "Brno", color: css("--s1"), points: D.mesta.Brno, label: "Brno", width: 3 }],
    { ref: 100, mr: [74, 96], vyska: 380, osa: v => nf.format(v), tip: v => nf.format(Math.round(v)), popis: "Index přenocování přes platformy, 2019 = 100" });

  sloupce($("g-poplatek"), D.poplatek.map(p => [p[0], p[1], p[2], p[2] ? String(p[0]) : `${p[0]} (leden–${MES[p[3] - 1]})`]),
    { osa: v => v >= 1e6 ? nf.format(Math.round(v / 1e6)) + " mil." : nf.format(v), tip: v => nf.format(Math.round(v)) + " Kč", popis: "Poplatek z pobytu po letech" });
}

function tabulky() {
  const a = D.airdna;
  tabulka($("t-airdna"), ["Měsíc", "Aktivní nabídky", "Obsazenost", "Cena za noc", "Tržby nabídky"],
    a.mesice.map((m, i) => [mesicK(m), nf.format(a.nabidky[i]), des(a.obsazenost[i]) + " %", nf.format(Math.round(a.cena[i])) + " Kč", nf.format(Math.round(a.trzby[i])) + " Kč"]).reverse());
  const roky = [...new Set([...D.huz.map(p => p[0]), ...D.platformy.map(p => p[0])])].sort().reverse();
  const h = Object.fromEntries(D.huz), p = Object.fromEntries(D.platformy), r = Object.fromEntries(D.pomer);
  tabulka($("t-hoste"), ["Rok", "Platformy", "Hotely a další", "Platformy na 100 v hotelech"], roky.map(k => [k, p[k] != null ? nf.format(p[k]) : null, nf.format(h[k]), r[k] != null ? des(r[k]) : null]));
  const mr = [...new Set(Object.values(D.mesta).flat().map(q => q[0]))].sort();
  tabulka($("t-mesta"), ["Město", ...mr], Object.entries(D.mesta).sort((x, y) => (x[0] === "Brno" ? -1 : y[0] === "Brno" ? 1 : x[0].localeCompare(y[0], "cs")))
    .map(([k, q]) => [k, ...mr.map(rr => { const z = q.find(z => z[0] === rr); return z ? nf.format(Math.round(z[1])) : null; })]));
  tabulka($("t-poplatek"), ["Rok", "Kč", "Poznámka"], D.poplatek.slice().reverse().map(q => [q[0], nf.format(q[1]), q[2] ? "" : "leden–" + MES[q[3] - 1]]));
}

/* ---------- výška pro vložení iframem ---------- */
function vyska() {
  if (window.parent !== window) window.parent.postMessage({ type: "airbnb-brno-vyska", vyska: document.documentElement.scrollHeight }, "*");
}

async function start() {
  if (new URLSearchParams(location.search).has("vlozeni")) document.body.classList.add("vlozeni");
  D = await (await fetch("data/data.json", { cache: "no-cache" })).json();
  texty(); grafy(); tabulky(); vyska();
  let sirka = innerWidth;
  addEventListener("resize", () => { if (innerWidth !== sirka) { sirka = innerWidth; grafy(); } });
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", grafy);
  new ResizeObserver(vyska).observe(document.body);
  addEventListener("scroll", skryj, { passive: true });
}
start().catch(e => { document.querySelector("main").insertAdjacentHTML("afterbegin", `<p class="karta">Data se nepodařilo načíst (${e.message}).</p>`); });
