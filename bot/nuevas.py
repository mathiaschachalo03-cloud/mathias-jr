"""Las tres versiones del cerebro nuevo: Activa, Paciente y Kimi estricta. Dinero de mentira, un solo analisis por hora para las tres.
La IA opina y elige las salidas; los montos, los frenos y los limites los pone este archivo. Toda compra pasa por el critico, en otra consulta.
Vive en estado/nuevas.json, aparte. Corre DESPUES de la atrevida y con un tope diario de consultas, para no dejarla sin cupo.
Usa las mismas cuentas que la atrevida (principal.py): frenos con velas de 5 minutos y dos comisiones, 0,25% y 0,90%."""
import calendar, copy, json, math, re, sys, time
from . import archivos as A, bloqueos, calendario, cerebro as C, clave, experta as X, fuentes, principal as P, revisor, salidas, situacion as S, tabla

F, H, D = "nuevas.json", 3600, 86400
MINUTOS = 15                                          # desde la foto hasta la compra; despues ya es vieja
corto = lambda m: m.split("-")[0]
NOMBRE = {"BTC": "Bitcoin", "ETH": "Ethereum", "PAXG": "oro digital"}
es = lambda x, d=1: f"{abs(x):.{d}f}".replace(".", ",")
jornada = lambda t: (t - 8 * H) // D                 # el cupo de Google empieza de nuevo a las 3:00 de Ecuador


def nuevo(cfg, t):
    s = P.nuevo(dict(cfg, versiones=cfg["versiones"]), t)
    return dict(s, critica={}, ultima={}, memoria=[], uso={"jornada": jornada(t), "van": 0, "sin_cupo": False, "dias": []})


# ---------- dinero ----------
base = lambda cfg: min(cfg["comisiones"])
costos = lambda m, cfg: 2 * base(cfg) + cfg["deslizamiento"][m]      # comprar, vender y lo que el precio suele saltar el freno


def mueve(dias, t):
    """Regla 18: cuanto achicar si la moneda se mueve mas de lo normal. 1 = nada."""
    r = [(x[2] - x[3]) / x[4] for x in S.cerradas(dias, t, D)]
    if len(r) < 60: return 1.0
    v = sorted(sum(r[i - 30:i]) / 30 for i in range(30, len(r) + 1))
    return min(1.0, v[len(v) // 2] / (sum(r[-30:]) / 30))


def lejos_del_redondo(precio, pct):
    """Regla 23: si el freno cae encima de un numero redondo, va 0,7% mas abajo. Devuelve la distancia en %."""
    f = precio * (1 - pct / 100); paso = 10 ** math.floor(math.log10(precio)) / 2; r = math.floor(f / paso) * paso
    otro = (1 - r * .993 / precio) * 100 if r else pct
    return round(otro, 3) if 0 <= f / (r or 1) - 1 <= .005 and otro <= salidas.FRENO_MAXIMO else pct


def pierde(p, m, cfg, c=None):
    """Lo que se perderia (positivo) o ganaria (negativo) si saltara el freno, con comision y deslizamiento. En partes de la alcancia de cuando compro."""
    c = c or str(base(cfg)); q = p["c"][c]
    return (q["gasto"] - q["cantidad"] * p["freno"] * (1 - cfg["deslizamiento"][m]) * (1 - float(c))) / q["total"]


def ultimo_viernes(t):
    x = time.gmtime(t); return x.tm_wday == 4 and time.gmtime(t + 7 * D).tm_mon != x.tm_mon


def tamano(k, v, m, o, cfg, t, extra):
    """(que parte de la alcancia poner en una primera compra, por que no). El freno decide el tamano."""
    r, f, l = cfg["versiones"][k], o["freno_pct"] / 100, v["libros"][str(base(cfg))]
    if k == "activa":                                 # las mismas cuentas que la atrevida
        q = {"direccion": "sube", "seguridad": o["prob_sube"], "espera_pct": o["espera_pct"], "freno_pct": o["freno_pct"]}
        return P.tamano(q, {"desde": cfg["niveles"][0][0], "maximo": r["primera_maxima"]}, dict(cfg, riesgo_maximo=r["riesgo"])), "no alcanza el mínimo de seguridad o de ganancia"
    riesgo, otra = r["riesgo"], {"BTC-USD": "ETH-USD", "ETH-USD": "BTC-USD"}.get(m)
    if k == "kimi":
        abre = [x["abre"] for x in v["cerradas"] if not x.get("parte")] + [p["t"] for p in v["posiciones"].values()]
        if sum(t - x < 7 * D for x in abre) >= r["por_semana"]: return 0.0, f"ya hizo {r['por_semana']} operaciones en 7 días, su máximo"
        riesgo *= extra.get("mueve", {}).get(m, 1)                      # regla 18
        if otra in v["posiciones"]: riesgo /= 2                          # Bitcoin y Ethereum son la misma apuesta
        if l["valor"] / l["pico"] <= .75: riesgo /= 2                     # regla 38
        if ultimo_viernes(t): riesgo *= .75                              # regla 33
        if o["calidad"] == "parcial": riesgo /= 2                         # paso 1 del cerebro
    elif otra in v["posiciones"]: riesgo -= max(0.0, pierde(v["posiciones"][otra], otra, cfg))      # una sola apuesta: el riesgo se suma
    x = min(r["primera_maxima"], riesgo / (f + costos(m, cfg)))
    return max(0.0, x), "ya tiene todo su riesgo puesto en la otra moneda"


def comprar(v, m, o, x, t, parte, medibles):
    q = {"direccion": "sube", "freno_pct": o["freno_pct"], "plazo_horas": int(o["plazo_horas"]), "espera_pct": o["espera_pct"], "seguridad": o["prob_sube"], "resumen": C.texto(o["razon_principal"]["texto"], 260)}
    if not P.abrir(v, m, q, x, t, parte): return False
    p = v["posiciones"][m]
    p.update(primera=p["entrada"], arriesga=o["freno_pct"] / 100, seguro=False, salidas_medibles=medibles, salida_no_medible=C.texto(o["salida_no_medible"], 260) or "ninguno", agregados=[], explicacion=C.texto(o["explicacion"], 500))
    v["ultima_compra"] = t
    return True


def cuanto_agregar(v, m, x, cfg):
    """La regla de dinero: la ganancia ya asegurada por el freno tiene que cubrir TODO lo que puede perder lo nuevo."""
    p = v["posiciones"][m]
    if x["vende"] <= p["entrada"]: return 0.0, "la compra va perdiendo: no se le agrega"
    seguro = -pierde(p, m, cfg)
    if seguro <= 0: return 0.0, "el freno todavía no asegura ganancia"
    l, q = v["libros"][str(base(cfg))], p["c"][str(base(cfg))]
    return seguro * q["total"] / l["valor"] / (1 - p["freno"] / x["compra"] + costos(m, cfg)), ""


def agregar(v, m, x, t, parte, medibles):
    p, g = v["posiciones"][m], {}
    for c, l in v["libros"].items():
        g[c] = min(parte * l["valor"], l["efectivo"])
        if g[c] < .01 * l["valor"]: return False
    for c, l in v["libros"].items():
        q, n = p["c"][c], g[c] * (1 - float(c)) / x["compra"]
        if c == min(v["libros"], key=float): p["entrada"] = (p["entrada"] * q["cantidad"] + x["compra"] * n) / (q["cantidad"] + n)
        q["gasto"] += g[c]; q["cantidad"] += n; l["efectivo"] -= g[c]
    p["agregados"].append({"t": t, "precio": x["compra"], "c": g})
    p["salidas_medibles"] += [y for y in medibles if y["valor"] not in [z["valor"] for z in p["salidas_medibles"]]]
    v["ultima_compra"] = t
    return True


def vender(v, m, precio, t, motivo, detalle="", mitad=False):
    """Usa la misma cuenta de la atrevida. Con mitad, la otra mitad sigue abierta. Anota que habria pasado agregando solo la mitad de lo asegurado."""
    p, resto = v["posiciones"][m], None
    if mitad:
        resto = copy.deepcopy(p)
        for q in [y["c"][c] for y in (p, resto) for c in p["c"]]: q["gasto"] /= 2; q["cantidad"] /= 2
        for y in (p, resto):
            for a in y["agregados"]: a["c"] = {c: g / 2 for c, g in a["c"].items()}
    P.cerrar(v, m, precio, t, motivo)
    _completar(v["cerradas"][-1], p, detalle, mitad)
    if resto: v["posiciones"][m] = resto


def _completar(o, p, detalle="", mitad=False):
    o.update(detalle=detalle, agregados=len(p["agregados"]))
    if mitad: o["parte"] = True
    if p["agregados"]:                                # en sombra: usar solo la mitad de lo asegurado
        o["sombra_mitad"] = {c: r["aporte"] - sum((a["c"][c] * ((1 - float(c)) ** 2 * o["salida"] / a["precio"] - 1)) for a in p["agregados"]) / 2 / p["c"][c]["total"] for c, r in o["c"].items()}


def subir_freno(k, p, m, precio, cfg):
    """El freno solo sube. Paciente y Kimi: al ganar 1 o 1,5 veces lo arriesgado pasa sobre la entrada con sus costos, y desde ahi sigue al precio."""
    veces = cfg["versiones"][k].get("asegura_al_ganar")
    if not veces or not p["seguro"] and precio < p["primera"] * (1 + veces * p["arriesga"]): return
    c = base(cfg)
    sirven = [x for x in (p["entrada"] / ((1 - c) ** 2 * (1 - cfg["deslizamiento"][m])), precio * (1 - p["arriesga"])) if x < precio * .997]
    if sirven and max(sirven) > p["freno"]: p["freno"] = max(sirven)
    p["seguro"] = p["seguro"] or p["freno"] > p["entrada"]


# ---------- lo que se hace siempre, con IA o sin ella ----------
def cuidar(s, cfg, precios, t):
    """Frenos, salidas medibles y subida del freno con el precio de ahora. No pregunta a la IA."""
    for k, v in s["versiones"].items():
        for m in list(v["posiciones"]):
            if m not in precios: continue
            p, x = v["posiciones"][m], precios[m]["vende"]
            hecho = salidas.vigilar(p, {"activos": {m: {"tecnico": {"precio": x}}}}, m)
            if x <= p["freno"]: vender(v, m, x, t, "freno")
            elif hecho: vender(v, m, x, t, "salida", hecho)
            else: subir_freno(k, p, m, x, cfg)
        e = k == "kimi" and calendario.cerca(t)       # regla 6: cerca de un dato, la mitad fuera si el freno no esta en ganancia
        if e and bloqueos.evento({"evento": e}):
            for m in [m for m, p in v["posiciones"].items() if m in precios and pierde(p, m, cfg) > 0 and p.get("evento") != e["que"] + P.fecha(t)]:
                v["posiciones"][m]["evento"] = e["que"] + P.fecha(t)
                vender(v, m, precios[m]["vende"], t, "evento", e["que"], mitad=True)


# ---------- la foto ----------
def lejanas(ahora, pedir):
    """Velas de un dia y de 6 horas desde enero de 2021, y el dinero de los fondos. Lo que no llegue queda sin dato."""
    sal, ini = {}, 1609459200
    for m in fuentes.ACTIVOS:
        for seg in (D, 21600):
            try: sal[m, seg] = fuentes.velas(m, seg, ini, ahora, pedir)
            except fuentes.FALLAS as x: print("Sin historia:", m, seg, type(x).__name__, file=sys.stderr); sal[m, seg] = []
    def uno(n, f):
        try: return f()
        except fuentes.FALLAS as x: print("Sin dato:", n, type(x).__name__, file=sys.stderr)
    dia = lambda x: calendar.timegm(time.strptime(x, "%Y-%m-%d"))
    sal["flujos"] = uno("fondos", lambda: [(dia(x["date"]), x["netFlowUsd"]) for x in json.loads(pedir("https://tftc.io/bitcoin-etf-flows/data.json"))["days"] if x["netFlowUsd"] is not None])
    def miedo():
        x = json.loads(pedir("https://api.alternative.me/fng/?limit=2"))["data"][0]
        return int(x["value"]) if ahora - int(x["timestamp"]) < 2 * D else None
    sal["miedo"] = uno("miedo", miedo)
    return sal


def completar(foto, l, t):
    """Agrega a la foto de siempre lo que pide el cerebro nuevo: tipo de mercado, tabla y salidas medidas."""
    fo, ev = S.fondos(l["flujos"], t), calendario.cerca(t)
    foto.update(fondos=fo, miedo=l["miedo"], evento=ev, mercado={}); extra = {"mueve": {}}
    for m, a in foto["activos"].items():
        dias, seis, tec = S.cerradas(l[m, D], t, D), l[m, 21600], a["tecnico"]
        a.update(tabla_de_hoy=None, salidas_que_sirven=None, mercado_segun_el_codigo=None)
        if not tec or len(dias) < 221 or len(seis) < 900 or dias[-1][0] < t - 3 * D: continue
        antes = [x[4] for x in seis if x[0] + 21600 <= t - 72 * H]
        tec["cambio_pct"]["72h"] = round((tec["precio"] / antes[-1] - 1) * 100, 2)
        h24 = tec["precio"] / (1 + (tec["cambio_pct"]["24h"] or 0) / 100)
        s = S.mirar(t, tec["precio"], dias, seis, h24, (a["deuda"] or {}).get("costo_anual_pct"), fo if m == "BTC-USD" else None, ev and max(0, ev["en_horas"]))
        a.update(mercado_segun_el_codigo=s, tabla_de_hoy=tabla.filas(dias, t, s["situaciones"], l["flujos"] if m == "BTC-USD" and fo else None), salidas_que_sirven=salidas.ofrecer(t, tec, s, dias, seis))
        extra["mueve"][m] = mueve(dias, t)
    return extra


def abiertas(s, precios, t):
    """Lo que tiene cada version, para que la IA decida por separado."""
    return {k: {corto(m): {"entrada": round(p["entrada"], 2), "horas_abierta": round((t - p["t"]) / H), "gana_pct": round((precios.get(m, {"vende": p["ultimo"]})["vende"] / p["entrada"] - 1) * 100, 2), "freno": round(p["freno"], 2),
                           "razon": p["resumen"], "salidas_medibles": p["salidas_medibles"], "salida_no_medible": p["salida_no_medible"]} for m, p in v["posiciones"].items()} for k, v in s["versiones"].items() if v["posiciones"]}


def recuerdo(s, t):
    """Lo decidido en las ultimas 72 horas, cada 6 horas mas la ultima vez."""
    v = [x for x in s["memoria"] if t - x["t"] <= 72 * H]
    return [{"hace_horas": round((t - x["t"]) / H), **x["d"]} for i, x in enumerate(v) if i == len(v) - 1 or x["t"] // (6 * H) != v[i + 1]["t"] // (6 * H)]


def bien_formada(ms):
    """Lo que no cumpla la forma cuenta como 'la respuesta no servia'."""
    def ver(r):
        for c in map(corto, ms):
            o = r[c]
            for k in ("prob_sube", "freno_pct", "espera_pct"):
                if not salidas.numero(o[k]): raise ValueError(k)
            if not 0 <= o["prob_sube"] <= 100 or o["plazo_horas"] not in X.PLAZOS or o["calidad"] not in ("completa", "parcial", "mala"): raise ValueError("fuera de rango")
            o["razon_principal"]["texto"], o["base"]["cual"], o["salida_no_medible"], o["cambiaria"], o["explicacion"], o["ya_ocurrio_lo_no_medible"]["respuesta"], [f["que"] + f["dato"] for f in o["a_favor"] + o["en_contra"]], list(o["salidas_elegidas"])
            if any(o[v]["accion"] not in X.ACCIONES for v in X.VERSIONES): raise ValueError("accion")
        return r
    return ver


# ---------- decir lo que paso, en simple ----------
def simple(x):
    """Un motivo del codigo, sin el nombre de la regla."""
    x = re.sub(r"^(regla \d+|fondos|salida|tabla): ", "", x)
    if y := re.match(r"pocos casos en la tabla \((\d+), mínimo (\d+)\)", x): return f"solo hay {y[1]} casos parecidos en el pasado y pide {y[2]}"
    if y := re.match(r"la tabla da (-?[\d.]+)% de media y pide ([\d.]+)%", x): return f"en casos parecidos {'ganó' if float(y[1]) >= 0 else 'perdió'} {es(float(y[1]))}% de media y pide ganar {es(float(y[2]))}%, para pagar bien la comisión"
    if "no tiene una fila" in x: return "no hay casos parecidos medidos para esa idea"
    if y := re.match(r"seguridad (\d+), mínimo (\d+)", x): return f"la IA ve {y[1]} de 100 de que suba y pide {y[2]}"
    if y := re.match(r"espera ganar ([\d.]+)% y el mínimo es ([\d.]+)%", x): return f"espera ganar {es(float(y[1]))}% y pide {es(float(y[2]))}%, para pagar bien la comisión"
    return re.sub(r"(\d)\.(\d)", r"\1,\2", x)


def resumir(k, t, ver, vendidas, antes, sin_ia):
    """Que hizo en esta hora y por que. ver[moneda] = lo que paso con cada una. Una sola frase para el panel; el detalle va aparte."""
    ms = [m for m in ver if ver[m]["hizo"] in ("compró", "agregó")]
    if ms: m = ms[0]; return {"t": t, "que": ver[m]["hizo"].capitalize(), "moneda": m, "porque": ver[m]["porque"], "falto": ""}
    if vendidas: o = vendidas[-1]; return {"t": t, "que": "Vendió la mitad" if o.get("parte") else "Vendió", "moneda": o["moneda"], "porque": o.get("detalle", ""), "motivo": o["motivo"], "falto": ""}
    if sin_ia: return {"t": t, "que": "Solo cuidó lo comprado" if antes else "No compró", "moneda": None, "porque": sin_ia, "falto": "Que la IA responda."}
    freno = [m for m in ver if ver[m]["quiso"]]
    if freno: m = freno[0]; return {"t": t, "que": "Quiso comprar y no pudo", "moneda": m, "porque": ver[m]["porque"], "falto": ver[m]["falta"][0]}
    ab = [m for m in ver if ver[m]["hizo"] == "mantuvo"]
    m = ab[0] if ab else max(ver, key=lambda m: ver[m]["prob"], default=None)
    return {"t": t, "que": "Mantuvo lo comprado" if ab else "Esperó", "moneda": m, "porque": ver[m]["porque"] if m else "No había precios.", "falto": (ver[m]["falta"] or [""])[0] if m else "Que vuelvan los precios."}


# ---------- un turno ----------
class Contador:
    """Cuenta cada consulta a Google y corta antes de pasar el tope del dia."""
    def __init__(self, uso, tope, enviar): self.uso, self.tope, self.enviar = uso, tope, enviar

    def __call__(self, modelo, llave, cuerpo, limite=180):
        if self.uso["van"] >= self.tope: raise C.SinIA("ya usó las consultas que le tocan hoy")
        self.uso["van"] += 1
        return self.enviar(modelo, llave, cuerpo, limite)


def turno(cfg, s, ahora, pedir=fuentes.pedir, enviar=C.enviar, grandes=None, anotar=lambda o: None, diario=lambda o: None, reloj=time.time, dormir=time.sleep, atrevida=None):
    s, ms = s or nuevo(cfg, ahora), list(fuentes.ACTIVOS)
    for k in cfg["versiones"]: s["versiones"].setdefault(k, nuevo(cfg, ahora)["versiones"][k])
    if s["dia"] != P.fecha(ahora):
        s["dia"] = P.fecha(ahora)
        for l in [l for v in s["versiones"].values() for l in v["libros"].values()]: l["hoy"] = l["valor"]
    u = s["uso"]
    if u["jornada"] != jornada(ahora): u.update(jornada=jornada(ahora), van=0, sin_cupo=False, dias=(u["dias"] + [u["van"]])[-14:])
    cerradas = {k: len(v["cerradas"]) for k, v in s["versiones"].items()}
    # 1. los frenos de los minutos que pasaron
    for m in ms:
        desde = s["mirado"].get(m, ahora // P.SEG * P.SEG)
        try: v = [x for x in fuentes.velas(m, P.SEG, desde, ahora, pedir) if x[0] + P.SEG <= ahora]
        except fuentes.FALLAS as x: print("Frenos sin revisar:", m, type(x).__name__, file=sys.stderr); s["mirado"].setdefault(m, desde); continue
        eran = {k: x["posiciones"].get(m) for k, x in s["versiones"].items()}
        P.frenos(s, m, v); P.calificar(s, m, v, anotar)
        for k, x in s["versiones"].items():
            if eran[k] and m not in x["posiciones"]: _completar(x["cerradas"][-1], eran[k])
        s["mirado"][m] = v[-1][0] + P.SEG if v else desde
    # 2. el precio de ahora: frenos, salidas medibles y subida del freno
    precios = P.cotizar(ms, pedir)
    P.valorar(s, precios); cuidar(s, cfg, precios, ahora); P.valorar(s, precios)
    # 3. un solo analisis por hora para las tres
    if s["hora"] != ahora // H: _pensar(cfg, s, ahora, ms, pedir, enviar, grandes, diario, reloj, dormir, cerradas, atrevida)
    else:
        for k, v in s["versiones"].items():
            if n := v["cerradas"][cerradas[k]:]: s["ultima"][k] = dict(resumir(k, ahora, {}, n, True, None), detalle=s["ultima"].get(k, {}).get("detalle", {}))
    P.valorar(s)
    t = int(reloj())
    s["historia"] = P.resumir_historia(s["historia"] + [{"t": t, **{k: [round(l["valor"] - 1, 6) for l in v["libros"].values()] for k, v in s["versiones"].items()}}], ahora)
    s["revisado"] = t
    return s


def _pensar(cfg, s, ahora, ms, pedir, enviar, grandes, diario, reloj, dormir, cerradas, atrevida):
    u, sin = s["uso"], None
    manda = Contador(u, cfg["consultas_por_dia"], enviar); k_ = {"enviar": manda, "dormir": dormir}
    foto, s["fuentes"] = fuentes.juntar(ahora, grandes, s["fuentes"], pedir)
    extra = completar(foto, lejanas(ahora, pedir), ahora)
    foto = dict(foto, activos={m: a for m, a in foto["activos"].items() if a["tecnico"]})      # sin precio, esa moneda no se analiza
    precios = P.cotizar(ms, pedir); P.valorar(s, precios)
    foto.update(compras=abiertas(s, precios, ahora), memoria=recuerdo(s, ahora))
    r, acc, notas = {}, {}, {"notas": [], "usos": []}
    if atrevida is not None and not atrevida: sin = "La atrevida se quedó sin IA en esta hora: las nuevas no preguntan, para no quitarle cupo."
    elif u["sin_cupo"]: sin = "Se acabó el cupo gratis de la IA hasta las 3:00 de la mañana."
    elif not foto["activos"]: sin = "No llegaron los precios."
    else:
        sit = {x for a in foto["activos"].values() for x in (a["mercado_segun_el_codigo"] or {}).get("situaciones", [])}
        tipo = "pánico" if any((a["mercado_segun_el_codigo"] or {}).get("tipo") == "pánico" for a in foto["activos"].values()) else ""
        pregunta = lambda f, te, c, **k: X.pensar(f, te, c, revisar=bien_formada(f["activos"]), **k)
        acc, r, notas = X.decidir(foto, X.temas(sit, bool(foto["compras"]), tipo, bool(foto["noticias"])), cfg, pregunta, **k_)
        if not r:
            sin = "La IA no respondió: " + next((n["sin_ia"] for n in notas["notas"] if "sin_ia" in n), "sin respuesta") + "."
            u["sin_cupo"] = "cupo agotado" in sin
    s["hora"] = ahora // H if r or sin and u["sin_cupo"] else s["hora"]      # si fue otra falla, se reintenta al proximo despertar
    s["ia"] = {"ok": bool(r), "t": ahora, "detalle": sin or "", "fallas": 0 if r else s["ia"]["fallas"] + 1, "uso": notas["usos"]}
    ver, criticas = {k: {} for k in s["versiones"]}, {}
    if r:
        s["analisis"] = {"t": ahora, "falta": sorted(foto["falta"]), "activos": {m: _resumen(r[corto(m)], foto["activos"][m]) for m in foto["activos"]}}
        s["memoria"] = [x for x in s["memoria"] if ahora - x["t"] <= 72 * H] + [{"t": ahora, "d": {corto(m): {"prob_sube": r[corto(m)]["prob_sube"], **{k: acc[k][corto(m)]["accion"] for k in acc}} for m in foto["activos"]}}]
    # primero todas las ventas; despues las compras, que esperan al critico
    precios = P.cotizar(ms, pedir); P.valorar(s, precios); t = int(reloj())
    cuidar(s, cfg, precios, t)
    antes = {k: set(v["posiciones"]) for k, v in s["versiones"].items()}
    vendidas = {(k, o["moneda"]) for k, v in s["versiones"].items() for o in v["cerradas"][cerradas[k]:]}
    quieren = []
    for k in acc:
        v = s["versiones"][k]
        for m in foto["activos"]:
            c = corto(m); o, a, x = r.get(c), acc[k][c], precios.get(m)
            ver[k][c] = d = {"hizo": "esperó", "quiso": False, "prob": o["prob_sube"] if o else 0, "porque": C.texto(o[k]["porque"], 260) if o else a["porque"], "falta": [], "bloqueos": a["bloqueos"], "anotado": a["anotado"], "propuso": a["propuso"]}
            if m in antes[k]: d["hizo"] = "mantuvo"
            if x and m in v["posiciones"]:
                p, dijo = v["posiciones"][m], C.texto(a["porque"], 260)
                if a["accion"] == "vender todo": vender(v, m, x["vende"], t, "salida" if a["quien"] == "código" else "noticia" if o["ya_ocurrio_lo_no_medible"]["respuesta"] == "sí" else "cambio", dijo); d["hizo"] = "vendió"
                elif a["accion"] == "vender una parte": vender(v, m, x["vende"], t, "cambio", dijo, mitad=True); d["hizo"] = "vendió la mitad"
                elif k == "activa" and (x["vende"] >= p["objetivo"] or t >= p["vence"]):      # como la atrevida: meta o plazo, salvo que la IA la sostenga
                    if o and a["accion"] in ("mantener", "agregar") and o["prob_sube"] >= bloqueos.SEGURIDAD_ACTIVA and 1 <= o["freno_pct"] <= salidas.FRENO_MAXIMO:
                        p["vence"], p["objetivo"], p["freno"] = t + int(o["plazo_horas"]) * H, x["vende"] * (1 + o["espera_pct"] / 100), max(p["freno"], x["vende"] * (1 - o["freno_pct"] / 100))
                    else: vender(v, m, x["vende"], t, "meta" if x["vende"] >= p["objetivo"] else "plazo"); d["hizo"] = "vendió"
            if o and m not in v["posiciones"] and m not in antes[k]:
                falta = a["bloqueos"] or bloqueos.mirar(k, m, o, foto)[0]
                nada = o["base"]["cual"].startswith("un momento cualquiera")
                d["falta"] = [simple(y).replace("en casos parecidos", "no hay una señal especial: en un momento cualquiera" if nada else "en casos parecidos") for y in falta] or [C.texto(o["cambiaria"], 260)]
            if o and a["propuso"] in ("comprar", "agregar") and a["accion"] not in ("vender todo", "vender una parte"):
                if a["propuso"] == "agregar" and k == "activa": continue
                d["quiso"] = a["propuso"] == "comprar"
                if a["accion"] in ("comprar", "agregar") and (k, c) not in {(q, corto(w)) for q, w in vendidas}: quieren.append((k, m, a["accion"]))
    for k, m, que in sorted(quieren, key=lambda z: -r[corto(z[1])]["prob_sube"]):
        v, c, d = s["versiones"][k], corto(m), ver[k][corto(m)]; o, l = r[c], v["libros"][str(base(cfg))]
        no = lambda por: d.update(falta=[por])
        if (que == "comprar") == (m in v["posiciones"]): continue
        if l["valor"] <= l["hoy"] * (1 - cfg["versiones"][k]["freno_dia"]): no(f"hoy perdió {cfg['versiones'][k]['freno_dia'] * 100:.0f}%: no compra más hasta mañana"); continue
        if m not in precios or precios[m]["compra"] / precios[m]["vende"] - 1 > cfg["margen_maximo"]: no("no hay un buen precio para comprar ahora"); continue
        if k == "kimi": o = dict(o, freno_pct=lejos_del_redondo(precios[m]["compra"], o["freno_pct"]))      # regla 23
        parte, porque = tamano(k, v, m, o, cfg, t, extra) if que == "comprar" else cuanto_agregar(v, m, precios[m], cfg)
        if parte < .01: no(porque or "la compra saldría demasiado pequeña"); continue
        if m not in criticas:                         # el critico, en otra consulta. Una por moneda: las tres proponen la misma idea
            criticas[m], uso = revisor.compra(foto, m, r[c], cfg, espera=240, **k_)
            if uso: notas["usos"].append(uso)
            if criticas[m].get("sin_respuesta") and "cupo agotado" in criticas[m]["porque"]: u["sin_cupo"] = True
            s["critica"][m] = {"t": int(reloj()), **{q: criticas[m].get(q) for q in ("suma", "porque", "sin_respuesta")}}
        z = criticas[m]
        if z.get("sin_respuesta"): no("el Crítico no respondió, y sin él no se compra"); continue
        d["critico"] = z["suma"]
        if not z["pasa"]: no(f"el Crítico le puso {z['suma']} de 24: {C.texto(z['porque'], 200)}"); continue
        if z["suma"] < cfg["critico_pasa"]:
            if k == "paciente": no(f"el Crítico le puso {z['suma']} de 24 y pide {cfg['critico_pasa']}"); continue
            parte /= 2
        x, t2 = P.cotizar([m], pedir).get(m), int(reloj())
        if not x or x["compra"] / x["vende"] - 1 > cfg["margen_maximo"] or t2 - ahora > MINUTOS * 60: no("cuando respondió el Crítico, el precio ya era viejo"); continue
        sirven = acc[k][c]["salidas_medibles"]
        if any(x["vende"] <= y["valor"] for y in sirven): no("el precio cayó hasta la salida mientras se revisaba"); continue
        if que == "agregar": parte = min(parte, cuanto_agregar(v, m, x, cfg)[0])
        ok = comprar(v, m, o, x, t2, parte, sirven) if que == "comprar" else agregar(v, m, x, t2, parte, sirven)
        if not ok: no("no queda dinero suficiente o la compra saldría muy pequeña"); continue
        d.update(hizo="compró" if que == "comprar" else "agregó", porque=C.texto(o["razon_principal"]["texto"], 260), falta=[]); P.valorar(s, precios)
    if r:
        for m in foto["activos"]:                     # todas se guardan y se califican, aunque no se compre nada
            o = r[corto(m)]; sube = o["prob_sube"] >= 50
            if m in precios: s["pendientes"].append({"moneda": m, "t": t, "vence": t + int(o["plazo_horas"]) * H, "precio": (precios[m]["compra"] + precios[m]["vende"]) / 2, "direccion": "sube" if sube else "baja", "seguridad": max(o["prob_sube"], 100 - o["prob_sube"]),
                                                     "espera_pct": o["espera_pct"], "plazo_horas": int(o["plazo_horas"]), "base": s["analisis"]["activos"][m]["base"]})
    for k, v in s["versiones"].items():
        s["ultima"][k] = dict(resumir(k, ahora, ver[k], v["cerradas"][cerradas[k]:], bool(v["posiciones"]), sin), detalle=ver[k])
    diario({"t": ahora, "sin_ia": sin, "notas": notas["notas"], "consultas_hoy": u["van"], "analisis": r, "versiones": ver, "criticas": {m: z for m, z in criticas.items()}, "precios": {m: x["compra"] for m, x in precios.items()}})


def _resumen(o, a):
    """Lo que muestra el panel. Las cifras de la tabla salen del codigo, no de la IA."""
    f = bloqueos.fila(a, o["base"]["cual"]); tx = lambda x, n=300: C.texto(x, n); fs = lambda l: [{"que": y["que"], "dato": tx(y["dato"], 200)} for y in l[:5]]
    return {"calidad": o["calidad"], "mercado": (a["mercado_segun_el_codigo"] or {}).get("tipo", "sin dato"), "que_paso": tx(o["que_paso"]), "base": f and dict(f, cual=o["base"]["cual"]), "prob_sube": round(o["prob_sube"]),
            "ajuste": tx(o["por_que_ajuste"]), "razon": tx(o["razon_principal"]["texto"]), "a_favor": fs(o["a_favor"]), "en_contra": fs(o["en_contra"]), "contrario": tx(o["argumento_contrario"]), "respuesta": tx(o["respuesta"]),
            "freno_pct": o["freno_pct"], "espera_pct": o["espera_pct"], "plazo_horas": int(o["plazo_horas"]), "cambiaria": tx(o["cambiaria"]), "explicacion": tx(o["explicacion"], 600)}


def anotar_en(carpeta, t, o):
    f = A.RAIZ / "estado" / carpeta / (P.fecha(t)[:7] + ".jsonl")
    f.parent.mkdir(parents=True, exist_ok=True)
    with open(f, "a", encoding="utf-8") as h: h.write(json.dumps(o, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    clave.tapar_salidas()
    cfg = A.config().get("nuevas") or {}
    if not cfg.get("activas"): sys.exit(print("Las tres versiones nuevas estan apagadas en config.json."))
    notas, dias, ahora = [], [], int(time.time())
    p = A.leer("principal.json")
    s = turno(cfg, A.leer(F), ahora, grandes=A.leer("grandes.json"), anotar=notas.append, diario=dias.append, atrevida=p and (p["ia"]["ok"] is not False or ahora - p["ia"]["t"] > H))
    A.guardar(F, s)
    for o in notas: anotar_en("predicciones_nuevas", o["t"], o)
    for o in dias: anotar_en("diario_nuevas", o["t"], o)
    print("IA:", s["ia"], "| consultas de hoy:", s["uso"])
    for k, x in s["ultima"].items(): print(k, "|", x["que"], x["moneda"], "|", x["porque"], "| falta:", x["falto"])
    print({k: (round(v["libros"]["0.0025"]["valor"], 5), list(v["posiciones"])) for k, v in s["versiones"].items()})
