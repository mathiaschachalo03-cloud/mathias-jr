"""LA REGLA. Sigue tendencias en los dos sentidos: gana si lo que sube sigue subiendo, o si lo que baja sigue bajando.
Mira cada moneda en 8 plazos, de 2 dias y medio a 80 dias, y los promedia. Nadie opina: son cuentas.
Entrada: cierres de velas de 6 horas, del mas viejo al mas nuevo. Solo usa datos ya cerrados."""
import math
from collections import deque

VELA, DIAS = 21600, 500          # velas de 6 horas; 500 dias de historia
CRUCES, PLAZOS = ((4, 16), (8, 32), (16, 64)), (10, 20, 40, 80)
POR_ANIO = 1460                  # velas de 6 horas en un anio


def ema(x, n):
    """Promedio que le da mas peso a lo reciente."""
    a, sal, y = 2 / (n + 1), [], None
    for v in x:
        if v is not None:
            y = v if y is None else y + a * (v - y)
        sal.append(y)
    return sal


def extremo(x, n, mejor):
    """Maximo o minimo de las ultimas n velas, contando la actual. None mientras no hay n."""
    d, sal = deque(), []
    for i, v in enumerate(x):
        while d and mejor(v, x[d[-1]]):
            d.pop()
        d.append(i)
        if d[0] <= i - n:
            d.popleft()
        sal.append(x[d[0]] if i >= n - 1 else None)
    return sal


def partes(c, k, ventana, plazos=1):
    """Tres formas clasicas de medir una tendencia, de -1 (baja clara) a 1 (sube clara). k = velas por dia.
    plazos = 1 es lo normal; 0,7 mira plazos mas cortos y 1,5 mas largos."""
    largos = [max(2, round(d * k * plazos)) for d in PLAZOS]
    n, cambio = len(c), [None] + [(b - a) ** 2 for a, b in zip(c, c[1:])]
    cruce = [0.0] * n
    for f, s in CRUCES:
        rap, len_, ruido = ema(c, f * k * plazos), ema(c, s * k * plazos), ema(cambio, s * k * plazos)
        x = [None if not r else (a - b) / math.sqrt(r) for a, b, r in zip(rap, len_, ruido)]
        suma, cuantos, cola = 0.0, 0, deque()
        for i, v in enumerate(x):
            if v is not None:
                suma += abs(v); cuantos += 1
            cola.append(v)
            if len(cola) > ventana:
                w = cola.popleft()
                if w is not None:
                    suma -= abs(w); cuantos -= 1
            cruce[i] = None if cruce[i] is None or v is None or cuantos < 60 * k or suma <= 0 else cruce[i] + max(-2, min(2, v / (suma / cuantos))) / 2
    rompe = [0.0] * n
    for d in largos:
        alto, bajo, va = extremo(c, d, lambda a, b: a >= b), extremo(c, d, lambda a, b: a <= b), None
        for i in range(n):
            if alto[i] is not None:
                va = -1 if c[i] <= bajo[i] else 1 if c[i] >= alto[i] else va
            rompe[i] = None if va is None or rompe[i] is None else rompe[i] + va / len(PLAZOS)
    sal = []
    for i in range(n):
        if cruce[i] is None or rompe[i] is None or i < largos[-1]:
            sal.append(None); continue
        va = sum((c[i] > c[i - d]) - (c[i] < c[i - d]) for d in largos) / len(PLAZOS)
        sal.append((max(-1, min(1, cruce[i] / 3)) + rompe[i] + va) / 3)
    return sal


def senal(cierres, t0, plazos=1):
    """t0 = hora en que empieza la primera vela. Junta la lectura lenta (dias) y la rapida (velas de 6 horas)."""
    fin = [i for i in range(len(cierres)) if (t0 + i * VELA) % 86400 == 64800]      # la vela de las 18:00 cierra el dia
    lenta, rapida = partes([cierres[i] for i in fin], 1, 400, plazos), partes(cierres, 4, 1600, plazos)
    sal, j, dia = [], 0, None
    for i in range(len(cierres)):
        if j < len(fin) and fin[j] == i:
            dia = lenta[j]; j += 1
        sal.append(None if dia is None or rapida[i] is None else (dia + rapida[i]) / 2)
    return sal


def pesos(series, t0, cfg):
    """series = {moneda: cierres}, todas del mismo largo. Devuelve (peso de cada moneda, su tendencia, cuanto se mueve al anio).
    Peso 0,10 = apostar con 10% de la cuenta a que sube; -0,10 = a que baja. Lo que se mueve mas recibe menos."""
    n = len(next(iter(series.values())))
    sen, mov, ret = {}, {}, {}
    for m, c in series.items():
        ret[m] = [None] + [b / a - 1 for a, b in zip(c, c[1:])]
        v = ema([None if r is None else r * r for r in ret[m]], 120)
        sen[m], mov[m] = senal(c, t0, cfg.get("plazos", 1)), [None if i < 119 or not x else math.sqrt(x * POR_ANIO) for i, x in enumerate(v)]
    crudo, gano = [], [None]
    for i in range(n):
        w = {m: sen[m][i] / mov[m][i] for m in series if sen[m][i] is not None and mov[m][i]}
        crudo.append({m: x / len(w) for m, x in w.items()})
        if i:
            gano.append(sum(x * ret[m][i] for m, x in crudo[i - 1].items()))
    cuanto = ema([None if g is None else g * g for g in gano], 240)[-1]
    escala = min(20, cfg["riesgo"] / math.sqrt(cuanto * POR_ANIO)) if cuanto else 0
    w = {m: max(-cfg["tope_moneda"], min(cfg["tope_moneda"], x * escala)) for m, x in crudo[-1].items()}
    total = sum(map(abs, w.values()))
    if total > cfg["tope_total"]:                 # nunca apuesta mas de lo que tiene: sin deuda
        w = {m: x * cfg["tope_total"] / total for m, x in w.items()}
    return w, {m: sen[m][-1] for m in series}, {m: mov[m][-1] for m in series}
