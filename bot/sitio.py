"""Arma la carpeta _sitio que se publica en GitHub Pages: la pagina de web/ mas los datos de estado/."""
import shutil, sys
from . import archivos as A

DATOS = ("estado.json", "mercado.json", "salud.json")


def armar(web=None, destino=None):
    destino = destino or A.RAIZ / "_sitio"
    shutil.rmtree(destino, ignore_errors=True)
    shutil.copytree(web or A.RAIZ / "web", destino)
    shutil.copy(A.RAIZ / "config.json", destino)
    (destino / "estado").mkdir()
    for n in DATOS:                     # si falta alguno, la pagina lo dice
        if (A.RAIZ / "estado" / n).exists():
            shutil.copy(A.RAIZ / "estado" / n, destino / "estado")
    return destino


if __name__ == "__main__":
    print(armar(), file=sys.stderr)
