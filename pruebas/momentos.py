"""Reconstruye lo que el bot habria visto en un momento del pasado, usando SOLO lo que ya existia entonces. No guarda nada."""
import csv, datetime, io, json, re, sys, zipfile, urllib.request
from bot import fuentes as F, salidas, situacion as S, tabla

H, D = 3600, 86400
t_de = lambda x: int(datetime.datetime.strptime(x, "%Y-%m-%d %H").replace(tzinfo=datetime.timezone.utc).timestamp())
dia = lambda t: S.utc(t).strftime("%Y-%m-%d")
_guardado = {}


def una_vez(k, f):
    if k not in _guardado:
        try: _guardado[k] = f()
        except F.FALLAS as x: print("SIN DATO", k, type(x).__name__, x, file=sys.stderr); _guardado[k] = None
    return _guardado[k]


def flujos():
    j = una_vez("tftc", lambda: json.loads(F.pedir("https://tftc.io/bitcoin-etf-flows/data.json")))
    return [(t_de(x["date"] + " 00"), x["netFlowUsd"]) for x in (j or {}).get("days", []) if x["netFlowUsd"] is not None]


def dolar(t):
    def bajar():
        q = urllib.request.Request("https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip", headers={"User-Agent": "mathias-jr/1.0"})
        z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(q, timeout=40).read()))
        return sorted((x["Date"], float(x["USD"])) for x in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]))) if x["Date"] > "2023")
    v = [x for x in una_vez("bce", bajar) or [] if x[0] < dia(t)]
    return {"fecha": v[-1][0], "dolares_por_euro": v[-1][1], "cambio_semana_pct": round((v[-1][1] / v[-6][1] - 1) * 100, 2)} if len(v) > 6 else None


def tasas(t):
    """Se borran del archivo del Tesoro los dias que en ese momento todavia no existian."""
    def antes(u):
        return re.sub(r"<m:properties>.*?</m:properties>", lambda e: e[0] if (f := re.search(r"NEW_DATE[^>]*>([\d-]{10})", e[0])) and f[1] < dia(t) else "", F.pedir(u), flags=re.S)
    return una_vez(("tes", dia(t)), lambda: F.tasas(t, antes))


def tasa_fed(t):
    u = f"https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json?startDate={dia(t - 9 * D)}&endDate={dia(t - 2 * D)}"
    j = una_vez(("fed", dia(t)), lambda: json.loads(F.pedir(u))["refRates"])
    x = max(j, key=lambda r: r["effectiveDate"]) if j else None
    return x and {"fecha": x["effectiveDate"], "tasa_pct": x["percentRate"], "rango_pct": [x.get("targetRateFrom"), x.get("targetRateTo")]}


def miedo(t):
    j = una_vez("miedo", lambda: json.loads(F.pedir("https://api.alternative.me/fng/?limit=0"))["data"])
    v = [x for x in j or [] if int(x["timestamp"]) <= t and t - int(x["timestamp"]) < 2 * D]
    return int(max(v, key=lambda x: int(x["timestamp"]))["value"]) if v else None


def velas(m, seg, a, b):
    """Una sola bajada larga por moneda y tamano; despues se recorta."""
    if seg == H:
        return F.velas(m, seg, a, b)
    v = una_vez((m, seg), lambda: F.velas(m, seg, t_de("2021-01-01 00"), INICIO))
    return [x for x in v or [] if a <= x[0] <= b]


INICIO = int(__import__("time").time())


def foto(t, sin=(), noticias=None):
    """Lo mismo que arma el bot cada hora. Lo que no tiene historia gratis queda en None y la IA lee 'sin dato'."""
    fo = None if "fondos" in sin else S.fondos(flujos(), t)
    sal = {"t": t, "activos": {}, "noticias": noticias, "fondos": fo, "miedo": None if "miedo" in sin else miedo(t), "evento": None, "mercado": {},
           "economia": {k: None if "economia" in sin else f(t) for k, f in (("tasas", tasas), ("tasa_fed", tasa_fed), ("dolar", dolar))} | {"inflacion": None}}
    for m in F.ACTIVOS:
        horas = S.cerradas(una_vez((m, "h", t), lambda: velas(m, H, t - 290 * H, t)) or [], t, H)
        dias = S.cerradas(velas(m, D, 0, t), t, D)
        try: tec = F.tecnico(horas, dias, t)
        except (RuntimeError, ZeroDivisionError): tec = None
        costo = None
        if "deuda" not in sin:
            h = una_vez((m, "f", t), lambda: json.loads(F.pedir(F.HL, {"type": "fundingHistory", "coin": m.split("-")[0], "startTime": (t - 24 * H) * 1000, "endTime": t * 1000})))
            if h: costo = round(sum(float(x["fundingRate"]) for x in h) / len(h) * 24 * 365 * 100, 1)
        sit = None
        if tec:
            h24 = [x[4] for x in horas if x[0] + H <= t - 24 * H][-1]
            sit = S.mirar(t, tec["precio"], dias, velas(m, 21600, 0, t), h24, costo, fo if m == "BTC-USD" else None)
            tec["cambio_pct"]["72h"] = round((tec["precio"] / F._antes(horas, t - 73 * H) - 1) * 100, 2)
        if "volumen" in sin and tec: tec["volumen_24h_contra_semana"] = None
        seis = velas(m, 21600, 0, t)
        sal["activos"][m] = {"tabla_de_hoy": tabla.filas(dias, t, sit["situaciones"], flujos() if m == "BTC-USD" and fo else None) if sit else None,
                             "salidas_que_sirven": salidas.ofrecer(t, tec, sit, dias, seis), "mercado_segun_el_codigo": sit, "tecnico": tec, "deuda": {"costo_anual_pct": costo, "dinero_apostado": None} if costo is not None else None, "grandes": None, "cierres_forzados": None}
    return sal
