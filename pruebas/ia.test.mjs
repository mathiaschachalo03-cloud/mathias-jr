// El panel de la IA principal: numeros exactos, palabras simples y textos de fuera siempre como texto.
import test from 'node:test';
import assert from 'node:assert/strict';
import * as I from '../web/ia.js';
const T = 1798700000, cfg = { versiones: { normal: { desde: 65 } } }, libro = (o = {}) => ({ efectivo: 1, valor: 1, pico: 1, caida_maxima: 0, hoy: 1, ...o }), ver = () => ({ libros: { '0.0025': libro(), '0.009': libro() }, posiciones: {}, cerradas: [] });
const op = (o = {}) => ({ direccion: 'sube', seguridad: 70, espera_pct: 3, plazo_horas: 24, freno_pct: 2, factores: [{ que: 'noticias', empuja: 'baja', peso: 1, porque: '<img src=x onerror=alert(1)>' }, { que: 'precio', empuja: 'sube', peso: 3, porque: 'Viene subiendo' }], riesgo: 'Una mala noticia', resumen: 'Sube con fuerza', ...o });
const pos = (o = {}) => ({ lado: 'sube', t: T - 3600, vence: T + 80000, entrada: 100, ultimo: 100, freno: 98, objetivo: 103, seguridad: 70, espera: 3, resumen: 'Sube', c: { '0.0025': { gasto: .15, cantidad: .15 * .9975 / 100, mantener: 0, total: 1 }, '0.009': { gasto: .15, cantidad: .15 * .991 / 100, mantener: 0, total: 1 } }, ...o });
const estado = (o = {}) => ({ inicio: T - 86400, dia: new Date((T - 18000) * 1000).toISOString().slice(0, 10), analisis: { t: T - 60, clima: 'En calma', falta: [], activos: { 'BTC-USD': op(), 'PAXG-USD': op({ direccion: 'baja', seguridad: 52, factores: [] }) } }, ia: { ok: true, t: T - 60, detalle: '' }, notas: {}, noches: [], versiones: { cuidadosa: ver(), normal: ver(), atrevida: ver(), subebaja: ver() }, ...o });
const sano = x => assert.doesNotMatch(typeof x === 'string' ? x : JSON.stringify(x), /NaN|undefined|Infinity|\[object/);
test('hoy: en dolares, con las dos comisiones y desde la medianoche', () => {
  const s = estado(), v = s.versiones.normal; for (const l of Object.values(v.libros)) l.efectivo = .85; v.posiciones['BTC-USD'] = pos(); v.libros['0.0025'].hoy = 1;
  const p = I.portada(s, cfg, { 'BTC-USD': 110 }, 200, T); sano(p); assert.equal(p.hoy.b, '+$2,92'); assert.equal(p.hoy.clase, 'sube'); assert.match(p.hoy.x, /^Ganaste hoy/);      // 200 * (.15*.9975*1.1 - .15)
  const [a, b] = I.cuenta(s, 'normal', {}, T); assert.ok(b.total < a.total && a.total < 0); assert.equal(I.cuenta({ ...s, dia: '2020-01-01' }, 'normal', {}, T)[0].hoy.toFixed(4), (-.0004).toFixed(4));
});
test('seguridad y factores en palabras simples', () => {
  const p = I.portada(estado(), cfg, {}, 200, T); sano(p); assert.equal(p.segura.b, '70 de 100'); assert.match(p.segura.x, /De que Bitcoin suba en 24 horas/); assert.equal(p.vio.b, '1 a favor'); assert.match(p.vio.x, /Y 1 en contra de que Bitcoin suba/); assert.equal(p.vio.lista[0].nombre, 'Precio');
  assert.match(I.enPalabras(52), /lanzar una moneda/); assert.match(I.portada(estado({ ia: { ok: false, t: T, detalle: 'cupo agotado' } }), cfg, {}, 200, T).segura.x, /no respondió .*cupo agotado.*no compra/); assert.equal(I.portada(null, cfg, {}, 200, T), null);
});
test('a la baja: gana si cae y descuenta lo de mantener', () => {
  const s = estado(), v = s.versiones.subebaja, p = pos({ lado: 'baja', freno: 102, objetivo: 97 }); p.c['0.0025'].mantener = .001; v.posiciones['BTC-USD'] = p; v.libros['0.0025'].efectivo = .85;
  assert.ok(Math.abs(I.valor(v, '0.0025', { 'BTC-USD': 90 }) - (.85 + .15 * .9975 * 1.1 - .001)) < 1e-9); assert.equal(I.valor(v, '0.0025', { 'BTC-USD': 900 }), .85);
  const x = I.explicar('c:subebaja:BTC-USD', s, cfg, { 'BTC-USD': 90 }); sano(x); assert.match(x.titulo, /Apuesta a la baja/); assert.match(x.cien, /ganando \$1,/); assert.equal(x.pasos.length, 4);
});
test('venta explicada y vista completa sin codigo de fuera', () => {
  const s = estado(), v = s.versiones.normal; v.posiciones['PAXG-USD'] = pos(); v.cerradas.push({ moneda: 'BTC-USD', lado: 'sube', entrada: 100, freno: 98, seguridad: 70, espera: 3, resumen: 'Sube', abre: T - 9000, cierra: T - 60, salida: 98, motivo: 'freno', c: { '0.0025': { resultado: -.025, aporte: -.0037, parte: .15, mantener: 0 }, '0.009': { resultado: -.038, aporte: -.0057, parte: .15, mantener: 0 } } });
  const x = I.explicar('v:normal:0', s, cfg, {}); sano(x); assert.match(x.cien, /puesto \$15,00: perdió \$0,37\. Con la comisión más cara, 0,90%, habría perdido \$0,57/); assert.match(x.pasos[1][1], /^Saltó el freno/);
  const h = I.vista(s, cfg, {}, 200, T); sano(h); assert.doesNotMatch(h, /<img/); assert.match(h, /Dinero de mentira/); assert.match(h, /0,25%/); assert.match(h, /0,90%/); assert.equal(I.explicar('v:normal:9', s, cfg, {}), null); assert.match(I.vista(null, cfg, {}, 200, T), /todavía no/);
  for (const q of ['hoy', 'segura', 'vio', 'hace']) for (const e of [s, null]) { const y = I.pregunta(q, e, cfg, {}, 200, T); sano(y); assert.ok(y.pasos.length); }
});
test('aciertos: las predicciones seguidas no cuentan como pruebas aparte', () => {
  assert.match(I.aciertos(estado({ notas: { a: { n: 40, bien: 22, aparte: 4, aparte_bien: 2 } } })).x, /Acertó 22 de 40.*aparte son 4: acertó 2.*muy pocas/);
});
test('camino: dice donde se detiene', () => {
  const c = { comisiones: [.0025, .009], veces_comision: 3, versiones: { normal: { desde: 65 }, atrevida: { desde: 55 }, subebaja: { desde: 65, baja: true } } }, s = estado(), de = (o, x = s) => { x.analisis.activos['BTC-USD'] = op(o); const r = I.camino(x, c, 'BTC-USD', .01, '7 min'); sano(r); return r; };
  assert.deepEqual(de({ seguridad: 53 }).map(z => z.ok), [true, true, true, false, false]); assert.equal(de({ seguridad: 53 })[3].b, 'Falta 2'); assert.equal(de({ seguridad: 60, direccion: 'baja' })[3].b, 'Falta 5'); assert.equal(de({ espera_pct: 1 })[3].b, 'Gana poco');
  s.versiones.normal.posiciones['BTC-USD'] = pos(); assert.deepEqual(de({}).map(z => z.ok), [true, true, true, true, true]); sano(I.camino(null, c, 'BTC-USD', null, '1 min'));
});
test('ideas y cuentas grandes', () => {
  const [i] = I.ideas({ pendientes: [{ moneda: 'BTC-USD', t: 1, vence: 9, precio: 100, direccion: 'baja', espera_pct: 2 }, { moneda: 'ETH-USD' }] }, 'BTC-USD'); assert.deepEqual(i, { t: 1, vence: 9, de: 100, a: 98, sube: false });
  const g = { lecturas: [{ t: T - 9e3, cuentas: { a: { 'BTC-USD': [1, true] }, b: {}, c: { 'BTC-USD': [-3, false] }, d: {} } }, { t: T, cuentas: { a: { 'BTC-USD': [1, true] }, b: { 'BTC-USD': [5, true] }, c: { 'BTC-USD': [-3, false] }, d: { 'BTC-USD': [.001, false] } } }] }, c = { monedas: ['BTC-USD'], grandes: { horas: 24, aumento_minimo: .05 } };
  const b = I.bandos(g, c, 'BTC-USD', 100, T); assert.deepEqual(b.sube, [{ d: 500, n: true }, { d: 100, n: false }]); assert.deepEqual(b.baja, [{ d: 300, n: false }]); assert.equal(b.fuera, 1); assert.equal(I.bandos(g, c, 'PAXG-USD', 1, T), null); assert.equal(I.bandos(null, c, 'BTC-USD', 1, T), null);
});
test('segunda vuelta: pide 30 operaciones y 60 dias nuevos', async () => {
  const K = await import('../web/cuentas.js'), cfg = { puerta: { operaciones: 100, caida_maxima: .2 }, segunda_vuelta: { operaciones: 30, dias: 60 } }, c = { desde: 0, caida_maxima: .1, cerradas: Array(30).fill({}) };
  assert.equal(K.puerta(c, .1, 0, cfg).length, 4); assert.equal(K.puerta(c, .1, 0, cfg)[0].ok, false);
  assert.deepEqual(K.puerta(c, .1, 0, cfg, 2, 60 * 86400).map(z => z.ok), [true, true, true, true, true]); assert.equal(K.puerta(c, .1, 0, cfg, 2, 59 * 86400)[1].ok, false);
  assert.equal(K.vuelta({}, 'reglas'), 1); assert.equal(K.vuelta({ vueltas: { reglas: { vuelta: 2 } } }, 'reglas'), 2);
});
