"""El examen con el pasado. Usa bot/cuenta.py, el mismo archivo que opera cada hora.
Supuestos: comision 0,045% y 0,045% mas por ejecutar peor; apostar a que sube cuesta 11% al anio y apostar a que baja no cobra nada.
Uso: python3 -m laboratorio.examen   (necesita numpy y pandas). Escribe estado/examen.json."""
import numpy as np, pandas as pd
from bot import archivos as A, cuenta as Q, regla as G
from laboratorio import referencia as R

DESDE, PEOR, SUBE = "2021-04-01", .00045, .11


def correr(W, C, cfg, dinero):
    c, w, C, hist = Q.nueva(0, dinero), W.loc[DESDE:], C.loc[DESDE:].ffill(), []
    for i, (k, fila) in enumerate(C.iterrows()):
        px = {m: x for m, x in fila.items() if x == x}
        for m, p in c["posiciones"].items():
            Q.cobrar(c, m, max(0, p["cantidad"] * px[m]) * SUBE / 1460)
        v = Q.anotar(c, px, i, str((k - pd.Timedelta("5h")).date()))
        Q.ajustar(c, {m: float(w[m].iloc[i]) for m in px}, px, cfg, i, {m: x * (1 + PEOR) for m, x in px.items()}, {m: x * (1 - PEOR) for m, x in px.items()}, solo_reducir=v <= c["valor_dia"] * (1 - cfg["freno_dia"]))
        hist.append(Q.valor(c, px))
    return pd.Series(hist, C.index), c


def principal():
    cfg, C = A.config(), R.cargar(); W = R.pesos(R.senal(C), C, cfg["riesgo"], cfg["tope_total"], cfg["tope_moneda"])
    i = len(C) - 1; n = G.DIAS * 4; v = C.iloc[i - n + 1:i + 1]
    w, _, _ = G.pesos({m: v[m].tolist() for m in v}, int(v.index[0].timestamp()), cfg)
    assert max(abs(w[m] - W[m].iloc[i]) for m in v) < .002, "la regla del bot y la del examen no coinciden"
    e, c = correr(W, C, cfg, cfg["dinero"]); z = c["cerradas"]; g, p = [x["neto"] for x in z if x["neto"] > 0], [x["neto"] for x in z if x["neto"] <= 0]
    anios = lambda s, ini: {str(y): round(100 * (x.iloc[-1] / (s[s.index.year < y].iloc[-1] if (s.index.year < y).any() else ini) - 1), 1) for y, x in s.groupby(s.index.year)}
    d = e.resample("D").last(); btc = C["BTC"].loc[DESDE:]; mes = pd.concat([pd.Series([float(cfg["dinero"])], [e.index[0]]), e]).resample("ME").last()
    sal = {"desde": DESDE, "hasta": str(C.index[-1].date()), "dinero": cfg["dinero"], "final": round(e.iloc[-1], 2), "anual": round(100 * ((e.iloc[-1] / cfg["dinero"]) ** (365 / len(d)) - 1), 1), "caida": round(100 * c["caida"], 1),
           "por_anio": anios(e, cfg["dinero"]), "btc_por_anio": anios(btc, btc.iloc[0]), "btc_final": round(cfg["dinero"] * btc.iloc[-1] / btc.iloc[0], 2), "ordenes_al_anio": round(len(c["ordenes"]) / len(d) * 365), "cerradas": len(z),
           "aciertos": round(100 * len(g) / len(z)), "gana": round(float(np.mean(g)), 2), "pierde": round(float(np.mean(p)), 2), "meses_buenos": round(100 * (mes.pct_change().dropna() > 0).mean()),
           "anios_12m_buenos": round(100 * (d.pct_change(365).dropna() > 0).mean()), "comisiones": round(c["comisiones"], 2), "sin_maximo": int((d < d.cummax()).astype(int).groupby((d >= d.cummax()).cumsum()).sum().max()), "curva": [[int(k.timestamp()), round(x, 1)] for k, x in e.resample("W").last().items()],
           "curva_btc": [[int(k.timestamp()), round(cfg["dinero"] * x / btc.iloc[0], 1)] for k, x in btc.resample("W").last().items()]}
    A.guardar("examen.json", sal); print({k: v for k, v in sal.items() if not k.startswith("curva")})


if __name__ == "__main__":
    principal()
