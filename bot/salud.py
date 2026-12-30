"""Como termino el ultimo turno. Sin esto, un turno fallido no dejaria rastro y el panel no podria avisar.
Desde el workflow: python3 -m bot.salud "que fallo" """
import sys, time
from . import archivos as A


def anotar(ok, detalle="", ahora=None):
    antes = A.leer("salud.json", {})
    t = int(ahora or time.time())
    A.guardar("salud.json", {"ok": ok, "t": t, "detalle": detalle[:300], "ultimo_bueno": t if ok else antes.get("ultimo_bueno")})


if __name__ == "__main__":
    if A.leer("salud.json", {}).get("ok", True) or time.time() - A.leer("salud.json")["t"] > 3600:
        anotar(False, " ".join(sys.argv[1:]) or "El turno no termino.")   # no tapa un detalle recien anotado
