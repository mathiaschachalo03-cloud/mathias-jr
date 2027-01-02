// Mathias Jr. en persona. Trabaja con tus operaciones de verdad: en la pantalla izquierda ve la moneda que vigila, minuto a minuto,
// y en la derecha cuanto va ganando o perdiendo. Cuando la toca con la mano pasa a la siguiente.
const N = 'http://www.w3.org/2000/svg', suave = x => x < 0 ? 0 : x > 1 ? 1 : x * x * (3 - 2 * x), azar = (a, b) => a + Math.random() * (b - a);
const TECLAS = 13, IZQ = [170, 233], DER = [230, 233], TOCA = [124, 150], SALUDA = [292, 96];

const DIBUJO = `
<defs>
  <radialGradient id="luz" cx="50%" cy="46%" r="52%"><stop offset="0" stop-color="#3a301c"/><stop offset=".55" stop-color="#15110a"/><stop offset="1" stop-color="#000"/></radialGradient>
  <linearGradient id="tela" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a3733"/><stop offset="1" stop-color="#191817"/></linearGradient>
  <linearGradient id="casco" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f3e3bd"/><stop offset=".5" stop-color="#cdae6d"/><stop offset="1" stop-color="#8a6e3a"/></linearGradient>
  <linearGradient id="visor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1d1c1a"/><stop offset="1" stop-color="#060606"/></linearGradient>
  <linearGradient id="vidrio" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#191713"/><stop offset="1" stop-color="#0a0908"/></linearGradient>
  <clipPath id="marco"><rect width="118" height="104" rx="7"/></clipPath>
</defs>
<rect width="400" height="288" fill="url(#luz)"/>
<rect x="150" y="128" width="100" height="116" rx="26" fill="#0d0c0b" stroke="#2b2822"/>
<g id="r-cuerpo">
  <path d="M146 246 C146 196 160 170 182 166 L218 166 C240 170 254 196 254 246 Z" fill="url(#tela)"/>
  <path d="M180 167 Q200 186 220 167" fill="none" stroke="#0c0b0a" stroke-width="7" stroke-linecap="round"/>
  <path d="M190 180 v18 M210 180 v14" stroke="#d9bf86" stroke-width="2" stroke-linecap="round"/>
</g>
<g id="r-cabeza">
  <rect x="191" y="146" width="18" height="18" rx="5" fill="#6d5930"/>
  <path d="M150 104 C150 50 250 50 250 104" fill="none" stroke="#26241f" stroke-width="7"/>
  <rect x="154" y="68" width="92" height="82" rx="30" fill="url(#casco)"/>
  <rect x="163" y="79" width="74" height="58" rx="22" fill="url(#visor)"/>
  <g id="r-ojos" fill="#fbf1d8"><ellipse id="r-o1" cx="186" cy="107" rx="7.500" ry="8.500"/><ellipse id="r-o2" cx="214" cy="107" rx="7.500" ry="8.500"/></g>
  <g id="r-feliz" fill="none" stroke="#fbf1d8" stroke-width="4.500" stroke-linecap="round" opacity="0"><path d="M178 110 Q186 99 194 110"/><path d="M206 110 Q214 99 222 110"/></g>
  <path id="r-brillo" d="M172 90 Q180 83 192 83" fill="none" stroke="#fff" stroke-opacity=".28" stroke-width="3" stroke-linecap="round"/>
  <rect x="140" y="92" width="17" height="34" rx="8" fill="#1f1d1a" stroke="#d9bf86" stroke-width="1.500"/><rect x="243" y="92" width="17" height="34" rx="8" fill="#1f1d1a" stroke="#d9bf86" stroke-width="1.500"/>
</g>
<path d="M0 246 H400 V288 H0 Z" fill="#070605"/><path d="M0 246 H400" stroke="#d9bf86" stroke-opacity=".55"/>
<g id="r-teclas"><rect x="140" y="235" width="120" height="15" rx="4" fill="#1a1815" stroke="#3a352b"/></g>
<g id="r-izq" transform="translate(8 58) skewY(7)">
  <rect width="118" height="104" rx="7" fill="url(#vidrio)" stroke="#5c4f33"/><g clip-path="url(#marco)"><g id="r-velas"></g></g>
  <text id="r-moneda" x="9" y="18" fill="#f5f1e8" font-size="13" font-weight="650"></text><circle id="r-onda" cx="110" cy="76" r="0" fill="none" stroke="#f3e3bd"/>
</g>
<g id="r-der" transform="translate(274 73) skewY(-7)">
  <rect width="118" height="104" rx="7" fill="url(#vidrio)" stroke="#5c4f33"/>
  <text id="r-lado" x="10" y="21" fill="#a39c8f" font-size="13"></text><text id="r-va" x="10" y="52" font-size="25" font-weight="600" fill="#f5f1e8"></text>
  <text id="r-precio" x="10" y="74" fill="#a39c8f" font-size="13"></text><g id="r-puntos"></g>
</g>
<g fill="none" stroke="url(#tela)" stroke-width="21" stroke-linecap="round"><path id="r-b1"/><path id="r-b2"/></g>
<g fill="url(#casco)" stroke="#5a4722" stroke-width=".8"><circle id="r-m1" r="9.500"/><circle id="r-m2" r="9.500"/></g>`;

export function robot(caja, K, alCambiar) {
  const g = document.createElementNS(N, 'svg'); g.setAttribute('viewBox', '0 36 400 232'); g.setAttribute('role', 'img'); g.setAttribute('aria-label', 'Mathias Jr. trabajando en sus pantallas'); g.innerHTML = DIBUJO; caja.replaceChildren(g);
  const q = {}; for (const n of ['cuerpo', 'cabeza', 'ojos', 'o1', 'o2', 'feliz', 'brillo', 'teclas', 'velas', 'moneda', 'onda', 'lado', 'va', 'precio', 'puntos', 'b1', 'b2', 'm1', 'm2']) q[n] = g.querySelector('#r-' + n);
  const pon = (e, a) => { for (const k in a) e.setAttribute(k, a[k]); }, tecla = [];
  for (let i = 0; i < TECLAS; i++) { const r = document.createElementNS(N, 'rect'); pon(r, { x: 145 + i * 8.6, y: 239, width: 6.4, height: 6.5, rx: 1.6, fill: '#37322a' }); q.teclas.append(r); tecla.push({ r, luz: 0 }); }
  const calma = matchMedia('(prefers-reduced-motion: reduce)').matches ? .5 : 1;      // se mueve menos, pero se mueve: asi lo pidio su duenio
  let ap = [], cual = 0, velas = {}, mira = 0, meta = 0, ojo = 0, t0 = 0, feliz = 0, saluda = -9, toca = -9, cambio = true, escribe = true, sigue = 0, pestana = 2, proxToca = 6, proxMira = 1, golpe = [0, 0], ultimo = 0;

  /** Velas de un minuto de la moneda que esta mirando: precios reales. */
  async function traer(m) {
    const v = velas[m]; if (v && Date.now() - v.t < 50000) return; velas[m] = { t: Date.now(), v: v?.v || [] };
    try { const f = Date.now(), r = await fetch('https://api.hyperliquid.xyz/info', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ type: 'candleSnapshot', req: { coin: m, interval: '1m', startTime: f - 24 * 60000, endTime: f } }) });
      if (r.ok) { velas[m].v = (await r.json()).slice(-22).map(x => [+x.o, +x.h, +x.l, +x.c]); pantalla(); } else velas[m].t -= 44000; } catch { velas[m].t -= 44000; /* lo intenta otra vez en unos segundos */ }
  }
  function pantalla() {
    const a = ap[cual % (ap.length || 1)]; if (!a) { q.moneda.textContent = 'Sin operaciones'; q.lado.textContent = 'Buscando'; q.va.textContent = ''; q.precio.textContent = 'tendencias'; q.velas.replaceChildren(); return; }
    q.moneda.textContent = K.NOMBRE[a.m]; q.lado.textContent = `a que ${a.sube ? 'sube' : 'baja'}`; q.va.textContent = K.plata(a.total); q.va.setAttribute('fill', a.total > .005 ? '#7ddc9f' : a.total < -.005 ? '#ff9583' : '#f5f1e8'); q.precio.textContent = K.precio(a.px);
    q.puntos.replaceChildren(...ap.map((_, i) => { const c = document.createElementNS(N, 'circle'); pon(c, { cx: 13 + i * 10, cy: 91, r: i === cual % ap.length ? 3 : 2, fill: i === cual % ap.length ? '#d9bf86' : '#4a4438' }); return c; }));
    const v = velas[a.m]?.v || []; if (v.length < 2) { q.velas.replaceChildren(); return; }
    const u = v.at(-1); u[3] = a.px; u[1] = Math.max(u[1], a.px); u[2] = Math.min(u[2], a.px);
    const al = Math.max(...v.map(x => x[1])), ba = Math.min(...v.map(x => x[2])), Y = p => 94 - (p - ba) / (al - ba || 1) * 64, an = 102 / v.length;
    q.velas.innerHTML = v.map((x, i) => { const s = x[3] >= x[0], X = 8 + i * an, y = Math.min(Y(x[0]), Y(x[3])), h = Math.max(1, Math.abs(Y(x[0]) - Y(x[3]))), c = s ? '#3db389' : '#dd5340'; return `<path d="M${(X + an * .35).toFixed(1)} ${Y(x[1]).toFixed(1)}V${Y(x[2]).toFixed(1)}" stroke="${c}"/><rect x="${X.toFixed(1)}" y="${y.toFixed(1)}" width="${(an * .7).toFixed(1)}" height="${h.toFixed(1)}" fill="${c}"/>`; }).join('') + `<path d="M0 ${Y(a.px).toFixed(1)}H118" stroke="#d9bf86" stroke-opacity=".6" stroke-dasharray="2 3"/>`;
  }
  const actual = () => ap[cual % (ap.length || 1)];
  function siguiente() { if (ap.length > 1) cual = (cual + 1) % ap.length; const a = actual(); if (a) traer(a.m); pantalla(); alCambiar(a); }

  function cuadro(ms) {
    const t = ms / 1000, d = Math.min(.05, t - ultimo); ultimo = t; t0 = t;
    if (t > sigue) { escribe = !escribe; sigue = t + (escribe ? azar(1.6, 3.6) : azar(.5, 1.2)); }                       // escribe por ratos, como una persona
    if (t > proxToca) { toca = t; cambio = false; proxToca = t + azar(7, 10); }
    if (t > proxMira) { meta = [-1, -1, 1, 1, 0][Math.floor(Math.random() * 5)]; proxMira = t + azar(1.4, 3.2); }
    if (t > pestana + .16) pestana = t + azar(1.8, 5);
    const tc = t - toca, sa = t - saluda, tocando = tc < 1.5, saludando = sa < 2.6, lleva = tocando ? suave(tc / .5) * suave((1.5 - tc) / .5) : 0, alza = saludando ? suave(sa / .4) * suave((2.6 - sa) / .5) : 0;
    if (tocando && tc > .62 && !cambio) { cambio = true; siguiente(); }
    const ve = saludando ? 0 : tocando ? -1 : meta; mira += (ve - mira) * Math.min(1, d * 6); ojo += (ve - ojo) * Math.min(1, d * 13);
    const aire = Math.sin(t * 1.7) * 1.2 * calma, teclea = escribe ? 1 : 0;
    for (const i of [0, 1]) {                                                                                                // cada mano golpea su lado del teclado
      const libre = i ? 1 - alza : 1 - lleva, f = Math.sin(t * (i ? 15.5 : 13.7) + i * 2), y = teclea * libre > .6 ? Math.max(0, f) * 7 * calma : 0;
      if (golpe[i] > .5 && y <= .5 && teclea * libre > .6) tecla[Math.floor(azar(0, 6.49)) + (i ? 6 : 0)].luz = 1; golpe[i] = y;
    }
    for (const k of tecla) { k.luz = Math.max(0, k.luz - d * 5); k.r.setAttribute('fill', k.luz > .02 ? `rgb(${55 + 188 * k.luz | 0},${50 + 177 * k.luz | 0},${42 + 147 * k.luz | 0})` : '#37322a'); }
    const vaiven = Math.sin(t * 2.3) * 5 * teclea * calma, h1 = [IZQ[0] + vaiven * .6 + (TOCA[0] - IZQ[0]) * lleva, IZQ[1] - golpe[0] + (TOCA[1] - IZQ[1]) * lleva - Math.sin(lleva * Math.PI) * 8], h2 = [DER[0] + vaiven * .6 + (SALUDA[0] - DER[0]) * alza + Math.sin(t * 13) * 11 * alza, DER[1] - golpe[1] + (SALUDA[1] - DER[1]) * alza];
    pon(q.m1, { cx: h1[0], cy: h1[1] }); pon(q.m2, { cx: h2[0], cy: h2[1] });
    pon(q.b1, { d: `M163 ${192 + aire} Q${147 - lleva * 8} ${228 - lleva * 24} ${h1[0]} ${h1[1]}` }); pon(q.b2, { d: `M237 ${192 + aire} Q${253 + alza * 30} ${228 - alza * 20} ${h2[0]} ${h2[1]}` });
    q.cuerpo.setAttribute('transform', `translate(0 ${aire})`); q.cabeza.setAttribute('transform', `translate(${mira * 5} ${aire * 1.5 + (teclea ? Math.sin(t * 7) * .8 * calma : 0)}) rotate(${mira * 4 + Math.sin(t * .9) * 1.2} 200 150)`);
    const cierra = t > pestana ? 1 - Math.sin(Math.min(1, (t - pestana) / .16) * Math.PI) * .93 : 1, rie = saludando || t < feliz;
    q.ojos.setAttribute('transform', `translate(${ojo * 9} ${saludando ? 0 : ojo ? 1 : 6})`); q.ojos.setAttribute('opacity', rie ? 0 : 1); q.feliz.setAttribute('opacity', rie ? 1 : 0); for (const o of [q.o1, q.o2]) o.setAttribute('ry', 8.5 * cierra);
    q.brillo.setAttribute('transform', `translate(${-mira * 5} 0)`); const on = tc - .62; pon(q.onda, on > 0 && on < .6 ? { r: on * 42, 'stroke-opacity': 1 - on / .6 } : { r: 0 });
    requestAnimationFrame(cuadro);
  }
  requestAnimationFrame(t => { ultimo = t / 1000; proxToca = ultimo + 5; proxMira = ultimo; pestana = ultimo + 1.5; sigue = ultimo + 3; cuadro(t); });
  caja.addEventListener('click', () => { if (t0 - saluda > 2.6) { saluda = t0; alCambiar(actual()); setTimeout(() => alCambiar(actual()), 2700); } });
  return {
    /** Se llama cada segundo con las operaciones y sus ganancias de ese instante. */
    poner(nuevas) { const m = actual()?.m; ap = nuevas; const i = ap.findIndex(a => a.m === m); if (i >= 0) cual = i; const a = actual(); if (a) traer(a.m); pantalla(); return a; },
    festejar() { feliz = t0 + 6; },
    saludando: () => performance.now() / 1000 - saluda < 2.6,
  };
}
