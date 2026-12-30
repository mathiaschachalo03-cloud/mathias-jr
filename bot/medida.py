"""Cuanto gasta un analisis: cuenta cada peticion que llega a Gemini, reintentos incluidos, y lo que Google
responde sobre el cupo. Solo mira la respuesta y la hora; la clave viaja en la peticion y aqui no se lee."""
import importlib, json, time

HOST = "generativelanguage.googleapis.com"


class Medida:
    def __init__(self):
        self.t0, self.veces, self.limites = time.time(), [], set()

    def anotar(self, estado, cuerpo, t=None):
        cuerpo = cuerpo if isinstance(cuerpo, dict) else {}
        u = cuerpo.get("usageMetadata") or {}
        self.veces.append({"t": time.time() if t is None else t, "estado": estado, "entra": u.get("promptTokenCount") or 0,
                           "sale": (u.get("candidatesTokenCount") or 0) + (u.get("thoughtsTokenCount") or 0), "modelo": cuerpo.get("modelVersion")})
        for d in (cuerpo.get("error") or {}).get("details") or []:      # el 429 dice que limite se acabo y de cuanto es
            for q in d.get("violations") or []:
                self.limites.add(f"{q.get('quotaId')} = {q.get('quotaValue')}")

    def resumen(self):
        bien, ts = [x for x in self.veces if x["estado"] == 200], sorted(x["t"] for x in self.veces)
        ventana = lambda t: [x for x in self.veces if t <= x["t"] < t + 60]
        return {"peticiones": len(ts), "respondidas": len(bien), "rechazadas": {str(s): sum(x["estado"] == s for x in self.veces) for s in sorted({x["estado"] for x in self.veces} - {200})},
                "modelo_que_respondio": sorted({x["modelo"] for x in bien if x["modelo"]}), "palabras_entran": sum(x["entra"] for x in bien), "palabras_salen": sum(x["sale"] for x in bien),
                "maximo_por_minuto": max((len(ventana(t)) for t in ts), default=0), "maximo_entrada_por_minuto": max((sum(x["entra"] for x in ventana(t)) for t in ts), default=0),
                "limites_que_dijo_google": sorted(self.limites), "segundos": round(time.time() - self.t0)}


def conectar():
    """Se engancha a httpx y httpx2: la libreria de Google envia cada peticion por uno de los dos."""
    m = Medida()
    for nombre in ("httpx", "httpx2"):
        try:
            cliente = importlib.import_module(nombre).Client
        except ImportError:
            continue
        cliente.send = envolver(cliente.send, m)
    return m


def envolver(enviar, m):
    def send(self, pedido, *a, **k):
        r = enviar(self, pedido, *a, **k)
        if pedido.url.host == HOST:
            try:
                cuerpo = json.loads(r.content)
            except Exception:
                cuerpo = {}
            m.anotar(r.status_code, cuerpo)
        return r
    return send
