"""Examen con el pasado: las 10 monedas, varios anos, comisiones incluidas. Escribe PASADO.md"""
import time
from . import archivos as A, cartera as K, datos, motor

if __name__ == "__main__":
    cfg, D = A.config(), datos.POR_DIA
    fin, L = int(time.time()), ["# Examen con el pasado", "", "Esto no promete nada del futuro.", "",
                              "| Desde | Bot | Peor caida | Operaciones | Bitcoin sin tocar |", "|---|---|---|---|---|"]
    v = datos.traer(cfg["monedas"], 6 * 365 * D)
    for anios in (5, 4, 3, 2, 1):
        d = fin - anios * 365 * 86400
        r = K.resumen(motor.probar_pasado(v, cfg["reglas"], cfg, D, d))
        b = [x for x in v["BTC-USD"] if x[0] >= d]
        btc = b[-1][1] / b[0][1] * (1 - cfg["costo_por_lado"]) - 1      # mismas reglas que para el bot: comision y ultima apertura
        L.append(f"| hace {anios} anos | {r['retorno']:+.1%} | {r['caida']:.1%} | {r['operaciones']} | {btc:+.1%} |")
    (A.RAIZ / "PASADO.md").write_text("\n".join(L) + "\n", "utf-8")
    print("\n".join(L))
