"""Precios publicos de Coinbase: gratis, sin cuenta y sin clave. Una sola fuente
para el pasado y para el dia a dia, asi el bot nunca ve precios distintos."""
import http.client, json, time, urllib.error, urllib.parse, urllib.request

SEG = 21600            # velas de 6 horas
POR_DIA = 86400 // SEG
PAUSA = 30 * 86400      # sin precios mas de 30 dias = la suspendieron y volvio: es otra historia
FALLAS = (OSError, ValueError, RuntimeError, http.client.HTTPException)   # red caida, respuesta rota o datos a medias
URL = "https://api.exchange.coinbase.com/products/%s/%s"


def _pedir(url):
    for intento in range(5):
        try:
            q = urllib.request.Request(url, headers={"User-Agent": "mathias-jr/1.0", "Accept": "application/json"})
            with urllib.request.urlopen(q, timeout=20) as r:
                return json.load(r)
        except (OSError, ValueError, http.client.HTTPException) as e:   # incluye conexiones cortadas a la mitad
            if isinstance(e, urllib.error.HTTPError) and e.code not in (429, 500, 502, 503, 504):
                raise
            if intento == 4:
                raise
            time.sleep(2 ** intento)


def velas(moneda, cuantas, ahora=None, pedir=_pedir):
    """De la mas vieja a la mas nueva; la ultima es la que esta en curso."""
    fin = int(ahora or time.time()) // SEG * SEG
    ini, todo = fin - (cuantas - 1) * SEG, {}
    while ini <= fin:
        hasta = min(ini + 299 * SEG, fin)
        q = urllib.parse.urlencode({"granularity": SEG, "start": ini, "end": hasta})
        for t, bajo, alto, abre, cierra, _ in pedir(URL % (moneda, "candles") + "?" + q):
            if ini <= t <= hasta and 0 < bajo <= min(abre, cierra) and alto >= max(abre, cierra):
                todo[int(t)] = [int(t), abre, alto, bajo, cierra]
        ini = hasta + SEG
        time.sleep(0.15 if pedir is _pedir else 0)
    ts = sorted(todo)
    corte = max((i for i in range(1, len(ts)) if ts[i] - ts[i - 1] > PAUSA), default=0)
    return [todo[t] for t in ts[corte:]]


def precio(moneda, pedir=_pedir):
    return float(pedir(URL % (moneda, "ticker"))["price"])


def traer(monedas, cuantas, **k):
    v = {m: velas(m, cuantas, **k) for m in monedas}
    hoy = int(k.get("ahora") or time.time()) // SEG * SEG
    vacias = [m for m, x in v.items() if len(x) < 3 or x[-1][0] < hoy - 86400]   # vacia o congelada hace mas de un dia
    if vacias:   # mejor saltarse el turno que decidir con datos a medias
        raise RuntimeError("Sin precios de: " + ", ".join(vacias))
    return v
