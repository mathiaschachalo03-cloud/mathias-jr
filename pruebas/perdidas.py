"""Compras perdidas: que propuso cada version, quien la bloqueo y que paso despues. Se corre al final, con las respuestas ya guardadas.
Uso: python3 -m pruebas.perdidas registro.txt [tabla]. Todo en % y con la comision de 0,25% por lado ya restada."""
import json, sys
from bot import archivos as A, experta as X, tabla

leer = lambda n: json.loads((A.RAIZ / "pruebas" / n).read_text("utf-8"))


def cambio(velas, entrada, horas):
    return round((velas[horas - 1][2] / entrada - 1) * 100, 1) if len(velas) >= horas else None


def como_habria_ido(velas, entrada, freno_pct, salidas_):
    """Con su freno y su salida, mirando cada hora como el bot. Despues de 7 dias se vende."""
    f, s = entrada * (1 - freno_pct / 100), max([x["valor"] for x in salidas_], default=0)
    for i, (_, bajo, cierre) in enumerate(velas[:168]):
        if bajo <= f: return round((f / entrada - 1) * 100 - tabla.COMISION, 1), f"freno a las {i + 1} h"
        if cierre < s: return round((cierre / entrada - 1) * 100 - tabla.COMISION, 1), f"salida a las {i + 1} h"
    return (round((velas[167][2] / entrada - 1) * 100 - tabla.COMISION, 1), "7 días") if len(velas) >= 168 else (None, "todavía no se sabe")


def filas(resultados):
    fotos, luego = leer("fotos.json"), leer("despues.json")
    for x in resultados:
        f = fotos[x["i"] - 1]["foto"]
        for m, a in f["activos"].items():
            c = m.split("-")[0]
            if not a["tecnico"] or c not in x["r"]: continue
            p, v, o = a["tecnico"]["precio"], luego[x["i"] - 1][m], x["r"][c]
            sirven, _ = X.salida_y_freno(o, a)
            yield {"i": x["i"], "momento": fotos[x["i"] - 1]["nombre"], "moneda": c, "a_3_dias": cambio(v, p, 72), "a_7_dias": cambio(v, p, 168), "con_su_freno": como_habria_ido(v, p, o["freno_pct"], sirven), "prob": o["prob_sube"], "base": o["base"]["cual"],
                   "versiones": {k: x["sal"][k][c] for k in X.VERSIONES}}


def leer_registro(ruta, cual="real"):
    r = [json.loads(l[l.index("JSON ") + 5:]) for l in open(ruta, errors="replace") if "JSON {" in l]
    return [x for x in r if x["tabla"] == cual]


if __name__ == "__main__":
    for z in filas(leer_registro(sys.argv[1], *sys.argv[2:3])):
        compras = {k: s for k, s in z["versiones"].items() if s["propuso"] in ("comprar", "agregar")}
        print(z["i"], z["momento"][:42].ljust(42), z["moneda"].ljust(4), "3 días", z["a_3_dias"], "7 días", z["a_7_dias"], "| prob", z["prob"], "|", "; ".join(f"{k} propuso {s['propuso']}: " + ("PASA" if s["accion"] == s["propuso"] else "BLOQUEADA por " + s["porque"][:260]) for k, s in compras.items()) or "nadie propuso comprar", ("| con su freno y salida: %s%% (%s)" % z["con_su_freno"]) if compras else "")
