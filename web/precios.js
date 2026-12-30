// Precios en vivo de Coinbase: los mismos que usa el bot, publicos, gratis y sin clave. Solo mueven la pantalla.
const TUBO = 'wss://ws-feed.exchange.coinbase.com', PREGUNTA = 'https://api.exchange.coinbase.com/products/';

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
