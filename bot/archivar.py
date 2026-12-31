"""Guarda aparte, sin borrar nada, las versiones que dejan de operar. Si vuelven a config.json, regresan con lo que tenian.
Nunca mira ni toca a las que se quedan."""
import copy
from . import archivos as A


def principal(s, cfg, t):
    """Las versiones de la IA principal que ya no estan en config.json pasan a estado/archivo/principal.json."""
    fuera = [k for k in s["versiones"] if k not in cfg["versiones"]]
    arch = A.leer("archivo/principal.json") or {"versiones": {}, "historia": {}}
    vuelven = [k for k in cfg["versiones"] if k not in s["versiones"] and k in arch["versiones"]]
    if not fuera and not vuelven: return
    for k in fuera:
        arch["versiones"][k] = dict(s["versiones"].pop(k), archivada=t)
        arch["historia"][k] = [[x["t"], *x[k]] for x in s["historia"] if k in x]
    for x in s["historia"]:
        for k in fuera: x.pop(k, None)
    for k in vuelven:
        v = copy.deepcopy(arch["versiones"][k]); v.pop("archivada"); s["versiones"][k] = v      # el archivo se queda como estaba
    A.guardar("archivo/principal.json", arch)


CAMPOS = ("pendientes", "opiniones", "fallas_ia", "falla_ia_t", "clave_usada")


def agentes(e, cfg, t):
    """La alcancia Reglas + agentes, sus opiniones y las compras frenadas que seguia, a estado/archivo/reglas_y_agentes.json."""
    activos, arch = cfg["agentes"].get("activos", True), A.leer("archivo/reglas_y_agentes.json")
    if not activos and "ia" in e["carteras"]:
        g = {"archivada": t, "cartera": e["carteras"].pop("ia"), "historia": [[x["t"], x.pop("ia")] for x in e["historia"] if "ia" in x], **{k: e.pop(k) for k in CAMPOS if k in e}}
        m = A.RAIZ / "estado" / "memoria_agentes.md"
        if m.exists(): g["memoria"] = m.read_text("utf-8")
        if v := e.get("vueltas", {}).pop("ia", None): g["vueltas"] = v
        e["pendientes"], e["opiniones"] = [], []
        A.guardar("archivo/reglas_y_agentes.json", g)
    elif activos and "ia" not in e["carteras"] and arch:
        e["carteras"]["ia"] = arch["cartera"]
        e["opiniones"] = arch["opiniones"] + e["opiniones"]
        if v := arch.get("vueltas"): e.setdefault("vueltas", {})["ia"] = v
