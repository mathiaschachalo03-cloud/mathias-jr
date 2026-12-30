"""Precios recientes para el panel. Solo mira: no compra, no vende y no cambia la memoria.
estado/mercado.json se publica con el panel pero no se guarda en el repositorio (cambia entero cada vez)."""
import time
from . import archivos as A, datos


def resumir(velas, reglas, por_dia, cuantas=180, rapida=None):
    """Lo mismo que miran las reglas: maximo de los dias de entrada y promedio de tendencia, con velas ya cerradas."""
    def niveles(listas, r):
        ne, nt = int(r["entrada_dias"] * por_dia), int(r["tendencia_dias"] * por_dia)
        return {"maximo": max(x[2] for x in listas[-ne:]), "tendencia": sum(x[4] for x in listas[-nt:]) / len(listas[-nt:])}
    sal = {}
    for m, v in velas.items():
        sal[m] = dict(niveles(v[:-1], reglas), velas=v[-cuantas:])
        if rapida:
            sal[m]["rapida"] = niveles(v[:-1], rapida)
    return sal


def traer(cfg, e, traer=datos.traer, ahora=None):
    ahora, r = int(ahora or time.time()), e["reglas"]
    ms = dict.fromkeys(cfg["monedas"] + ["BTC-USD"] + [m for c in e["carteras"].values() for m in c["posiciones"]])
    n = int(max(r["entrada_dias"], r["tendencia_dias"]) * datos.POR_DIA) + 60
    A.guardar("mercado.json", {"t": ahora, "monedas": resumir(traer(list(ms), n, ahora=ahora), r, datos.POR_DIA, rapida=cfg["rapida"])})
