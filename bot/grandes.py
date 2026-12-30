"""Alcancia "copia a los grandes": mira cuentas publicas de Hyperliquid y compra cuando varias suben a la vez.
Solo lectura: sin cuenta, sin clave y sin ordenes. No hay examen con el pasado, porque nadie guarda que cuentas
habrian salido elegidas antes; elegirlas hoy y probarlas hacia atras seria trampa.
Si Hyperliquid falla, esta alcancia no compra (el freno sigue funcionando) y las demas ni se enteran."""
import http.client, json, random, sys, time, urllib.error, urllib.request
from . import archivos as A, cartera as K, datos
from .estrategia import senales

LISTA = "https://stats-data.hyperliquid.xyz/Mainnet/leaderboard"
INFO = "https://api.hyperliquid.xyz/info"
FALLAS = datos.FALLAS + (KeyError, TypeError, IndexError, AttributeError)      # red caida o respuesta con otra forma
PESO = {"clearinghouseState": 2, "userRole": 60, "userFillsByTime": 20}      # Hyperliquid da 1200 por minuto
SEMANA = 7 * 86400


def _pedir(cuerpo):
    """cuerpo None = el ranking completo; si no, una consulta publica."""
    for intento in range(5):
        try:
            q = urllib.request.Request(LISTA) if cuerpo is None else urllib.request.Request(INFO, json.dumps(cuerpo).encode(), {"Content-Type": "application/json"})
            with urllib.request.urlopen(q, timeout=90 if cuerpo is None else 20) as r:
                x = json.load(r)
            if cuerpo:
                time.sleep((PESO[cuerpo["type"]] + (len(x) / 20 if isinstance(x, list) else 0)) / 18)      # despacio, para no pasar el limite
            return x
        except (OSError, ValueError, http.client.HTTPException) as e:
            if intento == 4 or isinstance(e, urllib.error.HTTPError) and e.code not in (429, 500, 502, 503, 504):
                raise
            time.sleep(3 * 2 ** intento)


corta = lambda moneda: moneda.split("-")[0]


def candidatas(ranking, g):
    """Primer filtro, con lo que ya trae el ranking. Rotacion = cuanto movio en el mes por cada dolar que tiene."""
    sal = []
    for x in ranking["leaderboardRows"]:
        w, valor = dict(x["windowPerformances"]), float(x["accountValue"])
        mes, total = float(w["month"]["pnl"]), float(w["allTime"]["pnl"])
        if valor > g["valor_minimo"] and mes > 0 and total > 0:
            rota = float(w["month"]["vlm"]) / valor
            if g["rotacion_minima"] <= rota <= g["rotacion_maxima"]:
                sal.append({"cuenta": x["ethAddress"], "valor": round(valor), "ganancia_mes": round(mes), "ganancia_total": round(total),
                            "rinde_mes": round(mes / valor, 4), "rotacion": round(rota, 2)})
    return sorted(sal, key=lambda x: -x["rinde_mes"])


def posiciones(cuenta, valor, monedas, g, pedir):
    """({moneda: [cantidad, al_alza]}, deuda). Una apuesta de menos de 1% de la cuenta no cuenta como apuesta."""
    s, sal = pedir({"type": "clearinghouseState", "user": cuenta}), {}
    por = {p["position"]["coin"]: p["position"] for p in s["assetPositions"]}
    for m in monedas:
        p = por.get(corta(m))
        if p:
            n = float(p["szi"])
            sal[m] = [n, n > 0 and float(p["positionValue"]) >= g["apuesta_minima"] * valor]
    return sal, float(s["marginSummary"]["totalNtlPos"]) / valor


def elegir(antes, cfg, ahora, pedir=_pedir):
    """20 cuentas repartidas en 4 grupos, de la que mas rindio en el mes a la que menos; dentro de cada grupo, al azar.
    Asi no son solo las primeras, que suelen estar ahi por suerte. La que ya estaba y aun cumple, se queda."""
    g, monedas = cfg["grandes"], cfg["monedas"]
    cand, ya, vistos, sal = candidatas(pedir(None), g), {x["cuenta"] for x in antes}, set(), []
    if len(cand) < g["cuentas"]:
        raise RuntimeError("Hyperliquid devolvio un ranking incompleto")
    azar, n = random.Random(ahora // SEMANA), len(cand)
    grupos = [cand[n * i // 4:n * (i + 1) // 4] for i in range(4)]
    for q in grupos:
        azar.shuffle(q)
        q.sort(key=lambda x: x["cuenta"] not in ya)

    def sirve(x):
        pos, deuda = posiciones(x["cuenta"], x["valor"], monedas, g, pedir)
        if deuda > g["deuda_maxima"] or not pos:      # sin nada en nuestras monedas no nos diria nada
            return False
        hechas = pedir({"type": "userFillsByTime", "user": x["cuenta"], "startTime": (ahora - SEMANA) * 1000, "aggregateByTime": True})
        ordenes = len({f["oid"] for f in hechas})
        if not g["ordenes_minimas"] <= ordenes <= g["ordenes_semana"]:      # ni maquinas ni cuentas dormidas
            return False
        rol = pedir({"type": "userRole", "user": x["cuenta"]})
        dueno = (rol.get("data") or {}).get("master", x["cuenta"]) if rol["role"] == "subAccount" else x["cuenta"]
        if rol["role"] == "vault" or dueno in vistos:      # un fondo de muchos, o la misma persona dos veces
            return False
        vistos.add(dueno)
        x.update(deuda=round(deuda, 2), ordenes_semana=ordenes)
        return True

    for i, q in enumerate(grupos):
        cupo = g["cuentas"] * (i + 1) // 4 - len(sal)      # si un grupo no alcanza, completa el siguiente
        while q and cupo:
            x = q.pop(0)
            if sirve(x):
                sal.append(dict(x, grupo=i + 1)); cupo -= 1
    for i, q in enumerate(grupos):
        while q and len(sal) < g["cuentas"]:
            x = q.pop(0)
            if sirve(x):
                sal.append(dict(x, grupo=i + 1))
    if len(sal) < g["cuentas"]:
        raise RuntimeError(f"Solo {len(sal)} cuentas cumplen todo")
    return {"t": ahora, "cuentas": sal, "candidatas": n}


def contar(lecturas, monedas, g, ahora):
    """Cuantas apuestan a la subida y cuantas de ellas entraron o aumentaron en las ultimas 24 horas."""
    hoy, viejas = lecturas[-1]["cuentas"], [x["cuentas"] for x in lecturas[:-1] if ahora - x["t"] <= g["horas"] * 3600 + 3 * 3600]
    sal = {}
    for m in monedas:
        alza = [a for a, p in hoy.items() if m in p and p[m][1]]
        nuevas = 0
        for a in alza:
            base = next((x[a] for x in viejas if a in x), None)      # la lectura mas vieja del ultimo dia; sin ella no se sabe
            nuevas += base is not None and hoy[a][m][0] >= max(base.get(m, [0])[0], 0) * (1 + g["aumento_minimo"])
        sal[m] = {"alza": len(alza), "baja": sum(p[m][0] < 0 for p in hoy.values() if m in p), "nuevas": nuevas}
    return sal


def paso(e, cfg, velas, ahora, pedir=_pedir, precio=datos.precio):
    """Una lectura por turno. Decide con el conteo y opera al precio de este momento."""
    g, c, h = cfg["grandes"], e["carteras"]["grandes"], A.leer("grandes.json", {"lista": None, "listas": [], "lecturas": [], "conteo": None, "t": None})
    h["falla_t"] = h["falla"] = None
    try:
        if not h["lista"] or ahora - h["lista"]["t"] >= SEMANA:
            try:
                h["lista"] = elegir((h["lista"] or {}).get("cuentas", []), cfg, ahora, pedir)
                h["listas"].append({"t": ahora, "cuentas": [x["cuenta"] for x in h["lista"]["cuentas"]]})
            except FALLAS:
                if not h["lista"]:
                    raise                 # sin lista no hay nada que mirar; con la vieja se puede seguir
                h["falla_lista_t"] = ahora
        lectura = {x["cuenta"]: posiciones(x["cuenta"], x["valor"], cfg["monedas"], g, pedir)[0] for x in h["lista"]["cuentas"]}      # todas o ninguna
        h["lecturas"] = [x for x in h["lecturas"] if ahora - x["t"] <= g["horas"] * 3600 + 3 * 3600] + [{"t": ahora, "cuentas": lectura}]
        h["conteo"], h["t"] = contar(h["lecturas"], cfg["monedas"], g, ahora), ahora
        operar(e, c, cfg, g, h["conteo"], velas, precio)
    except FALLAS as x:
        h["falla_t"], h["falla"] = ahora, type(x).__name__
        print("Hyperliquid no respondio bien; esta alcancia no compra:", type(x).__name__, x, file=sys.stderr)
    A.guardar("grandes.json", h)


def si_toca(e, cfg, velas, ahora, **k):
    """El bot despierta cada hora, pero esta alcancia sigue mirando cada 3, como siempre: si mirara mas seguido, compraria distinto."""
    t = A.leer("grandes.json", {}).get("t")
    if not t or ahora - t >= cfg["grandes"]["cada_horas"] * 3600 - 900:
        paso(e, cfg, velas, ahora, **k)


def operar(e, c, cfg, g, conteo, velas, precio):
    t, de = e["ultimo"], g["cuentas"]
    for m in list(c["posiciones"]):
        n = conteo.get(m)
        if n and n["alza"] < g["vender_si_menos_de"]:
            K.vender(c, m, precio(m), t, cfg, "quedaron pocos grandes", {"alza": n["alza"], "de": de, "minimo": g["vender_si_menos_de"]})
    vendidas = {o["moneda"] for o in c["cerradas"] if o["cierra"] == t}      # lo que acaba de vender no lo recompra en la misma vela
    for m in cfg["monedas"]:
        n = conteo[m]
        if m in c["posiciones"] or m in vendidas or n["alza"] < g["comprar_con"] or n["nuevas"] < g["comprar_nuevas"]:
            continue
        s = senales(velas[m][:-1], g["reglas"], datos.POR_DIA)
        if s:
            K.comprar(c, m, precio(m), s[max(s)][2], t, cfg, g["reglas"], "varios grandes apuestan a la subida",
                      {"alza": n["alza"], "nuevas": n["nuevas"], "de": de, "horas": g["horas"]})
    K.valorar(c, {})
