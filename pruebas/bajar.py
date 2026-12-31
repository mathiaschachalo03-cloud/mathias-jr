"""Baja los precios publicos de Coinbase y los fondos, y los imprime comprimidos para probar los calculos fuera de GitHub. No usa ninguna clave."""
import base64, gzip, json, time
from bot import fuentes as F
from pruebas import momentos as M


def imprimir(nombre, x):
    t = base64.b64encode(gzip.compress(json.dumps(x, separators=(",", ":")).encode(), 9)).decode()
    for i in range(0, len(t), 8000): print("@@", nombre, t[i:i + 8000])
    print("LISTO", nombre, len(t))


if __name__ == "__main__":
    ahora = int(time.time())
    for m, desde in (("BTC-USD", "2015-07-20 00"), ("ETH-USD", "2016-05-20 00"), ("PAXG-USD", "2020-01-01 00")):
        imprimir(m + "_dia", F.velas(m, 86400, M.t_de(desde), ahora))
        imprimir(m + "_6h", F.velas(m, 21600, M.t_de("2021-01-01 00"), ahora))
    imprimir("fondos", M.flujos())
    imprimir("miedo", [[int(x["timestamp"]), int(x["value"])] for x in json.loads(F.pedir("https://api.alternative.me/fng/?limit=0"))["data"]])
