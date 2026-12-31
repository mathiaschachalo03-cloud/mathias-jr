"""Tabla de probabilidades medida con precios de Coinbase. Para un momento t usa solo lo que ya habia terminado en t, tambien los resultados.
Reglas escritas el 31-dic-2026, ANTES de ver los numeros:
- Se compra al cierre diario (UTC) del dia en que ocurre la situacion y se mira el cierre 1, 3 o 7 dias despues (5 y 20 en los fondos).
- Desde julio de 2021, igual que la biblioteca. La historia para saber si un rango es estrecho empieza en enero de 2021.
- Casos separados: despues de contar uno, el siguiente tiene que empezar cuando el anterior ya termino. Todas las cifras salen de esos casos.
- Una sola compra por ruptura: despues de contar una, no se cuenta otra hasta 20 dias despues, cuando el rango ya es otro.
- Menos de 30 casos separados = pocos casos: sirve para frenar, nunca para justificar una compra en las versiones que obedecen a la tabla."""
import bisect, math
from . import situacion as S

D, DESDE, MINIMO, COMISION, ESPERA_RUPTURA = 86400, 1625097600, 30, 0.5, 20      # 1-jul-2021; 0,25% por lado
TITULO = {"cualquiera": "un momento cualquiera", "subio_3": "subió 3% o más en 24 horas", "cayo_3": "cayó 3% o más en 24 horas", "cayo_10": "cayó 10% o más en 24 horas",
          "rompe_arriba": "rompió hacia arriba tras calma", "rompe_abajo": "rompió hacia abajo tras calma", "fondos_salen": "sale dinero de los fondos", "fondos_entran": "entra dinero a los fondos"}
PLAZOS = {k: (5, 20) if k.startswith("fondos") else (1, 3, 7) for k in TITULO}


def calmas(d, q=0.30, minimo=100):
    """Lo mismo que situacion.calma para todos los dias de una vez: cada limite sale solo de los dias anteriores."""
    sal, orden = [None] * (len(d) + 1), []
    for i in range(20, len(d) + 1):
        a = S.ancho(d, i)
        if len(orden) >= minimo: sal[i] = a <= orden[min(len(orden) - 1, int(q * len(orden)))]
        bisect.insort(orden, a)
    return sal


def ocurre(d, flujos=None):
    """{situacion: [indices de los dias en que ocurrio]}. Todo se decide con el cierre de ese dia y lo anterior."""
    c, sal = calmas(d), {k: [] for k in TITULO}
    for i in range(1, len(d)):
        sal["cualquiera"].append(i)
        if d[i][0] - d[i - 1][0] == D:
            x = (d[i][4] / d[i - 1][4] - 1) * 100
            if x >= 3: sal["subio_3"].append(i)
            if x <= -3: sal["cayo_3"].append(i)
            if x <= -10: sal["cayo_10"].append(i)
        if i >= 20 and c[i]:
            if d[i][4] > max(x[2] for x in d[i - 20:i]): sal["rompe_arriba"].append(i)
            if d[i][4] < min(x[3] for x in d[i - 20:i]): sal["rompe_abajo"].append(i)
        if flujos:
            f = S.fondos(flujos, d[i][0] + D)
            if f and f["promedio_5_dias_millones"] >= 100: sal["fondos_entran"].append(i)
            if f and f["promedio_5_dias_millones"] <= -100: sal["fondos_salen"].append(i)
    return sal


def separados(indices, dias, minimo=0):
    sal = []
    for i in indices:
        if not sal or i - sal[-1] >= max(dias, minimo): sal.append(i)
    return sal


def casos(d, indices, dias, t, situacion="", desde=DESDE):
    """[(dia, ganancia %)] de los casos separados cuyo final ya se conocia en t."""
    es = separados([i for i in indices if d[i][0] >= desde], dias, ESPERA_RUPTURA if situacion.startswith("rompe") else 0)
    return [(d[i][0], (d[i + dias][4] / d[i][4] - 1) * 100) for i in es if i + dias < len(d) and d[i + dias][0] + D <= t and d[i + dias][0] - d[i][0] == dias * D]


def cifras(v):
    """De una lista de ganancias en %."""
    n = len(v)
    if not n: return None
    s, p = sorted(v), sum(x > 0 for x in v) / n
    return {"sube_pct": round(p * 100), "media_pct": round(sum(v) / n, 2), "mediana_pct": round((s[(n - 1) // 2] + s[n // 2]) / 2, 2), "casos": n, "margen_pct": round(196 * math.sqrt(max(p * (1 - p), .25 / n) / n))}


def nombre(s, dias):
    return f"{TITULO[s]}, a {dias * 24} horas" if dias < 5 else f"{TITULO[s]}, a {dias} días"


def filas(d, t, situaciones, flujos=None, desde=DESDE):
    """La tabla de hoy: un momento cualquiera y las situaciones que se cumplen. d: velas diarias desde enero de 2021."""
    d, sal = S.cerradas(d, t, D), {}
    o = ocurre(d, flujos)
    for s in ["cualquiera"] + [x for x in situaciones if x in TITULO]:
        for h in PLAZOS[s]:
            x = cifras([g for _, g in casos(d, o[s], h, t, s, desde)])
            if x: sal[nombre(s, h)] = dict(x, comision_pct=COMISION, media_menos_comision_pct=round(x["media_pct"] - COMISION, 2))
    return sal


def alcanza(fila, veces):
    """None si la fila permite comprar a una version que obedece a la tabla; si no, por que no. veces: cuantas comisiones debe ganar."""
    if not fila: return "la tabla no tiene una fila para esta idea"
    if fila["casos"] < MINIMO: return f"pocos casos en la tabla ({fila['casos']}, mínimo {MINIMO})"
    if fila["media_pct"] < veces * COMISION: return f"la tabla da {fila['media_pct']}% de media y pide {veces * COMISION}% ({veces} veces la comisión)"
    return None
