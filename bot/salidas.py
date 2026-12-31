"""El hecho que obliga a salir, partido en dos: lo que se mide lo vigila el codigo y vende sin preguntar; lo que no se mide lo juzga la IA.
Toda compra necesita al menos una salida medible valida, ademas del freno."""
import math

# dato: (como se dice, de que lado avisa que la idea fallo, valores posibles)
DATOS = {"precio": ("el precio", ("por debajo",), None),
         "contra_promedio_200_dias_pct": ("la distancia al promedio de 200 días, en %,", ("por debajo",), None),
         "fondos_promedio_5_dias_millones": ("el dinero de los fondos en 5 días, en millones,", ("por debajo",), (-1000, 500)),
         "costo_deuda_anual_pct": ("el costo anual de la deuda, en %,", ("por encima",), (0, 100)),
         "miedo_0_a_100": ("el índice de miedo", ("por debajo", "por encima"), (5, 95))}
LADOS = ("por debajo", "por encima")
numero = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def medir(foto, m, dato):
    """El valor de ahora, o None si hoy falta."""
    a = foto["activos"].get(m) or {}
    x = {"precio": (a.get("tecnico") or {}).get("precio"), "contra_promedio_200_dias_pct": (a.get("mercado_segun_el_codigo") or {}).get("contra_promedio_200_dias_pct"),
         "fondos_promedio_5_dias_millones": (foto.get("fondos") or {}).get("promedio_5_dias_millones"), "costo_deuda_anual_pct": (a.get("deuda") or {}).get("costo_anual_pct"),
         "miedo_0_a_100": foto.get("miedo")}[dato]
    return x if numero(x) else None


def cumplida(s, foto, m):
    """True, False, o None si hoy no hay con que medirla."""
    x = medir(foto, m, s["dato"])
    return None if x is None else x < s["valor"] if s["lado"] == "por debajo" else x > s["valor"]


def frase(s):
    return f"{DATOS[s['dato']][0]} {s['lado']} de {s['valor']}"


def problema(s, foto, m, freno):
    """Por que esa salida no sirve para una compra nueva, o None si sirve. freno: precio al que salta el freno."""
    if not isinstance(s, dict) or s.get("dato") not in DATOS or s.get("lado") not in LADOS or not numero(s.get("valor")):
        return "no dice qué dato, de qué lado y qué valor"
    _, lados, rango = DATOS[s["dato"]]
    if s["lado"] not in lados:
        return f"{frase(s)} no demuestra que la idea falló"
    if rango and not rango[0] <= s["valor"] <= rango[1]:
        return f"{frase(s)} es un valor que casi nunca llega"
    ya = cumplida(s, foto, m)
    if ya is None:
        return f"hoy falta el dato: {frase(s)}"
    if ya or s["dato"] == "precio" and s["valor"] == medir(foto, m, "precio"):
        return f"ya se cumple antes de comprar: {frase(s)}"
    en_precio = s["valor"] if s["dato"] == "precio" else None
    if s["dato"] == "contra_promedio_200_dias_pct":
        en_precio = medir(foto, m, "precio") / (1 + medir(foto, m, s["dato"]) / 100) * (1 + s["valor"] / 100)
    if en_precio is not None and en_precio <= freno:
        return f"el freno salta antes: {frase(s)}"
    return None


def validas(lista, foto, m, freno):
    """(las que sirven, por que no sirven las demas)"""
    p = [(s, problema(s, foto, m, freno)) for s in lista or []]
    return [{k: s[k] for k in ("dato", "lado", "valor")} for s, x in p if x is None], [x for _, x in p if x]


def vigilar(compra, foto, m):
    """El motivo de venta si alguna salida medible ya ocurrio; si no, None. No pregunta a la IA."""
    for s in compra.get("salidas_medibles") or []:
        if cumplida(s, foto, m):
            return f"ocurrió la salida anotada al comprar: {frase(s)} (ahora {medir(foto, m, s['dato'])})"
    return None
