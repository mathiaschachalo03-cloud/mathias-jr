"""Un solo motor para la prueba con el pasado y para el dia a dia. Se decide al
cierre de una vela y se opera a la apertura de la siguiente. Si GitHub se
atrasa o se salta un turno, el resultado es identico: procesa lo que falto."""
from . import cartera as K
from .estrategia import senales


def avanzar(c, velas, reglas, cfg, por_dia, desde, solo_proponer=False, tope=None, traza=None, comprables=None, solo_freno=False):
    """Procesa las velas con tiempo > desde. La ultima vela de cada moneda es la que
    esta en curso: solo se usa su apertura. Con solo_proponer no compra: devuelve las
    oportunidades para que opinen los agentes. En traza queda el valor de cada vela (al
    cierre y tras operar), asi un turno atrasado mide las mismas caidas que uno puntual.
    Solo compra monedas de comprables (todas si es None). Con solo_freno no usa la regla de salida. Devuelve (ultimo_tiempo, candidatas)."""
    sen = {m: senales(v[:-1], reglas, por_dia) for m, v in velas.items()}
    sigue = {m: {v[i][0]: v[i + 1][1] for i in range(len(v) - 1)} for m, v in velas.items()}
    tiempos = sorted({t for s in sen.values() for t in s if t > desde and (tope is None or t <= tope)})
    candidatas = []
    for t in tiempos:
        al_cierre = K.valorar(c, {m: s[t][3] for m, s in sen.items() if t in s})
        for m in list(c["posiciones"]):
            if t not in sen.get(m, {}):
                continue
            _, salir, _, cierre, _, minimo, _ = sen[m][t]
            vio = {"cierre": cierre, "minimo": minimo, "dias": reglas["salida_dias"]}      # para explicarlo despues
            if cierre <= c["posiciones"][m]["freno"]:
                K.vender(c, m, sigue[m][t], t, cfg, "salto el freno", vio)
            elif salir and not solo_freno:
                K.vender(c, m, sigue[m][t], t, cfg, "se acabo la tendencia", vio)
        for m, s in sen.items():
            if t in s and s[t][0] and m not in c["posiciones"] and (comprables is None or m in comprables):
                vio = {"cierre": s[t][3], "maximo": s[t][4], "promedio": s[t][6], "dias": reglas["entrada_dias"], "dias_promedio": reglas["tendencia_dias"]}
                if not solo_proponer:
                    K.comprar(c, m, sigue[m][t], s[t][2], t, cfg, reglas, "rompio su maximo a favor de la tendencia", vio)
                else:
                    candidatas.append({"moneda": m, "t": t, "freno": s[t][2], "precio": sigue[m][t], "vio": vio})
        tras_operar = K.valorar(c, {m: sigue[m][t] for m, s in sen.items() if t in s})
        if traza is not None:
            traza[t] = (al_cierre, tras_operar)
    return (tiempos[-1] if tiempos else desde), candidatas


def seguir(c, velas, reglas, cfg, por_dia, desde, tope):
    """Solo cuida lo que ya esta comprado, con el mismo freno y la misma salida. Nunca compra."""
    avanzar(c, {m: velas[m] for m in c["posiciones"]}, reglas, cfg, por_dia, desde, tope=tope, comprables=())


def probar_pasado(velas, reglas, cfg, por_dia, desde=0, hasta=None):
    if hasta is not None:
        velas = {m: [x for x in v if x[0] <= hasta] for m, v in velas.items()}
    c = K.nueva(desde)
    avanzar(c, {m: v for m, v in velas.items() if len(v) > 2}, reglas, cfg, por_dia, desde)
    return c
