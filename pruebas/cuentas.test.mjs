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
test('explica la apuesta', () => { const t = K.porque({ m: 'SOL', sube: false }, { fuerza: -.8, d5: -.02, d20: -.1, d80: .05 }); assert.match(t, /bajó 2,0 % en 5 días.*baja, con una tendencia muy clara: por eso gana si sigue bajando/); });
test('frase', () => assert.equal(K.frase(K.mirar(c, {}, T)), 'Apuesta a que 1 moneda sube y a que 1 moneda baja. Tiene $70 en juego.'));
