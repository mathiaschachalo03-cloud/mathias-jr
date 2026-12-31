"""Un turno: trae precios, procesa lo pendiente, aprende una vez por semana, guarda."""
import os, sys, time
from . import aprendizaje, archivar, archivos as A, cartera as K, datos, grandes, motor, panel, salud, vueltas
from .estrategia import velas_necesarias

D = datos.POR_DIA


def empezar(cfg, v, t):
    btc = next(x[1] for x in v["BTC-USD"] if x[0] > t)      # misma vela que las alcancias
    return {"version": 1, "inicio": t, "ultimo": t, "revisado": t, "reglas": cfg["reglas"], "reglas_config": cfg["reglas"],
            "carteras": {"reglas": K.nueva(t), "ia": K.nueva(t)}, "hold_inicio": btc, "hold": 0.0,
            "hold_pico": 1.0, "hold_caida": 0.0, "copia": None, "pendientes": [], "opiniones": [], "aprendizaje": [],
            "probadas": [], "historia": [], "semana": 0}


def config_cambio(e, cfg, ahora):
    """Si el dueno edita las reglas en config.json, se aplica solo lo que toco: lo aprendido se queda."""
    antes = e.get("reglas_config", cfg["reglas"])
    toco = {k: x for k, x in cfg["reglas"].items() if x != antes.get(k)}
    if toco:
        e["reglas"], e["copia"] = dict(e["reglas"], **toco), None    # el duelo ya no seria parejo
        e["aprendizaje"].append({"t": ahora, "texto": "Cambiaste las reglas en config.json: " + ", ".join(f"{aprendizaje.EN_SIMPLE.get(k, k)} = {x}" for k, x in toco.items()) + "."})
    e["reglas_config"] = cfg["reglas"]


def sombras(e):
    """Las compras frenadas que se siguen de mentira para saber en que habrian terminado."""
    return [o["sombra"] for o in e["opiniones"] if o.get("sombra") and o["sombra"]["posiciones"]]


def monedas(e, cfg):
    """Las de config.json, mas las que se quitaron con una compra abierta: esas se vigilan hasta vender."""
    cs = list(e["carteras"].values()) + ([e["copia"]["cartera"]] if e["copia"] else []) + sombras(e) if e else []
    return list(dict.fromkeys(cfg["monedas"] + ["BTC-USD"] + [m for c in cs for m in c["posiciones"]]))


def nuevas(e, cfg, v, t):
    """Las alcancias que se suman despues empiezan en 0% desde este momento; las que ya estaban no se tocan."""
    for k in ("rapida", "grandes"):
        if k in cfg and k not in e["carteras"]:
            e["carteras"][k] = K.nueva(t)
            e.setdefault("inicios", {})[k] = {"t": t, "btc": next(x[1] for x in v["BTC-USD"] if x[0] > t)}


def claves(e, amb, ahora):
    """Anota como esta cada clave de Gemini: bien, mala o falta. Si no se pudo saber, queda lo ultimo que se supo."""
    antes = e.get("claves", {})
    e["claves"] = {n: s if (s := amb.get("CLAVE_" + n.upper())) in ("bien", "mala", "falta") else antes.get(n, "duda") for n in ("principal", "repuesto")}
    e["claves"]["t"] = ahora


def turno(traer=datos.traer, ahora=None, copiar=None):
    cfg, e = A.config(), A.leer("estado.json")
    ahora = int(ahora or time.time())
    if e:
        config_cambio(e, cfg, ahora)
    reglas = [e["reglas"] if e else cfg["reglas"]] + ([e["copia"]["reglas"]] if e and e["copia"] else []) + [cfg["rapida"], cfg["grandes"]["reglas"]]
    falta = (ahora - e["ultimo"]) // datos.SEG if e else 0
    # 60 velas de sobra: si a la fuente le faltan algunas, los frenos siguen funcionando
    v = traer(monedas(e, cfg), max(velas_necesarias(r, D) for r in reglas) + falta + 60, ahora=ahora)
    tope = min(x[-2][0] for x in v.values())      # todas las monedas avanzan juntas
    if e is None:
        e = empezar(cfg, v, tope)
    archivar.agentes(e, cfg, ahora)
    agentes = "ia" in e["carteras"]
    nuevas(e, cfg, v, tope)
    desde, cop = e["ultimo"], e["copia"]
    if tope > desde:
        tr, ti, op = {}, {}, cfg["monedas"]
        motor.avanzar(e["carteras"]["reglas"], v, e["reglas"], cfg, D, desde, tope=tope, traza=tr, comprables=op)
        _, senaladas = motor.avanzar(e["carteras"]["ia"], v, e["reglas"], cfg, D, desde, solo_proponer=True, tope=tope, traza=ti, comprables=op) if agentes else (None, [])
        otras = {"rapida": {}, "grandes": {}}
        for k, tz in otras.items():      # las recien creadas empiezan despues de tope: aqui no hacen nada
            q = e["carteras"][k]
            motor.avanzar(q, v, cfg["rapida"] if k == "rapida" else cfg["grandes"]["reglas"], cfg, D, max(desde, q["desde"]), tope=tope, traza=tz,
                          comprables=op if k == "rapida" else (), solo_freno=k == "grandes")
        for s in sombras(e):
            motor.seguir(s, v, e["reglas"], cfg, D, desde, tope)
        if cop:
            motor.avanzar(cop["cartera"], v, cop["reglas"], cfg, D, desde, tope=tope, comprables=op)
            for p in (x for t in sorted(tr) for x in tr[t]):
                cop["pico_principal"] = max(cop["pico_principal"], p)
                cop["caida_principal"] = max(cop["caida_principal"], 1 - p / cop["pico_principal"])
        # una oportunidad por moneda; no se vuelve a preguntar lo que ya se opino en 3 dias
        recientes = {o["moneda"] for o in e["opiniones"] if ahora - o["t"] < 3 * 86400}
        por = {p["moneda"]: p for p in e["pendientes"]}
        for n in senaladas:
            if n["moneda"] not in recientes:
                por[n["moneda"]] = n
        e["pendientes"] = list(por.values())
        for t in sorted(tr):      # vela por vela: un turno atrasado no deja huecos ni esconde caidas
            cierre = [x[4] for x in v["BTC-USD"] if x[0] <= t][-1]
            for x in (cierre, next(x[1] for x in v["BTC-USD"] if x[0] > t)):
                btc = x / e["hold_inicio"] * (1 - cfg["costo_por_lado"])
                e["hold_pico"] = max(e["hold_pico"], btc); e["hold_caida"] = max(e["hold_caida"], 1 - btc / e["hold_pico"])
            e["hold"] = btc - 1
            e["historia"].append({"t": t, "reglas": tr[t][1] - 1, **({"ia": ti[t][1] - 1} if agentes else {}), "hold": e["hold"], **{k: z[t][1] - 1 for k, z in otras.items() if t in z}})
        e["ultimo"] = tope
        vueltas.revisar(e, cfg, tope, next(x[1] for x in v["BTC-USD"] if x[0] > tope))
    limite = cfg["agentes"]["horas_para_opinar"] * 3600
    abiertas = e["carteras"]["ia"]["posiciones"] if agentes else ()
    e["pendientes"] = [p for p in e["pendientes"] if ahora - p["t"] - datos.SEG < limite and p["moneda"] not in abiertas]
    e["revisado"] = ahora
    if copiar:                # al final y aparte: si falla, lo anterior ya esta hecho
        copiar(e, cfg, v, ahora)
    aprender(e, cfg, traer, ahora)
    A.guardar("estado.json", e)
    return e


def aprender(e, cfg, traer, ahora):
    anotar = lambda x: e["aprendizaje"].append({"t": ahora, "texto": x})
    cop, semana = e["copia"], ahora // 604800
    if cop:
        fallo = aprendizaje.juzgar(cop, e["carteras"]["reglas"], e["ultimo"], cfg)
        if fallo is not None:
            nombre = aprendizaje.EN_SIMPLE.get(cop["cambio"], cop["cambio"])
            if fallo:
                e["reglas"] = cop["reglas"]
                anotar(f"La copia ganó: {nombre} pasa de {cop['antes']} a {cop['despues']}.")
            else:
                anotar(f"La copia perdió: se descarta cambiar {nombre} de {cop['antes']} a {cop['despues']}.")
            e["copia"] = None
        return
    if e["semana"] == semana:
        return
    try:
        v = traer(cfg["monedas"], 3 * 365 * D, ahora=ahora)
    except datos.FALLAS as x:      # el turno ya hecho no se pierde; se reintenta en el siguiente
        return print("No pude estudiar el pasado, reintento luego:", type(x).__name__, x, file=sys.stderr)
    e["semana"] = semana
    x = aprendizaje.proponer(v, e["reglas"], cfg, D, e["probadas"])
    if x is None:
        return anotar("Revisó las reglas y ningún cambio fue mejor. Todo sigue igual.")
    p = e["carteras"]["reglas"]["valor"]
    e["probadas"].append([x["cambio"], x["despues"]])
    e["copia"] = dict(x, cartera=K.nueva(e["ultimo"]), base=p, pico_principal=p, caida_principal=0.0)
    anotar(f"Empieza a probar en una copia: {aprendizaje.EN_SIMPLE.get(x['cambio'], x['cambio'])}, de {x['antes']} a {x['despues']}.")


if __name__ == "__main__":
    try:
        e = turno(copiar=grandes.si_toca)
        e["hay_clave"] = os.environ.get("HAY_CLAVE") == "true"     # solo si existe; la clave nunca pasa por aqui
        claves(e, os.environ, int(time.time()))
        A.guardar("estado.json", e)
        panel.escribir()
    except Exception as x:
        salud.anotar(False, str(x) if isinstance(x, RuntimeError) else "No pude terminar el turno: " + type(x).__name__)
        raise
    salud.anotar(True)
    if os.environ.get("GITHUB_OUTPUT"):
        hoy = sum(time.time() - o["t"] < 86400 for o in e["opiniones"])
        hay = "ia" in e["carteras"] and e["hay_clave"] and bool(e["pendientes"]) and hoy < A.config()["agentes"]["max_analisis_por_dia"]
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"hay_oportunidad={'si' if hay else 'no'}\n")
