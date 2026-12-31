// Las cuentas del panel. Aqui no hay pantalla ni internet: entran los datos del bot, salen numeros.
export const SEG = 21600;                       // velas de 6 horas, igual que el bot
const DIA = 86400, suma = a => a.reduce((x, y) => x + y, 0);

/* ---- como se escriben los numeros ---- */
export const esc = s => String(s ?? '').replace(/[&<>"'`]/g, c => '&#' + c.charCodeAt(0) + ';');
export const num = (x, d = 1) => {
  const [a, b] = Math.abs(x).toFixed(d).split('.');
  return a.replace(/\B(?=(\d{3})+$)/g, '.') + (b ? ',' + b : '');
};
const signo = (x, d) => { const r = +(x * 100).toFixed(d); return r > 0 ? '+' : r < 0 ? '−' : ''; };
export const pc = (x, d = 1) => signo(x, d) + num(x * 100, d) + '%';
export const precio = p => num(p, p >= 1000 ? 0 : p >= 10 ? 2 : p >= 1 ? 3 : p >= .1 ? 4 : p >= .001 ? 5 : 8);
export const cls = x => Math.abs(x) < 5e-4 ? '' : x > 0 ? 'sube' : 'baja';
const MES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
const ec = t => new Date((t - 5 * 3600) * 1000);                       // hora de Ecuador
export const dia = t => { const d = ec(t); return d.getUTCDate() + ' ' + MES[d.getUTCMonth()]; };
export const mesDe = t => { const d = ec(t); return MES[d.getUTCMonth()] + ' ' + String(d.getUTCFullYear()).slice(2); };
export const hora = t => { const d = ec(t); return String(d.getUTCHours()).padStart(2, '0') + ':' + String(d.getUTCMinutes()).padStart(2, '0'); };
export const rato = s => s < 90 ? '1 min' : s < 3600 ? Math.round(s / 60) + ' min' : s < 2 * DIA
  ? Math.floor(s / 3600) + ' h' + (s < 6 * 3600 && Math.floor(s % 3600 / 60) ? ' ' + Math.floor(s % 3600 / 60) + ' min' : '')
  : Math.round(s / DIA) + ' días';
const NOMBRES = { BTC: 'Bitcoin', ETH: 'Ethereum', SOL: 'Solana', XRP: 'XRP', ADA: 'Cardano', DOGE: 'Dogecoin', LINK: 'Chainlink', LTC: 'Litecoin', AVAX: 'Avalanche', DOT: 'Polkadot', PAXG: 'Oro digital' };
export const corto = m => String(m).split('-')[0];
export const nombre = m => NOMBRES[corto(m)] || corto(m);

/* ---- como esta el bot ---- */
export function proxima(ahora) {               // cron-job.org lo despierta cada hora, al minuto 7
  const b = Math.floor(ahora / 3600) * 3600 + 7 * 60;
  return b > ahora ? b : b + 3600;
}
export function salud(e, s, ahora) {
  const visto = Math.max(e?.revisado || 0, s?.ultimo_bueno || 0), hace = visto ? rato(ahora - visto) : '';
  const vuelve = `Vuelve en ${rato(proxima(ahora) - ahora)}`;
  if (s && s.ok === false) return { k: 'error', b: 'Con error', x: visto ? `la última revisión buena fue hace ${hace}` : 'todavía no hay una revisión buena', detalle: s.detalle || 'El último turno no terminó.' };
  if (!e) return { k: 'vacio', b: 'Sin empezar', x: 'falta el primer turno' };
  if (ahora - visto > 3 * 3600) return { k: 'atraso', b: 'Atrasado', x: `no revisa desde hace ${hace}`, detalle: 'El bot debería revisar cada hora. Cuando vuelva, procesa todo lo que faltó.' };
  return { k: 'bien', b: 'Trabajando', x: `revisó hace ${hace}. ${vuelve}` };
}

/* ---- las alcancias ---- */
/** vivos = {moneda: precio}. Sin precio vivo se usa el de la ultima revision. */
export function valor(c, vivos) {
  return c.efectivo + suma(Object.entries(c.posiciones).map(([m, p]) => p.cantidad * (vivos[m] ?? p.ultimo)));
}
export const ALC = [
  ['reglas', 'Solo reglas', 'Compra cuando un precio rompe su máximo de 20 días. Es la principal.'],
  ['ia', 'Reglas + agentes', 'Igual que la principal, pero solo compra si los agentes de IA lo aprueban.'],
  ['rapida', 'Rápida', 'La misma idea con plazos más cortos: entra y sale antes.'],
  ['grandes', 'Copia a los grandes', 'Compra cuando varias cuentas de más de $1 millón apuestan a la subida.'],
];
export const NOMBRE = Object.fromEntries(ALC.map(a => [a[0], a[1]]));
export const reglasDe = (e, cfg, k) => k === 'rapida' ? cfg.rapida : k === 'grandes' ? cfg.grandes.reglas : e.reglas;
/** Desde cuando corre una alcancia y a cuanto estaba Bitcoin ese dia: cada una se compara desde su propio inicio. */
export const inicio = (e, k) => e.inicios?.[k] || { t: e.inicio, btc: e.hold_inicio };
export function hold(e, cfg, vivos, k) {
  const b = vivos['BTC-USD'], i = inicio(e, k).btc;
  return b ? b / i * (1 - cfg.costo_por_lado) - 1 : (1 + e.hold) * e.hold_inicio / i - 1;
}
/** Dos lineas, la alcancia k y Bitcoin: parten de 0 al empezar, siguen vela por vela y terminan en el precio de ahora. */
export function serie(e, cfg, vivos, tVivo, k) {
  const i = inicio(e, k), s = [{ t: i.t + SEG, [k]: 0, hold: 0 }, ...e.historia.filter(h => h.t > i.t && h[k] != null).map(h => ({ t: h.t + SEG, [k]: h[k], hold: (1 + h.hold) * e.hold_inicio / i.btc - 1 }))];
  return [...s, { t: Math.max(tVivo || e.revisado, s.at(-1).t + 1), [k]: valor(e.carteras[k], vivos) - 1, hold: hold(e, cfg, vivos, k) }];
}
/** Que decir de las dos claves de Gemini. Solo se sabe si sirven; ninguna llega nunca al panel. */
export function claves(e, ahora) {
  const c = e?.claves || {}, u = e?.clave_usada, no = x => x === 'mala' || x === 'falta', pon = 'Crea una nueva en Google, en el mismo proyecto, y guárdala en GitHub con el nombre GEMINI_API_KEY.';
  if (no(c.principal) && no(c.repuesto)) return { grave: true, t: `Ninguna de las dos claves de Gemini sirve. La alcancía con agentes no compra; las demás siguen igual. ${pon}` };
  if (no(c.principal)) return { grave: true, t: `Estoy usando la clave de repuesto de Gemini: la principal ${c.principal === 'mala' ? 'ya no sirve' : 'no está guardada'}. ${pon}` };
  if (u?.uso === 'repuesto' && u.motivo === 'cupo' && ahora - u.t < DIA) return { grave: false, t: `El ${dia(u.t)} se acabó el cupo de la clave principal de Gemini y usé la de repuesto. No tienes que hacer nada.` };
  if (u?.uso === 'repuesto' && u.motivo !== 'cupo' && ahora - u.t < 7 * DIA) return { grave: true, t: `El ${dia(u.t)} usé la clave de repuesto de Gemini porque la principal ${u.motivo === 'cancelada' ? 'fue rechazada' : 'falló'}. Si se repite, cambia la principal.` };
  if (no(c.repuesto)) return { grave: false, t: c.repuesto === 'falta' ? 'No encuentro la clave de repuesto. Guárdala en GitHub con el nombre GEMINI_API_KEY_REPUESTO.' : 'La clave de repuesto de Gemini ya no sirve. La principal sí.' };
  return null;
}
export const plata = (x, signo = false) => (signo ? (+x.toFixed(2) > 0 ? '+' : +x.toFixed(2) < 0 ? '−' : '') : +x.toFixed(2) < 0 ? '−' : '') + '$' + num(x, 2);
export const monto = z => { const t = String(z).replace(/[\s$]/g, ''), v = Number(/,\d{1,2}$/.test(t) || !t.includes('.') ? t.replace(/\./g, '').replace(',', '.') : /^\d{1,3}(\.\d{3})+$/.test(t) ? t.replace(/\./g, '') : t.replace(/,/g, '')); return t !== '' && isFinite(v) && v > 0 ? v : null; };
export function abiertas(c, vivos) {
  return Object.entries(c.posiciones).map(([m, p]) => {
    const u = vivos[m] ?? p.ultimo;
    return { m, t: p.t + SEG, e: p.entrada, f: p.freno, u, cambio: u / p.entrada - 1, abajo: 1 - p.freno / u, peso: p.cantidad * u, ap: p.cantidad * u - p.gasto };
  }).sort((a, b) => b.cambio - a.cambio);
}
export const cerradas = c => c.cerradas.map((o, i) => ({ i, m: o.moneda, a: o.abre + SEG, z: o.cierra + SEG, r: o.resultado, ap: o.aporte, motivo: o.motivo_salida })).sort((a, b) => a.z - b.z);
export function metricas(c, vivos) {
  const cer = cerradas(c), gan = cer.filter(o => o.ap > 0), per = cer.filter(o => o.ap <= 0), n = cer.length, v = valor(c, vivos), ab = abiertas(c, vivos);
  const pierde = -suma(per.map(o => o.ap)), media = a => a.length ? suma(a.map(o => o.r)) / a.length : null, por = {};
  for (const o of [...cer, ...ab]) por[o.m] = (por[o.m] || 0) + o.ap;
  return {
    cer, gan: gan.length, per: per.length, aciertos: n ? gan.length / n : null, factor: pierde > 0 ? suma(gan.map(o => o.ap)) / pierde : null,
    mg: media(gan), mp: media(per), dias: n ? suma(cer.map(o => o.z - o.a)) / n / DIA : null,
    mejor: n ? Math.max(...cer.map(o => o.r)) : null, peor: n ? Math.min(...cer.map(o => o.r)) : null,
    invertido: suma(ab.map(p => p.peso)) / v, por: Object.entries(por).sort((a, b) => b[1] - a[1]),
  };
}
export const caidas = (s, k) => { let p = 1; return s.map(f => { p = Math.max(p, 1 + f[k]); return (1 + f[k]) / p - 1; }); };
export function meses(s, k) {
  const o = []; let a = null, antes = { [k]: 0, hold: 0 };
  for (const f of s) {
    const n = mesDe(f.t);
    if (a?.n !== n) o.push(a = { n, r0: antes[k], h0: antes.hold });
    a.r = (1 + f[k]) / (1 + a.r0) - 1; a.h = (1 + f.hold) / (1 + a.h0) - 1; antes = f;
  }
  return o.slice(-12);
}
/** Las mismas condiciones de bot/vueltas.py, con los limites de config.json. vuelta 2 = empezo de cero y lo tiene que repetir. */
export const vuelta = (e, k) => e.vueltas?.[k]?.vuelta || 1;
export function puerta(c, r, h, cfg, v = 1, t = 0) {
  const g = cfg.puerta, z = cfg.segunda_vuelta, dos = v === 2, pide = dos ? z.operaciones : g.operaciones, n = c.cerradas.length, tope = num(g.caida_maxima * 100, 0), d = Math.max(0, Math.floor((t - c.desde) / DIA));
  return [
    { n: `${pide} operaciones cerradas${dos ? ' nuevas' : ''}`, v: `${n} de ${pide}`, p: Math.min(1, n / pide), ok: n >= pide },
    ...(dos ? [{ n: `${z.dias} días nuevos`, v: `${d} de ${z.dias}`, p: Math.min(1, d / z.dias), ok: d >= z.dias }] : []),
    { n: 'Ganancia después de comisiones', v: pc(r), p: 0, ok: r > 0 },
    { n: 'Mejor que Bitcoin sin tocar', v: `${pc(r)} contra ${pc(h)}`, p: 0, ok: r > h },
    { n: `Nunca cayó más de ${tope}%`, v: `peor caída ${num(c.caida_maxima * 100)}%`, p: 0, ok: c.caida_maxima <= g.caida_maxima },
  ];
}
export function frase(r, h) {
  const di = (x, igual) => Math.abs(x) < 5e-4 ? igual : `${x > 0 ? 'ganando' : 'perdiendo'} ${num(x * 100)}%`;
  return `Vas ${di(r, 'igual que al empezar')}, Bitcoin sin tocar va ${di(h, 'igual')}.`;
}

/* ---- mercado ---- */
/** Velas de la ultima revision mas la vela que va corriendo con el precio de ahora. */
export function velasCon(v, p, ahora, seg = SEG) {
  if (!p) return v;
  const o = v.map(x => [...x]), t0 = Math.floor(ahora / seg) * seg, u = o.at(-1);
  if (t0 > u[0]) o.push([t0, p, p, p, p]);
  else { u[2] = Math.max(u[2], p); u[3] = Math.min(u[3], p); u[4] = p; }
  return o;
}
export function cambio(v, dias) {             // contra el cierre de hace N dias
  const u = v.at(-1), t = u[0] - dias * DIA, x = v.filter(z => z[0] <= t).at(-1);
  return x ? u[4] / x[4] - 1 : null;
}

/* ---- palabras simples ---- */
export const porque = m => /freno/.test(m) ? 'Tocó el freno. Vendió para no perder más.' : /grandes/.test(m) ? 'Quedaban pocas cuentas grandes a la subida. Vendió.' : /tendencia/.test(m) ? 'Se acabó la subida. Vendió.' : m;
export const voto = v => ({ Buy: 'A favor', Overweight: 'A favor, con cautela', Hold: 'Prefirieron esperar', Underweight: 'Poco convencidos', Sell: 'En contra' })[v] || v;
export const REGLA = {
  entrada_dias: ['Días de máximo para comprar', 'días'], salida_dias: ['Días de mínimo para vender', 'días'],
  tendencia_dias: ['Días del promedio de tendencia', 'días'], freno_atr: ['Distancia del freno', 'veces lo que se mueve en un día'],
};
const ETIQUETA = [[/^Executive Summary\s*:/gim, 'Resumen:'], [/^Investment Thesis\s*:/gim, 'Razón:'], [/^Price Target\s*:/gim, 'Precio esperado:'], [/:\s*not provided\s*$/gim, ': no lo dijeron'], [/^Time Horizon\s*:/gim, 'Plazo:']];
/** Quita los adornos del texto de la IA y pasa a español los titulos que siempre escribe en ingles. */
export const limpio = s => ETIQUETA.reduce((t, [a, b]) => t.replace(a, b), String(s ?? '').replace(/[*#`]+/g, '').replace(/^\s*Rating\s*:.*$/gim, '')).replace(/\n\s*\n/g, '\n').trim();
