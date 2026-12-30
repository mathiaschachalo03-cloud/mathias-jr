// Las explicaciones salen de los numeros guardados y nunca muestran datos rotos. Uso: node --test pruebas/
import test from 'node:test';
import assert from 'node:assert/strict';
import * as X from '../web/explica.js';
import * as K from '../web/cuentas.js';
const cfg = { costo_por_lado: .0025, puerta: { caida_maxima: .2 }, monedas: ['BTC-USD', 'ETH-USD'] }, reglas = { entrada_dias: 20, salida_dias: 10, tendencia_dias: 50, freno_atr: 3, riesgo: .004 };
const vio = { cierre: 100, maximo: 98, promedio: 90, dias: 20, dias_promedio: 50 }, gasto = .04, p = { cantidad: gasto * .9975 / 100, gasto, entrada: 100, ultimo: 100, freno: 90, t: 0, total: 1, vio };
const todo = x => [x.titulo, x.cien, ...x.pasos.flat()].join(' '), sano = x => assert.doesNotMatch(todo(x), /NaN|undefined|null|Infinity|\[object/);
const venta = (salida, motivo, v) => { const r = p.cantidad * salida * .9975; return X.venta({ moneda: 'BTC-USD', abre: 0, cierra: 864000, entrada: 100, salida, resultado: r / gasto - 1, aporte: r - gasto, motivo_salida: motivo, cantidad: p.cantidad, gasto, freno: 90, total: 1, vio_salida: v }, { cfg }); };

test('compra: 4 frases y $100 con numeros exactos', () => {
  const x = X.compra('BTC-USD', p, { u: 110, cfg, reglas }); sano(x); assert.equal(x.pasos.length, 4);
  assert.match(x.cien, /puso \$4 en Bitcoin\. Hoy esa parte vale \$4,39: va ganando \$0,39/);      // 4 * .9975 * 1.1
  assert.match(x.cien, /cerca de \$0,42/);                                                             // 4 - 4*.9975*.9*.9975
  assert.match(X.compra('BTC-USD', p, { u: 89, cfg, reglas }).pasos[3][1], /bajo el freno/);
});
test('venta: dice por que, cuanto y que se aprende segun lo que paso', () => {
  const a = venta(89.5, 'salto el freno', { cierre: 89, minimo: 85, dias: 10 }), b = venta(130, 'se acabo la tendencia', { cierre: 131, minimo: 132, dias: 10 }), c = venta(97, 'se acabo la tendencia', { cierre: 97, minimo: 98, dias: 10 }), d = venta(80, 'salto el freno', { cierre: 82, minimo: 85, dias: 10 });
  for (const x of [a, b, c, d]) { sano(x); assert.equal(x.pasos.length, 5); }
  assert.match(a.pasos[1][1], /debajo del freno \(90,00\)/); assert.match(a.pasos[4][1], /parte del plan/); assert.match(b.pasos[4][1], /ganancia grande/); assert.match(c.pasos[4][1], /no asegura/); assert.match(d.pasos[4][1], /más de lo planeado/);
  assert.match(b.cien, /ganó \$1,17/);                                                                 // 4*.9975*1.3*.9975 - 4
});
test('frenada: usa el freno y la salida del bot, no "guardar hasta hoy"', () => {
  const o = { t: 9, moneda: 'ETH-USD', voto: 'Hold', compro: false, porque_no: 'voto', t_senal: 0 }, r = p.cantidad * 89.5 * .9975;
  const vendida = X.frenada({ ...o, sombra: { posiciones: {}, cerradas: [{ ...p, abre: 0, cierra: 864000, salida: 89.5, aporte: r - gasto, motivo_salida: 'salto el freno' }] } }, { u: 40, cfg }); sano(vendida);
  assert.match(vendida.pasos[2][1], /^Nada/); assert.match(vendida.pasos[3][1], /vendido el .* a 89,50, porque saltó el freno\. Frenarla evitó/);
  assert.match(vendida.cien, /recibido \$3,56: habría perdido \$0,44/); assert.doesNotMatch(todo(vendida), /hoy/i);      // el precio de hoy (40) ya no cuenta
  const abierta = X.frenada({ ...o, sombra: { posiciones: { 'ETH-USD': p }, cerradas: [] } }, { u: 110, cfg }); sano(abierta); assert.match(abierta.cien, /valdría \$4,39: iría ganando \$0,39/);
  assert.match(X.frenada({ ...o, sombra: { posiciones: { 'ETH-USD': p }, cerradas: [] } }, { u: 89, cfg }).pasos[3][1], /bajo su freno/);
  const sin = X.frenada({ ...o, voto: 'Buy', porque_no: 'chica', sombra: null }, { u: null, cfg }); sano(sin); assert.match(sin.pasos[1][1], /menos de 1%/);
});
test('ahora: explica que espera en cada caso', () => {
  const T = 1e6, e = (c = {}, x = {}) => ({ revisado: T, reglas, hay_clave: true, opiniones: [], pendientes: [], carteras: { reglas: { efectivo: 1, posiciones: {}, cerradas: [], ...c }, ia: { efectivo: 1, posiciones: {}, cerradas: [], ...c } }, ...x });
  const filas = [{ m: 'BTC-USD', u: 100, maximo: 110, tendencia: 120 }, { m: 'ETH-USD', u: 100, maximo: 105, tendencia: 90 }], de = { filas, precioDe: () => 100, t: T };
  const q = X.ahora(e(), cfg, 'reglas', de); assert.equal(q.hechos.length, 0); assert.match(q.pasos[0][1], /^Nada/); assert.match(q.pasos[3][1], /Ethereum: tendría que subir 5,0% y cerrar por encima de 105,00/); assert.match(q.cien, /\$100 están en efectivo/);
  assert.match(X.ahora(e({}, { hay_clave: false }), cfg, 'ia', de).pasos[1][1], /falta la clave/);
  assert.match(X.ahora(e({}, { pendientes: [{ moneda: 'BTC-USD' }] }), cfg, 'ia', de).pasos[1][1], /Espera el voto/);
  assert.match(X.ahora(e(), cfg, 'reglas', { ...de, filas: [{ m: 'BTC-USD', u: 130, maximo: 110, tendencia: 120 }] }).pasos[1][1], /falta que la vela/);
  assert.match(X.ahora(e(), cfg, 'reglas', { ...de, filas: [] }).pasos[1][1], /no guardó los precios/);
  const h = X.ahora(e({ efectivo: .96, posiciones: { 'BTC-USD': { ...p, t: T - 30000 } } }), cfg, 'reglas', de); assert.equal(h.hechos[0].x, 'c:BTC-USD'); assert.match(h.pasos[2][1], /cerca de 0,4%/);
});
test('diccionario: las seis palabras, con y sin datos', () => { for (const a of [[null, null], [{ reglas }, { cerradas: [], posiciones: {}, caida_maxima: 0 }]]) { const d = X.diccionario({ ...cfg, reglas }, ...a); assert.deepEqual(d.map(x => x[0]), ['Operación', 'Freno', 'Riesgo', 'Caída', 'Tendencia', 'Comisión']); assert.doesNotMatch(d.flat().join(), /NaN|undefined/); } });
test('copia a los grandes: compra, venta y espera', () => {
  const g = { ...cfg, grandes: { cuentas: 20, comprar_con: 6, comprar_nuevas: 3, vender_si_menos_de: 3, horas: 24 } }, v = { alza: 7, nuevas: 3, de: 20, horas: 24 };
  const a = X.compra('BTC-USD', { ...p, vio: v }, { u: 110, cfg: g, reglas }); sano(a); assert.match(a.pasos[1][1], /^7 de 20 cuentas .* y 3 de ellas/); assert.match(a.pasos[3][1], /menos de 3/);
  const b = venta(97, 'quedaron pocos grandes', { alza: 2, de: 20, minimo: 3 }); sano(b); assert.match(b.pasos[1][1], /Solo quedaban 2 de 20/); assert.match(b.pasos[4][1], /no asegura que acierten/);
  const l = { lista: {}, lecturas: [1], conteo: { 'BTC-USD': { alza: 7, nuevas: 1 } } };
  assert.match(X.grandes(null, g, 0).espera, /primera lectura/); assert.match(X.grandes(l, g, 0).espera, /no compra/); assert.match(X.grandes({ ...l, falla_t: 5 }, g, 0).espera, /falló/);
  assert.match(X.grandes({ ...l, lecturas: [1, 2] }, g, 0).espera, /al menos 6 de 20/); assert.match(X.grandes(l, g, 0).cerca, /Bitcoin: 7 de 20, y 1 entró/);
});
test('claves de Gemini: que aviso sale en cada caso', () => {
  const t = (p, r, u) => K.claves({ claves: { principal: p, repuesto: r }, clave_usada: u }, 1e6)?.t || '';
  assert.equal(t('bien', 'bien'), ''); assert.equal(K.claves({}, 1), null); assert.match(t('mala', 'bien'), /Estoy usando la clave de repuesto/); assert.match(t('mala', 'mala'), /Ninguna de las dos/);
  assert.match(t('bien', 'falta'), /No encuentro la clave de repuesto/); assert.match(t('bien', 'bien', { uso: 'repuesto', motivo: 'cancelada', t: 1e6 - 9 }), /fue rechazada/); assert.match(t('bien', 'bien', { uso: 'repuesto', motivo: 'cupo', t: 1e6 - 9 }), /se acabó el cupo.*No tienes que hacer nada/); assert.equal(t('bien', 'bien', { uso: 'repuesto', motivo: 'cupo', t: 1e6 - 9e4 }), ''); assert.equal(t('bien', 'bien', { uso: 'principal', t: 1e6 }), '');
});
test('el dinero es solo una cuenta sobre el porcentaje', () => {
  assert.deepEqual(['100', '1.250,50', '50,5', '$ 1.000', '0', 'x', '12.5'].map(K.monto), [100, 1250.5, 50.5, 1000, null, null, 12.5]);
  assert.deepEqual([K.plata(103.694), K.plata(-1.2), K.plata(.001, true), K.plata(3, true), K.plata(-3, true)], ['$103,69', '−$1,20', '$0,00', '+$3,00', '−$3,00']);
});
test('proxima: turno y respaldo', () => {
  const h = 3600, d = 10800 * 9; assert.deepEqual([0, 23 * 60, 40 * 60, 53 * 60, 2 * h].map(x => K.proxima(d + x) - d), [23 * 60, 53 * 60, 53 * 60, 3 * h + 23 * 60, 3 * h + 23 * 60]);
});
