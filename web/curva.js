// Una linea de dinero sobre la raya de lo que se puso. Encima de la raya gana, debajo pierde.
const N = 'http://www.w3.org/2000/svg', s = (n, a, t) => { const e = document.createElementNS(N, n); for (const k in a) e.setAttribute(k, a[k]); if (t != null) e.textContent = t; return e; };
let cuantas = 0;
export function curva(caja, p, btc, base, K, alto, largo) {
  const w = caja.clientWidth || 340, id = 'c' + cuantas++, der = 64, aba = 22; caja.replaceChildren();
  if (p.length < 2) { const n = document.createElement('p'); n.className = 'nota'; n.textContent = 'La línea de tu dinero aparece desde el segundo turno.'; caja.append(n); return; }
  const l = document.createElement('div'); l.className = 'leyenda'; l.innerHTML = '<span><i></i>Mathias Jr.</span><span class="btc"><i></i>Bitcoin quieto</span>'; if (btc.length) caja.append(l);
  const v = [...p, ...btc].map(x => x[1]).concat(base); let a = Math.min(...v), b = Math.max(...v); const aire = Math.max((b - a) * .08, base * .002); a -= aire; b += aire;
  const t0 = p[0][0], t1 = p.at(-1)[0], X = t => (t - t0) / (t1 - t0 || 1) * (w - der), Y = y => 4 + (b - y) / (b - a) * (alto - aba - 8), linea = q => q.map((x, i) => `${i ? 'L' : 'M'}${X(x[0]).toFixed(1)} ${Y(x[1]).toFixed(1)}`).join('');
  const g = s('svg', { viewBox: `0 0 ${w} ${alto}`, height: alto, role: 'img' }), y0 = Y(base), d = linea(p);
  g.innerHTML = `<defs><clipPath id="${id}a"><rect x="0" y="0" width="${w}" height="${y0}"/></clipPath><clipPath id="${id}b"><rect x="0" y="${y0}" width="${w}" height="${alto}"/></clipPath></defs>`;
  for (const [k, col] of [['a', '--gana'], ['b', '--pierde']]) g.append(s('path', { d: `${d}L${X(t1)} ${y0}L0 ${y0}Z`, fill: `var(${col})`, 'fill-opacity': .22, 'clip-path': `url(#${id}${k})` }));
  g.append(s('line', { x1: 0, x2: w - der, y1: y0, y2: y0, stroke: 'var(--niebla)', 'stroke-width': 1 }));
  if (btc.length > 1) g.append(s('path', { d: linea(btc), fill: 'none', stroke: 'var(--niebla)', 'stroke-width': 1.5, 'stroke-dasharray': '1.5 4', 'stroke-linecap': 'round' }));
  g.append(s('path', { d, fill: 'none', stroke: 'var(--hueso)', 'stroke-width': 2, 'stroke-linejoin': 'round' }), s('circle', { cx: X(t1), cy: Y(p.at(-1)[1]), r: 4, fill: 'var(--hueso)' }));
  const letra = { fill: 'var(--niebla)', 'font-size': 13 }, yf = Y(p.at(-1)[1]), cerca = Math.abs(yf - y0) < 15, dec = largo ? 0 : 2;
  if (!cerca) g.append(s('text', { ...letra, x: w - der + 7, y: y0 + 4 }, '$' + K.num(base, 0)));
  g.append(s('text', { ...letra, fill: 'var(--hueso)', x: w - der + 7, y: yf + 4 }, '$' + K.num(p.at(-1)[1], dec)));
  const cuando = t => largo ? String(K.fechaEc(t).getUTCFullYear()) : t1 - t0 < 2 * 86400 ? K.hora(t) : K.dia(t);
  g.append(s('text', { ...letra, x: 0, y: alto - 4 }, cuando(t0)), s('text', { ...letra, x: w - der, y: alto - 4, 'text-anchor': 'end' }, cuando(t1)));
  const raya = s('line', { y1: 0, y2: alto - aba, stroke: 'var(--arena)', 'stroke-width': 1, visibility: 'hidden' }), globo = document.createElement('div'); globo.className = 'globo'; globo.hidden = true; g.append(raya);
  const ver = ev => { const r = g.getBoundingClientRect(), t = t0 + Math.min(1, Math.max(0, (ev.clientX - r.left) / (w - der))) * (t1 - t0); let m = p[0]; for (const x of p) if (Math.abs(x[0] - t) < Math.abs(m[0] - t)) m = x;
    raya.setAttribute('x1', X(m[0])); raya.setAttribute('x2', X(m[0])); raya.setAttribute('visibility', 'visible'); globo.hidden = false; globo.textContent = `${K.dia(m[0])}${largo ? ' ' + K.fechaEc(m[0]).getUTCFullYear() : ', ' + K.hora(m[0])}: $${K.num(m[1])}`; globo.style.left = Math.min(w - 90, Math.max(90, X(m[0]))) + 'px'; };
  const fuera = () => { raya.setAttribute('visibility', 'hidden'); globo.hidden = true; };
  g.addEventListener('pointermove', ver); g.addEventListener('pointerdown', ver); g.addEventListener('pointerleave', fuera); caja.append(g, globo);
}
