"""Que le impide comprar a cada version del cerebro nuevo. Solo dice el motivo: no pone montos ni toca ninguna alcancia.
La tabla bloquea en KIMI y PACIENTE. En ACTIVA informa: manda el analisis de la IA, con la misma seguridad minima y ganancia minima que la atrevida."""
import time
from . import salidas, tabla

VECES = {"kimi": 2, "paciente": 3, "activa": 3}      # cuantas comisiones debe ganar
SEGURIDAD_ACTIVA = 55


def fila(activo, cual):
    """La fila de la tabla de la que dijo partir la IA."""
    t, igual = activo.get("tabla_de_hoy"), lambda x: str(x).strip().lower().replace(" por ciento", "%").translate(str.maketrans("áéíóú", "aeiou"))
    return next((x for k, x in t.items() if igual(k) == igual(cual)), None) if isinstance(t, dict) else None


def reglas_de_mercado(m, foto):
    """Reglas 13, 16, 19 y 21: en KIMI bloquean, en PACIENTE solo se anotan."""
    s, sal = foto["activos"][m].get("mercado_segun_el_codigo") or {}, []
    c, c90 = s.get("contra_promedio_200_dias_pct"), s.get("cambio_90_dias_pct")
    if c is None: sal.append("regla 16: falta el promedio de 200 días")
    elif c < 0: sal.append(f"regla 16: el precio está {abs(c)}% bajo su promedio de 200 días")
    if time.gmtime(foto["t"]).tm_wday >= 5: sal.append("regla 19: es fin de semana")
    if m == "ETH-USD" and not (c is not None and c > 0 and c90 is not None and c90 > 0): sal.append(f"regla 21: Ethereum sin viento a favor (en 90 días cambió {c90}%)")
    f = (foto.get("fondos") or {}).get("promedio_5_dias_millones")
    if m == "BTC-USD" and salidas.numero(f) and f <= -100: sal.append(f"regla 13: salen {abs(f)} millones al día de los fondos")
    return sal


def mirar(v, m, o, foto):
    """(motivos que bloquean, motivos que solo se anotan)"""
    a, mal, sombra = foto["activos"][m], [], []
    if o["calidad"] == "mala": mal.append("los datos son malos")
    if not 1 <= o["freno_pct"] <= salidas.FRENO_MAXIMO: mal.append(f"el freno de {o['freno_pct']}% no está entre 1% y {salidas.FRENO_MAXIMO}%")
    if v == "activa":
        if o["prob_sube"] < SEGURIDAD_ACTIVA: mal.append(f"seguridad {o['prob_sube']}, mínimo {SEGURIDAD_ACTIVA}")
        if o["espera_pct"] < VECES[v] * tabla.COMISION: mal.append(f"espera ganar {o['espera_pct']}% y el mínimo es {VECES[v] * tabla.COMISION}%")
        return mal, sombra
    x = tabla.alcanza(fila(a, o["base"]["cual"]), VECES[v])
    if x: mal.append("tabla: " + x)
    (mal if v == "kimi" else sombra).extend(reglas_de_mercado(m, foto))
    return mal, sombra
