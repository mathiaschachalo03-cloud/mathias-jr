"""Ensayo: con datos de verdad, obliga a la Activa a proponer Bitcoin y mira que hace el Critico real. Despues repite sin Critico.
No guarda nada en estado/. Gasta 2 consultas: un analisis y una critica."""
import copy, json, time
from bot import archivos as A, cerebro as C, clave, nuevas as N

clave.tapar_salidas()
cfg, vio, guardada = A.config()["nuevas"], [], {}


def enviar(modelo, llave, cuerpo, limite=180, sin_critico=False):
    d = json.loads(cuerpo["contents"][0]["parts"][0]["text"])
    if "propuesta_de_compra" in d:
        vio.append("critico")
        if sin_critico: raise C.SinIA("ensayo sin critico")
        return C.enviar(modelo, llave, cuerpo, limite)
    vio.append("analisis")
    r = guardada.setdefault("r", None) or C.enviar(modelo, llave, cuerpo, limite)
    guardada["r"] = copy.deepcopy(r)
    p = [x for x in r["candidates"][0]["content"]["parts"] if x.get("text") and not x.get("thought")][-1]
    o = json.loads(p["text"]); sirven = d["monedas"]["BTC"].get("salidas_que_sirven"); sirven = list(sirven) if isinstance(sirven, dict) else []
    o["BTC"].update(calidad="completa", prob_sube=66, espera_pct=4, freno_pct=7, salidas_elegidas=sirven[:1] or ["ninguna"], activa={"accion": "comprar", "porque": "ensayo: compra forzada"})
    p["text"] = json.dumps(o)
    return r


for sin in (False, True):
    vio.clear(); s = N.turno(cfg, None, int(time.time()), grandes=A.leer("grandes.json"), enviar=lambda *a, **k: enviar(*a, **k, sin_critico=sin))
    u = s["ultima"]["activa"]; print("SIN CRITICO:" if sin else "CON CRITICO:", vio, "|", u["que"], "|", u["falto"], "| nota:", s["critica"], "| puso:", {m: p["c"]["0.0025"]["gasto"] for m, p in s["versiones"]["activa"]["posiciones"].items()})
    if sin: assert not s["versiones"]["activa"]["posiciones"], "compro sin critico"
assert "critico" in vio, "la compra forzada no llego al critico"
