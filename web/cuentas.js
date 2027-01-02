// Las cuentas del panel. Sin pantalla: por eso se pueden probar solas.
export const NOMBRE = { BTC: 'Bitcoin', ETH: 'Ethereum', SOL: 'Solana', XRP: 'XRP', ADA: 'Cardano', DOGE: 'Dogecoin', LINK: 'Chainlink', LTC: 'Litecoin', AVAX: 'Avalanche', DOT: 'Polkadot' };
export const num = (x, d = 2) => Math.abs(x).toLocaleString('es-EC', { minimumFractionDigits: d, maximumFractionDigits: d, useGrouping: true });
const signo = (x, d) => { const r = +x.toFixed(d); return r > 0 ? '+' : r < 0 ? '−' : ''; };
export const plata = x => signo(x, 2) + '$' + num(x);
export const pct = (x, d = 1) => signo(x * 100, d) + num(x * 100, d) + ' %';
export const clase = x => Math.abs(x) < .005 ? '' : x > 0 ? 'gana' : 'pierde';
export const precio = p => '$' + num(p, p >= 1000 ? 0 : p >= 10 ? 2 : 4);

const EC = 5 * 3600;                                        // Ecuador: 5 horas menos, todo el año
export const fechaEc = t => new Date((t - EC) * 1000);
const MES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
export const dia = t => { const f = fechaEc(t); return `${f.getUTCDate()} ${MES[f.getUTCMonth()]}`; };
export const hora = t => { const f = fechaEc(t); return `${f.getUTCHours()}:${String(f.getUTCMinutes()).padStart(2, '0')}`; };
export function hace(s) {
  const m = Math.max(0, Math.round(s / 60));
  if (m < 60) return m <= 1 ? '1 minuto' : `${m} minutos`;
  const h = Math.round(m / 60);
  return h < 48 ? (h === 1 ? '1 hora' : `${h} horas`) : `${Math.round(h / 24)} días`;
}

/** La cuenta con los precios de este segundo. Si falta un precio en vivo usa el de la última revisión. */
export function mirar(c, vivos, ahora) {
  const ap = Object.entries(c.posiciones).map(([m, p]) => {
    const px = vivos[m] || p.precio, va = p.cantidad * (px - p.entrada);
    return { m, sube: p.cantidad > 0, juego: Math.abs(p.cantidad) * px, puso: Math.abs(p.cantidad) * p.entrada, px, entrada: p.entrada, t: p.t, freno: p.freno, persigue: !!p.freno && (p.cantidad > 0 ? p.freno > p.entrada : p.freno < p.entrada), alFreno: p.freno ? p.cantidad * (p.freno - p.entrada) + p.ganado - p.comisiones - p.mantener : null, va, total: va + p.ganado - p.comisiones - p.mantener, costos: p.comisiones + p.mantener };
  }).sort((a, b) => b.total - a.total);
  const valor = c.efectivo + ap.reduce((s, a) => s + a.va, 0);
  const hoy = new Date((ahora - EC) * 1000).toISOString().slice(0, 10), base = c.dia === hoy ? c.valor_dia : c.historia.at(-1)?.[1] ?? c.dinero;
  const z = c.cerradas, ganadas = z.filter(x => x.neto > 0);
  return {
    valor, hoy: valor - base, hoyPct: valor / base - 1, total: valor - c.dinero, totalPct: valor / c.dinero - 1, operaciones: ap,
    juego: ap.reduce((s, a) => s + a.juego, 0), suben: ap.filter(a => a.sube).length, bajan: ap.filter(a => !a.sube).length,
    cerradas: z.length, ganadas: ganadas.length, sumaCerradas: z.reduce((s, x) => s + x.neto, 0), abiertas: ap.reduce((s, a) => s + a.total, 0),
    costos: c.comisiones + c.mantener, caida: Math.max(c.caida, 1 - valor / Math.max(c.pico, valor)),
  };
}

/** Cada vela de 6 horas cierra a las 1, 7, 13 y 19 de Ecuador. El bot mide unos 8 minutos después. */
export const proxima = ahora => (Math.floor((ahora - 480) / 21600) + 1) * 21600 + 480;

const fuerza = f => { const a = Math.abs(f); return a > .7 ? 'muy clara' : a > .4 ? 'clara' : 'débil'; };
const movio = x => Math.abs(x) < .0005 ? 'igual' : `${x > 0 ? 'subió' : 'bajó'} ${num(x * 100, 1)} %`;
/** Por qué tiene esa operación, con los datos de la última medición. */
export function porque(a, s) {
  if (!s) return '';
  const lado = a.sube ? 'sube' : 'baja', va = (s.fuerza > 0) === a.sube;
  return `${NOMBRE[a.m]} ${movio(s.d5)} en 5 días, ${movio(s.d20)} en 20 y ${movio(s.d80)} en 80. ` + (va ? `En conjunto ${lado}, con una tendencia ${fuerza(s.fuerza)}: por eso gana si sigue ${a.sube ? 'subiendo' : 'bajando'}.` : 'La tendencia se está dando la vuelta: la cierra pronto.');
}
/** Que pasa si el precio llega al freno. */
export const freno = a => !a.freno ? 'Su freno se pone en la próxima revisión.' : `Freno en ${precio(a.freno)}. Si llega ahí, cierra sola y ${a.alFreno >= 0 ? `guardas unos $${num(a.alFreno)}` : `pierdes unos $${num(a.alFreno)}`}.`;
/** Noticias y cuentas grandes, en pocas lineas. Un dato viejo no se muestra como si fuera de ahora. */
export function tambien(x, ahora, ap) {
  const sal = [], n = x?.noticias, g = x?.grandes, fresco = q => q && ahora - q.t < 8 * 3600;
  if (fresco(n)) for (const q of [...n.lista].sort((a, b) => b.grave - a.grave).slice(0, 1)) sal.push([`${q.moneda === 'TODAS' ? 'Todo el mercado' : NOMBRE[q.moneda]}: ${q.texto.replace(/\.$/, '')}.`, `${q.grave ? 'Grave. ' : ''}Empuja a que ${q.empuja}. ${q.fuente}, hace ${hace(ahora - q.t)}.`]);
  if (fresco(n) && !n.lista.length) sal.push(['Sin noticias importantes.', `Revisadas hace ${hace(ahora - n.t)}.`]);
  if (fresco(g)) { const v = Object.values(g.monedas), s = v.reduce((a, q) => a + q.sube, 0), b = v.reduce((a, q) => a + q.baja, 0); sal.push([`${g.cuentas} cuentas grandes: ${s} operaciones a que sube y ${b} a que baja.`, `En las 10 monedas, hace ${hace(ahora - g.t)}.`]); }
  if (ap) { const u = ap.ultimo; sal.push(ap.dias < 1 && !u ? [`Aprende: prueba ${ap.copias} versiones de sí mismo.`, 'Empezó hoy, con dinero de mentira aparte.'] : [`Aprende: ${ap.mejor ? `la copia que ${ap.mejor} le gana por ${num(ap.ventaja * 100, 1)} %` : 'ninguna copia le gana'}.`, `${ap.faltan ? `Faltan ${ap.faltan} días para poder decidir.` : 'Solo cambia si no parece suerte.'}${u ? ` Último cambio: ${dia(u.t)}, ${u.que}.` : ''}`]); }
  return sal.length ? sal : [['Sin datos por ahora.', 'El bot sigue con su regla de tendencias.']];
}
export function frase(x, dinero) {
  if (!x.operaciones.length) return 'No tiene operaciones abiertas: ninguna tendencia alcanza para una orden.';
  const n = (k, q) => k === 1 ? `1 moneda ${q}` : `${k} monedas ${q === 'sube' ? 'suben' : 'bajan'}`;
  const q = x.suben && x.bajan ? `${n(x.suben, 'sube')} y a que ${n(x.bajan, 'baja')}` : x.suben ? n(x.suben, 'sube') : n(x.bajan, 'baja');
  return `Opera a que ${q}. Tiene $${num(x.juego, 0)} en juego.`;
}
