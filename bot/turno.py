"""Un turno. Corre cada hora: cobra lo que cuesta mantener las apuestas, y cada 6 horas vuelve a medir la tendencia y ajusta.
Si algo falla no opera con datos viejos ni inventados: deja todo como estaba y lo intenta en la hora siguiente."""
import datetime, sys, time
from . import aprende as P, archivos as A, contexto as X, cuenta as Q, fuentes as F, regla as G


def dia_ecuador(t):
    return datetime.datetime.fromtimestamp(t - 5 * 3600, datetime.timezone.utc).strftime("%Y-%m-%d")


def cobrar_mantener(c, px, f):
    """Lo que cobra el mercado cada hora por tener la apuesta abierta. Si no responde, se cobra completo en el turno siguiente."""
    for m, p in c["posiciones"].items():
        try:
            for t, tasa in f.costo_horas(m, max(p["t"], p.get("mantener_hasta", 0))):
                Q.cobrar(c, m, p["cantidad"] * px[m] * tasa); p["mantener_hasta"] = t
        except f.FALLAS as x:
            print("Sin costo de mantener de", m, type(x).__name__, file=sys.stderr)


def revisar_frenos(c, px, cfg, t, f):
    """Repasa minuto a minuto lo que paso desde la ultima vez. Si no hay velas, mira al menos el precio de ahora."""
    Q.poner_frenos(c, {m: s["mueve"] for m, s in c["senal"].items()}, cfg)
    for m in list(c["posiciones"]):
        p, v = c["posiciones"][m], []
        try:
            v = f.minutos(m, p.get("visto", -(-p["t"] // 60) * 60), t)
            if v:
                p["visto"] = v[-1][0] + 60
        except f.FALLAS as x:
            print("Sin minutos de", m, type(x).__name__, file=sys.stderr)
        Q.vigilar(c, m, [x[1:] for x in v] + [(px[m],) * 3], cfg, t)


def medir(c, cfg, t, f):
    """Mide la tendencia si cerro una vela nueva. Devuelve los pesos, o None si no toca o no se pudo."""
    vela = t // G.VELA * G.VELA - G.VELA
    if vela <= c["vela"]:
        return None
    series, faltan = {}, []
    for m in cfg["monedas"]:
        try:
            series[m] = f.historia(m, vela, G.DIAS)
        except f.FALLAS as x:
            faltan.append(m); print("Sin historia de", m, x, file=sys.stderr)
    if len(series) < len(cfg["monedas"]) * .7:
        raise RuntimeError("Faltan precios de " + ", ".join(faltan))
    if faltan and t < vela + G.VELA + 3 * 3600:      # primero reintenta cada hora; no reparte a medias
        raise RuntimeError("Espera precios de " + ", ".join(faltan))
    usado = sum(abs(p["peso"]) for m, p in c["posiciones"].items() if m in faltan and "peso" in p) if faltan else 0
    w, sen, mov = G.pesos(series, vela - (G.DIAS * 4 - 1) * G.VELA, {**cfg, "tope_total": max(.01, cfg["tope_total"] - usado)})
    for m, s in series.items():
        c["senal"][m] = {"t": vela + G.VELA, "fuerza": round(sen[m], 3), "peso": round(w.get(m, 0), 4), "mueve": round(mov[m], 3),
                         "d5": round(s[-1] / s[-21] - 1, 4), "d20": round(s[-1] / s[-81] - 1, 4), "d80": round(s[-1] / s[-321] - 1, 4)}
    c["vela"] = vela
    return w


def filtrar(c, w, px, cfg, t):
    """Noticias graves y cuentas grandes muy en contra: un dato mas. Solo evitan ABRIR; nunca abren, agrandan ni cierran nada por si solas.
    Se anota cada vez, con el precio, para medir despues si ayudaron o estorbaron."""
    ctx = A.leer("contexto.json", {}) if cfg.get("filtros", True) else {}
    for m, x in w.items():
        l, tiene = (x > 0) - (x < 0), c["posiciones"].get(m, {}).get("cantidad", 0)
        if l and tiene * l <= 0:
            por = X.frena(m, l, ctx, cfg, t)
            if por:
                w[m] = 0.0
                c["filtradas"] = (c.get("filtradas", []) + [{"t": t, "moneda": m, "lado": "sube" if l > 0 else "baja", "precio": px[m], "porque": por}])[-500:]
    return w


def turno(c, cfg, t, f=F):
    datos = f.ahora(cfg["monedas"])
    for m in c["posiciones"]:
        if m not in datos:
            raise RuntimeError("Sin precio de " + m)
    px = {m: x["precio"] for m, x in datos.items()}
    cobrar_mantener(c, px, f)
    antes = len(c["ordenes"]); revisar_frenos(c, px, cfg, t, f)
    v = Q.anotar(c, px, t, dia_ecuador(t))
    compra, vende = ({m: x[k] for m, x in datos.items()} for k in ("compra", "vende"))
    if not c["parado"] and v <= c["pico"] * (1 - cfg["freno_total"]):      # en 6 anios nunca cayo tanto: algo cambio y debe mirarlo una persona
        Q.cerrar_todo(c, px, cfg, t, compra, vende, "freno total"); c["parado"] = t
    if not c["parado"]:
        try:
            w = medir(c, cfg, t, f)
        except RuntimeError as x:               # sin historia no se mide: las apuestas siguen y se intenta en una hora
            w = None; print("No se pudo medir:", x, file=sys.stderr)
        if w is not None:
            w = filtrar(c, Q.sin_vetadas(c, {m: x for m, x in w.items() if m in datos}), px, cfg, t)
            Q.ajustar(c, w, px, cfg, t, compra, vende, {m: x["decimales"] for m, x in datos.items()}, solo_reducir=v <= c["valor_dia"] * (1 - cfg["freno_dia"]))
    Q.poner_frenos(c, {m: s["mueve"] for m, s in c["senal"].items()}, cfg)
    for m, p in c["posiciones"].items():
        p["precio"] = px[m]; p["peso"] = round(p["cantidad"] * px[m] / max(1, Q.valor(c, px)), 4)
    v = Q.anotar(c, px, t, dia_ecuador(t))
    c["btc_inicio"] = c.get("btc_inicio") or px.get("BTC")
    c["historia"].append([t, round(v, 3), px.get("BTC")])
    limpiar(c, t)
    return c["ordenes"][antes:]


def limpiar(c, t):
    """Un punto por hora los ultimos 14 dias; antes, uno cada 6 horas."""
    sal, visto = [], set()
    for x in c["historia"]:
        k = x[0] // G.VELA
        if t - x[0] < 14 * 86400 or k not in visto:
            sal.append(x); visto.add(k)
    c["historia"] = sal


def main(t=None, f=F):
    t, cfg, f = int(t or time.time()), P.ajustada(A.config()), P.Memoria(f)
    c = A.leer("cuenta.json") or Q.nueva(t, cfg["dinero"])
    try:
        hechas = turno(c, cfg, t, f)
    except (RuntimeError, *F.FALLAS) as x:
        s = A.leer("salud.json", {})
        A.guardar("salud.json", {"ok": False, "t": t, "detalle": f"{type(x).__name__}: {x}"[:200], "bueno": s.get("bueno"), "seguidas": s.get("seguidas", 0) + 1})
        print("No se opero en este turno:", type(x).__name__, x, file=sys.stderr)
        return 0
    A.guardar("cuenta.json", c)
    try:
        P.paso(c, A.config(), t, dia_ecuador(t), f, turno)
    except Exception as x:                       # aprender es un extra: nunca puede romper el turno del bot
        print("No se pudo aprender en este turno:", type(x).__name__, x, file=sys.stderr)
    atraso = max(0, t - (c["vela"] + 2 * G.VELA)) // 3600      # horas que lleva sin poder medir la tendencia
    A.guardar("salud.json", {"ok": atraso < 3, "t": t, "bueno": t, "seguidas": atraso, **({"detalle": "Sin historia de precios"} if atraso >= 3 else {})})
    print(f"Valor {c['historia'][-1][1]:.2f}. Ordenes: {len(hechas)}. Operaciones abiertas: {len(c['posiciones'])}.")
    for o in hechas:
        print(o["que"], o["moneda"], o["lado"], round(o["dolares"], 2), "a", o["precio"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
