"""Avisos al celular por ntfy: compras, ventas, turnos que fallan y claves por cambiar o por vencer. Si no paso nada, no avisa.
Corre al final y aparte, sin permiso para escribir: si ntfy falla, el turno ya esta hecho y guardado.
El nombre del canal es secreto: viaja dentro del mensaje cifrado, nunca en una direccion, y aqui no se imprime."""
import datetime, http.client, json, os, re, subprocess, sys, time, urllib.error, urllib.request
from . import archivos as A

NTFY = "https://ntfy.sh/"
ALCANCIA = {"reglas": "Solo reglas", "ia": "Reglas + agentes", "rapida": "Rápida", "grandes": "Copia a los grandes"}
MONEDA = {"BTC": "Bitcoin", "ETH": "Ethereum", "PAXG": "Oro digital", "SOL": "Solana", "ADA": "Cardano", "DOGE": "Dogecoin", "LINK": "Chainlink", "LTC": "Litecoin", "AVAX": "Avalanche", "DOT": "Polkadot"}


def num(x, d=2):
    return f"{abs(x):,.{d}f}".translate(str.maketrans(",.", ".,"))


precio = lambda p: "$" + num(p, 0 if p >= 1000 else 2 if p >= 10 else 4)
nombre = lambda m: MONEDA.get(m.split("-")[0], m.split("-")[0])
gano = lambda x: "quedó igual" if abs(x) < 5e-5 else "ganó" if x > 0 else "perdió"


def movimientos(antes, hoy, costo):
    """Compara la memoria de antes del turno con la de ahora. Cada aviso: dos lineas."""
    sal = []
    for k, c in hoy["carteras"].items():
        v = antes["carteras"].get(k) or {"posiciones": {}, "cerradas": []}
        for o in c["cerradas"][len(v["cerradas"]):]:
            real, r = o["aporte"] / o["total"], o["resultado"]
            porque = "Saltó el freno." if "freno" in o["motivo_salida"] else "Quedaban pocos grandes." if "grandes" in o["motivo_salida"] else "Se acabó la subida."
            sal.append(f"{ALCANCIA.get(k, k)} vendió {nombre(o['moneda'])} a {precio(o['salida'])}: {gano(r)} {num(r * 100, 1)}%.\n"
                       f"Con $100 en la alcancía: {gano(real)} ${num(real * 100)}. {porque}")
        for m, p in c["posiciones"].items():
            if m not in v["posiciones"] or v["posiciones"][m]["t"] != p["t"]:
                pierde = (p["gasto"] - p["cantidad"] * p["freno"] * (1 - costo)) / p["total"]
                sal.append(f"{ALCANCIA.get(k, k)} compró {nombre(m)} a {precio(p['entrada'])}.\n"
                           f"Con $100 en la alcancía: puso ${num(p['gasto'] / p['total'] * 100)}. Si sale mal, pierde cerca de ${num(pierde * 100)}.")
    return sal


VERSION = {"cuidadosa": "Cuidadosa", "normal": "Normal", "atrevida": "Atrevida", "subebaja": "Sube y baja"}
MOTIVO = {"freno": "Saltó el freno.", "cambio": "La IA cambió de idea.", "meta": "Llegó a su meta.", "plazo": "Se cumplió el plazo."}
juntos = lambda ks: " y ".join(", ".join(VERSION.get(k, k) for k in ks).rsplit(", ", 1))


def de_principal(antes, hoy):
    """Las cuatro versiones suelen hacer lo mismo a la vez: un solo aviso por moneda. El dinero es el de la primera nombrada."""
    ventas, compras, vs = {}, {}, (antes or {}).get("versiones", {})
    for k, v in (hoy or {}).get("versiones", {}).items():
        a = vs.get(k) or {"posiciones": {}, "cerradas": []}
        for o in v["cerradas"][len(a["cerradas"]):]:
            ventas.setdefault((o["moneda"], o["lado"], o["motivo"], o["abre"]), []).append((k, o))
        for m, p in v["posiciones"].items():
            if m not in a["posiciones"] or a["posiciones"][m]["t"] != p["t"]:
                compras.setdefault((m, p["lado"]), []).append((k, p))
    sal, b = [], lambda c: c[min(c, key=float)]
    for (m, lado, motivo, _), g in ventas.items():
        o, r = g[0][1], b(g[0][1]["c"])
        sal.append(f"IA principal {'vendió' if lado == 'sube' else 'cerró su apuesta a la baja en'} {nombre(m)} a {precio(o['salida'])} ({juntos([k for k, _ in g])}): {gano(r['resultado'])} {num(r['resultado'] * 100, 1)}%.\n"
                   f"Con $100 en {VERSION[g[0][0]]}: {gano(r['aporte'])} ${num(r['aporte'] * 100)}. {MOTIVO[motivo]}")
    for (m, lado), g in compras.items():
        p, c = g[0][1], min(g[0][1]["c"], key=float)
        q = p["c"][c]
        pierde = q["gasto"] - q["cantidad"] * (p["freno"] if lado == "sube" else 2 * p["entrada"] - p["freno"]) + float(c) * q["cantidad"] * p["freno"]
        sal.append(f"IA principal {'compró' if lado == 'sube' else 'apostó a que baja'} {nombre(m)} a {precio(p['entrada'])} ({juntos([k for k, _ in g])}).\n"
                   f"Con $100 en {VERSION[g[0][0]]}: puso ${num(q['gasto'] / q['total'] * 100)}. Si sale mal, pierde cerca de ${num(pierde / q['total'] * 100)}.")
    return sal


def de_claves(antes, hoy):
    """Avisa una sola vez, cuando una clave deja de servir o la principal falla y entra el repuesto. El cupo agotado no es para cambiarla."""
    a, c, no = antes.get("claves", {}), hoy.get("claves", {}), ("mala", "falta")
    peor = [n for n in ("principal", "repuesto") if c.get(n) in no and a.get(n) not in no]
    if peor and all(c.get(n) in no for n in ("principal", "repuesto")):
        return ["Cambia las claves de Gemini: ninguna de las dos sirve.\nReglas + agentes no compra hasta entonces; las demás alcancías siguen."]
    if "principal" in peor:
        return ["Cambia la clave principal de Gemini: ya no sirve.\nEstoy usando la de repuesto. Guarda la nueva en GitHub como GEMINI_API_KEY."]
    if "repuesto" in peor:
        return ["Cambia la clave de repuesto de Gemini: ya no sirve.\nLa principal sigue bien. Guarda la nueva como GEMINI_API_KEY_REPUESTO."]
    u, v = hoy.get("clave_usada") or {}, antes.get("clave_usada") or {}
    if u.get("uso") == "repuesto" and u.get("motivo") in ("cancelada", "fallo") and u.get("t") != v.get("t") and c.get("principal") not in no:
        return ["Revisa la clave principal de Gemini: falló en un análisis.\nUsé la de repuesto. Si se repite, cambia la principal."]
    return []


def hora_ecuador(fecha):
    """El comienzo de ese dia en Ecuador (UTC-5, sin cambio de hora)."""
    return datetime.datetime.fromisoformat(fecha + "T00:00:00-05:00").timestamp()


def de_vencimiento(antes, hoy, fecha):
    """La clave con que cron-job.org despierta al bot vence en una fecha. Avisa al cruzar 7, 3 y 1 dias, una vez cada uno."""
    if not fecha:
        return []
    vence = hora_ecuador(fecha)
    for dias in (1, 3, 7):
        if antes["revisado"] < vence - dias * 86400 <= hoy["revisado"]:
            return [f"La clave que despierta al bot vence {'mañana' if dias == 1 else f'en {dias} días'} ({'-'.join(fecha.split('-')[::-1])}).\n"
                    "Crea otra en GitHub y cámbiala en cron-job.org, o el bot se queda dormido."]
    return []


def de_fallas(amb):
    if amb.get("TURNO", "success") != "success":
        return ["Falló un turno del bot.\nNo se compró ni vendió en ese turno. Lo intenta otra vez en el siguiente."]
    if amb.get("PRINCIPAL", "success") != "success":
        return ["Falló el turno de la IA principal.\nNo compró ni vendió. Las otras alcancías siguen bien. Lo intenta otra vez en el siguiente."]
    if amb.get("CIERRE", "success") != "success":
        return ["Falló el final de un turno del bot.\nPuede faltar una compra de Reglas + agentes o el panel nuevo. Lo intenta en el siguiente."]
    if amb.get("PUBLICAR", "success") != "success":
        return ["El turno salió bien, pero el panel no se actualizó.\nLas alcancías están guardadas. Lo intenta en el siguiente."]
    return []


def canal(texto):
    """Acepta el nombre solo o la direccion completa pegada por error."""
    c = re.sub(r"^(https?://)?ntfy\.sh/", "", (texto or "").strip()).strip("/")
    return c if re.fullmatch(r"[-_A-Za-z0-9]{1,64}", c) else None


def enviar(texto, destino, click=None, abrir=urllib.request.urlopen, dormir=time.sleep):
    """True si ntfy lo recibio. Nunca lanza un error y solo imprime el numero de respuesta."""
    q = {"topic": destino, "title": "Mathias Jr. (dinero de mentira)", "message": texto}
    if click:
        q["click"] = click
    for espera in (5, 20, 60, None):
        try:
            with abrir(urllib.request.Request(NTFY, json.dumps(q).encode(), {"Content-Type": "application/json"}), timeout=15):
                return True
        except urllib.error.HTTPError as x:
            que = f"respondio {x.code}"
            x.close()                     # sin cerrarla, Python 3.14 imprime el texto de la respuesta
            if x.code not in (429, 500, 502, 503, 504):
                espera = None
        except (OSError, ValueError, http.client.HTTPException) as x:
            que = "no contesto: " + type(x).__name__
        print("ntfy", que, file=sys.stderr)
        if espera is None:
            return False
        dormir(espera)


def main(amb, modo, mandar=enviar):
    c, click = canal(amb.get("NTFY_CANAL")), amb.get("PANEL")
    if not c:
        print("::warning::" + ("El secreto NTFY_CANAL no tiene un nombre valido: solo letras, numeros, guion y guion bajo." if amb.get("NTFY_CANAL") else "No existe el secreto NTFY_CANAL. No se avisa."))
        return False
    if modo == "prueba":
        avisos = ["Aviso de prueba: los avisos de tu bot ya funcionan.\nTe escribo solo si compra, vende, falla o hay que cambiar una clave."]
    else:
        avisos = de_fallas(amb)
        try:
            ver = lambda n, **k: subprocess.run(["git", "show", amb["ANTES"] + ":estado/" + n], cwd=A.RAIZ, capture_output=True, **k).stdout
            viejo = json.loads(ver("estado.json", check=True))
            hoy, cfg = A.leer("estado.json"), A.config()
            avisos += movimientos(viejo, hoy, cfg["costo_por_lado"]) + de_claves(viejo, hoy) + de_vencimiento(viejo, hoy, cfg.get("despertador", {}).get("clave_vence"))
            avisos += de_principal(json.loads(ver("principal.json") or "null"), A.leer("principal.json"))
        except (KeyError, ValueError, OSError, TypeError, subprocess.CalledProcessError) as x:
            print("No pude comparar con el turno anterior:", type(x).__name__, file=sys.stderr)
    bien = [mandar(t, c, click) for t in avisos]
    print(f"Avisos: {len(avisos)}. Recibidos por ntfy: {sum(map(bool, bien))}.")
    return all(bien)


if __name__ == "__main__":
    sys.exit(0 if main(os.environ, (sys.argv + [""])[1]) else 1)
