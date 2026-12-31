"""Que tipo de mercado hay y que situaciones se cumplen en un momento. Lo calcula el codigo; la IA solo lo nombra.
Regla que no se rompe: todo limite ("estrecho", "extremo") sale solo de datos ANTERIORES al momento que se mira."""
import datetime

DIA = 86400
utc = lambda t: datetime.datetime.fromtimestamp(t, datetime.timezone.utc)


def cerradas(velas, t, seg):
    """Solo velas que ya habian terminado en ese momento."""
    return [x for x in velas if x[0] + seg <= t]


def parte(lista, q):
    s = sorted(lista)
    return s[min(len(s) - 1, int(q * len(s)))]


def ancho(d, i, n=20):
    """Ancho del rango de los n dias ANTERIORES al dia i, en % del ultimo cierre de ese rango."""
    v = d[i - n:i]
    return (max(x[2] for x in v) - min(x[3] for x in v)) / v[-1][4] * 100


def calma(d, i, q=0.30, minimo=100):
    """Si el rango previo al dia i esta entre los mas estrechos de su propia historia anterior. None = no hay historia suficiente."""
    if i < 20 + minimo:
        return None
    return ancho(d, i) <= parte([ancho(d, j) for j in range(20, i)], q)


def promedio(d, n, hasta=None):
    v = d[:hasta][-n:]
    return sum(x[4] for x in v) / n if len(v) == n else None


def fondos(flujos, t):
    """Promedio de los ultimos 5 dias de dinero de los fondos, en millones. Cada dato vale desde el dia siguiente a las 5:00 UTC, cuando ya esta cerrado."""
    v = [x for x in flujos or [] if x[0] + DIA + 5 * 3600 <= t][-5:]
    return {"promedio_5_dias_millones": round(sum(x[1] for x in v) / 5 / 1e6, 1), "ultimo_dia": utc(v[-1][0]).strftime("%Y-%m-%d")} if len(v) == 5 and t - v[-1][0] < 7 * DIA else None


def mirar(t, precio, dias, seis, hace24, costo_anual=None, fondos_=None, evento_horas=None):
    """dias y seis: velas de 1 dia y de 6 horas. hace24: precio de hace 24 horas."""
    d, s = cerradas(dias, t, DIA), cerradas(seis, t, 21600)
    m200, antes200 = promedio(d, 200), promedio(d, 200, -20)
    n, sit, techo = len(d), [], None
    est = calma(d, n)
    v20 = d[-20:]
    alto, bajo = max(x[2] for x in v20), min(x[3] for x in v20)
    rango6 = [(x[2] - x[3]) / x[4] * 100 for x in s[-1461:]]
    panico = len(rango6) > 400 and rango6[-1] > parte(rango6[:-1], 0.95) and precio < hace24
    cae, sube = m200 is not None and precio < m200, m200 is not None and antes200 is not None and precio > m200 > antes200
    if m200 is None:
        tipo = "sin dato"
    else:
        tipo = "pánico" if panico else "cae" if cae else "calma" if calma(d, n, 0.20) else "sube" if sube else "de lado"
    # la ruptura se mira en el ultimo cierre diario: el rango y su limite salen de los dias anteriores a ese cierre
    if n > 121:
        rompe = [i for i in range(n - 7, n) if i > 120 and calma(d, i) and d[i][4] > max(x[2] for x in d[i - 20:i])]
        cae_ = [i for i in range(n - 7, n) if i > 120 and calma(d, i) and d[i][4] < min(x[3] for x in d[i - 20:i])]
        if rompe and rompe[-1] == n - 1: sit.append("rompe_arriba"); techo = max(x[2] for x in d[n - 21:n - 1])
        if cae_ and cae_[-1] == n - 1: sit.append("rompe_abajo")
    c24 = (precio / hace24 - 1) * 100
    if c24 >= 3: sit.append("subio_3")
    if c24 <= -3: sit.append("cayo_3")
    if c24 <= -10: sit.append("cayo_10")
    if est: sit.append("calma")
    if fondos_ and fondos_["promedio_5_dias_millones"] <= -100: sit.append("fondos_salen")
    if fondos_ and fondos_["promedio_5_dias_millones"] >= 100: sit.append("fondos_entran")
    if costo_anual is not None and (costo_anual > 30 or costo_anual < -20): sit.append("deuda_extrema")
    if utc(t).weekday() >= 5: sit.append("fin_de_semana")
    if evento_horas is not None and evento_horas <= 24: sit.append("evento_cerca")
    return {"tipo": tipo, "situaciones": sit, "contra_promedio_200_dias_pct": round((precio / m200 - 1) * 100, 1) if m200 else None, "promedio_200_dias": round(m200, 2) if m200 else None, "promedio_200_sube": None if antes200 is None else m200 > antes200,
            "cambio_90_dias_pct": round((precio / d[-90][4] - 1) * 100, 1) if n >= 90 else None, "techo_que_rompio": techo, "maximo_20_dias": alto, "minimo_20_dias": bajo, "rango_estrecho": est}
