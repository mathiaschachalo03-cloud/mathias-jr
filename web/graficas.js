// Las graficas, dibujadas a mano en canvas: sin librerias de nadie.
import { num, pc, precio, dia, mesDe, hora, NOMBRE } from './cuentas.js';

export const C = { bot: '#eafcfc', hold: '#7c898c', cero: '#33474c', tenue: '#8a9a9e', txt: '#e8f1f2', sube: '#a5d8d3', baja: '#e2907f', base: '#070d10' };
export const SERIE = { ...NOMBRE, hold: 'Bitcoin sin tocar' };
const LETRA = "'Hanken Grotesk',sans-serif", chico = () => innerWidth <= 900;

function lienzo(el, pinta) {
  const c = document.createElement('canvas'), x = c.getContext('2d'); el.prepend(c);
  const dib = () => {
    const W = el.clientWidth, H = el.clientHeight; if (!W || !H) return;
    const d = Math.min(devicePixelRatio || 1, 3), w = Math.round(W * d), h = Math.round(H * d);
    if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
    x.setTransform(d, 0, 0, d, 0, 0); x.clearRect(0, 0, W, H); x.textBaseline = 'middle'; x.textAlign = 'left'; pinta(x, W, H);
  };
  new ResizeObserver(dib).observe(el); document.fonts.ready.then(dib);
  return dib;
}
const pasos = (lo, hi, n) => {
  const b = (hi - lo) / n, e = 10 ** Math.floor(Math.log10(b)), p = [1, 2, 5, 10].map(k => k * e).find(k => k >= b * .999), o = [];
  for (let v = Math.ceil(lo / p) * p; v <= hi + p * 1e-6; v += p) o.push(Math.abs(v) < p * 1e-6 ? 0 : v);
  return Object.assign(o, { p });
};
const linea = (x, P) => { x.beginPath(); P.forEach((p, i) => i ? x.lineTo(p[0], p[1]) : x.moveTo(p[0], p[1])); };
const raya = (x, a, b, y) => { x.beginPath(); x.moveTo(a, y + .5); x.lineTo(b, y + .5); x.stroke(); };
const cerca = (S, t) => { let a = 0, b = S.length - 1; while (b - a > 1) { const m = (a + b) >> 1; S[m].t <= t ? a = m : b = m; } return t - S[a].t < S[b].t - t ? a : b; };

/** La grafica protagonista. leer() da {S: serie, cer: operaciones cerradas, k: alcancia elegida}. */
export function principal(el, leer) {
  let dias = 0, foco = null, g = null;
  const tip = document.createElement('div'), pulso = document.createElement('i');
  tip.className = 'tip'; tip.hidden = true; pulso.className = 'pulso'; pulso.hidden = true; el.append(pulso, tip);
  const heroe = el.parentElement, dicho = heroe.querySelector('.dicho'), mandos = heroe.querySelector('.mandos'), viv = heroe.querySelector('.viv');
  const dib = lienzo(el, (x, W, H) => {
    const { S: todo, cer, k } = leer() || {}; if (!todo) { pulso.hidden = true; return; }
    const mov = chico(), m = dicho.offsetLeft, fin = todo.at(-1).t, S = dias ? todo.filter(f => f.t >= fin - dias * 86400) : todo;
    if (S.length < 2) S.unshift(todo.at(-2));
    const alto = Math.max(dicho.offsetTop + dicho.offsetHeight, mandos.offsetTop + mandos.offsetHeight, viv.offsetTop + viv.offsetHeight);
    const p = mov ? { l: m + 36, r: 66, t: alto + 22, b: 58 } : { l: m + 48, r: m + 156, t: alto + 26, b: 62 };
    let lo = Infinity, hi = -Infinity;
    for (const f of S) for (const q of [k, 'hold']) { lo = Math.min(lo, f[q]); hi = Math.max(hi, f[q]); }
    if (hi - lo < .02) { const c = (hi + lo) / 2; lo = c - .01; hi = c + .01; }        // el primer dia no exagera migajas
    const a = (hi - lo) * .07; lo -= a; hi += a;
    const t0 = S[0].t, X = t => p.l + (W - p.l - p.r) * (t - t0) / (fin - t0), Y = v => p.t + (H - p.t - p.b) * (hi - v) / (hi - lo);
    g = { S, X, Y, W, H, p, t0, fin };
    const P = {}; for (const q of [k, 'hold']) P[q] = S.map(f => [X(f.t), Y(f[q])]);

    // campo de puntos: se encienden debajo de tu linea
    const s = mov ? 7 : 9, R = P[k]; let j = 0;
    for (let q = s / 2; q < W; q += s) {
      let y0 = 1e9;
      if (q >= R[0][0] && q <= R.at(-1)[0]) { while (j < R.length - 2 && R[j + 1][0] < q) j++; const [A, B] = [R[j], R[j + 1]]; y0 = A[1] + (B[1] - A[1]) * (q - A[0]) / (B[0] - A[0] || 1); }
      for (let b = s / 2; b < H - (mov ? 46 : 50); b += s) {
        let o = Math.min(1, b / (H * .35)) * .075 + .02, r = .8;
        if (b > y0) { const d = b - y0; o = Math.max(o, .85 * Math.exp(-d / (mov ? 55 : 85))); r = .8 + 1.1 * Math.exp(-d / 70); }
        x.globalAlpha = o; x.fillStyle = b > y0 ? '#bfe9ea' : '#9db4b8'; x.fillRect(q - r, b - r, r * 2, r * 2);
      }
    }
    x.globalAlpha = 1; x.font = `${mov ? 12 : 13}px ${LETRA}`; x.lineWidth = 1;
    const marcas = pasos(lo, hi, mov ? 4 : 6);
    for (const v of marcas) {
      if (v === 0) { x.strokeStyle = C.cero; raya(x, p.l, W - p.r, Y(0)); }
      x.fillStyle = C.tenue; x.fillText(v ? pc(v, marcas.p < .00999 ? 1 : 0) : '0%', m - (mov ? 4 : 0), Y(v));
    }
    x.lineJoin = x.lineCap = 'round';
    x.setLineDash([2, 5]); x.strokeStyle = C.hold; x.lineWidth = 1.8; linea(x, P.hold); x.stroke(); x.setLineDash([]);
    x.strokeStyle = C.bot; x.lineWidth = 2.2; linea(x, P[k]); x.stroke();

    // una huella por operacion cerrada: arriba gano, abajo perdio
    const by = H - p.b + (mov ? 16 : 20), vis = cer.filter(o => o.z >= t0 && o.z <= fin);
    for (const o of vis) { const h = Math.min(12, 3 + Math.abs(o.ap) * 380); x.fillStyle = o.ap > 0 ? C.sube : C.baja; x.fillRect(X(o.z) - 1, o.ap > 0 ? by - h : by, 2, h); }
    x.fillStyle = C.tenue; if (!mov && vis.length) x.fillText('Operaciones', W - p.r + 12, by);
    const span = fin - t0, c = span < 2 * 86400 ? 1 : mov ? 3 : 6, di = t => span < 2 * 86400 ? `${dia(t)}, ${hora(t)}` : span > 330 * 86400 ? mesDe(t) : dia(t);
    for (let i = 0; i <= c; i++) { const t = t0 + span * i / c; x.textAlign = i === 0 ? 'left' : i === c ? 'right' : 'center'; x.fillText(di(t), X(t), H - 14); }
    x.textAlign = 'left';

    // puntas con su valor
    const F = [k, 'hold'].map(q => ({ q, v: S.at(-1)[q], y: Y(S.at(-1)[q]) })).sort((A, B) => A.y - B.y), sep = mov ? 20 : 38;
    F.forEach((o, i) => o.l = i ? Math.max(o.y, F[i - 1].l + sep) : o.y);
    const sobra = F.at(-1).l - (H - p.b); if (sobra > 0) F.forEach(o => o.l -= sobra);
    for (const o of F) {
      const xx = X(fin); x.fillStyle = o.q === k ? C.bot : C.hold; x.beginPath(); x.arc(xx, o.y, o.q === k ? 4.5 : 3, 0, 7); x.fill();
      x.fillStyle = C.txt; x.font = `600 ${mov ? 14 : 18}px ${LETRA}`; x.fillText(pc(o.v), xx + 12, o.l - (mov ? 0 : 7));
      if (!mov) { x.fillStyle = C.tenue; x.font = `13px ${LETRA}`; x.fillText(SERIE[o.q], xx + 12, o.l + 10); }
      if (o.q === k) { pulso.hidden = false; pulso.style.transform = `translate(${xx}px,${o.y}px)`; }
    }
    if (foco == null) { tip.hidden = true; return; }
    const f = S[Math.min(foco, S.length - 1)], xx = X(f.t);
    x.strokeStyle = C.tenue; x.lineWidth = 1; x.beginPath(); x.moveTo(xx + .5, p.t - 6); x.lineTo(xx + .5, H - p.b); x.stroke();
    for (const q of ['hold', k]) for (const [r, col] of [[5.5, C.base], [3.5, q === k ? C.bot : C.hold]]) { x.fillStyle = col; x.beginPath(); x.arc(xx, Y(f[q]), r, 0, 7); x.fill(); }
    tip.innerHTML = `<b>${dia(f.t)}, ${hora(f.t)}</b>` + [k, 'hold'].map(q => `<span><i style="background:${q === k ? C.bot : C.hold}"></i>${SERIE[q]}<em>${pc(f[q])}</em></span>`).join('');
    tip.hidden = false; const w = tip.offsetWidth;
    tip.style.left = Math.max(4, Math.min(W - w - 4, xx + (xx > W / 2 ? -w - 14 : 14))) + 'px'; tip.style.top = p.t + 'px';
  });
  const mira = ev => { if (!g) return; const q = ev.clientX - el.getBoundingClientRect().left; foco = cerca(g.S, g.t0 + (q - g.p.l) / (g.W - g.p.l - g.p.r) * (g.fin - g.t0)); dib(); };
  el.addEventListener('pointermove', mira); el.addEventListener('pointerdown', mira);
  for (const n of ['pointerleave', 'pointercancel']) el.addEventListener(n, () => { foco = null; dib(); });
  return { dib, rango: d => { dias = d; foco = null; dib(); } };
}

/** Velas de una moneda, lo que la IA cree que viene, y la compra si la hay. leer() da {V, seg, q, ideas}.
    ideas = [{t, vence, de, a, sube}], la ultima es la mas nueva: cada una es una linea desde el precio de ese momento hasta donde esperaba llegar. */
export function velas(el, leer) {
  let foco = null, g = null;
  const tip = document.createElement('div'); tip.className = 'tip'; tip.hidden = true; el.append(tip);
  const dib = lienzo(el, (x, W, H) => {
    const { V: todas, seg = 21600, q, ideas = [] } = leer() || {}; tip.hidden = true; g = null; if (!todas?.length) return;
    const mov = W < 620, V = todas.slice(mov ? -90 : -170), p = { l: 2, r: mov ? 66 : 84, t: 14, b: 26 }, fin = V.at(-1)[0] + seg, t0 = V[0][0], ult = ideas.at(-1);
    const luego = ult ? Math.min(Math.max(0, ult.vence - fin) + seg, (fin - t0) * .4) : 0, t1 = fin + luego, X = t => p.l + (W - p.l - p.r) * (t - t0) / (t1 - t0), s = X(t0 + seg) - X(t0);
    const vis = ideas.filter(o => o.vence > t0).map(o => { const z = Math.min(o.vence, t1), k = (z - o.t) / (o.vence - o.t); return { ...o, z, y: o.de + (o.a - o.de) * k }; });
    let lo = Math.min(...V.map(v => v[3]), ...vis.map(o => o.y)), hi = Math.max(...V.map(v => v[2]), ...vis.map(o => o.y)); if (q) { lo = Math.min(lo, q.f, q.e); hi = Math.max(hi, q.f, q.e); }
    const a = (hi - lo) * .06 || hi * .01; lo -= a; hi += a;
    const Y = v => p.t + (H - p.t - p.b) * (hi - v) / (hi - lo), u = V.at(-1)[4], lej = (v, o, d = 15) => Math.abs(Y(v) - Y(o)) > d;
    g = { V, X, seg, W, t0, t1, p };
    if (luego) { x.fillStyle = '#a5d8d30a'; x.fillRect(X(fin), p.t, X(t1) - X(fin), H - p.t - p.b); }
    x.font = `${mov ? 12 : 13}px ${LETRA}`; x.fillStyle = C.tenue;
    for (const v of pasos(lo, hi, 5)) if (lej(v, u, 17) && (!q || lej(v, q.f) && lej(v, q.e))) x.fillText(precio(v), W - p.r + 8, Y(v));
    for (const v of V) {
      const c = X(v[0] + seg / 2), sube = v[4] >= v[1], y = Y(Math.max(v[1], v[4])), h = Math.max(1.5, Math.abs(Y(v[1]) - Y(v[4]))), w = Math.max(1.5, s * .62);
      x.fillStyle = sube ? C.bot : C.baja; x.globalAlpha = sube ? .95 : .75;
      x.fillRect(c - .5, Y(v[2]), 1, Math.max(1, Y(v[3]) - Y(v[2]))); x.fillRect(c - w / 2, y, w, h);
      if (sube && w > 4) { x.globalAlpha = 1; x.fillStyle = C.base; x.fillRect(c - w / 2 + 1, y + 1, w - 2, Math.max(0, h - 2)); }
    }
    for (const o of vis) {                    // las ideas viejas, tenues; la de ahora, fuerte
      const f = o === vis.at(-1) && ult && o.t === ult.t, xa = X(Math.max(o.t, t0)), ya = Y(o.t >= t0 ? o.de : o.de + (o.a - o.de) * (t0 - o.t) / (o.vence - o.t));
      x.strokeStyle = x.fillStyle = o.sube ? C.sube : C.baja; x.globalAlpha = f ? 1 : .22; x.lineWidth = f ? 2 : 1.2; x.setLineDash(f ? [6, 5] : []); linea(x, [[xa, ya], [X(o.z), Y(o.y)]]); x.stroke(); x.setLineDash([]);
      if (f) { x.beginPath(); x.arc(X(o.z), Y(o.y), 4.5, 0, 7); x.fill(); x.globalAlpha = .1; linea(x, [[xa, ya], [X(o.z), Y(o.y)], [X(o.z), ya]]); x.fill(); }
    }
    x.globalAlpha = 1; x.lineWidth = 1;
    if (q) for (const [v, c, t] of [[q.f, C.baja, 'Freno'], [q.e, C.txt, 'Entrada']]) { x.strokeStyle = c; x.setLineDash([4, 4]); raya(x, p.l, W - p.r, Y(v)); x.setLineDash([]); if (lej(v, u, 18)) { x.fillStyle = c; x.fillText(t, W - p.r + 8, Y(v)); } }
    x.fillStyle = C.txt; x.fillRect(W - p.r + 2, Y(u) - 11, p.r - 2, 22); x.fillStyle = C.base; x.font = `600 ${mov ? 12 : 13}px ${LETRA}`; x.fillText(precio(u), W - p.r + 8, Y(u) + .5);
    x.font = `${mov ? 12 : 13}px ${LETRA}`; x.fillStyle = C.tenue; const k = mov ? 2 : 5, corta = fin - t0 < 2.5 * 86400;
    const paso = [3600, 7200, 10800, 21600, 43200, 86400, 172800, 432000, 864000].find(z => (fin - t0) / z <= k + 1) || 1728000, xa = X(fin);
    for (let t = Math.ceil((t0 - 18000) / paso) * paso + 18000; t < fin; t += paso) { const xx = X(t); if (xx > 20 && xa - xx > 60) { x.textAlign = 'center'; x.fillText(corta ? hora(t) : dia(t), xx, H - 8); } }      // horas y dias redondos de Ecuador
    x.textAlign = X(t1) - xa < 40 ? 'right' : 'center'; x.fillText('Ahora', xa, H - 8);
    x.textAlign = 'left';
    if (foco == null) return;
    const v = V[Math.min(foco, V.length - 1)], xx = X(v[0] + seg / 2), d = v[4] / v[1] - 1;
    x.strokeStyle = C.tenue; x.beginPath(); x.moveTo(xx + .5, p.t); x.lineTo(xx + .5, H - p.b); x.stroke();
    tip.innerHTML = `<b>${dia(v[0])}, ${hora(v[0])}</b><span>Precio<em>${precio(v[4])}</em></span><span>Cambio<em class="${d < 0 ? 'baja' : 'sube'}">${pc(d, 2)}</em></span>`; tip.hidden = false;
    const w = tip.offsetWidth; tip.style.left = Math.max(4, Math.min(W - w - 4, xx + (xx > W / 2 ? -w - 14 : 14))) + 'px'; tip.style.top = p.t + 'px';
  });
  const mira = ev => { if (!g) return; const t = g.t0 + (ev.clientX - el.getBoundingClientRect().left - g.p.l) / (g.W - g.p.l - g.p.r) * (g.t1 - g.t0); foco = Math.max(0, Math.min(g.V.length - 1, Math.round((t - g.V[0][0]) / g.seg - .5))); dib(); };
  el.addEventListener('pointermove', mira); el.addEventListener('pointerdown', mira);
  for (const n of ['pointerleave', 'pointercancel']) el.addEventListener(n, () => { foco = null; dib(); });
  return dib;
}

/** Caidas desde el punto mas alto. leer() da {bot, btc, tope, t0, t1}: bot y btc son [tiempo, caida]. */
export const caidas = (el, leer) => lienzo(el, (x, W, H) => {
  const { bot, btc, tope, t0, t1 } = leer() || {}; if (!bot) return;
  const l = 44, b = 24, lo = Math.min(-tope * 1.1, ...btc.map(p => p[1]), ...bot.map(p => p[1])) * 1.04, X = t => l + (W - l - 2) * (t - t0) / (t1 - t0 || 1), Y = v => 6 + (H - b - 6) * v / lo, pt = a => a.map(p => [X(p[0]), Y(p[1])]);
  x.font = `13px ${LETRA}`; x.fillStyle = C.tenue;
  for (const v of pasos(lo, 0, 4)) x.fillText(v ? pc(v, 0) : '0%', 0, Math.max(8, Y(v)));
  x.setLineDash([2, 4]); x.strokeStyle = C.hold; x.lineWidth = 1.5; linea(x, pt(btc)); x.stroke(); x.setLineDash([]);
  linea(x, pt(bot)); x.lineTo(X(t1), Y(0)); x.lineTo(X(t0), Y(0)); x.fillStyle = C.baja; x.globalAlpha = .28; x.fill(); x.globalAlpha = 1;
  linea(x, pt(bot)); x.strokeStyle = C.baja; x.lineWidth = 1.8; x.stroke();
  x.strokeStyle = C.txt; x.lineWidth = 1; raya(x, l, W, Y(-tope));
  const t = `Tope para dinero real, ${num(tope * 100, 0)}%`, w = x.measureText(t).width; x.fillStyle = '#0a1114'; x.fillRect(W - w - 14, Y(-tope) - 10, w + 14, 20);
  x.textAlign = 'right'; x.fillStyle = C.txt; x.fillText(t, W, Y(-tope) + 1); x.fillStyle = C.tenue; x.fillText(dia(t1), W, H - 7); x.textAlign = 'left'; x.fillText(dia(t0), l, H - 7);
});

export const chispa = (a, w = 110, h = 30) => {
  if (a.length < 2) return '<svg class="chispa" aria-hidden="true"></svg>';
  const lo = Math.min(...a), hi = Math.max(...a);
  return `<svg class="chispa" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true"><polyline points="${a.map((v, i) => (w * i / (a.length - 1)).toFixed(1) + ',' + (h - 2 - (h - 4) * (v - lo) / (hi - lo || 1)).toFixed(1)).join(' ')}"/></svg>`;
};
/** Del freno (izquierda) al precio de ahora, con la marca de la entrada. */
export const riel = p => {
  const arr = Math.max(p.u, p.e), hi = arr + (arr - p.f) * .06, k = v => Math.max(0, Math.min(100, (v - p.f) / (hi - p.f) * 100)).toFixed(1), a = Math.min(+k(p.e), +k(p.u)), b = Math.max(+k(p.e), +k(p.u));
  return `<div class="riel ${p.u >= p.e ? 'sube' : 'baja'}" aria-hidden="true"><i class="fr"></i><s style="left:${a}%;width:${(b - a).toFixed(1)}%"></s><i class="en" style="left:${k(p.e)}%"></i><i class="ah" style="left:${k(p.u)}%"></i></div>`;
};
