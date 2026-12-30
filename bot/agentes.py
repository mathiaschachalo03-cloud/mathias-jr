"""El comite: TradingAgents v0.7.1. Analistas -> debate -> riesgo -> jefe.
Solo puede aprobar o frenar una compra que las reglas ya encontraron.
Si la IA no responde o se acaba el cupo gratis, NO se compra: nunca improvisa."""
import datetime, sys, time
from . import archivos as A, cartera as K, datos

COMPRA = ("Buy", "Overweight")


def preguntar(moneda, cfg):
    from tradingagents.default_config import DEFAULT_CONFIG
    from tradingagents.graph.trading_graph import TradingAgentsGraph
    c = dict(DEFAULT_CONFIG)
    carpeta = A.RAIZ / "estado"
    c.update(llm_provider="google", deep_think_llm=cfg["agentes"]["modelo"], quick_think_llm=cfg["agentes"]["modelo"],
             temperature=0, output_language="Spanish", llm_max_retries=6, max_tool_rounds=4, benchmark_ticker="BTC-USD",
             memory_log_path=str(carpeta / "memoria_agentes.md"), results_dir="/tmp/mjr/informes", data_cache_dir="/tmp/mjr/cache")
    g = TradingAgentsGraph(selected_analysts=("market", "social", "news"), config=c)
    final, voto = g.propagate(moneda, datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"), asset_type="crypto")
    return voto, str(final.get("final_trade_decision", ""))[:1500]


def correr(preguntar=preguntar, precio=datos.precio, ahora=None):
    cfg, e = A.config(), A.leer("estado.json")
    ahora = int(ahora or time.time())
    hoy = [o for o in e["opiniones"] if ahora - o["t"] < 86400]
    cupo = cfg["agentes"]["max_analisis_por_dia"] - len(hoy)
    for p in list(e["pendientes"])[:max(cupo, 0)]:
        try:
            voto, razon = preguntar(p["moneda"], cfg)
            valor = precio(p["moneda"]) if voto in COMPRA else None
        except Exception as x:   # cupo, red, servicio o precio caido: queda pendiente hasta que caduque
            print("Sin respuesta de la IA o sin precio para", p["moneda"], type(x).__name__, file=sys.stderr)
            e["fallas_ia"] = e.get("fallas_ia", 0) + 1
            e["falla_ia_t"] = ahora
            break
        ok = voto in COMPRA
        if ok:
            ok = K.comprar(e["carteras"]["ia"], p["moneda"], valor, p["freno"], e["ultimo"], cfg, e["reglas"],
                           "reglas + agentes: " + voto)
        e["opiniones"].append({"t": ahora, "moneda": p["moneda"], "voto": voto, "compro": ok, "razon": razon,
                               "modelo": cfg["agentes"]["modelo"]})
        e["pendientes"].remove(p)
        A.guardar("estado.json", e)
    A.guardar("estado.json", e)


if __name__ == "__main__":
    correr()
    from . import panel
    panel.escribir()
