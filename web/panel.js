import * as K from './cuentas.js';
import { curva } from './curva.js';
import { robot } from './robot.js';
const $ = q => document.querySelector(q), ahora = () => Date.now() / 1000;
const pon = (q, t) => { const e = $(q); if (e.textContent !== t) e.textContent = t; };
const el = (n, c, t) => { const e = document.createElement(n); if (c) e.className = c; if (t != null) e.textContent = t; return e; };
let bot = null, vistas = null, c = null, salud = null, examen = null, ctx = null, apr = null, vivos = {}, pintado = 0;

async function leer(n) { const r = await fetch(`estado/${n}?${Math.floor(ahora() / 30)}`); if (!r.ok) throw new Error(n); return r.json(); }
async function cargar() {
  try { const n = await leer('cuenta.json'); if (n.version === 2) c = n; } catch (e) { console.warn('Sin cuenta:', e.message); }
  try { salud = await leer('salud.json'); } catch { /* la primera vez no existe */ }
  try { ctx = await leer('contexto.json'); } catch { /* la primera vez no existe */ }
  try { apr = await leer('aprende_resumen.json'); } catch { /* la primera vez no existe */ }
  if (!examen) try { examen = await leer('examen.json'); esperar(); } catch (e) { console.warn('Sin examen:', e.message); }
  if (c) {
    lista(); ultimos(); dibujar(); mira();
    const n = c.cerradas.length; if (vistas != null && c.cerradas.slice(vistas).some(z => z.neto > 0)) bot.festejar(); vistas = n;      // cerro algo ganando: se alegra
  }
  pintar();
}

function aviso() {
  const a = $('#aviso'), t = ahora(), atraso = c ? t - c.revisado : 0;
  a.textContent = !c ? 'El bot todavía no hace su primer turno.' : c.parado ? 'El bot se detuvo solo porque la cuenta cayó más de lo que nunca cayó en el examen. Hay que revisarlo antes de seguir.'
    : atraso > 3 * 3600 ? `El bot no despierta desde hace ${K.hace(atraso)}. Las operaciones siguen abiertas.` : salud && !salud.ok && salud.seguidas > 1 ? `El bot lleva ${salud.seguidas} horas sin poder leer precios. No opera a ciegas.` : '';
  a.hidden = !a.textContent;
}

function pintar() {
  aviso(); if (!c) { pon('#frase', 'Aquí verás tu dinero en cuanto haga su primer turno.'); return; }
  const t = ahora(), x = K.mirar(c, vivos, t);
  pon('#valor', '$' + K.num(x.valor)); document.title = `$${K.num(x.valor)} Mathias Jr.`;
  for (const [q, v, p] of [['#d-hoy', x.hoy, x.hoyPct], ['#d-total', x.total, x.totalPct]]) { pon(q, `${K.plata(v)} (${K.pct(p)})`); $(q).className = K.clase(v); }
  pon('#t-total', `Desde el ${K.dia(c.inicio)}`); pon('#frase', K.frase(x));
  const s = K.proxima(t) - t, h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60;
  pon('#reloj', c.parado ? '' : `Vuelve a medir las tendencias en ${h ? `${h} h ${m} min` : `${m} min`}, a las ${K.hora(K.proxima(t))}.`);
  const tope = Math.max(1, ...x.operaciones.map(a => Math.abs(a.total)));
  for (const a of x.operaciones) {
    const d = document.querySelector(`#lista [data-m="${a.m}"]`); if (!d) continue;
    const g = d.querySelector('.g'), b = d.querySelector('.soga i'); g.textContent = K.plata(a.total); g.className = 'g ' + K.clase(a.total);
    b.className = a.total >= 0 ? 's' : 'n'; b.style.width = `calc(${(Math.abs(a.total) / tope * 50).toFixed(2)}% - 1px)`;
    d.querySelector('.ahora').textContent = `Entró a ${K.precio(a.entrada)} el ${K.dia(a.t)} a las ${K.hora(a.t)} y ahora está en ${K.precio(a.px)}. Ya descontados ${'$' + K.num(a.costos)} de costos.`;
  }
  decir(bot.poner(x.operaciones)); bien(x);
}

/** La frase de abajo del personaje: que mira en este momento, con el dato real. */
function decir(a) {
  const d = $('#dice'), b = el('b', '', a ? K.NOMBRE[a.m] : ''), nuevo = c.ordenes.at(-1), hace = nuevo ? ahora() - nuevo.t : 1e9;
  if (bot.saludando()) { d.textContent = 'Hola, Matías.'; return; }
  if (c.parado) { d.textContent = 'Detenido. Espera que lo revises.'; return; }
  if (!a) { d.textContent = 'Buscando una tendencia que valga la pena.'; return; }
  d.replaceChildren('Vigila ', b, Math.abs(a.total) < .005 ? ', recién abierta' : `, va ${a.total > 0 ? 'ganando' : 'perdiendo'} $${K.num(a.total)}`, hace < 1800 ? `. Última orden hace ${K.hace(hace)}.` : '.');
}

function lista() {
  const x = K.mirar(c, vivos, ahora()), l = $('#lista'), abiertas = new Set([...l.querySelectorAll('[open]')].map(d => d.dataset.m));
  l.replaceChildren(...(x.operaciones.length ? x.operaciones.map(a => {
    const d = el('details'), s = el('summary'), m = el('span', 'm', K.NOMBRE[a.m] + ' '), b = el('span', 'soga'), q = el('div', 'porque');
    d.dataset.m = a.m; d.open = abiertas.has(a.m); m.append(el('span', '', `a que ${a.sube ? 'sube' : 'baja'}, $${K.num(a.puso, 0)}`)); b.append(el('i')); s.append(m, el('span', 'g'), b, el('span', 'freno', a.freno ? `Freno en ${K.precio(a.freno)}${a.persigue ? ', ya asegura ganancia' : ''}` : 'Freno: en la próxima revisión'));
    q.append(el('p', '', K.porque(a, c.senal[a.m])), el('p', 'ahora'), el('p', '', K.freno(a))); d.append(s, q); return d;
  }) : [el('p', 'vacio', 'Ninguna por ahora. Se abren cuando una tendencia alcanza para una orden de $10, el mínimo del mercado.')]));
}

function ultimos() {
  const o = c.ordenes.filter(x => x.que === 'abre' || x.que === 'cierra').slice(-5).reverse();
  $('#ultimos').replaceChildren(...(o.length ? o.map(x => {
    const li = el('li'), t = el('time', '', `${K.dia(x.t)}, ${K.hora(x.t)}`), q = el('span', '', x.que === 'abre' ? `Abrió ${K.NOMBRE[x.moneda]}, a que ${x.lado}` : `Cerró ${K.NOMBRE[x.moneda]}${x.porque === 'freno' ? ', tocó el freno' : ''}`);
    li.append(t, q, x.que === 'abre' ? el('b', '', '$' + K.num(x.dolares)) : el('b', K.clase(x.neto), K.plata(x.neto))); return li;
  }) : [el('li', '', 'Todavía nada.')]));
}

/** Noticias y cuentas grandes: un dato mas, en tres lineas como mucho. */
function mira() {
  const f = (c.filtradas || []).at(-1), x = K.tambien(ctx, ahora(), apr);
  if (f && ahora() - f.t < 86400) x.unshift([`No abrió ${K.NOMBRE[f.moneda]} a que ${f.lado}.`, `Lo frenó: ${f.porque}.`]);
  $('#mira').replaceChildren(...x.slice(0, 4).map(([a, b]) => { const l = el('li', '', a); l.append(el('small', '', b)); return l; }));
}

function bien(x) {
  const e = examen || {}, f = [
    ['Ya ganado o perdido', K.plata(x.sumaCerradas), `En ${x.cerradas} operaciones cerradas. Lo abierto va ${K.plata(x.abiertas)} y puede cambiar.`, K.clase(x.sumaCerradas)],
    ['Acertó', x.cerradas ? `${x.ganadas} de ${x.cerradas}` : 'Sin datos', `Lo normal es ${e.aciertos ?? 29} de cada 100: pierde poco y gana mucho.`],
    ['Costos', '$' + K.num(x.costos), 'Comisiones y mantener operaciones. Ya descontados.'],
    ['Peor caída', K.num(x.caida * 100, 1) + ' %', `En el examen llegó a ${K.num(e.caida ?? 20, 0)} %. Si la pasa, algo cambió.`]];
  const d = $('#bien'); if (!d.children.length) d.append(...f.map(() => { const v = el('div'); v.append(el('dt'), el('dd'), el('small')); return v; }));
  f.forEach(([a, b, s, k], i) => { const v = d.children[i].children; v[0].textContent = a; v[1].textContent = b; v[1].className = k || ''; v[2].textContent = s; });
}

function dibujar() {
  const h = c.historia, b0 = h[0]?.[2], p = h.map(x => [x[0], x[1]]);
  curva($('#curva'), p, h.filter(x => x[2] && b0).map(x => [x[0], c.dinero * x[2] / b0]), c.dinero, K, innerWidth > 959 ? 170 : 190);
}

function esperar() {
  const e = examen, v = e.final;
  pon('#ex-frase', `Con esta misma regla, $${K.num(e.dinero, 0)} de abril de 2021 serían $${K.num(v, 0)} a fines de 2026. Con Bitcoin quieto, $${K.num(e.btc_final, 0)}.`);
  const btc = e.curva_btc || []; curva($('#ex-curva'), e.curva, btc, e.dinero, K, innerWidth > 959 ? 280 : 210, true);
  pon('#ex-nota', `Son precios reales de 10 monedas, con comisiones incluidas. Es un examen, no una promesa: se eligió la regla mirando parte de ese pasado, y en la vida real suele rendir menos. Con otros grupos de 10 monedas al azar, el del medio ganó solo ${e.azar_anual ?? 4} % al año. Para planificar, cuenta con entre ${e.azar_anual ?? 4} y ${K.num(e.anual / 2, 0)} %. El freno bajó la peor caída de ${K.num(e.sin_freno?.caida ?? 28, 0)} a ${K.num(e.caida, 0)} %.`);
  const t = el('table'), cab = el('tr'); cab.append(el('th', '', 'Año'), el('th', '', 'Mathias Jr.'), el('th', '', 'Bitcoin quieto')); t.append(cab);
  for (const y in e.por_anio) { const f = el('tr'), a = e.por_anio[y], b = e.btc_por_anio[y]; f.append(el('td', '', y === '2021' ? '2021, desde abril' : y), el('td', K.clase(Math.round(a)), K.pct(a / 100, 0)), el('td', '', K.pct(b / 100, 0))); t.append(f); }
  $('#anios').replaceChildren(t);
  $('#normal').replaceChildren(...[`Falla más de lo que acierta: ${100 - e.aciertos} de cada 100 operaciones pierden. Pero cuando gana saca $${K.num(e.gana)} en promedio y cuando pierde deja $${K.num(-e.pierde)}.`,
    `${100 - e.meses_buenos} de cada 100 meses terminan perdiendo.`, `Su peor racha bajó la cuenta ${K.num(e.caida, 0)} % y llegó a pasar ${Math.round(e.sin_maximo / 30.4)} meses sin superar su mejor momento.`,
    `Mirando 12 meses seguidos, ganó ${e.anios_12m_buenos} de cada 100 veces.`].map(x => el('li', '', x)));
  calcular();
}
function calcular() {
  const e = examen, m = Math.min(1e7, parseInt($('#monto').value.replace(/\D/g, ''), 10) || 0), r = e.anual / 100;
  $('#calculo').replaceChildren(...[['En un año, si repite el examen', K.plata(m * r), 'gana'], [`En un año, con monedas al azar (${e.azar_anual ?? 4} %)`, K.plata(m * (e.azar_anual ?? 4) / 100), 'gana'], ['En su peor racha habrías visto', K.plata(-m * e.caida / 100), 'pierde']].map(([a, b, k]) => { const d = el('div'); d.append(el('dt', '', a), el('dd', k, b)); return d; }));
}

/** Precios en vivo: solo mueven la pantalla. El bot opera con los suyos. */
function enVivo() {
  let ws = null, fallas = 0, espera = 0;
  const llegan = mids => { for (const m in K.NOMBRE) { const p = Number(mids?.[m]); if (p > 0) vivos[m] = p; } if (ahora() - pintado > .9) { pintado = ahora(); pintar(); } document.body.dataset.vivo = 'si'; };
  async function preguntar() { try { const r = await fetch('https://api.hyperliquid.xyz/info', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{"type":"allMids"}' }); if (r.ok) llegan(await r.json()); } catch { /* se intenta otra vez */ } }
  function abrir() {
    clearTimeout(espera); if (document.hidden || ws) return;
    const s = ws = new WebSocket('wss://api.hyperliquid.xyz/ws');
    s.onopen = () => s.send('{"method":"subscribe","subscription":{"type":"allMids"}}');
    s.onmessage = ev => { try { const d = JSON.parse(ev.data); if (d.channel === 'allMids') { fallas = 0; llegan(d.data.mids); } } catch { /* mensaje roto */ } };
    s.onclose = () => { if (ws !== s) return; ws = null; if (document.hidden) return; fallas++; preguntar(); espera = setTimeout(abrir, Math.min(60000, 4000 * fallas)); };
  }
  document.addEventListener('visibilitychange', () => { if (document.hidden) { clearTimeout(espera); const s = ws; ws = null; s?.close(); } else { abrir(); cargar(); } });
  abrir();
}

function pagina() {
  const v = location.hash === '#esperar' ? 'esperar' : 'hoy';
  for (const q of ['hoy', 'esperar']) { $('#' + q).hidden = q !== v; $(`nav a[href="#${q}"]`).toggleAttribute('aria-current', q === v); }
  scrollTo(0, 0); if (v === 'esperar' && examen) esperar(); else if (c) dibujar();
}
addEventListener('hashchange', pagina); let ancho = innerWidth; addEventListener('resize', () => { if (innerWidth !== ancho) { ancho = innerWidth; pagina(); } });
$('#monto').addEventListener('input', calcular);
bot = robot($('#robot'), K, a => { if (c) decir(a); });
await cargar(); pagina(); enVivo(); setInterval(pintar, 1000); setInterval(cargar, 120000);
