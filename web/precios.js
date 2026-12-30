// Precios en vivo de Coinbase: los mismos que usa el bot, publicos, gratis y sin clave. Solo mueven la pantalla.
const TUBO = 'wss://ws-feed.exchange.coinbase.com', PREGUNTA = 'https://api.exchange.coinbase.com/products/';

const guardadas = {};
/** Velas recientes, pedidas al abrir la grafica: [tiempo, abre, alto, bajo, cierra], de la mas vieja a la mas nueva. null si no se pudo. */
export async function historia(m, seg, cuantas) {
  const k = m + seg, g = guardadas[k], t = Date.now() / 1000;
  if (g && t - g.t < 90) return g.v;
  guardadas[k] = { t, v: g?.v || null };             // no se pide dos veces a la vez
  try {
    const fin = Math.floor(t / seg) * seg, r = await fetch(`${PREGUNTA}${encodeURIComponent(m)}/candles?granularity=${seg}&start=${fin - (cuantas - 1) * seg}&end=${fin}`);
    if (!r.ok) throw new Error(r.status);
    const v = (await r.json()).filter(x => x.length > 4 && x.every(isFinite) && x[1] > 0).map(([t, bajo, alto, abre, cierra]) => [t, abre, alto, bajo, cierra]).sort((a, b) => a[0] - b[0]);
    if (v.length > 2) guardadas[k] = { t, v };
  } catch (e) { console.warn('Sin velas de', m, e.message); guardadas[k].t = t - 60; }
  return guardadas[k].v;
}

/** Llama a avisar(moneda, precio) con cada precio. Se apaga solo cuando la pestana no se ve. */
export function enVivo(monedas, avisar) {
  let ws = null, fallas = 0, espera = 0, turno = 0;
  const bueno = (m, p) => { p = Number(p); if (monedas.includes(m) && isFinite(p) && p > 0) avisar(m, p); };
  async function preguntar() {                 // plan B: pedir cada precio, por si el tubo esta bloqueado
    const mio = ++turno;
    for (const m of monedas) {
      if (mio !== turno || document.hidden) return;
      try { const r = await fetch(PREGUNTA + encodeURIComponent(m) + '/ticker'); if (r.ok) bueno(m, (await r.json()).price); } catch { /* sigue con la otra */ }
      await new Promise(r => setTimeout(r, 150));
    }
  }
  function abrir() {
    clearTimeout(espera);
    if (document.hidden || ws) return;
    const s = ws = new WebSocket(TUBO);
    s.onopen = () => s.send(JSON.stringify({ type: 'subscribe', product_ids: monedas, channels: ['ticker_batch'] }));
    s.onmessage = ev => { try { const d = JSON.parse(ev.data); if (d.type === 'ticker') { fallas = 0; bueno(d.product_id, d.price); } } catch { /* mensaje roto: se ignora */ } };
    s.onclose = () => { if (ws !== s) return; ws = null; if (document.hidden) return; fallas++; preguntar(); espera = setTimeout(abrir, Math.min(60000, 5000 * fallas)); };
  }
  const cerrar = () => { clearTimeout(espera); turno++; const s = ws; ws = null; s?.close(); };
  document.addEventListener('visibilitychange', () => document.hidden ? cerrar() : abrir());
  addEventListener('online', abrir);
  abrir();
}
