"""Todo lo que mira la IA principal cada hora. Fuentes publicas, gratis y sin clave. Solo lee.
Cada fuente va por su lado: si una falla, su lugar queda en None y la IA lee "sin dato". Nunca se rellena ni se inventa.
Las noticias son texto de fuera: aqui se limpian y se recortan; el cerebro las trata como informacion, nunca como instrucciones."""
import datetime, email.utils, html, http.client, json, re, sys, time, urllib.error, urllib.parse, urllib.request
from . import datos

ACTIVOS = {"BTC-USD": "Bitcoin", "ETH-USD": "Ethereum", "PAXG-USD": "Oro digital"}
HL = "https://api.hyperliquid.xyz/info"
TESORO = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value_month=%s"
NYFED = "https://markets.newyorkfed.org/api/rates/all/latest.json"
BLS = "https://api.bls.gov/publicAPI/v1/timeseries/data/CUUR0000SA0"
BCE = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml"
NOTICIAS = {"Reserva Federal": "https://www.federalreserve.gov/feeds/press_all.xml", "CoinDesk": "https://www.coindesk.com/arc/outboundfeeds/rss/",
            "Cointelegraph": "https://cointelegraph.com/rss"}
FALLAS = datos.FALLAS + (KeyError, TypeError, IndexError, AttributeError, ZeroDivisionError)      # red caida o respuesta con otra forma


def pedir(url, cuerpo=None, intentos=3, espera=2):
    for i in range(intentos):
        try:
            q = urllib.request.Request(url, None if cuerpo is None else json.dumps(cuerpo).encode(),
                                       {"User-Agent": "Mozilla/5.0 (compatible; mathias-jr/1.0)", "Accept": "*/*", "Content-Type": "application/json"})
            with urllib.request.urlopen(q, timeout=20) as r:
                return r.read(8_000_000).decode("utf-8", "replace")
        except (OSError, http.client.HTTPException) as x:
            if i == intentos - 1 or isinstance(x, urllib.error.HTTPError) and x.code not in (429, 500, 502, 503, 504):
                raise
            time.sleep(espera * 2 ** i)


def velas(moneda, seg, desde, hasta, pedir=pedir):
    """[[tiempo, abre, alto, bajo, cierra, volumen]] de la mas vieja a la mas nueva, tambien la que esta en curso."""
    todo, ini = {}, int(desde) // seg * seg
    while ini <= hasta:
        fin = min(ini + 299 * seg, int(hasta) // seg * seg)
        q = urllib.parse.urlencode({"granularity": seg, "start": ini, "end": fin})
        for t, bajo, alto, abre, cierra, vol in json.loads(pedir(datos.URL % (moneda, "candles") + "?" + q)):
            if ini <= t <= fin and 0 < bajo <= min(abre, cierra) and alto >= max(abre, cierra) and vol >= 0:
                todo[int(t)] = [int(t), abre, alto, bajo, cierra, vol]
        ini = fin + seg
    return [todo[t] for t in sorted(todo)]


def _antes(v, t):
    """El cierre de la ultima vela que ya habia terminado de verse en ese momento."""
    x = [c[4] for c in v if c[0] <= t]
    return x[-1] if x else None


def _rsi(cierres, n=14):
    d = [b - a for a, b in zip(cierres, cierres[1:])][-n:]
    if len(d) < n:
        return None
    sube, baja = sum(x for x in d if x > 0), -sum(x for x in d if x < 0)
    return round(100 * sube / (sube + baja), 1) if sube + baja else 50.0


def tecnico(horas, dias, ahora):
    """Precio, tendencia en varios plazos y volumen, en numeros ya calculados: la IA no tiene que sacar cuentas."""
    if not horas or horas[-1][0] < ahora - 3 * 3600:
        raise RuntimeError("precios viejos")
    p = horas[-1][4]
    pct = lambda a: None if not a else round((p / a - 1) * 100, 2)
    prom = lambda v, n: sum(x[4] for x in v[-n:]) / n if len(v) >= n else None
    cerradas, dia = [x for x in horas if x[0] + 3600 <= ahora], 86400
    rango = [(x[2] - x[3]) / x[4] * 100 for x in cerradas[-24:]]
    diario = [(x[2] - x[3]) / x[4] * 100 for x in dias[-15:-1]]
    vol = lambda a, b: sum(x[5] for x in cerradas if ahora - a * dia < x[0] + 3600 <= ahora - b * dia)
    v7 = vol(8, 1) / 7
    u7 = [x for x in horas if x[0] > ahora - 7 * dia]
    return {"precio": p,
            "cambio_pct": {"1h": pct(_antes(horas, ahora - 2 * 3600)), "4h": pct(_antes(horas, ahora - 5 * 3600)), "24h": pct(_antes(horas, ahora - 25 * 3600)),
                           "7d": pct(_antes(horas, ahora - 7 * dia - 3600)), "30d": pct(_antes(dias, ahora - 31 * dia)), "180d": pct(_antes(dias, ahora - 181 * dia))},
            "contra_su_promedio_pct": {"24h": pct(prom(horas, 24)), "7d": pct(prom(horas, 168)), "50d": pct(prom(dias, 50)), "200d": pct(prom(dias, 200))},
            "fuerza_0_a_100": {"horas": _rsi([x[4] for x in cerradas]), "dias": _rsi([x[4] for x in dias])},
            "maximo_7d": max(x[2] for x in u7), "minimo_7d": min(x[3] for x in u7),
            "se_mueve_por_hora_pct": round(sum(rango) / len(rango), 2), "se_mueve_por_dia_pct": round(sum(diario) / len(diario), 2),
            "volumen_24h_contra_semana": round(vol(1, 0) / v7, 2) if v7 else None}


def deuda(pedir=pedir):
    """Hyperliquid: cuanto pagan los que apuestan con deuda y cuanto dinero hay apostado."""
    m, c = json.loads(pedir(HL, {"type": "metaAndAssetCtxs"}))
    por = {a["name"]: x for a, x in zip(m["universe"], c)}
    return {k: {"costo_hora": float(x["funding"]), "costo_anual_pct": round(float(x["funding"]) * 24 * 365 * 100, 2), "apostado": round(float(x["openInterest"]) * float(x["markPx"]))}
            for k in ACTIVOS if (x := por.get(k.split("-")[0]))}


def tasas(ahora, pedir=pedir):
    """Bonos del Tesoro de EE. UU.: a 2 y a 10 anos, y cuanto cambiaron en una semana."""
    dia, filas = datetime.datetime.fromtimestamp(ahora, datetime.timezone.utc), []
    for f in ((dia.replace(day=1) - datetime.timedelta(days=1)), dia):
        x = pedir(TESORO % f.strftime("%Y%m"))
        for e in re.findall(r"<m:properties>(.*?)</m:properties>", x, re.S):
            g = lambda n: re.search(rf"<d:{n}[^>]*>([^<]+)<", e)
            if g("NEW_DATE") and g("BC_2YEAR") and g("BC_10YEAR"):
                filas.append((g("NEW_DATE")[1][:10], float(g("BC_2YEAR")[1]), float(g("BC_10YEAR")[1])))
    filas = sorted(set(filas))
    u, a = filas[-1], filas[-6]
    return {"fecha": u[0], "a_2_anos_pct": u[1], "a_10_anos_pct": u[2], "cambio_semana_2_anos": round(u[1] - a[1], 2), "cambio_semana_10_anos": round(u[2] - a[2], 2)}


def tasa_fed(pedir=pedir):
    x = next(r for r in json.loads(pedir(NYFED))["refRates"] if r["type"] == "EFFR")
    return {"fecha": x["effectiveDate"], "tasa_pct": x["percentRate"], "rango_pct": [x.get("targetRateFrom"), x.get("targetRateTo")]}


def inflacion(pedir=pedir):
    """Precios al consumidor en EE. UU., contra el mismo mes del ano anterior."""
    d = {(int(x["year"]), x["period"]): float(x["value"]) for x in json.loads(pedir(BLS))["Results"]["series"][0]["data"] if x["period"] != "M13" and re.fullmatch(r"[\d.]+", x["value"])}
    a, m = max(d)
    return {"mes": f"{a}-{m[1:]}", "anual_pct": round((d[a, m] / d[a - 1, m] - 1) * 100, 2)}


def dolar(pedir=pedir):
    """Banco Central Europeo: cuantos dolares cuesta un euro. Si sube, el dolar esta mas debil."""
    d = re.findall(r'time="([\d-]+)"(.*?)</Cube>', pedir(BCE), re.S)
    v = sorted((f, float(m[1])) for f, x in d if (m := re.search(r'currency="USD" rate="([\d.]+)"', x)))
    return {"fecha": v[-1][0], "dolares_por_euro": v[-1][1], "cambio_semana_pct": round((v[-1][1] / v[-6][1] - 1) * 100, 2)}


def limpiar(t, n=170):
    t = html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", t))))
    return re.sub(r"[\x00-\x1f\x7f\u200b-\u200f\u2028-\u202e\ufeff{}<>`]+|\s+", " ", t).strip()[:n]


def titulares(fuente, url, ahora, horas, tope, pedir=pedir):
    sal = []
    for e in re.findall(r"<item[ >](.*?)</item>", pedir(url), re.S):
        t, f = re.search(r"<title>(.*?)</title>", e, re.S), re.search(r"<pubDate>(.*?)</pubDate>", e, re.S)
        if t and f:
            hace = (ahora - email.utils.parsedate_to_datetime(limpiar(f[1])).timestamp()) / 3600
            if -1 <= hace <= horas:
                sal.append({"fuente": fuente, "hace_horas": max(round(hace, 1), 0), "titulo": limpiar(t[1])})
    return sorted(sal, key=lambda x: x["hace_horas"])[:tope]


def juntar(ahora, grandes=None, antes=None, pedir=pedir):
    """Una foto de todo. antes = lo guardado en la hora anterior (para comparar la deuda y no pedir de nuevo lo que cambia una vez al dia)."""
    antes, falta = antes or {}, {}

    def intento(nombre, f):
        try:
            return f()
        except FALLAS as x:
            falta[nombre] = str(getattr(x, "code", "") or type(x).__name__)
            return None

    lento = antes.get("lento") or {}
    if ahora - lento.get("t", 0) >= 6 * 3600 or lento.get("falta"):      # cambian una vez al dia o al mes
        n = {"tasas": intento("tasas", lambda: tasas(ahora, pedir)), "tasa_fed": intento("tasa_fed", lambda: tasa_fed(pedir)),
             "inflacion": intento("inflacion", lambda: inflacion(pedir)), "dolar": intento("dolar", lambda: dolar(pedir))}
        lento = {"t": ahora, "falta": [k for k, v in n.items() if v is None], "datos": n}
    ap = intento("deuda", lambda: deuda(pedir)) or {}
    hist = [x for x in antes.get("deudas", []) if ahora - x["t"] <= 27 * 3600]
    foto = {"t": ahora, "activos": {}, "economia": lento["datos"], "noticias": None}
    for k in ACTIVOS:
        a = {"tecnico": intento("precio " + k, lambda: tecnico(velas(k, 3600, ahora - 290 * 3600, ahora, pedir), velas(k, 86400, ahora - 215 * 86400, ahora, pedir), ahora)),
             "deuda": None, "grandes": None, "cierres_forzados": None}      # nadie da gratis y cada hora los cierres forzados
        if k in ap:
            vieja = next((x for x in hist if ahora - x["t"] >= 20 * 3600 and k in x["a"]), None)
            a["deuda"] = dict(ap[k], cambio_24h_pct=round((ap[k]["apostado"] / vieja["a"][k] - 1) * 100, 1) if vieja else None)
        g = (grandes or {}).get("conteo") or {}
        if k in g and ahora - (grandes.get("t") or 0) < 5 * 3600:
            a["grandes"] = dict(g[k], de=len(grandes["lista"]["cuentas"]))
        foto["activos"][k] = a
    notas = []
    for n, u in NOTICIAS.items():
        r = intento("noticias " + n, lambda: titulares(n, u, ahora, 96 if n == "Reserva Federal" else 14, 4 if n == "Reserva Federal" else 9, pedir))
        if r is not None:
            notas += r; foto["noticias"] = notas
    foto["falta"] = falta
    memoria = {"lento": lento, "deudas": hist + ([{"t": ahora, "a": {k: x["apostado"] for k, x in ap.items()}}] if ap else [])}
    return foto, memoria


if __name__ == "__main__":
    f, m = juntar(int(time.time()))
    print(json.dumps(f, ensure_ascii=False, indent=1))
    print("SIN DATO:", json.dumps(f["falta"], ensure_ascii=False), file=sys.stderr)
