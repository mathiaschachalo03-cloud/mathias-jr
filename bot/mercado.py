"""Precios recientes para el panel. Solo mira: no compra, no vende y no cambia la memoria.
estado/mercado.json se publica con el panel pero no se guarda en el repositorio (cambia entero en cada turno)."""
from . import archivos as A


def resumir(velas, reglas, por_dia, cuantas=180):
    """Lo mismo que miran las reglas: maximo de los dias de entrada y promedio de tendencia, con velas ya cerradas."""
    ne, nt, sal = int(reglas["entrada_dias"] * por_dia), int(reglas["tendencia_dias"] * por_dia), {}
    for m, v in velas.items():
        listas = v[:-1]
        sal[m] = {"maximo": max(x[2] for x in listas[-ne:]), "tendencia": sum(x[4] for x in listas[-nt:]) / len(listas[-nt:]),
                  "velas": v[-cuantas:]}
    return sal


def escribir(velas, reglas, por_dia, ahora):
    A.guardar("mercado.json", {"t": ahora, "monedas": resumir(velas, reglas, por_dia)})
