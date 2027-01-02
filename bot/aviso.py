"""Avisos al celular por ntfy: operaciones que abren o cierran, turnos que fallan y un resumen diario a las 8:00 de Ecuador.
El nombre del canal es secreto: viaja dentro del mensaje y aqui nunca se imprime. Si ntfy falla, el turno ya quedo guardado."""
import datetime, http.client, json, os, re, sys, time, urllib.error, urllib.request
from . import archivos as A, cuenta as Q

NTFY = "https://ntfy.sh/"
NOMBRE = {"BTC": "Bitcoin", "ETH": "Ethereum", "SOL": "Solana", "XRP": "XRP", "ADA": "Cardano", "DOGE": "Dogecoin", "LINK": "Chainlink", "LTC": "Litecoin", "AVAX": "Avalanche", "DOT": "Polkadot"}


def num(x, d=2):
    return f"{abs(x):,.{d}f}".translate(str.maketrans(",.", ".,"))


def plata(x):
    x = round(x, 2)
    return ("+" if x > 0 else "−" if x < 0 else "") + "$" + num(x)


def de_ordenes(c, t):
    """Un solo aviso por turno, aunque haga varias cosas. Los ajustes de tamanio no se avisan."""
    o = [x for x in c["ordenes"] if x["t"] == t]
    cierra, abre = [x for x in o if x["que"] == "cierra"], [x for x in o if x["que"] == "abre"]
    if not cierra and not abre:
        return []
    lineas = [f"Cerré {NOMBRE[x['moneda']]}{' por el freno' if x['porque'] == 'freno' else ''}: {plata(x['neto'])}" for x in cierra] + [f"Abrí {NOMBRE[x['moneda']]}, a que {x['lado']}: ${num(x['dolares'])}" for x in abre]
    if any(x["porque"] == "freno total" for x in cierra):
        lineas.insert(0, "FRENO TOTAL: la cuenta cayó demasiado. Cerré todo y no opero hasta que lo revises.")
    v = c["historia"][-1][1]
    return ["\n".join(lineas[:7] + ([f"y {len(lineas) - 7} más"] if len(lineas) > 7 else []) + [f"Cuenta: ${num(v)} ({plata(v - c['dinero'])} desde el inicio)"])]


def toca_diario(c, t):
    """Primer turno desde las 7:00 de Ecuador. Devuelve la hora de entrega (8:00), o None si hoy ya se mando."""
    dia = lambda x: int(x - 12 * 3600) // 86400
    previo = c["historia"][-2][0] if len(c["historia"]) > 1 else t
    return dia(t) * 86400 + 13 * 3600 if dia(previo) < dia(t) else None


def diario(c):
    v, ab = c["historia"][-1][1], c["posiciones"]
    baja = sum(p["cantidad"] < 0 for p in ab.values())
    juego = sum(abs(p["cantidad"]) * p["precio"] for p in ab.values())
    ayer = [x for x in c["historia"] if x[0] <= c["revisado"] - 86400]
    dia = f"Últimas 24 horas: {plata(v - ayer[-1][1])}\n" if ayer else ""
    return (f"Sigo trabajando. Cuenta: ${num(v)} ({plata(v - c['dinero'])} en total)\n{dia}"
            f"Operaciones abiertas: {len(ab)} ({len(ab) - baja} a que sube, {baja} a que baja), con ${num(juego)} en juego")


def canal(texto):
    c = re.sub(r"^(https?://)?ntfy\.sh/", "", (texto or "").strip()).strip("/")
    return c if re.fullmatch(r"[-_A-Za-z0-9]{1,64}", c) else None


def enviar(texto, destino, click=None, cuando=None, abrir=urllib.request.urlopen, dormir=time.sleep):
    """True si ntfy lo recibio. Nunca lanza un error y solo imprime el numero de respuesta."""
    q = {"topic": destino, "title": "Mathias Jr. (dinero de mentira)", "message": texto, **({"click": click} if click else {})}
    for espera in (5, 20, 60, None):
        q.pop("delay", None)
        if cuando and cuando - time.time() > 30:
            q["delay"] = str(int(cuando))
        try:
            with abrir(urllib.request.Request(NTFY, json.dumps(q).encode(), {"Content-Type": "application/json"}), timeout=15):
                return True
        except urllib.error.HTTPError as x:
            que = f"respondio {x.code}"; x.close()
            if x.code not in (429, 500, 502, 503, 504):
                espera = None
        except (OSError, ValueError, http.client.HTTPException) as x:
            que = "no contesto: " + type(x).__name__
        print("ntfy", que, file=sys.stderr)
        if espera is None:
            return False
        dormir(espera)


def juntar(c, salud, turno_bien=True):
    """[(texto, hora de entrega)]. Una falla se avisa a la tercera seguida: una sola suele arreglarse en la hora siguiente."""
    if not turno_bien:
        return [("Falló un turno del bot.\nNo compró ni vendió. Lo intenta otra vez en una hora.", None)]
    if not salud.get("ok"):
        return [(f"Llevo {salud['seguidas']} horas sin poder leer los precios.\nNo opero a ciegas: las operaciones siguen como estaban.", None)] if salud.get("seguidas") in (3, 24) else []
    hora = toca_diario(c, c["revisado"]); u = (A.leer("aprende_resumen.json") or {}).get("ultimo")
    nuevo = [(f"Aprendí algo: una copia que {u['que']} me ganó por {num(u['ventaja'] * 100, 1)} % en {u['dias']} días. Desde ahora opero así.", None)] if u and u["t"] == c["revisado"] else []
    return nuevo + [(x, None) for x in de_ordenes(c, c["revisado"])] + ([(diario(c), hora)] if hora else [])


def main(amb):
    destino = canal(amb.get("NTFY_CANAL"))
    if not destino:
        print("::warning::Falta el secreto NTFY_CANAL o no es un nombre valido. No se avisa.")
        return 0
    c, avisos = A.leer("cuenta.json"), []
    if c:
        avisos = juntar(c, A.leer("salud.json", {}), amb.get("TURNO", "success") == "success")
    bien = [enviar(t, destino, amb.get("PANEL"), h) for t, h in avisos]
    print(f"Avisos: {len(bien)}. Recibidos por ntfy: {sum(bien)}.")
    return 0 if all(bien) else 1


if __name__ == "__main__":
    sys.exit(main(os.environ))
