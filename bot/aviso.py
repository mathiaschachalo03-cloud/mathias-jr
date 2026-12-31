"""Avisos al celular por ntfy: compras, ventas, turnos que fallan y claves por cambiar o por vencer. Si no paso nada, no avisa,
salvo el "sigo vivo" de cada dia a las 8:00 de Ecuador y la cuenta de aciertos de los domingos.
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


VERSION = {"cuidadosa": "Cuidadosa", "normal": "Normal", "atrevida": "Atrevida", "subebaja": "Sube y baja", "activa": "Activa", "paciente": "Paciente", "kimi": "Kimi estricta"}
MOTIVO = {"freno": "Saltó el freno.", "cambio": "La IA cambió de idea.", "meta": "Llegó a su meta.", "plazo": "Se cumplió el plazo.", "salida": "Ocurrió la salida que anotó al comprar.", "noticia": "Una noticia le quitó la razón.", "evento": "Vendió la mitad por un dato económico cercano."}
juntos = lambda ks: " y ".join(", ".join(VERSION.get(k, k) for k in ks).rsplit(", ", 1))


def de_principal(antes, hoy, quien="IA principal"):
    """Las versiones suelen hacer lo mismo a la vez: un solo aviso por moneda. El dinero es el de la primera nombrada."""
    ventas, compras, mas, vs = {}, {}, [], (antes or {}).get("versiones", {})
    for k, v in (hoy or {}).get("versiones", {}).items():
        a = vs.get(k) or {"posiciones": {}, "cerradas": []}
        for o in v["cerradas"][len(a["cerradas"]):]:
            ventas.setdefault((o["moneda"], o["lado"], o["motivo"], o["abre"]), []).append((k, o))
        for m, p in v["posiciones"].items():
            if m not in a["posiciones"] or a["posiciones"][m]["t"] != p["t"]:
                compras.setdefault((m, p["lado"]), []).append((k, p))
            elif len(p.get("agregados", [])) > len(a["posiciones"][m].get("agregados", [])):
                x = p["agregados"][-1]; c = min(x["c"], key=float)
                mas.append(f"{quien}: {VERSION[k]} agregó más {nombre(m)} a {precio(x['precio'])}.\nCon $100: puso ${num(x['c'][c] / p['c'][c]['total'] * 100)} más. Lo cubre la ganancia que su freno ya asegura.")
    sal, b = [], lambda c: c[min(c, key=float)]
    for (m, lado, motivo, _), g in ventas.items():
        o, r = g[0][1], b(g[0][1]["c"])
        sal.append(f"{quien} {'vendió' if lado == 'sube' else 'cerró su apuesta a la baja en'} {nombre(m)} a {precio(o['salida'])} ({juntos([k for k, _ in g])}): {gano(r['resultado'])} {num(r['resultado'] * 100, 1)}%.\n"
                   f"Con $100 en {VERSION[g[0][0]]}: {gano(r['aporte'])} ${num(r['aporte'] * 100)}. {MOTIVO[motivo]}")
    for (m, lado), g in compras.items():
        p, c = g[0][1], min(g[0][1]["c"], key=float)
        q = p["c"][c]
        pierde = q["gasto"] - q["cantidad"] * (p["freno"] if lado == "sube" else 2 * p["entrada"] - p["freno"]) + float(c) * q["cantidad"] * p["freno"]
        sal.append(f"{quien} {'compró' if lado == 'sube' else 'apostó a que baja'} {nombre(m)} a {precio(p['entrada'])} ({juntos([k for k, _ in g])}).\n"
                   f"Con $100 en {VERSION[g[0][0]]}: puso ${num(q['gasto'] / q['total'] * 100)}. Si sale mal, pierde cerca de ${num(pierde / q['total'] * 100)}.")
    return sal + mas


def de_claves(antes, hoy):
    """Avisa una sola vez, cuando una clave deja de servir o la principal falla y entra el repuesto. El cupo agotado no es para cambiarla."""
    a, c, no = antes.get("claves", {}), hoy.get("claves", {}), ("mala", "falta")
    peor = [n for n in ("principal", "repuesto") if c.get(n) in no and a.get(n) not in no]
    if peor and all(c.get(n) in no for n in ("principal", "repuesto")):
        return ["Cambia las claves de Gemini: ninguna de las dos sirve.\nLas alcancías con IA no compran hasta entonces; las demás siguen."]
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


CON = 200                      # dolares de mentira por alcancia, como en el panel
con_y = lambda xs: " y ".join(", ".join(xs).rsplit(", ", 1))
reloj = lambda t: datetime.datetime.fromtimestamp(t - 5 * 3600, datetime.timezone.utc)      # hora de Ecuador


def plata(r):
    x = round(r * CON, 2)
    return ("+" if x > 0 else "-" if x < 0 else "") + "$" + num(x)


def toca_diario(antes, hoy):
    """El primer turno desde las 7:00 prepara el mensaje y ntfy lo entrega a las 8:00 en punto. Si el bot desperto tarde, sale enseguida.
    Devuelve la hora de entrega, o None si hoy ya se mando."""
    dia = lambda t: int(t - 12 * 3600) // 86400      # el dia cambia a las 7:00 de Ecuador
    return dia(hoy["revisado"]) * 86400 + 13 * 3600 if dia(antes["revisado"]) < dia(hoy["revisado"]) else None


def diario(e, ia, nuevas=None):
    """Sigo vivo, cuanto lleva cada alcancia y que tiene comprado. Cinco lineas como maximo; primero la que peor va."""
    def linea(titulo, xs):
        mov, quietas = sorted((x for x in xs if round(x[1] * CON, 2)), key=lambda x: x[1]), [n for n, r, _ in xs if not round(r * CON, 2)]
        return f"{titulo}: " + "; ".join([f"{n} {plata(r)}{z}" for n, r, z in mov] + ([(f"las {len(xs)}" if len(quietas) == len(xs) else con_y(quietas)) + " $0,00"] if quietas else [])) + "."
    dos = lambda k: " (segunda vuelta)" if e.get("vueltas", {}).get(k, {}).get("vuelta") == 2 else ""
    vs, ns = (ia or {}).get("versiones", {}), (nuevas or {}).get("versiones", {})
    def dos_comisiones(vs):
        baja, alta = (f(next(iter(vs.values()))["libros"], key=float) for f in (min, max))
        return [(VERSION[k], v["libros"][baja]["valor"] - 1, f" ({plata(v['libros'][alta]['valor'] - 1)} con comisión de {num(float(alta) * 100)}%)") for k, v in vs.items()]
    L = [f"Sigo vivo: revisé a las {reloj(e['revisado']):%H:%M}. Con ${CON} en cada alcancía, desde que empezaron:"]
    if ns:
        L.append(linea("En prueba", dos_comisiones(ns)))
    L.append(linea("Rivales", (dos_comisiones(vs) if vs else []) + [(ALCANCIA.get(k, k) + dos(k), c["valor"] - 1, "") for k, c in e["carteras"].items()]))
    tiene = [(VERSION[k], [nombre(m) + (" a la baja" if p["lado"] == "baja" else "") for m, p in v["posiciones"].items()]) for k, v in [*ns.items(), *vs.items()]] + [(ALCANCIA.get(k, k), list(map(nombre, c["posiciones"]))) for k, c in e["carteras"].items()]
    L.append("Comprado ahora: " + ("; ".join(f"{con_y(ms)} ({n})" for n, ms in tiene if ms) or "nada") + ".")
    mudas = [n for n, x in (("la atrevida", ia), ("las tres en prueba", nuevas)) if x and (x["ia"]["ok"] is False or e["revisado"] - x["revisado"] > 7200)]
    if mudas:
        L.append(f"Ojo: la IA no contesta para {con_y(mudas)}. No compran hasta que vuelva.")
    return "\n".join(L)


def semanal(cumplidas, pendientes):
    """Los domingos: cuantas veces la IA llego a cada nivel de seguridad y cuanto acerto. Separadas = las que no se pisan entre si."""
    L, todas = [], cumplidas + pendientes
    for s in (55, 65, 75):
        n, ya = sum(o["seguridad"] >= s for o in todas), sorted((o for o in cumplidas if o["seguridad"] >= s), key=lambda o: o["t"])
        libre, sep = {}, []
        for o in ya:
            if o["t"] >= libre.get(o["moneda"], 0):
                libre[o["moneda"]] = o["vence"]; sep.append(o)
        bien = lambda xs: f"{sum(o['acerto'] for o in xs)} de {len(xs)}"
        L.append(f"{s} o más: " + ("nunca llegó." if not n else f"{n} {'vez' if n == 1 else 'veces'}. " + (f"Acertó {bien(ya)} ya cumplidas; separadas, {bien(sep)}." if ya else "Ninguna se cumple todavía.")))
    return "\n".join([f"Seguridad de la IA desde el 30 de diciembre, en {len(todas)} predicciones:"] + L + ["Las seguidas se parecen: valen más las separadas. Al azar acertaría cerca de la mitad."])


def predicciones():
    return [json.loads(x) for f in sorted((A.RAIZ / "estado" / "predicciones").glob("*.jsonl")) for x in f.read_text("utf-8").splitlines() if x.strip()]


def de_cada_dia(e, ia, nuevas=None):
    return [diario(e, ia, nuevas)] + ([semanal(predicciones(), ia["pendientes"])] if ia and reloj(e["revisado"]).weekday() == 6 else [])


def de_fallas(amb):
    if amb.get("TURNO", "success") != "success":
        return ["Falló un turno del bot.\nNo se compró ni vendió en ese turno. Lo intenta otra vez en el siguiente."]
    if amb.get("PRINCIPAL", "success") != "success":
        return ["Falló el turno de la atrevida.\nNo compró ni vendió. Las otras alcancías siguen bien. Lo intenta otra vez en el siguiente."]
    if amb.get("NUEVAS", "success") not in ("success", "skipped"):
        return ["Falló el turno de las tres versiones en prueba.\nNo compraron ni vendieron. Las rivales siguen bien. Lo intenta otra vez en el siguiente."]
    if amb.get("CIERRE", "success") != "success":
        return ["Falló el final de un turno del bot.\nPuede faltar el panel nuevo. Lo intenta en el siguiente."]
    if amb.get("PUBLICAR", "success") != "success":
        return ["El turno salió bien, pero el panel no se actualizó.\nLas alcancías están guardadas. Lo intenta en el siguiente."]
    return []


def canal(texto):
    """Acepta el nombre solo o la direccion completa pegada por error."""
    c = re.sub(r"^(https?://)?ntfy\.sh/", "", (texto or "").strip()).strip("/")
    return c if re.fullmatch(r"[-_A-Za-z0-9]{1,64}", c) else None


def enviar(texto, destino, click=None, abrir=urllib.request.urlopen, dormir=time.sleep, cuando=None):
    """True si ntfy lo recibio. cuando = hora en que ntfy debe entregarlo. Nunca lanza un error y solo imprime el numero de respuesta."""
    q = {"topic": destino, "title": "Mathias Jr. (dinero de mentira)", "message": texto}
    if click:
        q["click"] = click
    for espera in (5, 20, 60, None):
        q.pop("delay", None)
        if cuando and cuando - time.time() > 30:      # si ya paso la hora, sale enseguida
            q["delay"] = str(int(cuando))
        try:
            with abrir(urllib.request.Request(NTFY, json.dumps(q).encode(), {"Content-Type": "application/json"}), timeout=15) as r:
                if "delay" in q:
                    print(f"ntfy lo entrega a las {reloj(json.loads(r.read())['time']):%H:%M} de Ecuador.")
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
    c, click, cada = canal(amb.get("NTFY_CANAL")), amb.get("PANEL"), []
    if not c:
        print("::warning::" + ("El secreto NTFY_CANAL no tiene un nombre valido: solo letras, numeros, guion y guion bajo." if amb.get("NTFY_CANAL") else "No existe el secreto NTFY_CANAL. No se avisa."))
        return False
    if modo == "prueba":
        avisos = ["Aviso de prueba: los avisos de tu bot ya funcionan.\nTe escribo solo si compra, vende, falla o hay que cambiar una clave."]
    elif modo == "diario":                # a mano, desde "Probar a mano"
        avisos, hoy = [], A.leer("estado.json")
        cada, hora = de_cada_dia(hoy, A.leer("principal.json"), A.leer("nuevas.json")), toca_diario({"revisado": 0}, {"revisado": time.time() + 3600})
    else:
        avisos = de_fallas(amb)
        try:
            ver = lambda n, **k: subprocess.run(["git", "show", amb["ANTES"] + ":estado/" + n], cwd=A.RAIZ, capture_output=True, **k).stdout
            viejo = json.loads(ver("estado.json", check=True))
            hoy, cfg = A.leer("estado.json"), A.config()
            avisos += movimientos(viejo, hoy, cfg["costo_por_lado"]) + de_claves(viejo, hoy) + de_vencimiento(viejo, hoy, cfg.get("despertador", {}).get("clave_vence"))
            avisos += de_principal(json.loads(ver("principal.json") or "null"), A.leer("principal.json"))
            avisos += de_principal(json.loads(ver("nuevas.json") or "null"), A.leer("nuevas.json"), "En prueba:")
            hora = toca_diario(viejo, hoy)
            cada = de_cada_dia(hoy, A.leer("principal.json"), A.leer("nuevas.json")) if hora else []
        except (KeyError, ValueError, OSError, TypeError, subprocess.CalledProcessError) as x:
            print("No pude comparar con el turno anterior:", type(x).__name__, file=sys.stderr)
    bien = [mandar(t, c, click) for t in avisos] + [mandar(t, c, click, cuando=hora) for t in cada]
    print(f"Avisos: {len(bien)}. Recibidos por ntfy: {sum(map(bool, bien))}.")
    return all(bien)


if __name__ == "__main__":
    sys.exit(0 if main(os.environ, (sys.argv + [""])[1]) else 1)
