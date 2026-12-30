// "Explicame": frases fijas que se llenan con los numeros que el bot guardo. Sin IA y sin inventar motivos:
// si falta un dato, la frase lo dice o no sale.
import { SEG, num, precio, nombre, dia, hora, reglasDe } from './cuentas.js';

const plata = x => '$' + num(x, Math.abs(x - Math.round(x)) < .005 ? 0 : 2), por = (x, d = 1) => num(x * 100, d) + '%', DIA = 86400;
const gano = x => Math.abs(x) < 5e-5 ? 'quedó igual' : x > 0 ? 'ganó' : 'perdió';
const van = x => Math.abs(x) < .005 ? 'va igual' : `va ${x > 0 ? 'ganando' : 'perdiendo'} ${plata(x)}`;
const lista = a => a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' y ' + a.at(-1);
/** Lo que se pierde, sobre el total de la alcancia, si se vende justo en el freno. Incluye las dos comisiones. */
const plan = (p, costo) => (p.gasto - p.cantidad * p.freno * (1 - costo)) / p.total;
const rompio = v => v ? `El precio cerró en ${precio(v.cierre)}: más alto que en los ${num(v.dias, 0)} días anteriores (hasta ${precio(v.maximo)}) y sobre su promedio de ${num(v.dias_promedio, 0)} días (${precio(v.promedio)}).` : 'Rompió su precio más alto de los últimos días a favor de la tendencia.';

const vieron = v => `${v.alza} de ${v.de} cuentas grandes apostaban a la subida, y ${v.nuevas} de ellas entraron o aumentaron en las últimas ${v.horas} horas.`;

export function compra(m, p, { u, cfg, reglas, ia }) {
  const n = nombre(m), r = plan(p, cfg.costo_por_lado), cien = p.gasto / p.total * 100, hoy = p.cantidad * u / p.total * 100;
  return {
    titulo: `Compra de ${n}`, fecha: p.t + SEG,
    pasos: [
      ['Qué hizo', `Compró ${n} a ${precio(p.entrada)}, con ${por(p.gasto / p.total)} de la alcancía.`],
      ['Por qué', p.vio?.alza ? vieron(p.vio) : rompio(p.vio) + (ia ? ' Y los agentes votaron a favor.' : '')],
      ['Cuánto arriesgó', `Cerca de ${por(r, 2)} de la alcancía. Eso perdería si salta el freno, que está en ${precio(p.freno)}.`],
      ['Qué puede pasar ahora', u <= p.freno ? 'El precio ya está bajo el freno: si la vela de 6 horas cierra así, vende.' : p.vio?.alza ? `Si los grandes siguen ahí, la guarda. Vende si cierra bajo el freno o si quedan menos de ${cfg.grandes.vender_si_menos_de} apostando a la subida.` : `Si sigue subiendo, la guarda. Vende si cierra bajo el freno o bajo su precio más bajo de ${num(reglas.salida_dias, 0)} días.`],
    ],
    cien: `De ${plata(100)} en la alcancía, puso ${plata(cien)} en ${n}. Hoy esa parte vale ${plata(hoy)}: ${van(hoy - cien)}. Si salta el freno, perdería cerca de ${plata(r * 100)}; un poco más si el precio cae de golpe.`,
  };
}

export function venta(o, { cfg }) {
  const n = nombre(o.moneda), r = plan(o, cfg.costo_por_lado), real = o.aporte / o.total, d = Math.max(1, Math.round((o.cierra - o.abre) / DIA)), v = o.vio_salida, freno = /freno/.test(o.motivo_salida), gente = /grandes/.test(o.motivo_salida);
  const aprende = o.aporte > 0 ? 'Una ganancia grande puede pagar varias pérdidas chicas. Por eso no vende apenas sube un poco.'
    : -real > r * 1.1 ? 'Perdió más de lo planeado, porque cuando pudo vender el precio ya estaba más abajo del freno. El freno ayuda, pero no es una garantía.'
      : freno ? 'Perder poco también es parte del plan. El freno cortó la pérdida cerca de lo que ya se había aceptado.'
        : gente ? 'Que cuentas grandes apuesten a la subida no asegura que acierten. Por eso arriesga poco en cada compra.' : 'Que un precio rompa su máximo no asegura que siga subiendo. Por eso arriesga poco en cada compra.';
  return {
    titulo: `Venta de ${n}`, fecha: o.cierra + SEG,
    pasos: [
      ['Qué hizo', `Vendió ${n} a ${precio(o.salida)}, ${d === 1 ? '1 día' : d + ' días'} después de comprarlo a ${precio(o.entrada)}. En esta operación ${gano(o.resultado)}${Math.abs(o.resultado) < 5e-5 ? '' : ' ' + por(o.resultado)}.`],
      ['Por qué', freno ? `El precio cerró en ${precio(v?.cierre ?? o.salida)}, por debajo del freno (${precio(o.freno)}).` : gente ? `Solo quedaban ${v.alza} de ${v.de} cuentas grandes apostando a la subida. Con menos de ${v.minimo}, vende.` : `${v ? `El precio cerró en ${precio(v.cierre)}, más bajo que en los ${num(v.dias, 0)} días anteriores (hasta ${precio(v.minimo)}).` : 'Cayó bajo su precio más bajo de los últimos días.'} Para el bot, ahí se acabó la subida.`],
      ['Cuánto arriesgó', `Había aceptado perder cerca de ${por(r, 2)} de la alcancía. Al final ${gano(real)} ${por(real, 2)}.`],
      ['Qué puede pasar ahora', `El dinero volvió al efectivo. Puede comprar ${n} otra vez si ${gente || o.vio_entrada?.alza ? 'los grandes vuelven a entrar' : 'vuelve a romper su máximo'}.`],
      ['Qué se aprende', aprende],
    ],
    cien: `De ${plata(100)} en la alcancía, había puesto ${plata(o.gasto / o.total * 100)}. Al vender recibió ${plata((o.gasto + o.aporte) / o.total * 100)}: ${gano(real)} ${plata(real * 100)}, con las comisiones incluidas.`,
  };
}

/** o.sombra es la compra que no se hizo: el bot la sigue aparte y la vende con su freno y su regla de salida. */
export function frenada(o, { u, cfg }) {
  const n = nombre(o.moneda), costo = cfg.costo_por_lado, p = o.sombra?.posiciones[o.moneda], v = o.sombra?.cerradas[0], x = p || v, r = x ? plan(x, costo) : null;
  const voto = o.porque_no === 'voto' ? { Hold: 'prefirieron esperar', Underweight: 'no quedaron convencidos', Sell: 'votaron en contra' }[o.voto] : null;
  const habria = d => Math.abs(d) < 5e-5 ? 'habría quedado igual' : `habría ${d > 0 ? 'ganado' : 'perdido'}`;
  const pasa = v ? `Si la compraba, el bot la habría vendido el ${dia(v.cierra + SEG)} a ${precio(v.salida)}, porque ${/freno/.test(v.motivo_salida) ? 'saltó el freno' : 'se acabó la subida'}. ${v.aporte < -5e-7 ? 'Frenarla evitó esa pérdida.' : v.aporte > 5e-7 ? 'Frenarla dejó pasar esa ganancia.' : 'Daba igual comprarla o no.'}`
    : p ? (u <= p.freno ? 'Si la compraba, seguiría abierta, pero el precio ya está bajo su freno: si la vela de 6 horas cierra así, la habría vendido.' : 'Si la compraba, todavía la tendría. El bot sigue la cuenta de mentira hasta que toque el freno o se acabe la subida.')
      : `Puede volver a mirar ${n} si rompe su máximo otra vez.`;
  const g = x && x.gasto * 100, hoy = p && p.cantidad * u * 100;
  return {
    titulo: `${n}: no se compró`, fecha: o.t,
    pasos: [
      ['Qué hizo', voto ? `Las reglas querían comprar ${n}, pero los agentes ${voto}. No compró.` : `Las reglas querían comprar ${n} y los agentes votaron a favor, pero no compró.`],
      ['Por qué', o.porque_no === 'chica' ? 'La compra habría sido de menos de 1% de la alcancía, y el bot no hace compras tan chicas.' : o.porque_no === 'freno' ? 'Cuando los agentes respondieron, el precio había caído tanto que ya no se podía poner el freno.' : 'En esta alcancía solo se compra si los agentes lo aprueban. Sus razones están en su texto, en el panel.'],
      ['Cuánto arriesgó', `Nada: no puso dinero.${x ? ` Si compraba, arriesgaba cerca de ${por(r, 2)} de la alcancía.` : ''}`],
      ['Qué puede pasar ahora', pasa],
    ],
    cien: !x ? 'Los $100 se quedaron en efectivo. No hay una compra que comparar.'
      : `De ${plata(100)} en la alcancía, habría puesto ${plata(g)} a ${precio(x.entrada)}. ${v ? `Al vender habría recibido ${plata(g + v.aporte * 100)}: ${habria(v.aporte)}${Math.abs(v.aporte) < 5e-5 ? '' : ' ' + plata(Math.abs(v.aporte) * 100)}, con las comisiones incluidas.` : `Hoy esa parte valdría ${plata(hoy)}: ${van(hoy - g).replace('va ', 'iría ')}. Si saltara el freno, perdería cerca de ${plata(r * 100)}.`}`,
  };
}

/** g = lo que el bot guardo de las cuentas grandes. */
export function grandes(g, cfg, t) {
  const G = cfg.grandes, f = Object.entries(g?.conteo || {}).sort((a, b) => b[1].alza - a[1].alza)[0];
  const espera = !g?.lista ? (g?.falla_t ? 'No pudo leer Hyperliquid, así que todavía no tiene lista. No compra hasta lograrlo.' : 'Falta la primera lectura.')
    : g.falla_t ? 'La última lectura de Hyperliquid falló. No compra hasta que vuelva a leer bien; el freno sigue funcionando.'
      : g.lecturas.length < 2 ? 'Ya hizo la primera lectura. Esa no compra: solo sirve para comparar con las siguientes.'
        : `Que al menos ${G.comprar_con} de ${G.cuentas} cuentas apuesten a la subida en una moneda y que ${G.comprar_nuevas} o más hayan entrado o aumentado en ${G.horas} horas.`;
  return { espera, cerca: f && f[1].alza ? `La moneda con más apuestas a la subida es ${nombre(f[0])}: ${f[1].alza} de ${G.cuentas}, y ${f[1].nuevas} ${f[1].nuevas === 1 ? 'entró o aumentó' : 'entraron o aumentaron'} hace poco.` : '' };
}

/** Lo que hizo en las ultimas 24 horas y, si no hizo nada, que esta esperando. filas = [{m, u, maximo, tendencia}] de cada moneda. */
export function ahora(e, cfg, k, { filas, precioDe, t, g }) {
  const c = e.carteras[k], desde = e.revisado - DIA, ia = k === 'ia', R = reglasDe(e, cfg, k), pos = Object.entries(c.posiciones), costo = cfg.costo_por_lado;
  const hechos = [
    ...pos.filter(([, p]) => p.t + SEG > desde).map(([m, p]) => ({ t: p.t + SEG, x: 'c:' + m, txt: `Compró ${nombre(m)}` })),
    ...c.cerradas.map((o, i) => ({ o, i })).filter(({ o }) => o.cierra + SEG > desde).map(({ o, i }) => ({ t: o.cierra + SEG, x: 'v:' + i, txt: `Vendió ${nombre(o.moneda)}: ${gano(o.resultado)} ${por(o.resultado)}` })),
    ...(ia ? e.opiniones.map((o, i) => ({ o, i })).filter(({ o }) => !o.compro && o.t > desde).map(({ o, i }) => ({ t: o.t, x: 'o:' + i, txt: `No compró ${nombre(o.moneda)}${o.porque_no === 'voto' ? ': los agentes la frenaron' : ''}` })) : []),
  ].sort((a, b) => b.t - a.t);
  const valor = c.efectivo + pos.reduce((a, [m, p]) => a + p.cantidad * precioDe(m, p), 0), efe = c.efectivo / valor;
  const riesgo = pos.reduce((a, [m, p]) => a + Math.max(0, p.cantidad * (precioDe(m, p) - p.freno * (1 - costo))), 0) / valor;
  const libres = filas.filter(f => !c.posiciones[f.m]).map(f => ({ ...f, meta: Math.max(f.maximo, f.tendencia) })), listas = libres.filter(f => f.u > f.meta);
  const cerca = libres.filter(f => f.u <= f.meta).sort((a, b) => a.meta / a.u - b.meta / b.u)[0], opino = m => e.opiniones.some(o => o.moneda === m && t - o.t < 3 * DIA), pend = e.pendientes.map(p => nombre(p.moneda));
  const dos = `romper su precio más alto de ${num(R.entrada_dias, 0)} días y estar sobre su promedio de ${num(R.tendencia_dias, 0)} días`;
  const espera = ia && !e.hay_clave ? 'Esta alcancía solo compra si los agentes lo aprueban, y todavía falta la clave de Gemini.'
    : ia && pend.length ? `Las reglas encontraron ${lista(pend)}. Espera el voto de los agentes.`
      : !filas.length ? 'La última revisión no guardó los precios, así que no puedo decirte qué tan cerca está cada moneda.'
        : !libres.length ? 'Ya tiene compradas todas las monedas que vigila.'
          : ia && listas.length && listas.every(f => opino(f.m)) ? `${lista(listas.map(f => nombre(f.m)))} ${listas.length > 1 ? 'cumplen' : 'cumple'} las condiciones, pero los agentes ya opinaron hace menos de 3 días.`
            : listas.length ? `${lista(listas.map(f => nombre(f.m)))} ${listas.length > 1 ? 'cumplen' : 'cumple'} las condiciones en este momento, pero falta que la vela de 6 horas cierre así.`
              : `Ninguna de las ${libres.length} monedas libres cumple las dos condiciones: ${dos}.`;
  const G = k === 'grandes' && grandes(g, cfg, t);
  const sigue = pos.length ? `Vigila ${pos.length === 1 ? 'su compra' : `sus ${pos.length} compras`} y vende si ${pos.length === 1 ? 'cierra bajo su freno' : 'alguna cierra bajo su freno'} o ${G ? 'los grandes se van' : 'se acaba la subida'}.` : '';
  return {
    hechos,
    pasos: [
      ['Qué hizo', hechos.length ? 'Se movió en las últimas 24 horas. Toca "Explícame" para ver cada caso.' : `Nada en las últimas 24 horas: no compró ni vendió.${pos.length ? '' : ' Todo está en efectivo.'}`],
      ['Qué está esperando', G ? G.espera : espera],
      ['Cuánto arriesga ahora', pos.length ? `Si saltaran todos los frenos, perdería cerca de ${por(riesgo)} de lo que tiene hoy.` : 'Nada. Mientras espera no hay dinero en riesgo.'],
      ['Qué puede pasar ahora', [sigue, G ? G.cerca : cerca && !(ia && !e.hay_clave) ? `La compra más cercana es ${nombre(cerca.m)}: tendría que subir ${por(cerca.meta / cerca.u - 1)} y cerrar por encima de ${precio(cerca.meta)}.` : ''].filter(Boolean).join(' ') || 'Vuelve a revisar cada 3 horas.'],
    ],
    cien: `De cada ${plata(100)} que hay hoy en la alcancía, ${plata(efe * 100)} están en efectivo y ${plata(100 - efe * 100)} en monedas. Esperar no cuesta comisión.`,
  };
}

/** Mini diccionario: que es, a que se parece y cuanto es en este bot. */
export function diccionario(cfg, e, c) {
  const R = e?.reglas || cfg.reglas, costo = cfg.costo_por_lado;
  return [
    ['Operación', 'Una compra y su venta. Hasta que no vende, la ganancia o la pérdida todavía puede cambiar.', 'Como comprar una bici usada para revenderla: solo sabes cuánto ganaste cuando la vendes.', c ? `Lleva ${c.cerradas.length} cerradas y ${Object.keys(c.posiciones).length} abiertas.` : 'Todavía no hay ninguna.'],
    ['Freno', 'El precio donde vende para no seguir perdiendo. Se decide al comprar y no se mueve.', 'Como el fusible de la casa: corta la luz antes de que el daño sea grande.', `Lo pone a ${num(R.freno_atr, R.freno_atr % 1 ? 1 : 0)} veces lo que la moneda suele moverse en un día.`],
    ['Riesgo', 'Lo que acepta perder si la compra sale mal. No es todo lo que puso, solo la parte que perdería hasta el freno.', 'Como prestarle a un amigo solo lo que no te dolería no recuperar.', `Cerca de ${por(R.riesgo)} por operación, más comisiones: unos ${plata(R.riesgo * 100)} de cada ${plata(100)}.`],
    ['Caída', 'Cuánto bajó desde su punto más alto. Puedes ir ganando y aun así estar en una caída.', 'Como subir al piso 10 y bajar al 8: sigues alto, pero bajaste 2 pisos.', `${c ? `La peor hasta ahora es ${por(c.caida_maxima)}. ` : ''}Para dinero real no puede pasar de ${por(cfg.puerta.caida_maxima, 0)}.`],
    ['Tendencia', 'Hacia dónde va el precio en general, sin fijarse en cada subida y bajada.', 'Como la marea: una ola sola no dice nada, pero si cada ola llega más arriba, está subiendo.', `Solo compra si el precio está sobre su promedio de ${num(R.tendencia_dias, 0)} días.`],
    ['Comisión', 'Lo que se cobra por cada compra y por cada venta, ganes o pierdas.', 'Como el peaje de una carretera: pagas al ir y pagas al volver.', `Descuenta ${por(costo, 2)} al comprar y ${por(costo, 2)} al vender: unos ${plata(costo * 200)} por cada ${plata(100)} que compra y vende.`],
  ];
}

/** Las cuatro respuestas de la portada, en simple. x = lo que ya se ve en pantalla. */
export function portada(cual, x) {
  const cuenta = `Es como una libreta: anota que empezó con ${x.con} y va sumando y restando lo que habría pasado.`;
  return {
    vivo: ['¿Está vivo?', [['Qué mira', 'Si el bot hizo su última revisión a tiempo. No está prendido todo el día: despierta cada 3 horas, revisa los precios, decide y se vuelve a dormir. Media hora después de cada turno hay otro de respaldo, por si el primero no salió.'], ['Qué puede salir', '"Sí": revisó hace poco. "Atrasado": pasaron más de 7 horas. "Con error": intentó, pero algo falló.'], ['Si se atrasa', 'Cuando vuelve, revisa todo lo que faltó. Pero mientras duerme no puede vender, así que un freno puede llegar tarde.']]],
    llevo: ['¿Cuánto llevo?', [['Qué muestra', `Cuánto tendrías hoy si hubieras empezado con ${x.con} en la alcancía principal, que se llama Solo reglas. Hoy serían ${x.hoy}.`], ['Es de mentira', cuenta], ['Cambiar el monto', 'Puedes escribir otro monto. Solo cambia esta cuenta: el bot decide siempre en porcentajes, así que se porta igual con $50 que con $5.000.'], ['Las comisiones', 'Ya están descontadas.']]],
    btc: ['¿Voy mejor que Bitcoin?', [['Qué compara', `El bot contra algo muy fácil: comprar Bitcoin el primer día y no tocarlo. El bot va ${x.bot} y Bitcoin va ${x.btc}.`], ['Por qué importa', 'Si no le gana a eso, tanto trabajo no sirve: era mejor comprar Bitcoin y olvidarse.'], ['Cuidado', 'Unos días o semanas no prueban nada. Cuando el mercado cae, el bot puede ganarle a Bitcoin solo por quedarse quieto.']]],
    hace: ['¿Qué hace ahora?', x.pasos],
  }[cual];
}
