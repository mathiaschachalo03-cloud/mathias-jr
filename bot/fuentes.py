"""Precios publicos, gratis y sin clave. Coinbase: la historia con que se mide la tendencia.
Hyperliquid: el precio al que de verdad se compraria o venderia cada hora, y el costo por hora de mantener la apuesta."""
import http.client, json, time, urllib.error, urllib.request

HL, CB = "https://api.hyperliquid.xyz/info", "https://api.exchange.coinbase.com/products/{}-USD/candles?granularity=21600&start={}&end={}"
FALLAS = (OSError, ValueError, KeyError, IndexError, TypeError, http.client.HTTPException)
VELA = 21600


def pedir(url, cuerpo=None, intentos=4, dormir=time.sleep):
    for i in range(intentos):
        try:
            q = urllib.request.Request(url, None if cuerpo is None else json.dumps(cuerpo).encode(), {"User-Agent": "mathias-jr/2", "Content-Type": "application/json"})
            with urllib.request.urlopen(q, timeout=25) as r:
                return json.loads(r.read())
        except FALLAS as x:
            if isinstance(x, urllib.error.HTTPError) and x.code not in (429, 500, 502, 503, 504) or i == intentos - 1:
                raise
            dormir(2 + 4 * i)


def ahora(monedas, pedir=pedir):
    """{moneda: precio medio, compra, vende, decimales}. compra y vende ya incluyen lo que se mueve el precio con una orden grande."""
    meta, datos = pedir(HL, {"type": "metaAndAssetCtxs"})
    sal = {}
    for u, d in zip(meta["universe"], datos):
        if u["name"] in monedas and not u.get("isDelisted") and d.get("impactPxs"):
            x = {"precio": float(d.get("midPx") or d["markPx"]), "vende": float(d["impactPxs"][0]), "compra": float(d["impactPxs"][1]), "decimales": u["szDecimals"]}
            if 0 < x["vende"] <= x["compra"] < x["vende"] * 1.02:      # si los dos precios estan muy lejos, esa moneda espera
                sal[u["name"]] = x
    return sal


def costo_horas(m, desde, pedir=pedir):
    """[(hora, tasa)] que se cobro cada hora despues de `desde` (segundos). Tasa positiva: paga el que apuesta a que sube."""
    x = pedir(HL, {"type": "fundingHistory", "coin": m, "startTime": desde * 1000 + 1})
    return [(f["time"] // 1000, float(f["fundingRate"])) for f in x if f["time"] > desde * 1000]


def minutos(m, desde, hasta, pedir=pedir):
    """Velas de un minuto ya cerradas desde la ultima revision: asi el freno salta aunque el bot estuviera dormido. [(inicio, abre, maximo, minimo)]"""
    if hasta - desde < 60:
        return []                 # todavia no cierra ni un minuto
    x = pedir(HL, {"type": "candleSnapshot", "req": {"coin": m, "interval": "1m", "startTime": desde * 1000, "endTime": hasta * 1000}})
    return [(v["t"] // 1000, float(v["o"]), float(v["h"]), float(v["l"])) for v in x if v["t"] >= desde * 1000 and v["T"] < hasta * 1000]


def historia(m, hasta, dias, pedir=pedir, dormir=time.sleep):
    """Cierres de velas de 6 horas ya cerradas. hasta = hora en que empieza la ultima vela cerrada. Rellena huecos de hasta 2 dias."""
    desde, v = hasta - (dias * 4 - 1) * VELA, {}
    a = desde
    while a <= hasta:
        b = min(hasta, a + 299 * VELA)
        for x in pedir(CB.format(m, a, b)):
            if desde <= x[0] <= hasta and x[4] > 0:
                v[x[0]] = float(x[4])
        a = b + VELA
        dormir(.15)
    if hasta not in v:
        raise ValueError(f"{m}: todavia no esta la ultima vela")
    sal, hueco = [], 0
    for t in range(desde, hasta + 1, VELA):
        if t in v:
            sal.append(v[t]); hueco = 0
        else:
            hueco += 1
            if not sal or hueco > 8:
                raise ValueError(f"{m}: faltan velas desde {t}")
            sal.append(sal[-1])
    return sal
