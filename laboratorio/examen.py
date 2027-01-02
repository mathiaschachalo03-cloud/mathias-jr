"""El examen con el pasado, hora por hora. Usa bot/cuenta.py, el mismo archivo que opera: reparto, frenos, comisiones y todo.
Supuestos: comision 0,045% y 0,045% mas por ejecutar peor (0,1% mas si sale por el freno); mantener cuesta 11% al anio a que sube y 3% a que baja.
Opera al abrir la hora siguiente a cada vela. No incluye noticias ni cuentas grandes: no hay forma honesta de saber que decian entonces.
Uso: python3 -m laboratorio.examen   (necesita numpy y pandas). Escribe estado/examen.json."""
import numpy as np, pandas as pd
from bot import archivos as A, cuenta as Q, regla as G
from laboratorio import referencia as R

DESDE, PEOR, SUBE, BAJA = "2021-04-01", .00045, .11, .03
HASTA = pd.Timestamp("2027-01-01", tz="UTC")


def correr(W, V, datos, cfg, dinero, frenos=True):
    """W y V: pesos y lo que se mueve al anio cada moneda, por inicio de vela de 6 horas."""
    t, M, (O, H, L, C) = datos; seis = pd.Timedelta("6h"); W, V = W.set_axis(W.index + seis), V.set_axis(V.index + seis)
    c, hist, fila = Q.nueva(0, dinero), [], {k: i for i, k in enumerate(W.index)}; w, mv = W[M].values, V[M].values
    ini = int(np.searchsorted(t, pd.Timestamp(DESDE, tz="UTC")))
    for i in range(ini, int(np.searchsorted(t, HASTA))):
        px = {m: O[i, j] for j, m in enumerate(M) if O[i, j] == O[i, j]}; v = Q.anotar(c, px, i, str((t[i] - pd.Timedelta("5h")).date())); k = fila.get(t[i])
        if k is not None:
            p = Q.sin_vetadas(c, {m: float(w[k, j]) for j, m in enumerate(M) if m in px})
            Q.ajustar(c, p, px, cfg, i, {m: x * (1 + PEOR) for m, x in px.items()}, {m: x * (1 - PEOR) for m, x in px.items()}, solo_reducir=v <= c["valor_dia"] * (1 - cfg["freno_dia"]))
            if frenos:
                Q.poner_frenos(c, {m: float(mv[k, j]) for j, m in enumerate(M) if mv[k, j] == mv[k, j]}, cfg)
        for j, m in enumerate(M):
            if m in c["posiciones"] and not Q.vigilar(c, m, [(O[i, j], H[i, j], L[i, j])], cfg, i):
                x = c["posiciones"][m]["cantidad"] * C[i, j]; Q.cobrar(c, m, (max(0, x) * SUBE + max(0, -x) * BAJA) / 8760)
        hist.append(Q.valor(c, {m: C[i, j] for j, m in enumerate(M) if C[i, j] == C[i, j]}))
    return pd.Series(hist, t[ini:ini + len(hist)]), c


def principal():
    cfg, C, datos = A.config(), R.cargar(), R.horas(); W = R.pesos(R.senal(C), C, cfg["riesgo"], cfg["tope_total"], cfg["tope_moneda"])
    i = len(C) - 1; n = G.DIAS * 4; v = C.iloc[i - n + 1:i + 1]
    w, _, mov = G.pesos({m: v[m].tolist() for m in v}, int(v.index[0].timestamp()), cfg); V = C.pct_change(); V = np.sqrt(R.ema(V * V, 120) * 1460)
    assert max(abs(w[m] - W[m].iloc[i]) for m in v) < .002 and max(abs(mov[m] / V[m].iloc[i] - 1) for m in v) < .01, "la regla del bot y la del examen no coinciden"
    sf, c0 = correr(W, V, datos, cfg, cfg["dinero"], False); e, c = correr(W, V, datos, cfg, cfg["dinero"]); z = c["cerradas"]; g, p = [x["neto"] for x in z if x["neto"] > 0], [x["neto"] for x in z if x["neto"] <= 0]
    anios = lambda s, ini: {str(y): round(100 * (x.iloc[-1] / (s[s.index.year < y].iloc[-1] if (s.index.year < y).any() else ini) - 1), 1) for y, x in s.groupby(s.index.year)}
    d = e.resample("D").last(); btc = C["BTC"].loc[DESDE:]; mes = pd.concat([pd.Series([float(cfg["dinero"])], [e.index[0]]), e]).resample("ME").last(); frenos = sum(o.get("porque") == "freno" for o in c["ordenes"])
    sal = {"desde": DESDE, "hasta": str(e.index[-1].date()), "dinero": cfg["dinero"], "final": round(e.iloc[-1], 2), "anual": round(100 * ((e.iloc[-1] / cfg["dinero"]) ** (365 / len(d)) - 1), 1), "caida": round(100 * (1 - e / e.cummax()).max(), 1),
           "sin_freno": {"final": round(sf.iloc[-1], 2), "caida": round(100 * (1 - sf / sf.cummax()).max(), 1)}, "frenos_al_anio": round(frenos / len(d) * 365), "azar_anual": 4,      # 80 grupos de 10 monedas al azar, 1-ene-2027: el del medio gano 4% al anio
           "por_anio": anios(e, cfg["dinero"]), "btc_por_anio": anios(btc, btc.iloc[0]), "btc_final": round(cfg["dinero"] * btc.iloc[-1] / btc.iloc[0], 2), "ordenes_al_anio": round(len(c["ordenes"]) / len(d) * 365), "cerradas": len(z),
           "aciertos": round(100 * len(g) / len(z)), "gana": round(float(np.mean(g)), 2), "pierde": round(float(np.mean(p)), 2), "meses_buenos": round(100 * (mes.pct_change().dropna() > 0).mean()),
           "anios_12m_buenos": round(100 * (d.pct_change(365).dropna() > 0).mean()), "comisiones": round(c["comisiones"], 2), "sin_maximo": int((d < d.cummax()).astype(int).groupby((d >= d.cummax()).cumsum()).sum().max()), "curva": [[int(k.timestamp()), round(x, 1)] for k, x in e.resample("W").last().items()],
           "curva_btc": [[int(k.timestamp()), round(cfg["dinero"] * x / btc.iloc[0], 1)] for k, x in btc.resample("W").last().items()]}
    A.guardar("examen.json", sal); print({k: v for k, v in sal.items() if not k.startswith("curva")})


if __name__ == "__main__":
    principal()
