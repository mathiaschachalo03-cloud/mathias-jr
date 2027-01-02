import test from 'node:test'; import assert from 'node:assert/strict';
import * as K from '../web/cuentas.js';
const T = 1798754400, c = { dinero: 200, efectivo: 199.5, dia: '2026-12-31', valor_dia: 200, pico: 201, caida: .01, comisiones: .4, mantener: .1, historia: [[T, 200, 1]], cerradas: [{ neto: 1 }, { neto: -.5 }],
  posiciones: { BTC: { cantidad: -.001, entrada: 50000, precio: 50000, t: T, ganado: 0, comisiones: .02, mantener: 0 }, ETH: { cantidad: .01, entrada: 2000, precio: 2000, t: T, ganado: 0, comisiones: .01, mantener: .01 } } };
test('gana en los dos sentidos con precios en vivo', () => {
  const x = K.mirar(c, { BTC: 49000, ETH: 2100 }, T + 60);
  assert.ok(Math.abs(x.valor - 201.5) < 1e-9); assert.ok(Math.abs(x.hoy - 1.5) < 1e-9); assert.equal(x.bajan, 1); assert.equal(x.suben, 1); assert.ok(Math.abs(x.juego - 70) < 1e-9);
  assert.equal(x.ganadas, 1); assert.equal(x.sumaCerradas, .5);
});
test('sin precio en vivo usa el de la ultima revision', () => assert.equal(K.mirar(c, {}, T).valor, 199.5));
test('formatos', () => { assert.equal(K.plata(-1234.5), '−$1.234,50'); assert.equal(K.plata(.001), '$0,00'); assert.equal(K.pct(.0123), '+1,2 %'); assert.equal(K.hace(7200), '2 horas'); });
test('proxima medicion a la 1:08, 7:08, 13:08 o 19:08', () => { for (const h of [0, 5, 13, 22]) assert.match(K.hora(K.proxima(1798754400 + h * 3600)), /^(1|7|13|19):08$/); });
test('explica la operacion', () => { const t = K.porque({ m: 'SOL', sube: false }, { fuerza: -.8, d5: -.02, d20: -.1, d80: .05 }); assert.match(t, /bajó 2,0 % en 5 días.*baja, con una tendencia muy clara: por eso gana si sigue bajando/); });
test('el freno dice cuanto se pierde o se guarda', () => {
  const p = { BTC: { ...c.posiciones.BTC, freno: 55000 } }, a = K.mirar({ ...c, posiciones: p }, {}, T).operaciones[0]; assert.match(K.freno(a), /Freno en \$55\.000.*pierdes unos \$5,02/); assert.equal(a.persigue, false);
  const b = K.mirar({ ...c, posiciones: { BTC: { ...p.BTC, freno: 40000 } } }, { BTC: 38000 }, T).operaciones[0]; assert.match(K.freno(b), /guardas unos \$9,98/); assert.ok(b.persigue);
});
test('noticias viejas no se muestran', () => { const x = { noticias: { t: T, lista: [{ moneda: 'SOL', empuja: 'baja', grave: true, texto: 'Se cayó la red.', fuente: 'Decrypt', t: T }] } }; assert.match(K.tambien(x, T + 60)[0][0], /Solana: Se cayó la red\./); assert.match(K.tambien(x, T + 9 * 3600)[0][0], /Sin datos/); });
test('el aprendizaje cabe en una linea', () => {
  const a = { dias: 20, faltan: 40, copias: 4, mejor: 'mira plazos más largos', ventaja: .012, ultimo: null }, x = K.tambien({}, T, a); assert.equal(x.length, 1); assert.match(x[0][0], /la copia que mira plazos más largos le gana por 1,2 %/); assert.match(x[0][1], /Faltan 40 días/);
  assert.match(K.tambien({}, T, { ...a, dias: 0 })[0][1], /Empezó hoy/);
});
test('frase', () => assert.equal(K.frase(K.mirar(c, {}, T)), 'Opera a que 1 moneda sube y a que 1 moneda baja. Tiene $70 en juego.'));
