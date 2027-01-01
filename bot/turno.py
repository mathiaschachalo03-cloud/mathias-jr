"""Un turno. Corre cada hora: cobra lo que cuesta mantener las apuestas, y cada 6 horas vuelve a medir la tendencia y ajusta.
Si algo falla no opera con datos viejos ni inventados: deja todo como estaba y lo intenta en la hora siguiente."""
import datetime, sys, time
from . import archivos as A, cuenta as Q, fuentes as F, regla as G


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
    w, sen, mov = G.pesos(series, vela - (G.DIAS * 4 - 1) * G.VELA, cfg)
    for m, s in series.items():
        c["senal"][m] = {"t": vela + G.VELA, "fuerza": round(sen[m], 3), "peso": round(w.get(m, 0), 4), "mueve": round(mov[m], 3),
                         "d5": round(s[-1] / s[-21] - 1, 4), "d20": round(s[-1] / s[-81] - 1, 4), "d80": round(s[-1] / s[-321] - 1, 4)}
    c["vela"] = vela
    return w


def turno(c, cfg, t, f=F):
    datos = f.ahora(cfg["monedas"])
    for m in c["posiciones"]:
        if m not in datos:
            raise RuntimeError("Sin precio de " + m)
    px = {m: x["precio"] for m, x in datos.items()}
    cobrar_mantener(c, px, f)
    v, antes = Q.anotar(c, px, t, dia_ecuador(t)), len(c["ordenes"])
    compra, vende = ({m: x[k] for m, x in datos.items()} for k in ("compra", "vende"))
    if not c["parado"] and v <= c["pico"] * (1 - cfg["freno_total"]):      # en 6 anios nunca cayo tanto: algo cambio y debe mirarlo una persona
        Q.cerrar_todo(c, px, cfg, t, compra, vende, "freno total"); c["parado"] = t
    if not c["parado"]:
        try:
            w = medir(c, cfg, t, f)
        except RuntimeError as x:               # sin historia no se mide: las apuestas siguen y se intenta en una hora
            w = None; print("No se pudo medir:", x, file=sys.stderr)
        if w is not None:
            w = {m: x for m, x in w.items() if m in datos}
            Q.ajustar(c, w, px, cfg, t, compra, vende, {m: x["decimales"] for m, x in datos.items()}, solo_reducir=v <= c["valor_dia"] * (1 - cfg["freno_dia"]))
    for m, p in c["posiciones"].items():
        p["precio"] = px[m]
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
    t, cfg = int(t or time.time()), A.config()
    c = A.leer("cuenta.json") or Q.nueva(t, cfg["dinero"])
    try:
        hechas = turno(c, cfg, t, f)
    except (RuntimeError, *F.FALLAS) as x:
        s = A.leer("salud.json", {})
        A.guardar("salud.json", {"ok": False, "t": t, "detalle": f"{type(x).__name__}: {x}"[:200], "bueno": s.get("bueno"), "seguidas": s.get("seguidas", 0) + 1})
        print("No se opero en este turno:", type(x).__name__, x, file=sys.stderr)
        return 0
    A.guardar("cuenta.json", c)
    atraso = max(0, t - (c["vela"] + 2 * G.VELA)) // 3600      # horas que lleva sin poder medir la tendencia
    A.guardar("salud.json", {"ok": atraso < 3, "t": t, "bueno": t, "seguidas": atraso, **({"detalle": "Sin historia de precios"} if atraso >= 3 else {})})
    print(f"Valor {c['historia'][-1][1]:.2f}. Ordenes: {len(hechas)}. Apuestas abiertas: {len(c['posiciones'])}.")
    for o in hechas:
        print(o["que"], o["moneda"], o["lado"], round(o["dolares"], 2), "a", o["precio"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
