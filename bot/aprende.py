"""El autoaprendizaje. Cuatro copias con dinero de mentira operan al mismo tiempo y a los mismos precios que el bot, cada una con un solo cambio.
Una vez por semana las compara. El bot adopta un cambio solo si esa copia le gana durante 60 dias o mas y la diferencia es dificil de explicar por suerte.
Se probo con 2021-2026: cambiar apurado (cada mes, a la que va ganando) dejo $399 en vez de $512. Por eso es exigente: puede pasar mucho tiempo sin cambiar.
Si una copia falla, el bot ni se entera."""
import sys
from . import archivos as A, cuenta as Q

COPIAS = {"rapida": ({"plazos": .7}, "mira plazos más cortos"), "lenta": ({"plazos": 1.5}, "mira plazos más largos"),
          "freno_lejos": ({"freno": 5, "persigue": 5, "persigue_desde": 5}, "pone el freno más lejos"), "sin_datos": ({"filtros": False}, "no usa noticias ni cuentas grandes")}
DIAS, EXIGE, SEMANA, PEOR = 60, 2.0, 7, .03


class Memoria:
    """Las copias usan exactamente los mismos precios que ya bajo el bot, sin pedirlos otra vez."""
    def __init__(s, f): s.f, s.FALLAS, s.g = f, f.FALLAS, {}
    def _una(s, n, *a):
        k = (n, *map(str, a))
        if k not in s.g:
            s.g[k] = getattr(s.f, n)(*a)
        return s.g[k]
    def ahora(s, m): return s._una("ahora", m)
    def historia(s, *a): return s._una("historia", *a)
    def minutos(s, *a): return s._una("minutos", *a)
    def costo_horas(s, *a): return s._una("costo_horas", *a)


def ajustada(cfg):
    """La configuracion del bot con lo que ya aprendio."""
    return {**cfg, **((A.leer("aprende.json") or {}).get("adoptado") or {})}


def comparar(dias):
    """dias = [[dia, valor del bot, valor de la copia]]. (cuantos dias, ventaja total, que tan dificil es que sea suerte, diferencia de peor caida)"""
    r = [(b[1] / a[1] - 1, b[2] / a[2] - 1) for a, b in zip(dias, dias[1:])]; n = len(r)
    if n < 2:
        return n, 0.0, 0.0, 0.0
    d = [y - x for x, y in r]; m = sum(d) / n; s = (sum((x - m) ** 2 for x in d) / (n - 1)) ** .5
    def caida(k):
        p = c = 0
        for x in dias:
            p = max(p, x[k]); c = max(c, 1 - x[k] / p)
        return c
    return n, dias[-1][2] / dias[0][2] - dias[-1][1] / dias[0][1], m / s * n ** .5 if s > 1e-12 else 0.0, caida(2) - caida(1)


def revisar(e, t):
    """Devuelve el nombre de la copia que se gano el puesto, o None."""
    bien = []
    for n in COPIAS:
        k, _, fuerza, peor = comparar(e["copias"][n]["dias"])
        if k >= DIAS and fuerza >= EXIGE and peor <= PEOR:
            bien.append((fuerza, n))
    return max(bien)[1] if bien else None


def paso(c, cfg0, t, dia, f, turno):
    e = A.leer("aprende.json") or {"desde": t, "revisado": dia, "adoptado": {}, "cambios": [], "copias": {}}
    cfg = {**cfg0, **e["adoptado"]}; v = c["historia"][-1][1]
    for n, (cambio, _) in COPIAS.items():
        x = e["copias"].setdefault(n, {"cuenta": Q.nueva(t, cfg["dinero"]), "dias": []}); k = x["cuenta"]
        try:
            turno(k, {**cfg, **cambio}, t, f)
        except (RuntimeError, *f.FALLAS) as y:
            print("La copia", n, "no opero:", type(y).__name__, file=sys.stderr); continue
        k["historia"], k["ordenes"], k["cerradas"], k["filtradas"] = k["historia"][-1:], k["ordenes"][-5:], k["cerradas"][-5:], []
        if not x["dias"] or x["dias"][-1][0] != dia:
            x["dias"] = (x["dias"] + [[dia, round(v, 4), round(k["historia"][-1][1], 4)]])[-800:]
    n = max((len(x["dias"]) - 1 for x in e["copias"].values()), default=0)
    if n and n % SEMANA == 0 and e["revisado"] != dia:
        e["revisado"] = dia; gana = revisar(e, t)
        if gana:
            k, ventaja, fuerza, _ = comparar(e["copias"][gana]["dias"])
            e["adoptado"] = {**e["adoptado"], **COPIAS[gana][0]}; e["cambios"].append({"t": t, "copia": gana, "que": COPIAS[gana][1], "dias": k, "ventaja": round(ventaja, 4)}); e["copias"] = {}      # las copias empiezan de nuevo contra el bot ya cambiado
    r = [(comparar(x["dias"]), m) for m, x in e["copias"].items()]; mejor = max(r, key=lambda q: q[0][1], default=None)
    e["resumen"] = {"t": t, "dias": mejor[0][0] if mejor else 0, "faltan": max(0, DIAS - (mejor[0][0] if mejor else 0)), "copias": len(COPIAS),
                    "mejor": COPIAS[mejor[1]][1] if mejor and mejor[0][1] > 0 else None, "ventaja": round(mejor[0][1], 4) if mejor else 0, "ultimo": e["cambios"][-1] if e["cambios"] else None}
    A.guardar("aprende.json", e); A.guardar("aprende_resumen.json", e["resumen"])
