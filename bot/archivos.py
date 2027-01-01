"""La memoria del bot vive en la carpeta estado/."""
import json, os, pathlib

RAIZ = pathlib.Path(os.environ.get("MJR_RAIZ") or pathlib.Path(__file__).resolve().parent.parent)


def config():
    return json.loads((RAIZ / "config.json").read_text("utf-8"))


def leer(nombre, defecto=None):
    f = RAIZ / "estado" / nombre
    return json.loads(f.read_text("utf-8")) if f.exists() else defecto


def guardar(nombre, x):
    f = RAIZ / "estado" / nombre
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(x, ensure_ascii=False, separators=(",", ":")), "utf-8")
    tmp.replace(f)   # o se guarda completo o no se guarda
