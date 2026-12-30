"""Las dos claves de Gemini: cual sirve y cuando toca la de repuesto. Nunca se imprime ni se guarda ninguna.
El repuesto entra si la principal se cancela, falla o se queda sin cupo. Las dos son del mismo proyecto de Google y el
cupo es del proyecto: si se acabo el del dia, se acabo para las dos. Mismo modelo, mismas instrucciones y misma memoria."""
import http.client, json, os, re, sys, urllib.error, urllib.request

URL = "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1"      # preguntar por la lista no gasta cupo
VARIABLE = {"principal": "GOOGLE_API_KEY", "repuesto": "GEMINI_API_KEY_REPUESTO"}
ESTADOS = ("bien", "mala", "duda", "falta")
CUPO, OCUPADO = 429, 503      # con el servicio ocupado no se cambia de clave; con el cupo agotado si
DICE = {CUPO: "cupo agotado", OCUPADO: "servicio ocupado"}
NOMBRE = {"RESOURCE_EXHAUSTED": 429, "UNAVAILABLE": 503}


def tapar(texto):
    """Por si un error de fuera trae la clave escrita adentro."""
    for v in VARIABLE.values():
        c = os.environ.get(v, "")
        if len(c) > 5:
            texto = texto.replace(c, "[clave oculta]")
    return re.sub(r"AIza[\w-]{20,}|AQ\.[\w-]{20,}", "[clave oculta]", texto)


class Tapador:
    """Todo lo que se imprime pasa por tapar(), tambien lo que escriben las librerias de otros."""
    def __init__(self, salida): self.salida = salida
    def write(self, t): return self.salida.write(tapar(t))
    def __getattr__(self, n): return getattr(self.salida, n)


def tapar_salidas():
    sys.stdout, sys.stderr = Tapador(sys.stdout), Tapador(sys.stderr)


def disponibles():
    """En orden: primero siempre la principal."""
    hay = [(n, os.environ.get(v, "")) for n, v in VARIABLE.items()]
    return [x for x in hay if x[1]] or [("principal", "")]


def codigo(error):
    """El numero con que respondio Google, buscando desde el error de afuera hacia el que lo causo. None = no hubo."""
    visto = set()
    while error is not None and id(error) not in visto:
        visto.add(id(error))
        for a in ("code", "status_code"):
            n = getattr(error, a, None)
            if isinstance(n, int) and 400 <= n < 600:
                return n
        for t, n in NOMBRE.items():
            if t in str(error):
                return n
        error = error.__cause__ or error.__context__
    return None


def texto(error):
    """Lo que dicen el error de afuera y los que lo causaron."""
    partes = []
    while error is not None and len(partes) < 9:
        partes.append(str(error)); error = error.__cause__ or error.__context__
    return " ".join(partes)


def cancelada(n, cuerpo):
    return n in (401, 403) or n == 400 and ("API_KEY_INVALID" in cuerpo or "API key" in cuerpo)


def mirar(clave, abrir=urllib.request.urlopen):
    if not clave:
        return "falta"
    try:
        with abrir(urllib.request.Request(URL, headers={"x-goog-api-key": clave}), timeout=20):
            return "bien"
    except urllib.error.HTTPError as e:
        with e:
            return "mala" if cancelada(e.code, e.read().decode("utf-8", "replace")) else "duda"
    except (OSError, ValueError, http.client.HTTPException):
        return "duda"                     # sin internet no se sabe: no se acusa a la clave


if __name__ == "__main__":
    estado = {n: mirar(os.environ.get(v, "")) for n, v in VARIABLE.items()}
    print(json.dumps(estado))
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.writelines(f"{n}={v}\n" for n, v in estado.items())
