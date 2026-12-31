"""Prueba del revisor (Helium). Usa los 20 momentos congelados y las respuestas ya guardadas de la IA de siempre. No compra y no guarda nada.
Le pregunta solo dos cosas: las compras que pasaron los limites del codigo en alguna version, y las compras abiertas con una salida por noticia cuando hay titulares.
Uso: python3 -m pruebas.revisar [numeros] [modelo=...] [--seco]. Con el primer 'cupo agotado' se detiene, sin usar la clave de repuesto."""
import json, sys, time
from bot import archivos as A, clave, experta as X, revisor as V
from pruebas.obediencia import SinCupo, cuidadoso, poner_tabla

leer = lambda n: json.loads((A.RAIZ / "pruebas" / n).read_text("utf-8"))


def pendientes(solo=()):
    """[(momento, 'compra' o 'noticia', moneda, versiones)]"""
    fotos, sal = leer("fotos.json"), []
    for i, x in enumerate(fotos, 1):
        if x["foto"]["noticias"] and V.abiertas(x["foto"]): sal.append((i, "noticia", None, list(V.abiertas(x["foto"]))))
    for z in leer("respuestas.json"):
        for c in z["r"]:
            pasan = [v for v in X.VERSIONES if z["sal"][v][c]["accion"] in ("comprar", "agregar")]
            if pasan: sal.append((z["i"], "compra", c, pasan))
    return [x for x in sal if not solo or x[0] in solo]


def main():
    clave.tapar_salidas()
    ops, solo = dict(x.split("=", 1) for x in sys.argv[1:] if "=" in x), [int(x) for x in sys.argv[1:] if x.isdigit()]
    cfg, fotos, resp = {"modelo_revisor": ops.get("modelo", "gemini-4-helium")}, leer("fotos.json"), {z["i"]: z for z in leer("respuestas.json")}
    lista = pendientes(solo); print("REVISOR", cfg["modelo_revisor"], "| consultas:", len(lista))
    for i, que, c, vs in lista:
        f = fotos[i - 1]["foto"]; print(f"\n===== {i}. {fotos[i - 1]['nombre']} | {que} {c or ''} | {vs}", flush=True)
        if "--seco" in sys.argv: continue
        poner_tabla(f, "real"); t0 = time.time(); enviar = lambda *a: cuidadoso(*a, limite=300)
        try: r, uso = V.noticias(f, cfg, enviar=enviar) if que == "noticia" else V.compra(f, c + "-USD", resp[i]["r"][c], cfg, enviar=enviar)
        except SinCupo: print("PARO: se acabó el cupo del revisor"); break
        print("JSON", json.dumps({"i": i, "que": que, "moneda": c, "versiones": vs, "r": r, "uso": uso, "segundos": round(time.time() - t0)}, ensure_ascii=False), flush=True)
        time.sleep(15)


if __name__ == "__main__":
    main()
