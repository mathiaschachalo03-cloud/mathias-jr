"""Aprender sin autoenganarse: un solo cambio a la vez, probado en una copia."""
from . import cartera as K, motor
from .estrategia import LIMITES

EN_SIMPLE = {"entrada_dias": "los días de máximo para comprar", "salida_dias": "los días de mínimo para vender",
             "tendencia_dias": "los días del promedio de tendencia", "freno_atr": "la distancia del freno",
             "riesgo": "el riesgo por operación", "tope_moneda": "el tope por moneda"}


def _nota(c):
    return (c["valor"] - 1) / max(c["caida_maxima"], 0.05)


def variantes(r):
    for k, (lo, hi) in LIMITES.items():
        for f in (0.75, 1.33):
            x = min(max(r[k] * f, lo), hi)
            x = round(x, 1) if k == "freno_atr" else round(x)
            if x != r[k]:
                yield k, dict(r, **{k: x})


def proponer(velas, r, cfg, por_dia, ya_probadas=()):
    """El cambio debe ganar en la parte vieja (75%) Y en la reciente (25%), que no se uso para elegir."""
    tiempos = sorted({x[0] for v in velas.values() for x in v})
    corte = tiempos[int(len(tiempos) * 0.75)]
    base_v = _nota(motor.probar_pasado(velas, r, cfg, por_dia, 0, corte))
    base_n = _nota(motor.probar_pasado(velas, r, cfg, por_dia, corte))
    op = [(_nota(motor.probar_pasado(velas, x, cfg, por_dia, 0, corte)), k, x)
          for k, x in variantes(r) if [k, x[k]] not in list(ya_probadas)]
    if not op:
        return None
    nota, k, x = max(op, key=lambda o: o[0])
    if nota <= base_v or _nota(motor.probar_pasado(velas, x, cfg, por_dia, corte)) <= base_n:
        return None
    return {"cambio": k, "antes": r[k], "despues": x[k], "reglas": x}


def juzgar(copia, principal, t, cfg):
    """None = sigue el duelo; True = la copia reemplaza; False = se descarta."""
    c, n = copia["cartera"], cfg["copia"]
    if t - c["desde"] < n["dias_minimos"] * 86400 or len(c["cerradas"]) < n["operaciones_minimas"]:
        return None
    return c["valor"] - 1 > principal["valor"] / copia["base"] - 1 and c["caida_maxima"] <= copia["caida_principal"] + 0.02
