// Las tres en prueba: numeros exactos, frases simples y textos de fuera siempre como texto.
import test from 'node:test';
import assert from 'node:assert/strict';
import * as N from '../web/nuevas.js';
const T = 1798700000, cfg = { versiones: { activa: { riesgo: .02, freno_dia: .05, primera_maxima: .3 }, paciente: { riesgo: .02, freno_dia: .05, primera_maxima: .3 }, kimi: { riesgo: .01, freno_dia: .03, primera_maxima: 1 } } };
const libro = () => ({ efectivo: 1, valor: 1, pico: 1, caida_maxima: 0, hoy: 1 }), ver = () => ({ libros: { '0.0025': libro(), '0.009': libro() }, posiciones: {}, cerradas: [] }), malo = '<img src=x onerror=alert(1)>';
const det = { hizo: 'esperó', quiso: false, prob: 52, porque: malo, falta: ['bajo su promedio de 200 días'], bloqueos: [], anotado: [], propuso: 'esperar' }, ult = { t: T - 60, que: 'Quiso comprar y no pudo', moneda: 'BTC-USD', porque: malo, falto: 'bajo su promedio de 200 días', detalle: { BTC: det } };
const activo = { calidad: 'completa', mercado: 'sube', que_paso: malo, base: { sube_pct: 60, media_pct: -1.25, casos: 35, cual: 'x' }, prob_sube: 62, ajuste: 'x', razon: malo, a_favor: [{ que: 'fondos', dato: malo }], en_contra: [], contrario: 'x', respuesta: 'x', freno_pct: 4, espera_pct: 3, plazo_horas: 72, cambiaria: 'x', explicacion: 'x' };
const estado = () => ({ inicio: T - 3 * 86400, dia: new Date((T - 18000) * 1000).toISOString().slice(0, 10), versiones: { activa: ver(), paciente: ver(), kimi: ver() }, ultima: { activa: ult, paciente: ult, kimi: ult }, analisis: { t: T - 60, falta: [], activos: { 'BTC-USD': activo } }, critica: { 'BTC-USD': { t: T - 50, suma: 14, porque: malo } }, ia: { ok: true, t: T, detalle: '' }, notas: {} });
const pos = { lado: 'sube', t: T - 3600, vence: T + 9e4, entrada: 100, primera: 100, ultimo: 100, freno: 95, objetivo: 104, resumen: malo, salidas_medibles: [{ dato: 'el precio baja del mínimo de 7 días', lado: 'por debajo', valor: 96 }], salida_no_medible: 'ninguno', agregados: [], c: { '0.0025': { gasto: .3, cantidad: .3 * .9975 / 100, total: 1 }, '0.009': { gasto: .3, cantidad: .3 * .991 / 100, total: 1 } } };
const sano = x => assert.doesNotMatch(typeof x === 'string' ? x : JSON.stringify(x), /NaN|undefined|Infinity|\[object/);
test('tarjeta: ganancia de hoy, lo comprado, su freno, que hizo, que le falto y cuantos dias', () => {
  const s = estado(), v = s.versiones.paciente; v.posiciones['BTC-USD'] = pos; for (const l of Object.values(v.libros)) l.efectivo = .7; v.ultima_compra = T - 3600;
  const x = N.tarjeta(s, 'paciente', { 'BTC-USD': 110 }, 200, T); sano(x); assert.equal(x.hoy, '+$5,83'); assert.match(x.tiene[0].t, /^Bitcoin \+10,0%$/); assert.match(x.tiene[0].f, /^Freno en 95,00, 13,6% abajo$/); assert.equal(x.dias, 'Compró hace menos de un día.');
  const y = N.tarjeta(s, 'kimi', {}, 200, T); assert.equal(y.que, 'Quiso comprar y no pudo: Bitcoin'); assert.equal(y.falto, 'Bajo su promedio de 200 días.'); assert.equal(y.dias, 'Lleva 3 días sin comprar, desde que empezó.');
  const h = N.portada(s, {}, 200, T); sano(h); assert.doesNotMatch(h, /<img/); assert.equal(h.match(/en prueba/g).length, 3); assert.equal(N.portada(null, {}, 200, T).match(/primer turno/g).length, 3);
});
test('vista y explicaciones sin datos rotos ni codigo de fuera', () => {
  const s = estado(), v = s.versiones.kimi; v.posiciones['BTC-USD'] = pos; v.cerradas.push({ moneda: 'ETH-USD', lado: 'sube', entrada: 100, freno: 95, resumen: 'Subía', abre: T - 9e3, cierra: T - 60, salida: 95, motivo: 'salida', detalle: 'el precio baja del mínimo de 7 días', c: { '0.0025': { resultado: -.055, aporte: -.0165, parte: .3 }, '0.009': { resultado: -.068, aporte: -.0204, parte: .3 } } });
  const h = N.vista(s, {}, 200, T); sano(h); assert.doesNotMatch(h, /<img/); assert.match(h, /En 35 casos parecidos subió 60 de cada 100 veces, con −1,3% de media/); assert.match(h, /Crítico: 14 de 24/); assert.match(N.vista(null, {}, 200, T), /todavía no/);
  for (const q of ['h:activa', 'h:paciente', 'h:kimi', 'm:BTC-USD', 'c:kimi:BTC-USD', 'v:kimi:0']) { const x = N.explicar(q, s, cfg, {}, 200, T); sano(x); assert.ok(x.pasos.length > 2, q); }
  assert.match(N.explicar('h:paciente', s, cfg, {}, 200, T).pasos.at(-2)[1], /30% \(\$60,00\)/); assert.match(N.explicar('v:kimi:0', s, cfg, {}, 200, T).cien, /perdió \$1,65.*0,90%.*perdió \$2,04/); assert.equal(N.explicar('c:kimi:ETH-USD', s, cfg, {}, 200, T), null);
});
