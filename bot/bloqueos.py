"""Que le impide comprar a cada version del cerebro nuevo. Solo dice el motivo: no pone montos ni toca ninguna alcancia.
KIMI ESTRICTA obedece sus reglas al pie de la letra. La tabla bloquea en KIMI y PACIENTE, y PACIENTE tampoco compra si sale dinero de los fondos. En ACTIVA informa: manda el analisis de la IA, con la misma seguridad minima y ganancia minima que la atrevida."""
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
    if m == "BTC-USD" and not salidas.numero(f): sal.append("regla 13: hoy no hay dato de los fondos")
    if m == "BTC-USD" and salidas.numero(f) and f <= -100: sal.append(f"regla 13: salen {abs(f)} millones al día de los fondos")
    return sal


def evento(foto):
    """Regla 6: de 2 horas antes a 4 despues de la Fed, la inflacion o el empleo de EE. UU."""
    e = foto.get("evento")
    return e if e and -4 <= e["en_horas"] <= 2 else None


def reglas_de_kimi(m, o, foto):
    """Las otras reglas de Kimi que se pueden medir: 6, 7, 10, 17 y 20."""
    a, sal = foto["activos"][m], []
    s, costo = a.get("mercado_segun_el_codigo") or {}, (a.get("deuda") or {}).get("costo_anual_pct")
    sit, e = s.get("situaciones") or [], evento(foto)
    if e: sal.append(f"regla 6: hay un dato económico muy cerca ({e['que']})")
    if {f["que"] for f in o["a_favor"]} <= {"precio"}: sal.append("regla 7: la única razón es que el precio se movió")
    if salidas.numero(costo) and costo > 30: sal.append(f"regla 10: demasiada gente apuesta con deuda a que sube (pagan {costo}% al año)")
    if "calma" in sit and "rompe_arriba" not in sit: sal.append("regla 17: el precio está muy quieto y todavía no rompe hacia ningún lado")
    if m == "ETH-USD" and s.get("tipo") == "pánico": sal.append("regla 20: en pánico no compra Ethereum")
    return sal


def salen_fondos(m, foto):
    """PACIENTE: no compra Bitcoin ni Ethereum si en los ultimos 5 dias salio dinero de los fondos, o si no se sabe. El oro no depende de ellos."""
    if m == "PAXG-USD": return []
    f = (foto.get("fondos") or {}).get("promedio_5_dias_millones")
    if not salidas.numero(f): return ["fondos: hoy no hay dato de los fondos de Bitcoin"]
    return [f"fondos: en los últimos 5 días salieron {abs(f)} millones de dólares al día de los fondos de Bitcoin"] if f < 0 else []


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
    if v == "kimi": mal += reglas_de_mercado(m, foto) + reglas_de_kimi(m, o, foto)
    else:
        mal += salen_fondos(m, foto); sombra += [x for x in reglas_de_mercado(m, foto) if not x.startswith("regla 13")]
    return mal, sombra
