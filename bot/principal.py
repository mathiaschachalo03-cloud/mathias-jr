"""La IA principal: una prediccion por hora para sus versiones. Dinero de mentira. Desde el 31-dic-2026 solo opera la atrevida; las otras tres estan en estado/archivo/.
La IA solo opina. Los limites estan aqui, en el codigo, y ninguna respuesta suya puede pasarlos.
Vive en estado/principal.json, aparte: las 4 alcancias de antes no se enteran.
Cada version lleva dos cuentas con las mismas operaciones: una con comision de 0,25% y otra con 0,90%."""
import datetime, json, os, sys, time
from . import archivar, archivos as A, cerebro, clave, datos, fuentes

F, SEG = "principal.json", 300                      # los frenos se revisan con velas de 5 minutos, tambien las horas perdidas
fecha = lambda t: datetime.datetime.fromtimestamp(t - 5 * 3600, datetime.timezone.utc).strftime("%Y-%m-%d")      # dia de Ecuador


def nuevo(cfg, t):
    libro = lambda: {"efectivo": 1.0, "valor": 1.0, "pico": 1.0, "caida_maxima": 0.0, "hoy": 1.0}
    return {"version": 1, "inicio": t, "revisado": t, "dia": fecha(t), "hora": None, "mirado": {}, "precios": {}, "analisis": None, "pendientes": [], "notas": {}, "ultimas": [],
            "ia": {"ok": None, "t": None, "detalle": "", "fallas": 0, "uso": None}, "consultas": {}, "historia": [], "noches": [], "fuentes": {},
            "versiones": {k: {"libros": {str(x): libro() for x in cfg["comisiones"]}, "posiciones": {}, "cerradas": []} for k in cfg["versiones"]}}


# ---------- dinero ----------
def vale(p, c, precio):
    """Lo que vale una posicion. A la baja: contrato respaldado al 100%, gana cuando el precio cae y nunca pierde mas de lo puesto."""
    q = p["c"][c]
    return q["cantidad"] * precio if p["lado"] == "sube" else max(0.0, q["cantidad"] * (2 * p["entrada"] - precio) - q["mantener"])


def valorar(s, precios=None):
    for v in s["versiones"].values():
        for m, p in v["posiciones"].items():
            x = (precios or {}).get(m)
            p["ultimo"] = (x["vende"] if p["lado"] == "sube" else x["compra"]) if x else p["ultimo"]
        for c, l in v["libros"].items():
            l["valor"] = l["efectivo"] + sum(vale(p, c, p["ultimo"]) for p in v["posiciones"].values())
            l["pico"] = max(l["pico"], l["valor"]); l["caida_maxima"] = max(l["caida_maxima"], 1 - l["valor"] / l["pico"])


def cerrar(v, m, precio, t, motivo):
    p, r = v["posiciones"].pop(m), {}
    for c, q in p["c"].items():
        recibe = max(0.0, vale(p, c, precio) - float(c) * q["cantidad"] * precio)
        v["libros"][c]["efectivo"] += recibe
        r[c] = {"resultado": recibe / q["gasto"] - 1, "aporte": (recibe - q["gasto"]) / q["total"], "parte": q["gasto"] / q["total"], "mantener": q["mantener"] / q["gasto"]}
    v["cerradas"].append({k: p[k] for k in ("lado", "entrada", "freno", "seguridad", "espera", "resumen")} | {"moneda": m, "abre": p["t"], "cierra": t, "salida": precio, "motivo": motivo, "c": r})


def tamano(o, ver, cfg):
    """Que parte de la alcancia poner. 0 = no comprar. Todo en porcentajes."""
    base = min(cfg["comisiones"])
    if o["seguridad"] < ver["desde"] or o["direccion"] == "baja" and not ver.get("baja"):
        return 0.0
    if o["espera_pct"] / 100 < cfg["veces_comision"] * 2 * base - 1e-9:      # comprar y vender: dos comisiones
        return 0.0
    nivel = max((p for s, p in cfg["niveles"] if o["seguridad"] >= s), default=0.0)
    return min(nivel, ver["maximo"], cfg["riesgo_maximo"] / (o["freno_pct"] / 100 + 2 * base))


def abrir(v, m, o, x, t, parte):
    sube = o["direccion"] == "sube"
    precio, signo = (x["compra"], 1) if sube else (x["vende"], -1)
    c = {}
    for k, l in v["libros"].items():
        gasto = min(parte * l["valor"], l["efectivo"])
        if gasto < 0.01 * l["valor"]:
            return False
        c[k] = {"gasto": gasto, "cantidad": gasto * (1 - float(k)) / precio, "mantener": 0.0, "total": l["valor"]}
    for k, l in v["libros"].items():
        l["efectivo"] -= c[k]["gasto"]
    v["posiciones"][m] = {"lado": o["direccion"], "t": t, "vence": t + o["plazo_horas"] * 3600, "entrada": precio, "ultimo": precio, "freno": precio * (1 - signo * o["freno_pct"] / 100),
                          "objetivo": precio * (1 + signo * o["espera_pct"] / 100), "seguridad": o["seguridad"], "espera": o["espera_pct"], "resumen": o["resumen"], "costo_t": t, "c": c}
    return True


# ---------- lo que se hace siempre, con IA o sin ella ----------
def frenos(s, m, velas):
    for v in s["versiones"].values():
        for x in velas:
            p = v["posiciones"].get(m)
            if not p or x[0] + SEG <= p["t"]:
                continue
            sube, entera = p["lado"] == "sube", x[0] >= p["t"]      # en la vela en que se compro solo cuenta como cerro
            peor = (x[3] if sube else x[2]) if entera else x[4]
            if peor <= p["freno"] if sube else peor >= p["freno"]:
                salto = (min if sube else max)(p["freno"], x[1]) if entera else x[4]      # si el precio salto el freno, se vende peor
                cerrar(v, m, salto, x[0] + SEG, "freno")


def mantener(s, ahora, pedir):
    """Costo real de sostener los contratos a la baja (Hyperliquid). Si ese rato pagaban en vez de cobrar, no se cuenta a favor."""
    por = {m for v in s["versiones"].values() for m, p in v["posiciones"].items() if p["lado"] == "baja"}
    for m in por:
        ps = [p for v in s["versiones"].values() if (p := v["posiciones"].get(m)) and p["lado"] == "baja"]
        try:
            h = json.loads(pedir(fuentes.HL, {"type": "fundingHistory", "coin": m.split("-")[0], "startTime": int(min(p["costo_t"] for p in ps)) * 1000}))
            h = [(x["time"] / 1000, float(x["fundingRate"])) for x in h]
        except fuentes.FALLAS as x:
            print("Costo de mantener sin dato, se cobra luego:", m, type(x).__name__, file=sys.stderr); continue
        for p in ps:
            for t, r in h:
                if p["costo_t"] < t <= ahora:
                    for q in p["c"].values():
                        q["mantener"] += max(0.0, -r) * q["cantidad"] * p["ultimo"]
            p["costo_t"] = max([p["costo_t"]] + [t for t, _ in h if t <= ahora])


def calificar(s, m, velas, anotar):
    """Que paso con cada prediccion al cumplirse su plazo, se haya comprado o no."""
    quedan = []
    for o in s["pendientes"]:
        fin = next((x for x in velas if x[0] + SEG >= o["vence"]), None) if o["moneda"] == m else None
        if fin is None:
            quedan.append(o); continue
        real = (fin[4] / o["precio"] - 1) * 100
        o = dict(o, final=fin[4], real_pct=round(real, 2), acerto=real > 0 if o["direccion"] == "sube" else real < 0)
        n = s["notas"].setdefault(m, {"n": 0, "bien": 0, "aparte": 0, "aparte_bien": 0, "libre": 0, "bandas": {}})
        aparte = o["t"] >= n["libre"]                 # las seguidas se parecen: solo cuenta aparte la que empezo despues de terminar la anterior
        b = n["bandas"].setdefault(str(max(50, min(90, o["seguridad"] // 10 * 10))), {"n": 0, "bien": 0, "aparte": 0, "aparte_bien": 0})
        for d in (n, b):
            d["n"] += 1; d["bien"] += o["acerto"]; d["aparte"] += aparte; d["aparte_bien"] += aparte and o["acerto"]
        if aparte:
            n["libre"] = o["vence"]
        s["ultimas"] = (s["ultimas"] + [{k: o[k] for k in ("t", "moneda", "direccion", "seguridad", "espera_pct", "plazo_horas", "real_pct", "acerto", "vence")}])[-120:]
        anotar(dict(o, aparte=aparte))
    s["pendientes"] = quedan


def salidas(s, precios, ops, t):
    """Vende si la IA ahora cree lo contrario, o si la idea ya se cumplio o vencio y la IA no la sostiene."""
    for k, v in s["versiones"].items():
        for m in list(v["posiciones"]):
            p, x, o = v["posiciones"][m], precios.get(m), (ops or {}).get(m)
            if not x:
                continue
            sube = p["lado"] == "sube"
            precio = x["vende"] if sube else x["compra"]
            if precio <= p["freno"] if sube else precio >= p["freno"]:
                cerrar(v, m, precio, t, "freno")
            elif o and o["direccion"] != p["lado"] and o["seguridad"] >= 55:
                cerrar(v, m, precio, t, "cambio")
            else:
                llego = precio >= p["objetivo"] if sube else precio <= p["objetivo"]
                if llego or t >= p["vence"]:
                    if o and o["direccion"] == p["lado"] and o["seguridad"] >= s["_desde"][k]:
                        signo = 1 if sube else -1       # la IA la sostiene: nuevo plazo y nueva meta; el freno solo puede acercarse
                        p["vence"], p["objetivo"] = t + o["plazo_horas"] * 3600, precio * (1 + signo * o["espera_pct"] / 100)
                        p["freno"] = (max if sube else min)(p["freno"], precio * (1 - signo * o["freno_pct"] / 100))
                    else:
                        cerrar(v, m, precio, t, "meta" if llego else "plazo")


def compras(s, precios, ops, cfg, t, vendidas):
    hechas = []
    for k, v in s["versiones"].items():
        l = v["libros"][str(min(cfg["comisiones"]))]
        if l["valor"] <= l["hoy"] * (1 - cfg["freno_dia"]):
            continue                                  # perdio 5% hoy: no compra mas hasta manana
        for m, o in sorted(ops.items(), key=lambda z: -z[1]["seguridad"]):
            x = precios.get(m)
            if m in v["posiciones"] or (k, m) in vendidas or not x or x["compra"] / x["vende"] - 1 > cfg["margen_maximo"]:
                continue
            parte = tamano(o, cfg["versiones"][k], cfg)
            if parte and abrir(v, m, o, x, t, parte):
                hechas.append((k, m))
    return hechas


# ---------- un turno ----------
def cotizar(ms, pedir):
    """A cuanto se puede comprar y vender en este momento. La diferencia tambien la paga la alcancia."""
    sal = {}
    for m in ms:
        try:
            x = json.loads(pedir(datos.URL % (m, "ticker")))
            a, b = float(x["ask"]), float(x["bid"])
            if 0 < b <= a:
                sal[m] = {"compra": a, "vende": b}
        except fuentes.FALLAS as x:
            print("Sin precio en vivo:", m, type(x).__name__, file=sys.stderr)
    return sal


def resumir_historia(h, ahora):
    """Cada hora los ultimos 14 dias; antes, un punto por dia."""
    viejos = {fecha(x["t"]): x for x in h if ahora - x["t"] > 14 * 86400}
    return list(viejos.values()) + [x for x in h if ahora - x["t"] <= 14 * 86400]


def turno(cfg, s, ahora, pedir=fuentes.pedir, pensar=cerebro.pensar, repasar=cerebro.repasar, grandes=None, anotar=lambda o: None, reloj=time.time):
    s, ms = s or nuevo(cfg, ahora), list(fuentes.ACTIVOS)
    archivar.principal(s, cfg, ahora)
    for k in cfg["versiones"]:
        s["versiones"].setdefault(k, nuevo(cfg, ahora)["versiones"][k])
    s["_desde"] = {k: x["desde"] for k, x in cfg["versiones"].items()}
    ayer = s["dia"] if s["dia"] != fecha(ahora) else None
    if ayer:
        s["dia"] = fecha(ahora)
        for v in s["versiones"].values():
            for l in v["libros"].values():
                l["hoy"] = l["valor"]
    antes = {(k, m) for k, v in s["versiones"].items() for m in v["posiciones"]}
    mantener(s, ahora, pedir)
    for m in ms:
        desde = s["mirado"].get(m, ahora // SEG * SEG)
        try:
            v = [x for x in fuentes.velas(m, SEG, desde, ahora, pedir) if x[0] + SEG <= ahora]
        except fuentes.FALLAS as x:                   # se revisan completos en el siguiente turno
            print("Frenos sin revisar:", m, type(x).__name__, file=sys.stderr); s["mirado"].setdefault(m, desde); continue
        frenos(s, m, v); calificar(s, m, v, anotar)
        s["mirado"][m] = v[-1][0] + SEG if v else desde
    foto, s["fuentes"] = fuentes.juntar(ahora, grandes, s["fuentes"], pedir)
    ops, hora = None, ahora // 3600
    if s["hora"] != hora:                             # un analisis por hora, aunque lo despierten varias veces
        try:
            r, uso = pensar(foto, s["notas"], cfg)
            ops = r["activos"]
            s["analisis"] = {"t": ahora, "clima": r["clima"], "activos": ops, "falta": sorted(foto["falta"])}
            s["ia"] = {"ok": True, "t": ahora, "detalle": "", "fallas": 0, "uso": uso}
            s["hora"] = hora
        except cerebro.SinIA as x:                    # si la IA falla o se acaba el cupo, no compra; los frenos siguen
            s["ia"] = {"ok": False, "t": ahora, "detalle": str(x), "fallas": s["ia"]["fallas"] + 1, "uso": None}
        s["consultas"][fecha(ahora)] = s["consultas"].get(fecha(ahora), 0) + 1
    precios, t = cotizar(ms, pedir), int(reloj())
    s["precios"] = {m: dict(x, t=t) for m, x in precios.items()} or s["precios"]
    valorar(s, precios)
    salidas(s, precios, ops, t)
    vendidas = antes - {(k, m) for k, v in s["versiones"].items() for m in v["posiciones"]}
    valorar(s, precios)
    if ops:
        for m, o in ops.items():
            if m in precios:                          # todas se guardan y se califican, aunque no se compre nada
                s["pendientes"].append(dict(o, moneda=m, t=t, vence=t + o["plazo_horas"] * 3600, precio=(precios[m]["compra"] + precios[m]["vende"]) / 2))
        if t - ahora <= 600:                          # nunca se compra con una foto vieja
            compras(s, precios, ops, cfg, t, vendidas)
    valorar(s, precios)
    if ayer and any(s["notas"].values()):
        try:
            s["noches"] = (s["noches"] + [dict(repasar(s["ultimas"], s["notas"], cfg), dia=ayer, t=t)])[-60:]
        except cerebro.SinIA as x:
            print("Sin repaso de la noche:", x, file=sys.stderr)
    s["historia"] = resumir_historia(s["historia"] + [{"t": t, **{k: [round(l["valor"] - 1, 6) for l in v["libros"].values()] for k, v in s["versiones"].items()}}], ahora)
    s["consultas"] = dict(sorted(s["consultas"].items())[-14:])
    s["revisado"] = t
    del s["_desde"]
    return s


def guardar_nota(o):
    f = A.RAIZ / "estado" / "predicciones" / (fecha(o["t"])[:7] + ".jsonl")
    f.parent.mkdir(parents=True, exist_ok=True)
    with open(f, "a", encoding="utf-8") as h:
        h.write(json.dumps(o, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    clave.tapar_salidas()
    notas = []
    s = turno(A.config()["principal"], A.leer(F), int(time.time()), grandes=A.leer("grandes.json"), anotar=notas.append)
    A.guardar(F, s)
    for o in notas:                                   # despues de guardar: si algo fallo antes, no quedan notas repetidas
        guardar_nota(o)
    print("IA:", s["ia"], "| sin dato:", s["analisis"] and s["analisis"]["falta"])
    for m, o in ((s["analisis"] or {}).get("activos") or {}).items():
        print(m, o["direccion"], o["seguridad"], "espera", o["espera_pct"], "en", o["plazo_horas"], "h |", o["resumen"])
    print({k: (round(v["libros"]["0.0025"]["valor"], 5), list(v["posiciones"])) for k, v in s["versiones"].items()})
