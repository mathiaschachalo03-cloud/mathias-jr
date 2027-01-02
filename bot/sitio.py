"""Arma la carpeta _sitio que se publica: la pagina de web/ mas los datos de estado/."""
import shutil
from . import archivos as A


def armar():
    destino = A.RAIZ / "_sitio"
    shutil.rmtree(destino, ignore_errors=True)
    shutil.copytree(A.RAIZ / "web", destino)
    shutil.copy(A.RAIZ / "config.json", destino)
    (destino / "estado").mkdir()
    for n in ("cuenta.json", "salud.json", "examen.json", "contexto.json", "aprende_resumen.json"):
        if (A.RAIZ / "estado" / n).exists():
            shutil.copy(A.RAIZ / "estado" / n, destino / "estado")
    return destino


if __name__ == "__main__":
    print(armar())
