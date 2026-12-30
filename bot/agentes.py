"""El comite: TradingAgents v0.7.1. Analistas -> debate -> riesgo -> jefe.
Solo puede aprobar o frenar una compra que las reglas ya encontraron.
Si la IA no responde o se acaba el cupo gratis, NO se compra: nunca improvisa."""
import datetime, json, os, shutil, sys, time
from . import archivos as A, cartera as K, clave, datos

COMPRA = ("Buy", "Overweight")
VOTOS = COMPRA + ("Hold", "Underweight", "Sell")
ENTREGA = A.RAIZ / "entrega"      # lo unico que sale del trabajo de los agentes


def preguntar(moneda, cfg):
    from tradingagents.default_config import DEFAULT_CONFIG
    from tradingagents.graph.trading_graph import TradingAgentsGraph
    c = dict(DEFAULT_CONFIG)
    c.update(llm_provider="google", deep_think_llm=cfg["agentes"]["modelo"], quick_think_llm=cfg["agentes"]["modelo"],
             temperature=0, output_language="Spanish", llm_max_retries=6, max_tool_rounds=4, benchmark_ticker="BTC-USD",
             memory_log_path=str(ENTREGA / "memoria_agentes.md"), results_dir="/tmp/mjr/informes", data_cache_dir="/tmp/mjr/cache")
    g = TradingAgentsGraph(selected_analysts=("market", "social", "news"), config=c)
    final, voto = g.propagate(moneda, datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"), asset_type="crypto")
    return voto, str(final.get("final_trade_decision", ""))[:1500]


def con_claves(moneda, cfg, preguntar):
    """Pregunta con la clave principal. Si falla o responde algo que no sirve, repite UNA vez con la de repuesto.
    Con el servicio ocupado no cambia: es el mismo servicio para las dos."""
    claves, motivo = clave.disponibles(), None
    for i, (nombre, valor) in enumerate(claves):
        if valor:
            os.environ["GOOGLE_API_KEY"] = valor
        try:
            voto, razon = preguntar(moneda, cfg)
            if voto not in VOTOS or not razon.strip():
                raise RuntimeError("Respuesta que el bot no acepta: " + repr(voto)[:80])
            return clave.tapar(razon), voto, {"uso": nombre, "motivo": motivo}
        except Exception as x:
            n = clave.codigo(x)
            print(f"Fallo con la clave {nombre} en {moneda}:", type(x).__name__, clave.tapar(str(x))[:300], file=sys.stderr)
            if n == clave.OCUPADO or i == len(claves) - 1:
                raise RuntimeError(clave.DICE.get(n) or f"sin respuesta util ({n or type(x).__name__})") from None
            motivo = "cupo" if n == clave.CUPO else "cancelada" if clave.cancelada(n, clave.texto(x)) else "fallo"


def sombra(ia, moneda, precio, p, t, cfg, reglas):
    """Lo que habria pasado si no la frenaban: una alcancia aparte con esa sola compra, del tamano que
    habria tenido. motor.seguir la vende con las mismas reglas que a las demas. No toca ninguna alcancia real."""
    s = dict(K.nueva(t), efectivo=ia["efectivo"] / ia["valor"])
    return s if K.comprar(s, moneda, precio, p["freno"], t, cfg, reglas, "sombra", p.get("vio")) else None


def probar(moneda, preguntar=preguntar):
    """Prueba a mano: pide un voto de verdad y lo muestra. No lee ni escribe estado/, asi que no puede comprar."""
    ENTREGA.mkdir(exist_ok=True)
    razon, voto, uso = con_claves(moneda, A.config(), preguntar)
    return {"moneda": moneda, "voto": voto, "razon": razon, "clave": uso}


def opinar(preguntar=preguntar, ahora=None):
    """Corre junto a TradingAgents, en un trabajo SIN permiso para escribir en el repositorio.
    Solo mira la memoria y devuelve opiniones; no compra ni guarda."""
    cfg, e = A.config(), A.leer("estado.json")
    ahora = int(ahora or time.time())
    cupo = cfg["agentes"]["max_analisis_por_dia"] - sum(ahora - o["t"] < 86400 for o in e["opiniones"])
    votos, uso = [], None
    for p in e["pendientes"][:max(cupo, 0)]:
        try:
            razon, voto, uso = con_claves(p["moneda"], cfg, preguntar)
        except Exception as x:   # cupo, red o servicio caido: queda pendiente hasta que caduque
            print("Sin respuesta de la IA para", p["moneda"], type(x).__name__, str(x)[:300], file=sys.stderr)
            return {"votos": votos, "falla": True, "clave": uso}
        votos.append({"moneda": p["moneda"], "voto": voto, "razon": razon})
    return {"votos": votos, "falla": False, "clave": uso}


def revisar(r):
    """Lo que llega del otro trabajo es texto de fuera: solo pasa lo que tiene la forma esperada."""
    bien = isinstance(r, dict) and isinstance(r.get("votos"), list)
    votos = [{k: v[k] for k in ("moneda", "voto", "razon")} for v in (r["votos"][:20] if bien else [])
             if isinstance(v, dict) and all(isinstance(v.get(k), str) for k in ("moneda", "voto", "razon")) and v["voto"] in VOTOS]
    uso = r.get("clave") if bien and isinstance(r.get("clave"), dict) else {}
    uso = {"uso": uso["uso"], "motivo": uso.get("motivo") if uso.get("motivo") in ("cupo", "cancelada", "fallo") else None} if uso.get("uso") in clave.VARIABLE else None
    return {"clave": uso, "votos": votos, "falla": not bien or r.get("falla") is not False or len(votos) < len(r["votos"])}


def aplicar(r, precio=datos.precio, ahora=None):
    """Aqui no hay codigo de terceros. Vuelve a exigir cupo, oportunidad pendiente y precio propio."""
    cfg, e, r = A.config(), A.leer("estado.json"), revisar(r)
    ahora, falla = int(ahora or time.time()), r["falla"]
    cupo = cfg["agentes"]["max_analisis_por_dia"] - sum(ahora - o["t"] < 86400 for o in e["opiniones"])
    for v in r["votos"][:max(cupo, 0)]:
        p = next((x for x in e["pendientes"] if x["moneda"] == v["moneda"]), None)
        if p is None:            # solo puede opinar de lo que las reglas ya encontraron
            continue
        ok, porque = v["voto"] in COMPRA, "voto"
        ia, valor, otra = e["carteras"]["ia"], None, None
        try:
            valor = precio(p["moneda"])
        except Exception as x:
            print("Sin precio para", p["moneda"], type(x).__name__, file=sys.stderr)
            if ok:               # sin precio no se compra; queda pendiente
                falla = True
                break
        if ok:
            ok = K.comprar(e["carteras"]["ia"], p["moneda"], valor, p["freno"], e["ultimo"], cfg, e["reglas"],
                           "reglas + agentes: " + v["voto"], p.get("vio"))
            porque = None if ok else "freno" if valor <= p["freno"] else "chica"
        elif valor:
            otra = sombra(ia, p["moneda"], valor, p, e["ultimo"], cfg, e["reglas"])
        e["opiniones"].append({"t": ahora, "moneda": p["moneda"], "voto": v["voto"], "compro": ok, "razon": v["razon"][:1500],
                               "modelo": cfg["agentes"]["modelo"], "porque_no": porque,      # voto, freno o chica
                               "t_senal": p["t"], "sombra": otra})
        e["pendientes"].remove(p)
    if r["clave"]:               # para avisar en el panel si hizo falta el repuesto
        e["clave_usada"] = dict(r["clave"], t=ahora)
    if falla:
        e["fallas_ia"], e["falla_ia_t"] = e.get("fallas_ia", 0) + 1, ahora
    A.guardar("estado.json", e)


def correr(preguntar=preguntar, precio=datos.precio, ahora=None):
    aplicar(opinar(preguntar, ahora), precio, ahora)


def recibir(carpeta):
    """Lee la entrega del trabajo de los agentes. Si falta o viene rota, cuenta como falla: no se compra."""
    f, m = carpeta / "opiniones.json", carpeta / "memoria_agentes.md"
    normal = lambda x: x.is_file() and not x.is_symlink() and x.stat().st_size < 2_000_000
    try:
        r = json.loads(f.read_text("utf-8")) if normal(f) else None
    except ValueError:
        r = None
    if normal(m):                # la memoria de los agentes es solo texto que ellos mismos releen
        (A.RAIZ / "estado" / "memoria_agentes.md").write_text(m.read_text("utf-8", "replace"), "utf-8")
    return r


if __name__ == "__main__":
    clave.tapar_salidas()
    if sys.argv[1] == "opinar":
        ENTREGA.mkdir(exist_ok=True)
        antes = A.RAIZ / "estado" / "memoria_agentes.md"
        if antes.exists():
            shutil.copy(antes, ENTREGA)
        (ENTREGA / "opiniones.json").write_text(json.dumps(opinar(), ensure_ascii=False), "utf-8")
        if (ENTREGA / "memoria_agentes.md").exists():      # la entrega se puede descargar: nunca con una clave adentro
            m = ENTREGA / "memoria_agentes.md"
            m.write_text(clave.tapar(m.read_text("utf-8", "replace")), "utf-8")
    elif sys.argv[1] == "probar":
        from . import medida
        m = medida.conectar()
        try:
            print(json.dumps(probar(sys.argv[2]), ensure_ascii=False, indent=1))
        finally:                 # si falla, tambien interesa cuanto gasto
            print("MEDIDA", json.dumps(m.resumen(), ensure_ascii=False))
    else:
        from . import panel
        aplicar(recibir(ENTREGA))
        panel.escribir()
