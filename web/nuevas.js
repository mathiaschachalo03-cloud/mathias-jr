// Las tres versiones en prueba: Activa, Paciente y Kimi estricta. Todo sale de estado/nuevas.json; si falta un dato, lo dice. No decide nada.
// Los textos de la IA se tratan siempre como texto: pasan por esc() antes de llegar a la pagina.
import { esc, num, pc, precio, cls, nombre, dia, hora, rato, plata } from './cuentas.js';
import { cuenta, aciertos } from './ia.js';

export const TRIO = [['activa', 'Activa', 'Compra más seguido. La tabla de casos le informa, no la frena.'], ['paciente', 'Paciente', 'Compra poco, pero fuerte. Tiene que cumplir todo.'], ['kimi', 'Kimi estricta', 'Sigue las reglas de Kimi al pie de la letra.']];
const NOMBRE = Object.fromEntries(TRIO.map(v => [v[0], v[1]])), DIA = 86400, por = (x, d = 1) => num(x * 100, d) + '%', punto = t => !t ? '' : /[.!?…]$/.test(t) ? t : t + '.', mayus = t => t && t[0].toUpperCase() + t.slice(1);
const M = { BTC: 'BTC-USD', ETH: 'ETH-USD', PAXG: 'PAXG-USD' }, QUE = { precio: 'Precio', volumen: 'Cuánto se compra y vende', deuda: 'Apuestas con deuda', grandes: 'Cuentas grandes', fondos: 'Fondos', tasas: 'Intereses en EE. UU.', inflacion: 'Inflación', dolar: 'El dólar', noticias: 'Noticias', noticia: 'Noticia', miedo: 'Miedo y euforia', tabla: 'Casos del pasado', mercado: 'Mercado', evento: 'Dato económico', economia: 'Economía' };
export const POR = { freno: 'Saltó el freno', cambio: 'La IA cambió de idea', meta: 'Llegó a su meta', plazo: 'Se cumplió el plazo', salida: 'Ocurrió la salida que anotó al comprar', noticia: 'Una noticia le quitó la razón', evento: 'Vendió la mitad por un dato económico cercano' };
const libros = v => Object.keys(v.libros).sort((a, b) => a - b), gana = (p, x) => x / p.entrada - 1;

/** Cuanto tiempo lleva una version sin comprar. */
export const sinComprar = (s, k, t) => { const u = s.versiones[k].ultima_compra, d = Math.floor((t - (u || s.inicio)) / DIA), n = `${d} ${d === 1 ? 'día' : 'días'}`; return u ? (d ? `Lleva ${n} sin comprar.` : 'Compró hace menos de un día.') : d ? `Lleva ${n} sin comprar, desde que empezó.` : 'No ha comprado desde que empezó, hoy.'; };

export function tarjeta(s, k, vivos, con, t) {
  const v = s?.versiones?.[k]; if (!v) return null;
  const [a, b] = cuenta(s, k, vivos, t), u = s.ultima?.[k], vieja = u && t - u.t > 2 * 3600;
  return {
    hoy: plata(a.hoy * con, true), clase: cls(a.hoy), total: `Desde el ${dia(s.inicio)}: ${plata(a.total * con, true)}. Con comisión de ${por(b.c, 2)}: ${plata(b.total * con, true)}.`,
    tiene: Object.entries(v.posiciones).map(([m, p]) => { const x = vivos[m] ?? p.ultimo; return { m, t: `${nombre(m)} ${pc(gana(p, x))}`, clase: cls(gana(p, x)), f: `Freno en ${precio(p.freno)}, ${x > p.freno ? num((1 - p.freno / x) * 100) + '% abajo' : 'ya lo tocó: vende en la próxima revisión'}` }; }),
    que: u ? `${u.que}${u.moneda && !['Esperó', 'No compró'].includes(u.que) ? (/^Quiso/.test(u.que) ? `: ${nombre(u.moneda)}` : /^Mantuvo/.test(u.que) ? '' : ` ${nombre(u.moneda)}`) : ''}` : 'Todavía nada', cuando: u ? `${hora(u.t)}${vieja ? `, hace ${rato(t - u.t)}` : ''}` : '',
    porque: u ? [POR[u.motivo] && punto(POR[u.motivo]), punto(mayus(u.porque))].filter(Boolean).join(' ') : 'Aparece cuando haga su primer análisis.', falto: u?.falto ? punto(mayus(u.falto)) : '', dias: sinComprar(s, k, t),
  };
}
export function portada(s, vivos, con, t) {
  return TRIO.map(([k, n, d]) => { const x = tarjeta(s, k, vivos, con, t);
    return `<section class="p ver" data-v3="${k}"><h2>${n} <em>en prueba</em></h2><p class="nota">${d}</p>${!x ? '<p class="vacio">Aparece cuando haga su primer turno.</p>' : `<div class="gr ${x.clase}">${x.hoy}</div><p class="nota">Ganancia de hoy. ${x.total}</p>
      <h3>Tiene comprado</h3>${x.tiene.length ? x.tiene.map(z => `<p><b class="${z.clase}">${esc(z.t)}</b><small>${esc(z.f)}</small></p>`).join('') : '<p>Nada. Todo está en efectivo.</p>'}
      <h3>Última hora${x.cuando ? ` (${x.cuando})` : ''}</h3><p><b>${esc(x.que)}.</b> <span class="corta">${esc(x.porque)}</span></p>
      ${x.falto ? `<h3>Qué le faltó</h3><p class="corta">${esc(x.falto)}</p>` : ''}<p class="nota dias">${x.dias}</p><button class="explicame" data-x="n:h:${k}" aria-haspopup="dialog">Explícame</button>`}</section>`; }).join('');
}

const boton = x => `<button class="explicame" data-x="n:${esc(x)}" aria-haspopup="dialog">Explícame</button>`;
const partida = b => b ? `${/^un momento cualquiera/.test(b.cual) ? `No hay una señal especial. En un momento cualquiera (${num(b.casos, 0)} casos)` : `En ${num(b.casos, 0)} casos parecidos`} subió ${num(b.sube_pct, 0)} de cada 100 veces, con ${b.media_pct < 0 ? '−' : '+'}${num(Math.abs(b.media_pct), 1)}% de media.` : 'No hay casos parecidos medidos.';
export function vista(s, vivos, con, t) {
  if (!s) return '<p class="vacio ancha">Las tres versiones en prueba todavía no hacen su primer turno.</p>';
  const A = s.analisis, filas = TRIO.filter(([k]) => s.versiones[k]), q = aciertos(s), cs = libros(s.versiones[filas[0][0]]).map(x => por(x, 2));
  const ab = filas.flatMap(([k]) => Object.entries(s.versiones[k].posiciones).map(([m, p]) => ({ k, m, p }))), ve = filas.flatMap(([k]) => s.versiones[k].cerradas.map((o, i) => ({ k, i, o }))).sort((a, b) => b.o.cierra - a.o.cierra).slice(0, 8);
  return `<div class="tit ancha"><h2>Las tres en prueba</h2><p class="nota">Dinero de mentira. Un solo análisis por hora para las tres; cada una decide aparte. ${A ? `Último: ${dia(A.t)}, ${hora(A.t)}.` : ''}${s.ia.ok === false ? ` <b class="baja">${esc(punto(s.ia.detalle))} No compran hasta que vuelva.</b>` : ''}</p></div>
  <section class="p compara ancha"><h2>Cuánto llevan</h2><table><thead><tr><th scope="col">Versión</th><th scope="col">Hoy</th><th scope="col">En total,<br>comisión ${cs[0]}</th><th scope="col">En total,<br>comisión ${cs[1]}</th></tr></thead><tbody>${filas.map(([k, n, d]) => { const [a, b] = cuenta(s, k, vivos, t); return `<tr><th scope="row"><span class="nom">${n}</span><small><span class="de">${d} </span>${sinComprar(s, k, t)} Peor caída: ${por(a.caida)}.</small></th>${[a.hoy, a.total, b.total].map(x => `<td class="${cls(x)}">${plata(x * con, true)}</td>`).join('')}</tr>`; }).join('')}</tbody></table></section>
  ${A ? Object.entries(A.activos).map(([m, o]) => { const c = s.critica?.[m]; return `<section class="p cree"><h2>${esc(nombre(m))}</h2><div class="d">${o.prob_sube}<small>de 100 de que suba</small></div><p>${esc(partida(o.base))} ${esc(punto(o.razon))}</p><ul class="vio lado2">${[...o.a_favor.map(f => ['sube', 'A favor', f]), ...o.en_contra.map(f => ['baja', 'En contra', f])].map(([z, n, f]) => `<li><b class="${z}">${n}</b><span>${esc(QUE[f.que] || f.que)}: ${esc(punto(f.dato))}</span></li>`).join('') || '<li>Sin señales claras.</li>'}</ul><p class="nota">Crítico: ${c ? c.sin_respuesta ? `no respondió el ${dia(c.t)} a las ${hora(c.t)}, así que no se compró.` : `${c.suma} de 24 el ${dia(c.t)} a las ${hora(c.t)}. ${esc(punto(c.porque))}` : 'todavía no revisa ninguna compra aquí.'}</p>${boton('m:' + m)}</section>`; }).join('') : ''}
  <section class="p doble"><h2>Sus compras y ventas</h2><ul class="mov">${ab.map(({ k, m, p }) => { const r = gana(p, vivos[m] ?? p.ultimo); return `<li><span>Compró ${esc(nombre(m))} a ${precio(p.primera ?? p.entrada)}: va <b class="${cls(r)}">${pc(r)}</b><small>${NOMBRE[k]}, ${dia(p.t)} a las ${hora(p.t)}.${p.agregados.length ? ` Agregó ${p.agregados.length} ${p.agregados.length === 1 ? 'vez' : 'veces'}.` : ''} Sigue abierta.</small></span>${boton(`c:${k}:${m}`)}</li>`; }).join('')}${ve.map(({ k, i, o }) => { const r = o.c[libros(s.versiones[k])[0]].resultado; return `<li><span>Vendió ${o.parte ? 'la mitad de ' : ''}${esc(nombre(o.moneda))}: <b class="${cls(r)}">${pc(r)}</b><small>${NOMBRE[k]}, ${dia(o.cierra)} a las ${hora(o.cierra)}. ${POR[o.motivo]}.</small></span>${boton(`v:${k}:${i}`)}</li>`; }).join('')}</ul>${ab.length + ve.length ? '' : '<p class="vacio">Todavía no han comprado nada.</p>'}</section>
  <section class="p"><h2>¿Aciertan?</h2><p class="vacio">${q.x}</p><p class="nota">Se guarda y califica todo lo que cree, aunque no compre.</p></section>
  ${A?.falta.length ? `<p class="nota ancha">En el último análisis faltaron datos (${esc(A.falta.join(', '))}); la IA lo supo y no los inventó.</p>` : ''}`;
}

/** llave = h:version (que hizo), m:moneda (que cree), c:version:moneda (abierta) o v:version:numero (cerrada). */
export function explicar(llave, s, cfg, vivos, con, t) {
  const [q, k, id] = llave.split(':'), nota = 'Dinero de mentira.'; if (!s) return null;
  if (q === 'm') {
    const o = s.analisis?.activos[k]; if (!o) return null;
    return { titulo: `Qué cree de ${nombre(k)}`, nota, pasos: [['Qué pasó', punto(o.que_paso)], ['De dónde parte', partida(o.base)], ['Qué cree ahora', `${o.prob_sube} de 100 de que suba en ${o.plazo_horas < 48 ? `${o.plazo_horas} horas` : `${o.plazo_horas / 24} días`}. ${punto(o.ajuste)}`], ['Lo más fuerte en contra', `${punto(o.contrario)} Su respuesta: ${punto(o.respuesta)}`], ['Qué la haría cambiar', punto(o.cambiaria)], ['En simple', punto(o.explicacion)]].filter(x => x[1]) };
  }
  const v = s.versiones[k], r = cfg.versiones[k]; if (!v || !r) return null;
  if (q === 'h') {
    const u = s.ultima[k], x = tarjeta(s, k, vivos, con, t), de = Object.entries(u?.detalle || {});
    const reglas = { activa: 'Pone 5% desde 55 de seguridad, 15% desde 65 y 30% desde 80, si espera ganar 3 veces la comisión.', paciente: `Compra solo si hay 30 casos o más que paguen 3 veces la comisión, el Crítico da 20 de 24 o más, no sale dinero de los fondos y hay freno y otra salida medible. La primera compra llega hasta ${por(r.primera_maxima, 0)} (${plata(r.primera_maxima * con)}). Agrega solo con ganancia ya asegurada.`, kimi: 'Sigue sus reglas: no compra bajo el promedio de 200 días, en fin de semana ni cerca de un dato económico grande. Pide 30 casos o más que paguen 2 veces la comisión.' }[k];
    return { titulo: `${NOMBRE[k]}: qué hizo`, nota: x.cuando ? `A las ${x.cuando}. ${nota}` : nota, pasos: [['En la última hora', `${x.que}. ${x.porque}`], ...de.map(([c, d]) => [nombre(M[c]), `${mayus(d.hizo)}. ${punto(d.porque)}${d.falta.length ? ` Le faltó: ${punto(d.falta.join('; '))}` : ''}${d.critico != null ? ` El Crítico le puso ${d.critico} de 24.` : ''}`]), ['Cuándo compra', `${reglas} Nunca arriesga más de ${por(r.riesgo, 0)} por idea.`], ['Si pierde en el día', `Con ${por(r.freno_dia, 0)} de pérdida no compra más hasta mañana.`]] };
  }
  const [c, c2] = libros(v);
  if (q === 'c') {
    const p = v.posiciones[id]; if (!p) return null;
    const b = p.c[c], x = vivos[id] ?? p.ultimo, va = (b.cantidad * x - b.gasto) / b.total, freno = (b.cantidad * p.freno * (1 - c) - b.gasto) / b.total, di = z => `${z < 0 ? 'perdería' : 'ganaría'} cerca de ${plata(Math.abs(z) * 100)}`;
    return { titulo: `Compra de ${nombre(id)}`, nota: `${dia(p.t)}, versión ${NOMBRE[k]}. ${nota}`, pasos: [['Qué hizo', `Compró a ${precio(p.primera ?? p.entrada)}. Tiene puesto ${por(b.gasto / b.total)} de la alcancía.${p.agregados.length ? ` Agregó ${p.agregados.length} ${p.agregados.length === 1 ? 'vez' : 'veces'}, solo con ganancia ya asegurada.` : ''}`], ['Por qué', punto(p.resumen)], ['Su freno', `Está en ${precio(p.freno)}. ${p.freno > p.entrada ? 'Ya asegura parte de la ganancia.' : 'Todavía no asegura ganancia.'} Solo puede subir.`], ['Cuándo más vende', `${p.salidas_medibles.map(z => `Si ${z.dato} (${precio(z.valor)}).`).join(' ')} También si la IA dice que la razón ya no vale${p.salida_no_medible && p.salida_no_medible !== 'ninguno' ? ` o si ${esc(p.salida_no_medible).replace(/&#\d+;/g, '').replace(/[.]$/, '')}` : ''}.${k === 'activa' ? ` Tiene meta en ${precio(p.objetivo)} y plazo hasta el ${dia(p.vence)}.` : ' No tiene plazo.'}`]],
      cien: `De $100 en la alcancía, tiene puesto ${plata(b.gasto / b.total * 100)}. Ahora va ${Math.abs(va) < 5e-5 ? 'igual' : `${va > 0 ? 'ganando' : 'perdiendo'} ${plata(Math.abs(va) * 100)}`}. Si salta el freno, ${di(freno)}; un poco peor si el precio salta de golpe.` };
  }
  const o = v.cerradas[id]; if (!o) return null;
  const a = o.c[c], b = o.c[c2], di = z => `${Math.abs(z) < 5e-5 ? 'quedó igual' : `${z > 0 ? 'ganó' : 'perdió'} ${plata(Math.abs(z) * 100)}`}`;
  return { titulo: `Venta de ${nombre(o.moneda)}`, nota: `${dia(o.cierra)}, versión ${NOMBRE[k]}. ${nota}`, pasos: [['Qué hizo', `Compró a ${precio(o.entrada)} y vendió ${o.parte ? 'la mitad ' : ''}a ${precio(o.salida)}, después de ${rato(o.cierra - o.abre)}.`], ['Por qué vendió', `${POR[o.motivo]}. ${punto(mayus(o.detalle || ''))}`], ['Por qué había comprado', punto(o.resumen)], ['Cómo le fue', `${mayus(di(a.aporte))} de cada $100, con las comisiones incluidas. Una sola operación no prueba nada.`]], cien: `De $100 en la alcancía, había puesto ${plata(a.parte * 100)}: ${di(a.aporte)}. Con la comisión más cara, ${por(c2, 2)}, el resultado sería: ${di(b.aporte)}.` };
}
