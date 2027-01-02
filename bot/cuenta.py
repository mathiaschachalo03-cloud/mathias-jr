"""La cuenta de mentira. Cobra lo mismo que cobraria una de verdad: el precio de compra o de venta del momento, la comision
y el costo por hora de mantener cada apuesta. El examen con el pasado usa este mismo archivo."""


def nueva(t, dinero):
    return {"version": 2, "inicio": t, "revisado": t, "dinero": dinero, "efectivo": dinero, "posiciones": {}, "cerradas": [], "ordenes": [],
            "comisiones": 0.0, "mantener": 0.0, "pico": dinero, "caida": 0.0, "dia": None, "valor_dia": dinero, "vela": 0, "senal": {}, "vetadas": {}, "filtradas": [], "historia": [], "parado": None}


def valor(c, px):
    return c["efectivo"] + sum(p["cantidad"] * (px[m] - p["entrada"]) for m, p in c["posiciones"].items())


def cobrar(c, m, pago):
    """Costo por hora de mantener la apuesta. Positivo = la cuenta paga; negativo = la cuenta cobra."""
    c["efectivo"] -= pago; c["mantener"] += pago; c["posiciones"][m]["mantener"] += pago


def mover(c, m, cantidad, precio, comision, t, porque=""):
    """Compra (cantidad positiva) o vende (negativa). Lleva la ganancia de cada apuesta desde que abre hasta que cierra."""
    p, cobro = c["posiciones"].get(m), abs(cantidad) * precio * comision
    que = "abre"
    if p:
        que = "aumenta" if p["cantidad"] * cantidad > 0 else "reduce"
    if p and que == "reduce" and abs(cantidad) >= abs(p["cantidad"]) * (1 - 1e-9):      # se cierra del todo (y quiza se da la vuelta)
        resto, cierra = cantidad + p["cantidad"], -p["cantidad"]
        parte = cobro * abs(cierra) / abs(cantidad)
        gana = p["cantidad"] * (precio - p["entrada"])
        c["efectivo"] += gana - parte; c["comisiones"] += parte
        neto = p["ganado"] + gana - parte - p["comisiones"] - p["mantener"]
        c["cerradas"].append({"moneda": m, "lado": "sube" if p["cantidad"] > 0 else "baja", "abre": p["t"], "cierra": t, "entrada": p["entrada"], "salida": precio,
                              "puso": p["puso"], "bruto": p["ganado"] + gana, "comisiones": p["comisiones"] + parte, "mantener": p["mantener"], "neto": neto})
        del c["posiciones"][m]
        c["ordenes"].append({"t": t, "moneda": m, "que": "cierra", "lado": c["cerradas"][-1]["lado"], "dolares": abs(cierra) * precio, "precio": precio, "neto": neto, "porque": porque})
        if abs(resto) * precio > 1e-6 and abs(resto) > abs(cantidad) * 1e-9:
            mover(c, m, resto, precio, comision, t, porque)
        return
    c["efectivo"] -= cobro; c["comisiones"] += cobro
    if not p:
        p = c["posiciones"][m] = {"cantidad": 0.0, "entrada": precio, "t": t, "puso": 0.0, "ganado": 0.0, "comisiones": 0.0, "mantener": 0.0}
    if que == "reduce":
        gana = -cantidad * (precio - p["entrada"])
        c["efectivo"] += gana; p["ganado"] += gana
    else:
        p["entrada"] = (p["entrada"] * abs(p["cantidad"]) + precio * abs(cantidad)) / (abs(p["cantidad"]) + abs(cantidad))
    p["cantidad"] += cantidad; p["comisiones"] += cobro
    p["puso"] = max(p["puso"], abs(p["cantidad"]) * p["entrada"])
    c["ordenes"].append({"t": t, "moneda": m, "que": que, "lado": "sube" if p["cantidad"] > 0 else "baja", "dolares": abs(cantidad) * precio, "precio": precio, "porque": porque})


def juntar(pesos, total, minimo):
    """Con poco dinero, repartir entre todas deja apuestas mas chicas que la orden minima. Pone el mismo total en las tendencias mas fuertes."""
    orden, suma = sorted((m for m in pesos if pesos[m]), key=lambda m: -abs(pesos[m])), sum(map(abs, pesos.values()))
    while orden and abs(pesos[orden[-1]]) * suma / sum(abs(pesos[m]) for m in orden) * total < minimo:
        orden.pop()
    parte = sum(abs(pesos[m]) for m in orden)
    return {m: pesos[m] * suma / parte if m in orden else 0.0 for m in pesos}


def ajustar(c, pesos, px, cfg, t, compra=None, vende=None, decimales=None, solo_reducir=False):
    """Lleva cada apuesta hacia su peso. No hace ordenes de menos del minimo ni por cambios chicos: la comision se comeria la ganancia.
    compra y vende = precio real al que se ejecuta cada lado en ese momento. Una moneda que no viene en pesos no se toca."""
    total, minimo, hechas = valor(c, px), cfg["orden_minima"], 0
    pesos = juntar(pesos, total, minimo)
    for m in sorted(pesos, key=lambda m: -abs(c["posiciones"].get(m, {}).get("cantidad", 0)) * px[m]):
        tiene = c["posiciones"].get(m, {}).get("cantidad", 0.0) * px[m]
        meta = pesos[m] * total
        falta = meta - tiene
        if not tiene and meta or abs(falta) >= minimo and (abs(falta) > cfg["banda"] * abs(meta) or meta == 0):
            n = meta
        elif tiene and (meta * tiene <= 0 or abs(meta) < minimo / 2):
            n = 0.0
        else:
            n = tiene
        if abs(n) < minimo / 2:
            n = 0.0
        if solo_reducir and not (n * tiene >= 0 and abs(n) <= abs(tiene)):
            n = 0.0 if n * tiene < 0 else tiene
        if n == tiene:
            continue
        q = -c["posiciones"][m]["cantidad"] if n == 0 else (n - tiene) / px[m]
        if decimales and n:
            q = round(q, decimales[m])
        if q:
            mover(c, m, q, (compra if q > 0 else vende)[m] if compra else px[m], cfg["comision"], t)
            hechas += 1
    return hechas


def poner_frenos(c, mueve, cfg):
    """Toda operacion tiene freno. Distancia: `freno` veces lo que esa moneda se mueve en un dia, para que no la saque el ruido."""
    for m, p in c["posiciones"].items():
        if "freno" not in p and mueve.get(m):
            p["paso"] = mueve[m] / 365 ** .5; p["mejor"] = p["entrada"]
            p["freno"] = p["entrada"] * (1 - (1 if p["cantidad"] > 0 else -1) * cfg["freno"] * p["paso"])


def vigilar(c, m, velas, cfg, t):
    """velas = [(abre, maximo, minimo)] en orden. Cierra si el precio toco el freno, como si estuviera puesto en la plataforma.
    Cuando la ganancia ya es grande, el freno persigue al precio. Nunca retrocede. Devuelve True si cerro."""
    p = c["posiciones"][m]
    if "freno" not in p:
        return False
    l = 1 if p["cantidad"] > 0 else -1
    for abre, alto, bajo in velas:
        if (p["freno"] - (bajo if l > 0 else alto)) * l >= 0:
            px = p["freno"] if (abre - p["freno"]) * l >= 0 else abre      # si el precio salto por encima del freno, sale a ese precio peor
            mover(c, m, -p["cantidad"], px * (1 - l * cfg["freno_desliz"]), cfg["comision"], t, "freno")
            c.setdefault("vetadas", {})[m] = l                             # no vuelve a entrar en ese sentido hasta que cambie la tendencia
            return True
        mejor = alto if l > 0 else bajo
        p["mejor"] = max(p["mejor"], mejor) if l > 0 else min(p["mejor"], mejor)
        if (p["mejor"] - p["entrada"]) * l >= cfg["persigue_desde"] * p["paso"] * p["entrada"]:
            f = p["mejor"] * (1 - l * cfg["persigue"] * p["paso"])
            p["freno"] = max(p["freno"], f) if l > 0 else min(p["freno"], f)
    return False


def sin_vetadas(c, pesos):
    """Quita del reparto las que tocaron su freno, mientras la tendencia siga igual que cuando salio."""
    v = c.setdefault("vetadas", {})
    for m in [m for m, l in v.items() if m in pesos and pesos[m] * l <= 0]:
        del v[m]
    return {m: 0.0 if m in v else x for m, x in pesos.items()}


def cerrar_todo(c, px, cfg, t, compra, vende, porque):
    for m in list(c["posiciones"]):
        q = -c["posiciones"][m]["cantidad"]
        mover(c, m, q, (compra if q > 0 else vende)[m], cfg["comision"], t, porque)


def anotar(c, px, t, dia):
    """Valor de la cuenta, peor caida y con cuanto empezo el dia."""
    v = valor(c, px)
    if c["dia"] != dia:
        c["dia"], c["valor_dia"] = dia, v
    c["pico"] = max(c["pico"], v); c["caida"] = max(c["caida"], 1 - v / c["pico"]); c["revisado"] = t
    return v
