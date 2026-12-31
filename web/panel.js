// Pinta el panel. Lee lo que el bot dejo en estado/ y config.json; nunca escribe ni decide nada.
import * as K from './cuentas.js';
import * as X from './explica.js';
import * as I from './ia.js';
import { enVivo, historia } from './precios.js';
import { SERIE, principal, velas, caidas, chispa, riel } from './graficas.js';

const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const { esc, num, pc, precio, cls, nombre, corto, dia, hora, rato, plata } = K, ahora = () => Date.now() / 1000;
let cfg = null, e = null, s = null, mer = null, ex = null, gra = null, ia = null, falla = '';      // config, estado, salud, mercado, examen y cuentas grandes e IA principal
let con = 200; try { con = K.monto(localStorage.getItem('monto')) || 200; } catch { /* sin permiso para recordar */ }      // con cuanto hacer la cuenta en dinero
let k = 'reglas', elegida = 'BTC-USD', todas = false, S = null;  // lo que elegiste ver
const vivos = {}; let tVivo = 0;

/* ---- leer los datos ---- */
async function leer(n) {                       // null = el archivo todavia no existe
  const r = await fetch(`${n}?t=${Math.floor(Date.now() / 60000)}`, { cache: 'no-store' });
  if (r.status === 404) return null;
  if (!r.ok) throw new Error(n + ' ' + r.status);
  return r.json();
}
async function traer() {
  try {
    const x = await Promise.all(['config.json', 'estado/estado.json', 'estado/salud.json', 'estado/mercado.json', 'estado/examen.json', 'estado/grandes.json', 'estado/principal.json'].map(leer));
    const nuevo = JSON.stringify([x[1]?.revisado, x[2]?.t, x[1]?.opiniones?.length, x[4]?.t, x[5]?.t, x[6]?.revisado]) !== JSON.stringify([e?.revisado, s?.t, e?.opiniones?.length, ex?.t, gra?.t, ia?.revisado]) || !cfg || falla;
    [cfg, e, s, mer, ex, gra, ia] = x; falla = '';
    if (e && e.revisado > tVivo) { for (const m in vivos) delete vivos[m]; tVivo = 0; }    // lo guardado es mas nuevo
    return nuevo;
  } catch (err) { console.warn('No pude leer los datos:', err.message); const antes = falla; falla = 'No pude leer los datos del bot. Revisa tu conexión; reintento solo.'; return !antes; }
}

/* ---- atajos ---- */
const c = () => e.carteras[k], abiertas = () => K.abiertas(c(), vivos), fin = () => S.at(-1);
const V = m => { const v = mer?.monedas?.[m]?.velas; return v ? K.velasCon(v, vivos[m], tVivo) : null; };
const px = m => vivos[m] ?? V(m)?.at(-1)[4] ?? null;
const R = () => K.reglasDe(e, cfg, k), nivel = m => { const z = mer?.monedas?.[m]; return k === 'rapida' && z?.rapida || z; };      // maximo y promedio con los dias de esta alcancia
const boton = x => `<button class="explicame" data-x="${esc(x)}" aria-haspopup="dialog">Explícame</button>`;
const luces = (p, n = 50) => `<div class="luces" aria-hidden="true">${Array.from({ length: n }, (_, i) => `<i${i < p * n ? ' class="on"' : ''}></i>`).join('')}</div>`;
const pon = (q, h) => { const x = $(q); if (x.dataset.h !== h) { x.innerHTML = h; x.dataset.h = h; } };   // no toca lo que no cambio
const di = (q, t) => { const x = $(q); if (x.textContent !== t) x.textContent = t; };

/* ---- la portada: cuatro preguntas, cuatro respuestas ---- */
const tarjeta = (id, grande, chico, clase = '') => { const d = $('#i-' + id); d.querySelector('.gr').className = 'gr ' + clase; di(`#i-${id} .gr`, grande); di(`#i-${id} .gr + p`, chico); };
const redonda = x => plata(x).replace(/,00$/, '');
function resultado(q) { return { r: K.valor(e.carteras[q], vivos) - 1, h: K.hold(e, cfg, vivos, q) }; }
const deAhora = q => { const antes = k; k = q; const a = X.ahora(e, cfg, q, { filas: Object.keys(mer?.monedas || {}).filter(m => cfg.monedas.includes(m)).map(m => ({ m, u: px(m), maximo: nivel(m).maximo, tendencia: nivel(m).tendencia })), precioDe: (m, p) => vivos[m] ?? p.ultimo, t: ahora(), g: gra }); k = antes; return a; };
function portada() {
  const p = I.portada(ia, cfg?.principal, vivos, con, ahora());
  for (const q of ['hoy', 'segura', 'vio', 'hace']) tarjeta(q, p ? p[q].b : 'Sin datos', p ? p[q].x : falla ? '' : 'Aparece cuando la IA haga su primer análisis.', p?.[q].clase || '');
  di('#vio-t', p?.vio.t || '¿Qué vio?'); pon('#vio', (p?.vio.lista || []).map(f => `<li><b class="${f.empuja}">${f.empuja === 'sube' ? 'Sube' : 'Baja'}</b><span>${esc(f.nombre)}</span></li>`).join(''));
}
function pintaIA() {
  pon('#v-ia', I.vista(ia, cfg?.principal, vivos, con, ahora()));
}
function tabla() {
  pon('#tabla', `<table><thead><tr><th scope="col">Alcancía</th><th scope="col">Lleva</th><th scope="col">Con ${redonda(con)}<br>tendrías</th><th scope="col">Bitcoin en<br>ese tiempo</th></tr></thead><tbody>${K.ALC.filter(([q]) => e.carteras[q]).map(([q, n, t]) => { const { r, h } = resultado(q), c = Object.keys(e.carteras[q].posiciones).length; return `<tr><th scope="row"><button data-k="${q}" aria-pressed="${q === k}">${n}</button><small><span class="de">${t} </span>${q === 'grandes' ? 'Sin examen con el pasado. ' : ''}Desde el ${dia(K.inicio(e, q).t + K.SEG)}, ${c ? `${c} ${c === 1 ? 'compra abierta' : 'compras abiertas'}` : 'sin compras abiertas'}.</small></th><td class="${cls(r)}">${pc(r)}</td><td>${plata(con * (1 + r))}</td><td class="ten">${pc(h)}</td></tr>`; }).join('')}</tbody></table>`);
}
function pintaGente() {
  const G = cfg.grandes, L = gra?.lista, nota = `Esta alcancía no tiene examen con el pasado: no hay forma honesta de saber qué cuentas habría elegido antes. Es un experimento desde cero.`;
  if (!L) { pon('#gente', `<h2>Qué hacen los grandes</h2><p class="nota">${nota}</p><p class="vacio">${X.grandes(gra, cfg, ahora()).espera}</p>`); return; }
  const f = Object.entries(gra.conteo || {}).sort((a, b) => b[1].alza - a[1].alza || b[1].baja - a[1].baja);
  pon('#gente', `<h2>Qué hacen los grandes</h2><p class="nota">${nota}</p><p class="nota">Lee Hyperliquid, que es público, sin cuenta y sin enviar órdenes. Compra con ${G.comprar_con} de ${G.cuentas} a la subida y ${G.comprar_nuevas} que entraron hace poco. Última lectura: ${dia(gra.t)}, ${hora(gra.t)}.${gra.falla_t ? ' <b class="baja">La lectura más reciente falló: no compra hasta que vuelva.</b>' : ''}</p>
    <table><thead><tr><th scope="col">Moneda</th><th scope="col">A la<br>subida</th><th scope="col">A la<br>bajada</th><th scope="col">Entraron<br>en 24 h</th></tr></thead><tbody>${f.map(([m, z]) => `<tr><th scope="row">${esc(nombre(m))}</th><td class="${z.alza >= G.comprar_con ? 'sube' : ''}">${z.alza} de ${G.cuentas}</td><td>${z.baja}</td><td>${z.nuevas}</td></tr>`).join('')}</tbody></table>
    <details><summary>Ver las ${L.cuentas.length} cuentas elegidas el ${dia(L.t)}</summary><p class="nota">De ${L.candidatas} que pasaron el primer filtro. Hay cinco de cada nivel de ganancia del mes, para no quedarse solo con las primeras. Cambia una vez por semana.</p><table><thead><tr><th scope="col">Cuenta</th><th scope="col">Tiene</th><th scope="col">Ganó en<br>el mes</th><th scope="col">Deuda</th></tr></thead><tbody>${L.cuentas.map(z => `<tr><th scope="row">${esc(String(z.cuenta).slice(0, 8))}…</th><td>$${num(z.valor / 1e6)} M</td><td>${pc(z.rinde_mes)}</td><td>${num(z.deuda)} veces</td></tr>`).join('')}</tbody></table></details>`);
}
function pintaMeta() {
  const { r } = resultado('reglas'), v = Math.max(...(ex?.filas || []).map(x => 1 + x.bot), 0);
  pon('#meta', `<h2>La meta</h2><div class="d">$50 → $10.000</div><p>Multiplicar por 200 lo depositado, algún día y con dinero real.</p><p class="nota">Hoy la alcancía principal va en ${num(1 + r, 2)} veces.${v ? ` En su mejor examen con el pasado llegó a ${num(v, 1)} veces, en varios años.` : ''} Está muy lejos y nadie puede prometerlo. No se sube el riesgo para llegar antes: así se pierde todo.</p>`);
}

/* ---- estado del bot: siempre a la vista ---- */
function pintaSalud() {
  const h = falla && !cfg ? { k: 'error', b: 'Sin conexión', x: '' } : K.salud(e, s, ahora()), x = $('#est');
  x.dataset.k = h.k; pon('#est', `<b>${h.b}</b>${h.x ? ', ' + esc(h.x) : ''}`);
  const ll = e && K.claves(e, ahora()), aviso = [falla || h.detalle, ll?.t].filter(Boolean).map(t => t.replace(/([^.])$/, '$1.')).join(' ');
  for (const q of ['#aviso', '#i-aviso']) { $(q).hidden = !aviso; di(q, aviso); $(q).classList.toggle('leve', !falla && !h.detalle && !ll?.grave); }
}

/** Si no hay nada comprado: las monedas que estan mas cerca de una señal. */
function cercanas() {
  if (k === 'grandes') return '';
  const f = Object.keys(mer?.monedas || {}).map(m => [m, nivel(m)]).map(([m, z]) => ({ m, d: Math.max(0, 1 - px(m) / z.maximo), bien: px(m) > z.tendencia })).sort((a, b) => a.d - b.d).slice(0, 4);
  return f.length ? `<ul class="cerca">${f.map(z => `<li><span>${esc(nombre(z.m))}</span><span>${z.d ? `a ${num(z.d * 100)}% de su máximo` : 'rompe su máximo'}${z.bien ? '' : ', aún bajo su promedio'}</span></li>`).join('')}</ul>` : '';
}

/* ---- lo que cambia con cada precio ---- */
function vivo() {
  if (!e) return;
  S = K.serie(e, cfg, vivos, tVivo, k);
  const f = fin(), r = f[k], h = f.hold;
  di('#tot', pc(r)); di('#frase', K.frase(r, h)); di('#cual', SERIE[k]); di('#din', `${plata(r * con, true)} con ${redonda(con)}`); portada(); tira(); tabla(); pintaMeta(); $('#tot').classList.toggle('baja', r < -5e-4);
  const v = $('#vivo'), alDia = ahora() - tVivo < 60; v.hidden = false; v.classList.toggle('si', alDia);
  di('#vivo', alDia ? 'Precios en vivo' : `Precios de las ${hora(tVivo || e.revisado)}${ahora() - (tVivo || e.revisado) > 86400 ? ' del ' + dia(tVivo || e.revisado) : ''}`);
  $('#principal').setAttribute('aria-label', `Resultado en el tiempo. ${[k, 'hold'].map(q => SERIE[q] + ' ' + pc(f[q])).join(', ')}.`);
  const pu = K.puerta(c(), r, h, cfg, K.vuelta(e, k), e.ultimo), vu = K.vuelta(e, k), n = pu.filter(p => p.ok).length;
  pon('#puerta', pu.map(z => `<li class="p"><div><b>${z.n}</b><span>${z.v}</span></div>${luces(z.ok ? 1 : z.p)}<span class="${z.ok ? 'ok' : ''}">${z.ok ? 'Cumple' : 'Falta'}</span></li>`).join(''));
  di('#puerta-n', `${SERIE[k]}: cumple ${n} de ${pu.length}. ${vu === 2 ? 'Segunda vuelta: ya llegó una vez y lo repite desde cero. ' : ''}${n < pu.length ? 'Sigue con dinero de mentira.' : vu === 2 ? 'Todas cumplidas dos veces; la decisión es tuya.' : 'Ahora empieza de cero y debe repetirlo.'}`);
  const ab = abiertas();
  // la lista se arma una vez y despues solo cambian los numeros: asi un toque nunca se pierde
  pon('#ab', ab.length ? ab.map(p => `<div class="pos" data-m="${esc(p.m)}"><b>${esc(nombre(p.m))}<small>desde el ${dia(p.t)}</small></b><span class="tr"></span><div class="med"></div><span class="res"></span>${boton('c:' + p.m)}</div>`).join('')
    : `<p class="vacio">Nada comprado ahora. ${k === 'ia' && !e.hay_clave ? 'Esta alcancía no compra hasta que guardes la clave de Gemini.' : k === 'grandes' ? 'Espera a que varios grandes entren a la vez en una moneda.' : 'Espera a que una moneda rompa su máximo a favor de la tendencia.'}</p>${cercanas()}`);
  for (const p of ab) {
    const d = [...$('#ab').children].find(x => x.dataset.m === p.m), v = V(p.m), tr = v?.filter(x => x[0] >= p.t - K.SEG).map(x => x[4]) || [], r = d.querySelector('.res');
    d.querySelector('.tr').innerHTML = chispa(tr.length > 3 ? tr : (v || []).slice(-20).map(x => x[4]), 150, 44);
    d.querySelector('.med').innerHTML = `${riel(p)}<div class="rot"><span>${p.abajo > 0 ? `Freno ${precio(p.f)}, ${num(p.abajo * 100)}% abajo` : `Bajo el freno de ${precio(p.f)}: si cierra así, vende`}</span><span>Ahora ${precio(p.u)}</span></div>`;
    r.className = 'res ' + cls(p.cambio); r.textContent = pc(p.cambio);
  }
  pintaAhora();
  const lista = [...new Set([...ab.map(p => p.m), ...cfg.monedas])].filter(m => px(m)).slice(0, 5);
  pon('#viv', lista.map(m => { const v = V(m), d = v && K.cambio(v, 1); return `<div><dt>${esc(nombre(m))}</dt><dd>${precio(px(m))}</dd><dd class="${d == null ? '' : cls(d)}">${d == null ? '' : pc(d)}</dd></div>`; }).join(''));
  G.dib(); pintaIA();
  const vista = document.body.dataset.v;
  if (vista === 'metricas') pintaMetricas();
  if (vista === 'mercados') pintaMercados();
}

/* ---- lo que cambia con cada turno ---- */
function fijo() {
  document.body.classList.toggle('sin', !e);
  pintaSalud(); pintaAprender(); portada(); di('#marca', cfg?.nombre || 'Mathias Jr.'); document.title = cfg?.nombre || 'Mathias Jr.';
  if (!e) {
    di('#tot', falla ? 'Sin conexión' : 'Aún sin datos'); di('#frase', falla ? '' : 'El primer resultado aparece cuando termine el primer turno.');
    for (const q of ['#v-metricas', '#v-mercados']) pon(q, '<p class="vacio ancha">Aún no hay datos. Aparecen cuando termine el primer turno.</p>');
    di('#pie', ''); pintaIA(); G.dib(); return;
  }
  const cer = K.cerradas(c()).reverse(), n = todas ? 60 : 6;
  di('#ul-n', cer.length ? 'La más nueva primero' : '');
  pon('#ul', cer.slice(0, n).map(o => `<article class="p"><span>${esc(nombre(o.m))}</span><b class="${cls(o.r)}">${pc(o.r)}</b><small>${esc(K.porque(o.motivo))}<br>${dia(o.a)} a ${dia(o.z)}</small>${boton('v:' + o.i)}</article>`).join('') || '<p class="vacio ancha">Todavía no ha cerrado ninguna operación.</p>');
  const mas = $('#ul-mas'); mas.hidden = cer.length <= 6; di('#ul-mas', todas ? 'Ver menos' : `Ver más (${cer.length} en total)`);
  pintaExamen(); pintaGente();
  // los agentes: su texto entra siempre como texto, nunca como codigo
  const op = e.opiniones.slice(-3).reverse(), pen = e.pendientes.map(p => nombre(p.moneda)), notas = [];
  if (!e.hay_clave) notas.push('Falta la clave de Gemini: los agentes no opinan y siguen solo las reglas.');
  if (pen.length && e.hay_clave) notas.push(`Esperando opinión: ${pen.join(', ')}.`);
  if (e.falla_ia_t && ahora() - e.falla_ia_t < 86400) notas.push(`La IA no respondió hace ${rato(ahora() - e.falla_ia_t)}. Sin respuesta no se compra.`);
  $('#op-n').hidden = !notas.length; di('#op-n', notas.join(' '));
  const lista = $('#op'); lista.replaceChildren(...op.map(o => {
    const li = document.createElement('li'), a = document.createElement('div'), t = document.createElement('p'), razon = K.limpio(o.razon) || 'No dejaron explicación.';
    const uno = document.createElement('span'), dos = document.createElement('span'); a.className = 'a'; uno.textContent = nombre(o.moneda); dos.textContent = K.voto(o.voto); if (!o.compro) dos.className = 'ten';
    a.append(uno, dos); t.textContent = razon; t.className = 'razon'; const pie = document.createElement('small'); pie.textContent = `${dia(o.t)}. ${o.compro ? 'Compró.' : 'No compró.'}`; li.append(a, t); const llave = o.compro ? comprada(o) : 'o:' + e.opiniones.indexOf(o), botones = document.createElement('span'); const baj = document.createElement('div'); baj.className = 'bajo';
    if (razon.length > 170) { const b = document.createElement('button'); b.className = 'leer'; b.textContent = 'Leer todo'; b.setAttribute('aria-expanded', 'false'); b.onclick = () => { const x = t.classList.toggle('abierto'); b.textContent = x ? 'Leer menos' : 'Leer todo'; b.setAttribute('aria-expanded', x); }; botones.append(b); }
    if (llave) { const b = document.createElement('button'); b.className = 'explicame'; b.dataset.x = llave; b.setAttribute('aria-haspopup', 'dialog'); b.textContent = 'Explícame'; botones.append(b); }
    baj.append(pie, botones); li.append(baj); return li;
  }));
  if (!op.length) { const li = document.createElement('li'); li.className = 'vacio'; li.textContent = e.hay_clave ? 'Aún no opinan. Los llama solo cuando las reglas encuentran una compra.' : 'Aún no hay opiniones.'; lista.append(li); }
  // que aprende
  const x = e.copia, ap = e.aprendizaje.slice(-4).reverse(); let h = '';
  if (x) {
    const [t, u] = K.REGLA[x.cambio] || [x.cambio, ''], q = v => String(v).replace('.', ','), d = Math.max(0, Math.floor((e.revisado - x.cartera.desde) / 86400)), o = x.cartera.cerradas.length, g = cfg.copia;
    h = `<div class="duelo"><div class="d"><s>${esc(q(x.antes))}</s> → ${esc(q(x.despues))}</div><div><span>${esc(t)}, a prueba en una copia</span>${luces(Math.min(1, d / g.dias_minimos, o / g.operaciones_minimas))}<small>Día ${d} de ${g.dias_minimos}, ${o} de ${g.operaciones_minimas} operaciones</small></div></div>
      <p class="nota">En ${esc(u)}. Desde que empezó la prueba: la copia va ${pc(x.cartera.valor - 1)}, las reglas de ahora ${pc(e.carteras.reglas.valor / x.base - 1)}. Solo cambia si gana al final.</p>`;
  } else h = '<p class="nota" style="margin-top:14px">No hay ningún cambio a prueba. Revisa una vez por semana y solo prueba lo que habría sido mejor en el pasado.</p>';
  pon('#ap', h + `<ul class="li">${ap.map(a => `<li><p>${esc(a.texto)} <small>${dia(a.t)}</small></p></li>`).join('') || '<li class="vacio">Todavía no ha aprendido nada.</li>'}</ul>`);
  di('#pie', `Última revisión: ${dia(e.revisado)}, ${hora(e.revisado)} (hora de Ecuador). Precios públicos de Coinbase. Es una práctica con dinero de mentira, no un consejo de inversión.`);
  $$('[data-k]').forEach(b => b.setAttribute('aria-pressed', b.dataset.k === k));
  vivo();
}

/* ---- aprender: que hace ahora, "Explicame" y el diccionario ---- */
const pasosHtml = p => p.map(([a, b]) => `<li><h3>${esc(a)}</h3><p>${esc(b)}</p></li>`).join(''), cienHtml = t => `<div class="cien"><h3>Con $100</h3><p>${esc(t)}</p></div>`;
const comprada = o => {                       // la compra que salio de esta opinion: abierta o ya vendida
  const a = e.carteras.ia, t = o.t_senal ?? o.t - 2 * 86400, p = a.posiciones[o.moneda];
  if (p && p.t >= t) return 'ia:c:' + o.moneda;
  const i = a.cerradas.findIndex(x => x.moneda === o.moneda && x.abre >= t); return i < 0 ? null : 'ia:v:' + i;
};
function pintaAhora() {
  const a = deAhora(k);
  if (!$('#hechos')) $('#ahora').innerHTML = '<h2>Qué está haciendo ahora</h2><ul class="hechos" id="hechos"></ul><ul class="pasos" id="ahora-p"></ul><div id="ahora-c"></div>';
  $('#hechos').hidden = !a.hechos.length;
  pon('#hechos', a.hechos.map(h => `<li><span>${esc(h.txt)}<small>${dia(h.t)}, ${hora(h.t)}</small></span>${boton(h.x)}</li>`).join(''));
  pon('#ahora-p', pasosHtml(a.pasos)); pon('#ahora-c', cienHtml(a.cien));
}
const hoja = (t, nota, pasos, cien = '') => {
  $('#x-hoja').innerHTML = `<div class="x-cab"><div><h2 id="x-tit" tabindex="-1">${esc(t)}</h2><p class="nota">${esc(nota)}</p></div><button class="cerrar" aria-label="Cerrar">Cerrar</button></div><ol class="pasos">${pasosHtml(pasos)}</ol>${cien && cienHtml(cien)}<a class="mas" href="#aprender">Ver el mini diccionario</a>`;
  $('#explica').showModal(); $('#x-tit').focus(); $('#explica').scrollTop = 0;
};
function explicar(llave) {
  if (llave.startsWith('p:')) { const x = I.explicar(llave.slice(2), ia, cfg.principal, vivos); if (x) hoja(x.titulo, x.nota, x.pasos, x.cien); return; }
  const cual = /^(ia|o):/.test(llave) ? 'ia' : k, ia = cual === 'ia', [q, ...r] = llave.replace('ia:', '').split(':'), id = r.join(':'), a = e.carteras[cual], de = { cfg, reglas: K.reglasDe(e, cfg, cual), ia };
  const x = q === 'c' ? a.posiciones[id] && X.compra(id, a.posiciones[id], { ...de, u: vivos[id] ?? a.posiciones[id].ultimo }) : q === 'v' ? a.cerradas[id] && X.venta(a.cerradas[id], de)
    : e.opiniones[id] && X.frenada(e.opiniones[id], { ...de, u: px(e.opiniones[id].moneda) ?? e.opiniones[id].sombra?.posiciones[e.opiniones[id].moneda]?.ultimo });
  if (!x) return;
  $('#x-hoja').innerHTML = `<div class="x-cab"><div><h2 id="x-tit" tabindex="-1">${esc(x.titulo)}</h2><p class="nota">${dia(x.fecha)}, alcancía ${SERIE[cual]}. Dinero de mentira.</p></div><button class="cerrar" aria-label="Cerrar">Cerrar</button></div><ol class="pasos">${pasosHtml(x.pasos)}</ol>${cienHtml(x.cien)}<a class="mas" href="#aprender">Ver el mini diccionario</a>`;
  $('#explica').showModal(); $('#x-tit').focus(); $('#explica').scrollTop = 0;
}
function pregunta(q) {
  const x = I.pregunta(q, ia, cfg?.principal, vivos, con, ahora()); hoja(x.titulo, x.nota, x.pasos);
}
document.addEventListener('click', ev => {
  const ir = ev.target.closest('[data-ir]'); if (ir) { elegida = ir.dataset.ir; return; }
  const z = ev.target.closest('[data-q]'); if (z) return pregunta(z.dataset.q);
  const y = ev.target.closest('[data-k]'); if (y) { k = y.dataset.k; todas = false; if (e) fijo(); if (y.closest('#tabla')) scrollTo({ top: 0, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); return; }
  const b = ev.target.closest('[data-x]'); if (b) return explicar(b.dataset.x);
  if (ev.target.closest('.cerrar') || ev.target.id === 'explica' || ev.target.closest('#explica a')) $('#explica').close();
});
function pintaAprender() {
  if (!cfg) return;
  pon('#v-aprender', `<div class="tit ancha"><h2>Mini diccionario</h2><p class="nota">Las seis palabras que más vas a ver aquí.</p></div>${X.diccionario(cfg, e, e && e.carteras.reglas).map(([a, b, d, f]) => `<section class="p voz"><h2>${esc(a)}</h2><p>${esc(b)}</p><p class="como">${esc(d)}</p><p class="tuyo"><span>En tu bot</span>${esc(f)}</p></section>`).join('')}`);
}

/* ---- el examen con el pasado, salga como salga ---- */
function pintaExamen() {
  const tope = cfg.puerta.caida_maxima, f = (k === 'rapida' ? ex?.rapida : ex?.filas) || [];
  if (k === 'grandes') { pon('#examen', '<h2>Examen con el pasado</h2><p>No hay. No existe una forma honesta de saber qué cuentas grandes habría elegido antes, así que esta alcancía se prueba solo hacia adelante.</p>'); return; }
  if (!f.length) { pon('#examen', '<h2>Examen con el pasado</h2><p class="vacio">Todavía no se ha hecho. Aparece después del primer turno.</p>'); return; }
  const peor = Math.max(...f.map(x => x.caida)), mal = peor > tope, con2 = f.every(x => x.alta), anos = z => z.join(' y ').replace(/^1$/, '1 año').replace(/(\d)$/, '$1 años'), pierde = f.filter(x => x.bot < 0).map(x => x.anios), pierde2 = con2 ? f.filter(x => x.alta.bot < 0).map(x => x.anios) : [], peor2 = con2 ? Math.max(...f.map(x => x.alta.caida)) : 0;
  pon('#examen', `<div class="nota-ex"><h2>Examen con el pasado</h2><div class="d ${mal ? 'baja' : ''}">${num(peor * 100)}%</div><p>Peor caída. ${mal ? `<b class="baja">No pasa el tope de ${num(tope * 100, 0)}%.</b>` : `Pasa el tope de ${num(tope * 100, 0)}%.`}</p>
    <p class="nota">${pierde.length ? `Habría perdido dinero empezando hace ${anos(pierde)}. ` : ''}${con2 ? `Con comisión de 0,90%, ${pierde2.length ? `habría perdido empezando hace ${anos(pierde2)}` : 'habría ganado en todos'} y la peor caída sería ${num(peor2 * 100)}%${peor2 > tope ? `: <b class="baja">no pasa el tope de ${num(tope * 100, 0)}%</b>` : ''}. ` : ''}Son las reglas de ${k === 'rapida' ? 'la rápida' : 'hoy'} sobre precios reales, con comisiones y sin agentes. Hecho el ${dia(ex.t)}. No promete nada del futuro.</p></div>
    <table><thead><tr><th scope="col">Empezando<br>hace</th><th scope="col">Bot${con2 ? ' con<br>0,25%' : ''}</th>${con2 ? '<th scope="col">Bot con<br>0,90%</th>' : ''}<th scope="col">Peor<br>caída</th><th scope="col">Compras<br>cerradas</th><th scope="col">Bitcoin<br>sin tocar</th></tr></thead><tbody>${f.map(x => `<tr><th scope="row">${x.anios} ${x.anios === 1 ? 'año' : 'años'}</th><td class="${cls(x.bot)}">${pc(x.bot)}</td>${con2 ? `<td class="${cls(x.alta.bot)}">${pc(x.alta.bot)}</td>` : ''}<td class="${x.caida > tope ? 'baja' : ''}">${num(x.caida * 100)}%</td><td>${x.operaciones}</td><td class="ten">${pc(x.btc)}</td></tr>`).join('')}</tbody></table>`);
}

/* ---- metricas ---- */
let graficaCaidas = null, graficaVelas = null;
function pintaMetricas() {
  const m = K.metricas(c(), vivos), no = 'Sin datos', r = fin()[k], x = (v, f) => v == null ? no : f(v);
  const kp = [['Resultado', pc(r), 'Después de comisiones', cls(r)], ['Peor caída', num(c().caida_maxima * 100) + '%', 'Lo más que bajó desde su punto más alto', c().caida_maxima > 5e-4 ? 'baja' : ''],
    ['Aciertos', x(m.aciertos, v => num(v * 100, 0) + '%'), `${m.gan} ganadas y ${m.per} perdidas`], ['Gana por cada 1 perdido', x(m.factor, v => num(v, 2)), 'Más de 1 es bueno'],
    ['Ganancia media', x(m.mg, pc), 'Cuando acierta', m.mg == null ? '' : 'sube'], ['Pérdida media', x(m.mp, pc), 'Cuando falla', m.mp == null ? '' : 'baja'],
    ['Tiempo por operación', x(m.dias, v => v < 1.5 ? num(v * 24, 0) + ' h' : num(v, 0) + ' días'), 'En promedio'], ['Invertido ahora', num(m.invertido * 100, 0) + '%', 'El resto está en efectivo']];
  if (!$('#caidas')) {
    $('#v-metricas').innerHTML = `<div class="tit ancha"><h2>Métricas</h2><p class="nota" id="met-n"></p></div><div class="kpis" id="kpis"></div>
      <section class="p ancha"><h2>Caídas desde el punto más alto</h2><p class="nota">Bot en línea llena, Bitcoin en puntos.</p><div class="lz" id="caidas" role="img" aria-label="Caídas del bot y de Bitcoin"></div></section>
      <section class="p"><h2>Cada operación, en orden</h2><p class="nota">Hacia arriba ganó, hacia abajo perdió.</p><div id="m-ops"></div></section>
      <section class="p"><h2>Mes a mes</h2><p class="nota">Bot y, debajo, Bitcoin sin tocar.</p><div class="meses" id="m-mes"></div></section>
      <section class="p"><h2>Qué moneda aportó más</h2><p class="nota">Puntos sobre el total, con lo abierto incluido.</p><div class="aporte" id="m-apo"></div></section>`;
    delete $('#v-metricas').dataset.h;
    graficaCaidas = caidas($('#caidas'), () => { if (!e || !S) return null; const t = S.map(f => f.t), a = K.caidas(S, k), b = K.caidas(S, 'hold'); return { bot: t.map((z, i) => [z, a[i]]), btc: t.map((z, i) => [z, b[i]]), tope: cfg.puerta.caida_maxima, t0: t[0], t1: t.at(-1) }; });
  }
  di('#met-n', `De la alcancía ${SERIE[k]}. La cambias en Resumen.`);
  pon('#kpis', kp.map(z => `<div class="kpi"><span>${z[0]}</span><b class="${z[1] === no ? 'nada' : z[3] || ''}">${z[1]}</b><small>${z[2]}</small></div>`).join(''));
  const ult = m.cer.slice(-80), mx = Math.max(...ult.map(o => Math.abs(o.r))), me = K.meses(S, k), mm = Math.max(1e-9, ...me.flatMap(z => [Math.abs(z.r), Math.abs(z.h)])), mo = Math.max(1e-9, ...m.por.map(z => Math.abs(z[1])));
  const barra = (v, t, q = '') => `<i class="${q || cls(v)}" style="${v < 0 ? 'right' : 'left'}:50%;width:${(Math.abs(v) / t * 50).toFixed(1)}%"></i>`;
  pon('#m-ops', ult.length ? `<div class="ops">${ult.map(o => `<i class="${o.r > 0 ? 'sube' : 'baja'}" title="${esc(nombre(o.m))} ${pc(o.r)}, ${dia(o.z)}"><s style="height:${(Math.abs(o.r) / mx * 50).toFixed(1)}%"></s></i>`).join('')}</div><div class="ext"><span>Mejor <b class="${cls(m.mejor)}">${pc(m.mejor)}</b></span><span>Peor <b class="${cls(m.peor)}">${pc(m.peor)}</b></span></div>` : '<p class="vacio">Todavía no ha cerrado ninguna operación.</p>');
  pon('#m-mes', me.map(z => `<div><span>${z.n}</span><u>${barra(z.r, mm)}${barra(z.h, mm, 'btc')}</u><b class="${cls(z.r)}">${pc(z.r)}</b><em>${pc(z.h)}</em></div>`).join(''));
  pon('#m-apo', m.por.map(z => `<div><span>${esc(nombre(z[0]))}</span><u>${barra(z[1], mo)}</u><b class="${cls(z[1])}">${pc(z[1])}</b></div>`).join('') || '<p class="vacio">Todavía no ha comprado nada.</p>');
  graficaCaidas();
}

/* ---- mercados ---- */
const TRES = ['BTC-USD', 'ETH-USD', 'PAXG-USD'], RANGO = { 1: [900, 96], 7: [3600, 168], 30: [21600, 120] }; let rango = 1; const cerca = {};
/** Velas del rango elegido con el precio de ahora; si Coinbase no contesta, las de la ultima revision. */
const vela = (m, r) => { const [seg] = RANGO[r], v = cerca[m + r]; return v ? { V: K.velasCon(v, vivos[m], tVivo, seg), seg } : V(m) ? { V: V(m), seg: K.SEG } : null; };
async function pedirVelas(m, r) { const [seg, n] = RANGO[r], v = await historia(m, seg, n); if (v && cerca[m + r] !== v) { cerca[m + r] = v; if (e) { tira(); if (document.body.dataset.v === 'mercados') pintaMercados(); } } }
const ahoraDe = m => vivos[m] ?? cerca[m + 1]?.at(-1)[4] ?? px(m), en24 = m => { const v = cerca[m + 1]; return v ? ahoraDe(m) / v[0][1] - 1 : V(m) ? K.cambio(V(m), 1) : null; };
const opina = m => { const o = ia?.analisis?.activos[m]; return o ? `<span class="op ${o.direccion}">IA ${o.direccion === 'sube' ? '↑' : '↓'} ${o.seguridad}</span>` : '<span class="op"></span>'; };
const mini = m => { const p = ahoraDe(m), d = en24(m), v = cerca[m + 1]; return `<b>${esc(nombre(m))}</b>${opina(m)}<span class="pr">${p ? precio(p) : 'Sin precio'}</span><span class="${d == null ? '' : cls(d)}">${d == null ? '' : pc(d)}</span>${chispa(v ? [...v.map(z => z[4]), p] : (V(m) || []).slice(-30).map(z => z[4]), 220, 46)}`; };
function tira() { for (const m of TRES) pedirVelas(m, 1); pon('#tira', TRES.map(m => `<a href="#mercados" data-ir="${m}">${mini(m)}</a>`).join('')); }
function pintaBandos() {
  const b = I.bandos(gra, cfg, elegida, ahoraDe(elegida), ahora()), G = cfg.grandes;
  if (!b) { pon('#bandos', `<p class="vacio">${cfg.monedas.includes(elegida) ? 'Todavía no hay lectura.' : `A los grandes no los sigue en ${esc(nombre(elegida))}.`}</p>`); return; }
  const mx = Math.max(1, ...[...b.sube, ...b.baja].map(z => z.d)), $M = x => x >= 1e6 ? `$${num(x / 1e6)} M` : `$${num(x / 1e3, 0)} mil`, suma = l => l.reduce((a, z) => a + z.d, 0), S = suma(b.sube), B = suma(b.baja), nuevas = b.sube.filter(z => z.n).length;
  const lado = (l, k, t) => `<div class="${k}"><h3>${l.length} ${t} <span>${$M(suma(l))}</span></h3><div class="bolas">${l.map(z => { const d = (14 + 62 * Math.sqrt(z.d / mx)).toFixed(0); return `<i class="${z.n ? 'n' : ''}" style="width:${d}px;height:${d}px" title="${$M(z.d)}${z.n ? ', entró o aumentó hoy' : ''}"></i>`; }).join('')}</div></div>`;
  const meta = (n, de, t) => `<div><b class="${n >= de ? 'sube' : ''}">${n}</b><small>${t}, pide ${de}</small></div>`, r = resultado('grandes').r, tieneC = e.carteras.grandes.posiciones[elegida];
  pon('#bandos', `<div class="soga" aria-hidden="true"><i style="width:${(S / (S + B || 1) * 100).toFixed(1)}%"></i></div><div class="lados">${lado(b.sube, 'sube', 'suben')}${lado(b.baja, 'baja', 'bajan')}</div><div class="metas">${meta(b.sube.length, G.comprar_con, 'a que sube')}${meta(nuevas, G.comprar_nuevas, 'nuevas hoy')}<div><b>${b.fuera}</b><small>sin apuesta</small></div><div class="cuando"><b class="${cls(r)}">${plata(r * con, true)}</b><small>lleva la copia, ${tieneC ? 'comprada aquí' : 'sin compra aquí'}</small></div></div>`);
}
function pintaMercados() {
  const ms = Object.keys(mer?.monedas || {}), todasM = [...TRES, ...ms.filter(m => !TRES.includes(m))];
  if (!$('#velas')) {
    $('#v-mercados').innerHTML = `<div class="tres ancha" id="tres" role="group" aria-label="Mercados que analiza la IA"></div>
      <section class="p ancha"><div class="mcab"><h2 id="mnom"></h2><div class="rangos" role="group" aria-label="Tiempo">${[[1, '1 día'], [7, '1 semana'], [30, '1 mes']].map(([d, t]) => `<button data-t="${d}" aria-pressed="${d === rango}">${t}</button>`).join('')}</div></div><div class="mdat" id="mdat"></div><div class="lz" id="velas" role="img"></div><p class="ley" id="ley"></p></section>
      <section class="p ancha"><div class="mcab"><h2>Del precio a la compra</h2><button class="explicame" data-q="flujo" aria-haspopup="dialog">Explícame</button></div><ol class="camino" id="camino"></ol></section>
      <section class="p ancha"><h2 id="b-tit"></h2><div id="bandos"></div></section>
      <section class="p ancha"><h2>Radar</h2><p class="nota" id="radar-n"></p><div class="radar" id="radar"></div></section>`;
    delete $('#v-mercados').dataset.h;
    graficaVelas = velas($('#velas'), () => { if (!e) return null; const v = vela(elegida, rango), r = abiertas().find(p => p.m === elegida); return v && { ...v, q: I.tiene(ia, elegida) || r, ideas: I.ideas(ia, elegida) }; });
    $('#v-mercados').addEventListener('click', ev => { const t = ev.target.closest('[data-t]'), m = ev.target.closest('[data-m3]'); if (t) rango = +t.dataset.t; else if (m) elegida = m.dataset.m3; else return; pintaMercados(); });
  }
  if (!todasM.includes(elegida)) elegida = TRES[0];
  for (const m of TRES) pedirVelas(m, 1); pedirVelas(elegida, rango); if (!TRES.includes(elegida)) pedirVelas(elegida, 1);
  $$('[data-t]').forEach(b => b.setAttribute('aria-pressed', +b.dataset.t === rango));
  if (!$('#tres').children.length) $('#tres').innerHTML = TRES.map(m => `<button data-m3="${m}"></button>`).join('');
  for (const b of $('#tres').children) { const h = mini(b.dataset.m3); if (b.dataset.h !== h) { b.innerHTML = h; b.dataset.h = h; } b.setAttribute('aria-pressed', b.dataset.m3 === elegida); }
  const v = vela(elegida, rango), p = ahoraDe(elegida), d = v && v.V.length > 1 ? p / v.V[0][1] - 1 : null, ab = abiertas(), q = I.tiene(ia, elegida), id = I.ideas(ia, elegida), T = k === 'grandes' ? e.reglas : R();
  di('#mnom', nombre(elegida)); $('#velas').dataset.n = v?.V.length || 0; $('#velas').setAttribute('aria-label', `Precio de ${nombre(elegida)}: ${p ? precio(p) : 'sin datos'}`);
  pon('#mdat', `<b>${p ? precio(p) : 'Sin precio'}</b>${d == null ? '' : `<span class="${cls(d)}">${pc(d)}</span>`}${q ? `<span>${q.lado === 'sube' ? 'Comprada' : 'A la baja'}, versión ${q.n}</span>` : ''}`);
  pon('#ley', id.length ? `<i class="${id.at(-1).sube ? 'sube' : 'baja'}"></i>Lo que la IA cree que viene<i class="viejas"></i>Lo que creía antes` : '');
  const c = cfg.principal && I.camino(ia, cfg.principal, elegida, en24(elegida), rato(K.proxima(ahora()) - ahora())), alto = c ? c.findIndex(z => !z.ok) : -1, esTres = TRES.includes(elegida);
  pon('#camino', !esTres || !c ? '<li class="vacio">La IA no analiza esta moneda. La vigilan las alcancías rivales.</li>' : c.map((z, i) => `<li class="${z.ok ? 'si' : i === alto ? 'alto' : ''}"><span>${z.t}</span><b>${esc(z.b)}</b><small>${esc(z.x)}</small></li>`).join(''));
  di('#b-tit', `Los grandes en ${nombre(elegida)}`); pintaBandos(); graficaVelas();
  if (!ms.length) { di('#radar-n', 'Sin datos por ahora.'); $('#radar').replaceChildren(); return; }
  di('#radar-n', `Qué tan cerca está cada moneda de su máximo de ${num(T.entrada_dias, 0)} días. Ahí compran las rivales.`);
  const filas = ms.map(m => { const v = V(m), z = nivel(m), u = v.at(-1)[4]; return { m, v, u, falta: Math.max(0, 1 - u / z.maximo), rompe: u > z.maximo, bien: u > z.tendencia, w: K.cambio(v, 7), q: ab.some(p => p.m === m) }; });
  const caja = $('#radar'), hay = Object.fromEntries([...caja.children].map(b => [b.dataset.m, b]));
  for (const f of filas) {                    // cada fila se actualiza en su sitio: no se pierde el toque ni el foco
    let b = hay[f.m];
    if (!b) { b = document.createElement('button'); b.dataset.m = f.m; b.onclick = () => { elegida = f.m; pintaMercados(); $('#mnom').scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); }; }
    const txt = f.q ? 'Comprada' : f.rompe ? (f.bien ? 'Rompe su máximo' : 'Lo rompe, sin tendencia') : `A ${num(f.falta * 100)}% de su máximo${f.bien ? '' : ', bajo su promedio'}`;
    const h = `<b>${esc(corto(f.m))}<small>${esc(nombre(f.m))}</small></b>${chispa(f.v.slice(-60).map(z => z[4]))}<span class="pr">${precio(f.u)}</span><span class="sem ${f.w == null ? '' : cls(f.w)}">${f.w == null ? '' : pc(f.w)}<small>7 días</small></span><span class="dist"><u><i style="width:${Math.max(3, 100 - f.falta / .2 * 100).toFixed(0)}%"></i></u><small>${txt}</small></span>`;
    if (b.dataset.h !== h) { b.innerHTML = h; b.dataset.h = h; } b.setAttribute('aria-pressed', f.m === elegida); f.b = b;
  }
  if (!caja.children.length || !caja.matches(':hover,:focus-within')) { const o = filas.sort((a, b) => a.falta - b.falta || b.u / nivel(b.m).maximo - a.u / nivel(a.m).maximo).map(f => f.b); if (o.some((b, i) => caja.children[i] !== b) || caja.children.length !== o.length) caja.replaceChildren(...o); }
}

/* ---- arranque ---- */
const G = principal($('#principal'), () => e && S ? { S, cer: K.cerradas(c()), k } : null);
$('#monto').value = num(con, con % 1 ? 2 : 0); $('#monto').oninput = () => { const v = K.monto($('#monto').value); if (!v) return; con = v; try { localStorage.setItem('monto', v); } catch { /* sin permiso para recordar */ } if (e) vivo(); };
$$('[data-r]').forEach(b => b.onclick = () => { G.rango(+b.dataset.r); $$('[data-r]').forEach(z => z.setAttribute('aria-pressed', z === b)); });
$('#ul-mas').onclick = () => { todas = !todas; fijo(); };
function ver() {
  const h = ['ia', 'resumen', 'metricas', 'mercados', 'aprender'].includes(location.hash.slice(1)) ? location.hash.slice(1) : 'inicio';
  $$('.vista').forEach(v => v.hidden = v.id !== 'v-' + h); document.body.dataset.v = h;
  $$('nav a').forEach(a => a.getAttribute('href') === '#' + h ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  scrollTo(0, 0); if (e) vivo();
}
addEventListener('hashchange', ver); ver();
let conectado = false, cola = 0;
async function refrescar() {
  if (await traer()) fijo(); else pintaSalud();
  if (!conectado && cfg) {
    conectado = true;
    enVivo([...new Set([...cfg.monedas, 'BTC-USD', 'PAXG-USD', ...(e ? Object.values(e.carteras).flatMap(q => Object.keys(q.posiciones)) : [])])], (m, p) => { vivos[m] = p; tVivo = ahora(); cola ||= setTimeout(() => { cola = 0; vivo(); }, 1000); });
  }
}
refrescar();
setInterval(() => { if (!document.hidden) refrescar(); }, 120000);
setInterval(() => { if (!document.hidden) { pintaSalud(); if (e && ahora() - tVivo > 60) vivo(); } }, 30000);
document.addEventListener('visibilitychange', () => { if (!document.hidden) refrescar(); });
