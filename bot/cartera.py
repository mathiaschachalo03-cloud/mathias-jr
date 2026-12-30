"""La alcancia de mentira. Empieza en 1.0 (= 100%): todo es porcentaje, nunca dolares."""


def nueva(desde):
    return {"desde": desde, "efectivo": 1.0, "posiciones": {}, "cerradas": [], "pico": 1.0,
            "caida_maxima": 0.0, "valor": 1.0}


def valorar(c, precios):
    for m, p in c["posiciones"].items():
        p["ultimo"] = precios.get(m, p["ultimo"])
    c["valor"] = c["efectivo"] + sum(p["cantidad"] * p["ultimo"] for p in c["posiciones"].values())
    c["pico"] = max(c["pico"], c["valor"])
    c["caida_maxima"] = max(c["caida_maxima"], 1 - c["valor"] / c["pico"])
    return c["valor"]


def tamano(c, precio, freno, reglas):
    """Cuanto poner para que, si salta el freno, se pierda aprox. el % de riesgo del total."""
    return min(min(reglas["riesgo"] * precio / freno, reglas["tope_moneda"]) * c["valor"], c["efectivo"])


def comprar(c, moneda, precio, freno, t, cfg, reglas, motivo, vio=None):
    """vio = los numeros que activaron la compra; no deciden nada, quedan guardados para explicarla."""
    if moneda in c["posiciones"] or not 0 < freno < precio:
        return False
    costo, gasto = cfg["costo_por_lado"], tamano(c, precio, freno, reglas)
    if gasto < 0.01 * c["valor"]:
        return False
    c["efectivo"] -= gasto
    c["posiciones"][moneda] = {"cantidad": gasto * (1 - costo) / precio, "gasto": gasto, "entrada": precio,
                               "ultimo": precio, "freno": precio - freno, "t": t, "motivo": motivo, "total": c["valor"], "vio": vio}
    return True


def vender(c, moneda, precio, t, cfg, motivo, vio=None):
    p = c["posiciones"].pop(moneda)
    recibe = p["cantidad"] * precio * (1 - cfg["costo_por_lado"])
    c["efectivo"] += recibe
    c["cerradas"].append({"moneda": moneda, "abre": p["t"], "cierra": t, "entrada": p["entrada"], "salida": precio,
                          "resultado": recibe / p["gasto"] - 1, "aporte": recibe - p["gasto"], "motivo_entrada": p["motivo"], "motivo_salida": motivo,
                          "cantidad": p["cantidad"], "gasto": p["gasto"], "freno": p["freno"], "total": p["total"], "vio_entrada": p["vio"], "vio_salida": vio})


def resumen(c):
    g = [o["aporte"] for o in c["cerradas"]]
    gana, pierde = [x for x in g if x > 0], [-x for x in g if x <= 0]
    return {"retorno": c["valor"] - 1, "caida": c["caida_maxima"], "operaciones": len(g),
            "aciertos": len(gana) / len(g) if g else 0.0,
            "gana_por_1_perdido": sum(gana) / sum(pierde) if sum(pierde) else None}
