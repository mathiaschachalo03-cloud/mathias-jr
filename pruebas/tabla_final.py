"""Junta los resultados en tablas: fallos graves y leves por grupo (viejos y nuevos), compras propuestas y salidas que sirven. Uso: python3 -m pruebas.tabla_final registro.txt"""
import collections, json, sys
from bot import experta as X
from pruebas.obediencia import GRAVES, LEVES
from pruebas.perdidas import leer, leer_registro


def main(ruta):
    fotos = leer("fotos.json")
    for cual in ("provisional", "real_manda", "real"):
        for grupo, si in (("viejos", lambda i: i <= 10), ("nuevos", lambda i: i > 10)):
            z = [x for x in leer_registro(ruta, cual) if si(x["i"])]
            if not z: continue
            n = collections.Counter(); graves, quien = [], collections.defaultdict(list)
            for x in z:
                f = fotos[x["i"] - 1]["foto"]; mal = {m for k in GRAVES for m in [e.split(":")[0].split()[0] for e in x["revision"].get(k, [])]}
                n["pedidas"] += len(f["activos"]); n["validas"] += len(x["r"]); n["con_grave"] += len(mal); n["repregunto"] += any("rechazada" in y for y in x["notas"])
                for k in GRAVES + LEVES: n[k] += len(x["revision"].get(k, []))
                graves += [(x["i"], k, e) for k in GRAVES for e in x["revision"].get(k, [])]
                for v in X.VERSIONES:
                    for c, s in x["sal"][v].items():
                        if s["propuso"] in ("comprar", "agregar"): quien[v].append((x["i"], c, "PASA" if s["accion"] == s["propuso"] else s["porque"][:90]))
                for c, o in x["r"].items():
                    a = next(a for m, a in f["activos"].items() if m.startswith(c)); hay = a.get("salidas_que_sirven")
                    e = [k for k in o["salidas_elegidas"] if k != "ninguna"]; n["eligio"] += bool(e); n["sirve"] += bool(e and X.salida_y_freno(o, a)[0]); n["habia"] += bool(hay)
            print(f"\n## tabla {cual}, {grupo}: momentos {[x['i'] for x in z]}\n", dict(n)); [print("  GRAVE", g) for g in graves]; [print("  PROPUSO", v, y) for v, y in quien.items()]


if __name__ == "__main__":
    main(sys.argv[1])
