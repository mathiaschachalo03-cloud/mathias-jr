// La IA principal en palabras simples. Todo sale de estado/principal.json; si falta un dato, lo dice. No decide nada.
// Los textos de la IA se tratan siempre como texto: pasan por esc() antes de llegar a la pagina.
import { esc, num, pc, precio, cls, nombre, dia, hora, rato, plata } from './cuentas.js';

export const VERSIONES = [['atrevida', 'Atrevida', 'La IA de antes. Compra desde 55 de seguridad.']];
const NOMBRE = Object.fromEntries(VERSIONES.map(v => [v[0], v[1]])), QUE = { precio: 'Precio', volumen: 'Cuánto se compra y vende', deuda: 'Apuestas con deuda', grandes: 'Cuentas grandes', tasas: 'Intereses en EE. UU.', inflacion: 'Inflación', dolar: 'El dólar', noticias: 'Noticias' };
const POR = { freno: 'Saltó el freno', cambio: 'La IA cambió de idea', meta: 'Llegó a su meta', plazo: 'Se cumplió el plazo' }, DIA = 86400;
const gano = x => Math.abs(x) < 5e-5 ? 'quedó igual' : x > 0 ? 'ganó' : 'perdió', por = (x, d = 1) => num(x * 100, d) + '%', punto = t => /[.!?…]$/.test(t) ? t : t + '.';
const fecha = t => new Date((t - 5 * 3600) * 1000).toISOString().slice(0, 10);      // dia de Ecuador
const menos = c => Object.keys(c).sort((a, b) => a - b);                           // las dos comisiones, la mas baja primero

const vale = (p, c, x) => p.lado === 'sube' ? p.c[c].cantidad * x : Math.max(0, p.c[c].cantidad * (2 * p.entrada - x) - p.c[c].mantener);
export const valor = (v, c, vivos) => v.libros[c].efectivo + Object.entries(v.posiciones).reduce((a, [m, p]) => a + vale(p, c, vivos[m] ?? p.ultimo), 0);
/** Lo ganado hoy y desde el inicio, como parte de lo que se puso al empezar. Con cada comision. */
export function cuenta(s, k, vivos, t) {
  const v = s.versiones[k], mismo = s.dia === fecha(t);
  return menos(v.libros).map(c => { const x = valor(v, c, vivos), l = v.libros[c]; return { c: +c, total: x - 1, hoy: x - (mismo ? l.hoy : l.valor), caida: l.caida_maxima }; });
}
/** La prediccion de la que la IA esta mas segura. */
export const fuerte = s => Object.entries(s?.analisis?.activos || {}).sort((a, b) => b[1].seguridad - a[1].seguridad)[0];
export const enPalabras = n => n < 55 ? 'Es casi como lanzar una moneda. Con tan poca seguridad no compra.' : n < 65 ? 'Está algo segura: pondría un poco.' : n < 80 ? 'Está bastante segura, pero puede equivocarse.' : 'Está muy segura, pero puede equivocarse.';
const verbo = o => o.direccion === 'sube' ? 'sube' : 'baja', que = o => o.direccion === 'sube' ? 'suba' : 'baje', plazo = h => h < 48 ? `${h} horas` : `${h / 24} días`;
const factores = o => [...o.factores].sort((a, b) => b.peso - a.peso).map(f => ({ empuja: f.empuja, nombre: QUE[f.que] || f.que, porque: punto(f.porque) }));

/** Las ideas que siguen abiertas en una moneda, de la mas vieja a la mas nueva, para dibujarlas sobre la grafica. */
export const ideas = (s, m) => (s?.pendientes || []).filter(o => o.moneda === m).slice(-14).map(o => ({ t: o.t, vence: o.vence, de: o.precio, a: o.precio * (1 + (o.direccion === 'sube' ? 1 : -1) * o.espera_pct / 100), sube: o.direccion === 'sube' }));
/** La primera version que tenga comprada esa moneda. */
export const tiene = (s, m, quienes = VERSIONES) => { for (const [k, n] of quienes) { const p = s?.versiones[k]?.posiciones[m]; if (p) return { k, n, e: p.entrada, f: p.freno, lado: p.lado }; } return null; };
/** Del movimiento del precio a la compra: cinco pasos y en cual se detiene ahora mismo. */
export function camino(s, cfg, m, d24, falta, q = tiene(s, m)) {
  const o = s?.analisis?.activos[m], min = Math.min(...Object.values(cfg.versiones).filter(v => o?.direccion !== 'baja' || v.baja).map(v => v.desde)), pasa = o && o.seguridad >= min, alcanza = o && o.espera_pct >= cfg.veces_comision * 2 * Math.min(...cfg.comisiones) * 100 - 1e-9;
  return [
    { t: 'Precio', b: d24 == null ? 'En vivo' : pc(d24), x: 'en 24 h', ok: true },
    { t: 'Mira', b: falta, x: 'para volver a mirar', ok: true },
    { t: 'IA', b: o ? `${o.direccion === 'sube' ? '↑' : '↓'} ${o.seguridad}` : 'Sin dato', x: 'de 100', ok: !!o },
    { t: 'Límites', b: !o ? '' : min === Infinity ? 'No compra' : !pasa ? `Falta ${min - o.seguridad}` : !alcanza ? 'Gana poco' : 'Pasa', x: !o ? '' : min === Infinity ? 'cree que baja' : !pasa ? `pide ${min}` : !alcanza ? 'no paga la comisión' : 'todo bien', ok: !!(pasa && alcanza) },
    { t: 'Dinero', b: q ? (q.lado === 'sube' ? 'Comprado' : 'A la baja') : 'Espera', x: q ? q.n : 'nada puesto', ok: !!q },
  ];
}
/** Las 20 cuentas grandes en una moneda: cuanto apuesta cada una y hacia donde. nueva = entro o aumento en 24 h. */
export function bandos(g, cfg, m, p, t) {
  const L = g?.lecturas?.at(-1); if (!L || !p || !cfg.monedas.includes(m)) return null;
  const viejas = g.lecturas.slice(0, -1).filter(x => t - x.t <= (cfg.grandes.horas + 6) * 3600), sube = [], baja = [];
  for (const [a, z] of Object.entries(L.cuentas)) {
    const q = z[m]; if (!q || !(q[1] || q[0] < 0)) continue;
    const base = viejas.find(x => x.cuentas[a])?.cuentas[a], n = !!base && Math.abs(q[0]) >= Math.max(q[0] < 0 ? -(base[m]?.[0] ?? 0) : base[m]?.[0] ?? 0, 0) * (1 + cfg.grandes.aumento_minimo);
    (q[0] < 0 ? baja : sube).push({ d: Math.abs(q[0]) * p, n });
  }
  for (const l of [sube, baja]) l.sort((a, b) => b.d - a.d);
  return { sube, baja, fuera: Object.keys(L.cuentas).length - sube.length - baja.length, t: L.t };
}

const boton = x => `<button class="explicame" data-x="p:${esc(x)}" aria-haspopup="dialog">Explícame</button>`;
const lado = p => p.lado === 'sube' ? 'Compró' : 'Apostó a que baja', pct = c => num(c * 100, 2) + '%';
export function aciertos(s) {
  const n = Object.values(s.notas).reduce((a, x) => ({ n: a.n + x.n, bien: a.bien + x.bien, aparte: a.aparte + x.aparte, ab: a.ab + x.aparte_bien }), { n: 0, bien: 0, aparte: 0, ab: 0 });
  return { ...n, x: !n.n ? 'Todavía no se cumple ninguna. La primera se califica cuando pase su plazo.' : `Acertó ${n.bien} de ${n.n}. Muchas se parecen, porque piensa cada hora. Las que de verdad cuentan aparte son ${n.aparte}: acertó ${n.ab}.${n.aparte < 30 ? ' Son muy pocas para saber si sirve.' : ''}` };
}
export function vista(s, cfg, vivos, con, t) {
  if (!s || !cfg) return '<p class="vacio ancha">La Atrevida todavía no hace su primer análisis.</p>';
  const cs = menos(s.versiones.atrevida.libros), A = s.analisis, q = aciertos(s), filas = VERSIONES.filter(([k]) => s.versiones[k]);
  const abiertas = filas.flatMap(([k]) => Object.entries(s.versiones[k].posiciones).map(([m, p]) => ({ k, m, p }))), ventas = filas.flatMap(([k]) => s.versiones[k].cerradas.map((o, i) => ({ k, i, o }))).sort((a, b) => b.o.cierra - a.o.cierra).slice(0, 8), no = s.noches.at(-1);
  return `<div class="tit ancha"><h2>La Atrevida, rival</h2><p class="nota">Dinero de mentira. Es la IA de antes. Piensa una vez por hora. ${A ? `Último análisis: ${dia(A.t)}, ${hora(A.t)}.` : ''}${s.ia.ok === false ? ` <b class="baja">La última vez no respondió (${esc(s.ia.detalle)}): no compra hasta que vuelva.</b>` : ''}</p></div>
  <section class="p compara ancha"><h2>Cuánto lleva</h2><table><thead><tr><th scope="col">Versión</th><th scope="col">Hoy</th><th scope="col">En total,<br>comisión ${pct(cs[0])}</th><th scope="col">En total,<br>comisión ${pct(cs[1])}</th></tr></thead><tbody>${filas.map(([k, n, d]) => { const [a, b] = cuenta(s, k, vivos, t), c = Object.keys(s.versiones[k].posiciones).length; return `<tr><th scope="row"><span class="nom">${n}</span><small><span class="de">${d} </span>${c ? `${c} ${c === 1 ? 'compra abierta' : 'compras abiertas'}` : 'Sin compras abiertas'}. Peor caída: ${por(a.caida)}.</small></th>${[a.hoy, a.total, b.total].map(x => `<td class="${cls(x)}">${plata(x * con, true)}</td>`).join('')}</tr>`; }).join('')}</tbody></table><p class="nota">Empezó el ${dia(s.inicio)} con ${plata(con).replace(/,00$/, '')} de mentira. Son las mismas operaciones con dos comisiones, porque todavía no sabemos cuál te cobrarían en Ecuador.</p></section>
  ${A ? Object.entries(A.activos).map(([m, o]) => `<section class="p cree"><h2>${esc(nombre(m))}</h2><div class="d">${o.seguridad}<small>de 100</small></div><p>Cree que <b class="${o.direccion}">${verbo(o)}</b> cerca de ${num(o.espera_pct)}% en ${plazo(o.plazo_horas)}. ${o.direccion === 'baja' ? 'No apuesta a la baja, así que no compra.' : enPalabras(o.seguridad)}</p><ul class="vio">${factores(o).map(f => `<li><b class="${f.empuja}">${f.empuja === 'sube' ? 'Sube' : 'Baja'}</b><span>${esc(f.nombre)}: ${esc(f.porque)}</span></li>`).join('') || '<li>Sin señales claras.</li>'}</ul><p class="nota">Puede fallar: ${esc(punto(o.riesgo))}</p></section>`).join('') : ''}
  <section class="p doble"><h2>Compras y ventas</h2><ul class="mov">${abiertas.map(({ k, m, p }) => { const x = vivos[m] ?? p.ultimo, r = vale(p, cs[0], x) / p.c[cs[0]].gasto - 1; return `<li><span>${lado(p)} ${esc(nombre(m))} a ${precio(p.entrada)}: va <b class="${cls(r)}">${pc(r)}</b><small>${NOMBRE[k]}, ${dia(p.t)} a las ${hora(p.t)}. Sigue abierta.</small></span>${boton(`c:${k}:${m}`)}</li>`; }).join('')}${ventas.map(({ k, i, o }) => { const r = o.c[cs[0]].resultado; return `<li><span>${o.lado === 'sube' ? 'Vendió' : 'Cerró la apuesta en'} ${esc(nombre(o.moneda))}: <b class="${cls(r)}">${pc(r)}</b><small>${NOMBRE[k]}, ${dia(o.cierra)} a las ${hora(o.cierra)}. ${POR[o.motivo]}.</small></span>${boton(`v:${k}:${i}`)}</li>`; }).join('')}</ul>${abiertas.length + ventas.length ? '' : '<p class="vacio">Todavía no ha comprado nada. Si no está segura, esperar es lo correcto.</p>'}</section>
  <section class="p"><h2>¿Acierta?</h2><p class="vacio">${q.x}</p><p class="nota">Guarda y califica todo lo que cree, aunque no compre.</p>${no ? `<h3>Repaso de la noche del ${dia(no.t - DIA / 2)}</h3><p>${esc(no.resumen)}</p>` : ''}</section>
  <p class="nota ancha">${A?.falta.length ? `En el último análisis faltaron datos (${esc(A.falta.join(', '))}); la IA lo supo y no los inventó. ` : ''}Los cierres forzados siempre van "sin dato": nadie los da gratis cada hora.</p>`;
}

/** llave = c:version:moneda (abierta) o v:version:numero (cerrada). Con $100 en la alcancia. */
export function explicar(llave, s, cfg, vivos) {
  const [q, k, id] = llave.split(':'), v = s?.versiones[k]; if (!v) return null;
  const c = menos(v.libros)[0], c2 = menos(v.libros)[1];
  if (q === 'c') {
    const p = v.posiciones[id]; if (!p) return null;
    const b = p.c[c], x = vivos[id] ?? p.ultimo, sube = p.lado === 'sube', r = (vale(p, c, x) - b.gasto) / b.total, pierde = (b.gasto - vale(p, c, p.freno) + c * b.cantidad * p.freno) / b.total;
    return { titulo: `${sube ? 'Compra de' : 'Apuesta a la baja en'} ${nombre(id)}`, nota: `${dia(p.t)}, versión ${NOMBRE[k]}. Dinero de mentira.`, pasos: [
      ['Qué hizo', sube ? `Compró ${nombre(id)} a ${precio(p.entrada)} con ${por(b.gasto / b.total)} de la alcancía.` : `Hizo un contrato que gana si ${nombre(id)} baja de ${precio(p.entrada)}. Puso ${por(b.gasto / b.total)} de la alcancía, sin deuda.`],
      ['Por qué', `La IA tenía ${p.seguridad} de 100 de seguridad. ${punto(p.resumen)}`],
      ['Cuánto arriesgó', `Cerca de ${por(pierde, 2)} de la alcancía. Eso perdería si salta el freno, en ${precio(p.freno)}.`],
      ['Qué puede pasar ahora', `Vende si toca el freno, si la IA cambia de idea, si llega a ${precio(p.objetivo)} o si llega el ${dia(p.vence)} a las ${hora(p.vence)} y la IA ya no la apoya.`]],
      cien: `De $100 en la alcancía, puso ${plata(b.gasto / b.total * 100)}. Ahora va ${Math.abs(r) < 5e-5 ? 'igual' : `${r > 0 ? 'ganando' : 'perdiendo'} ${plata(Math.abs(r) * 100)}`}. Si salta el freno, perdería cerca de ${plata(pierde * 100)}; un poco más si el precio salta de golpe.` };
  }
  const o = v.cerradas[id]; if (!o) return null;
  const a = o.c[c], b = o.c[c2], di = x => `${gano(x)}${Math.abs(x) < 5e-5 ? '' : ' ' + plata(Math.abs(x) * 100)}`;
  return { titulo: `${o.lado === 'sube' ? 'Venta de' : 'Fin de la apuesta en'} ${nombre(o.moneda)}`, nota: `${dia(o.cierra)}, versión ${NOMBRE[k]}. Dinero de mentira.`, pasos: [
    ['Qué hizo', `${o.lado === 'sube' ? 'Compró' : 'Apostó a que bajaba'} a ${precio(o.entrada)} y salió a ${precio(o.salida)}, después de ${rato(o.cierra - o.abre)}.`],
    ['Por qué', `${POR[o.motivo]}. Al empezar, la IA tenía ${o.seguridad} de 100 de seguridad: ${punto(o.resumen)}`],
    ['Cómo le fue', `En esta operación ${gano(a.resultado)}${Math.abs(a.resultado) < 5e-5 ? '' : ' ' + por(Math.abs(a.resultado))}, con las comisiones incluidas.`],
    ['Qué se aprende', a.aporte > 0 ? 'Acertar una vez no prueba nada. Hay que ver muchas.' : o.motivo === 'freno' ? 'El freno cortó la pérdida. Perder poco también es parte del plan.' : 'La IA se equivocó o ganó menos que la comisión. Queda anotado.']],
    cien: `De $100 en la alcancía, había puesto ${plata(a.parte * 100)}: ${di(a.aporte)}. Con la comisión más cara, ${pct(c2)}, ${di(b.aporte).replace('ganó', 'habría ganado').replace('perdió', 'habría perdido').replace('quedó', 'habría quedado')}.` };
}

export const FLUJO = [['1. El precio se mueve', 'Lo ves en vivo. El bot todavía no hace nada: un movimiento solo no dice mucho.'], ['2. Cada hora, mira', 'Junta precio, volumen, noticias, intereses, el dólar y lo que hacen los grandes.'], ['3. La IA opina', 'Dice si cree que sube o baja, cuánto, en qué plazo y qué tan segura está.'], ['4. Los límites deciden', 'La IA no toca el dinero. El código revisa las condiciones de cada versión. En las tres en prueba, otra consulta aparte, el Crítico, busca los fallos de la idea. Si no responde, no se compra.'], ['5. Compra con freno', 'Pone una parte y un precio de salida por si sale mal. Nunca arriesga más de 2%.'], ['6. Cuida y vende', 'Vende si toca el freno, si la IA cambia de idea, si ocurre la salida que anotó o, en Activa y Atrevida, si llega a la meta o al plazo. El freno se revisa cada hora, no al segundo.']];
export const pregunta = () => ({ titulo: 'Del precio a la compra', nota: 'Dinero de mentira.', pasos: FLUJO });
