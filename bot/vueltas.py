"""Segunda vuelta: la alcancia que llega a la meta empieza de cero y tiene que repetirlo con operaciones y dias nuevos.
Con varias alcancias a la vez, una puede llegar por suerte. Lo de la primera vuelta queda guardado, no se borra."""
from . import cartera as K


def bitcoin(e, k):
    """Cuanto lleva Bitcoin sin tocar desde que empezo esta alcancia, o esta vuelta."""
    i = e.get("inicios", {}).get(k)
    return (1 + e["hold"]) * e["hold_inicio"] / i["btc"] - 1 if i else e["hold"]


def cual(e, k):
    return e.get("vueltas", {}).get(k, {}).get("vuelta", 1)


def condiciones(e, k, cfg):
    """[(que se pide, si cumple, como va)]. La primera vuelta pide muchas operaciones; la segunda, menos pero todas nuevas."""
    c, g, dos = e["carteras"][k], cfg["puerta"], cual(e, k) == 2
    r, hold, pc = K.resumen(c), bitcoin(e, k), lambda x: f"{x * 100:+.1f}%"
    n, dias = cfg["segunda_vuelta"]["operaciones"] if dos else g["operaciones"], int((e["ultimo"] - c["desde"]) // 86400)
    return [(f"{n} operaciones cerradas{' nuevas' if dos else ''}", r["operaciones"] >= n, str(r["operaciones"]))] + (
        [(f"{cfg['segunda_vuelta']['dias']} dias nuevos", dias >= cfg["segunda_vuelta"]["dias"], str(dias))] if dos else []) + [
        ("Ganancia despues de comisiones", r["retorno"] > 0, pc(r["retorno"])),
        ("Mejor que comprar Bitcoin y no tocarlo", r["retorno"] > hold, f"{pc(r['retorno'])} contra {pc(hold)}"),
        (f"Nunca cayo mas de {g['caida_maxima']:.0%}", r["caida"] <= g["caida_maxima"], f"peor caida {r['caida']:.1%}")]


def lista(e, k, cfg):
    return cual(e, k) == 2 and all(x[1] for x in condiciones(e, k, cfg))


def revisar(e, cfg, t, btc):
    """Al final de cada vela. t = la ultima vela procesada; btc = el precio con que empieza la siguiente."""
    for k, c in e["carteras"].items():
        v, x = e.get("vueltas", {}).get(k), condiciones(e, k, cfg)
        if cual(e, k) == 1:
            if not all(z[1] for z in x) or k == "reglas" and e["copia"]:      # si hay un duelo con la copia, primero termina
                continue
            v = e.setdefault("vueltas", {}).setdefault(k, {"pasadas": []})
            v["pasadas"].append({"vuelta": 1, "t": t, "paso": True, "bitcoin": bitcoin(e, k), "cartera": c})
            v.update(vuelta=2, juzgada=False)
            e["carteras"][k] = K.nueva(t)
            e.setdefault("inicios", {})[k] = {"t": t, "btc": btc}
        elif not v["juzgada"] and x[0][1] and x[1][1]:      # se juzga una sola vez, al completar operaciones y dias
            paso = all(z[1] for z in x)
            v["pasadas"].append({"vuelta": 2, "t": t, "paso": paso, "bitcoin": bitcoin(e, k), "resumen": K.resumen(c)})
            v.update(vuelta=2 if paso else 1, juzgada=True)      # si no lo repitio, sigue igual y tiene que volver a llegar a la meta completa
