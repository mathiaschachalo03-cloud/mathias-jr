"""Examen con el pasado: las 10 monedas, varios anos, comisiones incluidas. Escribe PASADO.md y estado/examen.json.
Con --si-toca solo corre si nunca se hizo, si cambiaron las reglas o si ya paso un mes."""
import sys, time
from . import archivos as A, cartera as K, datos, motor

MES = 30 * 86400


def en_uso(cfg):
    """Se examinan las reglas que el bot usa hoy, incluido lo aprendido, y lo que cambia el resultado."""
    e = A.leer("estado.json")
    return {"reglas": e["reglas"] if e else cfg["reglas"], "monedas": cfg["monedas"], "costo": cfg["costo_por_lado"], "costo_alto": cfg["examen"]["comision_alta"], "rapida": cfg["rapida"]}


def toca(cfg, ahora):
    x = A.leer("examen.json")
    return not x or x["con"] != en_uso(cfg) or ahora - x["t"] > MES


def examen(cfg, v, fin):
    """Cada examen se hace dos veces: con la comision de las alcancias y con una mas alta, para ver si la ganancia aguanta."""
    con = en_uso(cfg)
    alto = dict(cfg, costo_por_lado=con["costo_alto"])
    dos = lambda r: [dict(f, alta={k: g[k] for k in ("bot", "caida", "operaciones", "btc")}) for f, g in zip(filas(cfg, v, fin, r), filas(alto, v, fin, r))]
    return {"t": fin, "con": con, "filas": dos(con["reglas"]), "rapida": dos(con["rapida"])}


def filas(cfg, v, fin, reglas):
    filas = []
    for anios in (5, 4, 3, 2, 1):
        d = fin - anios * 365 * 86400
        r = K.resumen(motor.probar_pasado(v, reglas, cfg, datos.POR_DIA, d))
        b = [x for x in v["BTC-USD"] if x[0] >= d]
        btc = b[-1][1] / b[0][1] * (1 - cfg["costo_por_lado"]) - 1      # mismas reglas que para el bot: comision y ultima apertura
        filas.append({"anios": anios, "bot": r["retorno"], "caida": r["caida"], "operaciones": r["operaciones"], "btc": btc})
    return filas


def tabla(titulo, filas, tope, con):
    peor, alta = max(f["caida"] for f in filas), max(f["alta"]["caida"] for f in filas)
    c = lambda x: f"{x:.2%}".replace(".", ",")
    return [f"## {titulo}", "", f"**Peor caida: {peor:.1%}. " + (f"NO pasa el tope de {tope:.0%}.**" if peor > tope else f"Pasa el tope de {tope:.0%}.**"), "",
            f"Con comision de {c(con['costo_alto'])}: peor caida {alta:.1%}. " + ("NO pasa el tope." if alta > tope else "Pasa el tope."), "",
            f"| Desde | Bot con {c(con['costo'])} | Bot con {c(con['costo_alto'])} | Peor caida | Operaciones | Bitcoin sin tocar |", "|---|---|---|---|---|---|"] + [
            f"| hace {f['anios']} anos | {f['bot']:+.1%} | {f['alta']['bot']:+.1%} | {f['caida']:.1%} | {f['operaciones']} | {f['btc']:+.1%} |" for f in filas] + [""]


def escribir(x, cfg):
    tope = cfg["puerta"]["caida_maxima"]
    L = ["# Examen con el pasado", "", "Esto no promete nada del futuro.", ""] + tabla("Solo reglas", x["filas"], tope, x["con"]) + tabla("Rapida", x["rapida"], tope, x["con"])
    L += ["## Copia a los grandes", "", "No tiene examen: no hay forma honesta de saber que cuentas habria elegido antes."]
    (A.RAIZ / "PASADO.md").write_text("\n".join(L) + "\n", "utf-8")
    A.guardar("examen.json", x)
    print("\n".join(L))


if __name__ == "__main__":
    cfg, fin = A.config(), int(time.time())
    if "--si-toca" in sys.argv and not toca(cfg, fin):
        print("El examen esta al dia.")
    else:
        escribir(examen(cfg, datos.traer(cfg["monedas"], 6 * 365 * datos.POR_DIA), fin), cfg)
