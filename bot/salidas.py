"""El hecho que obliga a salir, partido en dos: lo que se mide lo vigila el codigo y vende sin preguntar; lo que no se mide lo juzga la IA.
Toda compra necesita al menos una salida medible, ademas del freno. El codigo ofrece las que sirven y la IA elige."""
import math

DATOS = {"precio": "el precio", "contra_promedio_200_dias_pct": "la distancia al promedio de 200 días, en %,", "fondos_promedio_5_dias_millones": "el dinero de los fondos en 5 días, en millones,",
         "costo_deuda_anual_pct": "el costo anual de la deuda, en %,", "miedo_0_a_100": "el índice de miedo"}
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
    return f"{DATOS[s['dato']]} {s['lado']} de {s['valor']}"


FRENO_MAXIMO = 8          # el mismo de config.json: ningun freno va mas lejos
NIVELES = {"minimo_7_dias": "el mínimo de 7 días", "minimo_20_dias": "el mínimo de 20 días", "promedio_200_dias": "el promedio de 200 días", "vuelve_al_rango": "el techo del rango que acaba de romper",
           "movimiento_de_un_dia": "lo que se mueve en un día normal", "dia_y_medio": "una vez y media lo que se mueve en un día normal"}


def tocadas(seis, t):
    """Para 3 y 7 dias: la peor caida desde cada cierre de 6 horas del pasado, en %, solo con ventanas que ya habian terminado en t."""
    v, sal = [x for x in seis if x[0] + 21600 <= t], {}
    for dias in (3, 7):
        n = dias * 4
        sal[dias] = [(1 - min(x[3] for x in v[i + 1:i + 1 + n]) / v[i][4]) * 100 for i in range(len(v) - n)]
    return sal


def ofrecer(t, tecnico, mercado, seis):
    """Las salidas de hoy entre las que elige la IA: por debajo del precio, mas lejos que el movimiento de un dia normal y con sitio para un freno mas abajo.
    freno_minimo_pct: el freno tiene que ir por lo menos a esa distancia, para que la salida salte antes que el."""
    if not tecnico or not mercado or not tecnico.get("se_mueve_por_dia_pct"): return {}
    p, normal = tecnico["precio"], tecnico["se_mueve_por_dia_pct"]
    nivel = {"minimo_7_dias": tecnico.get("minimo_7d"), "minimo_20_dias": mercado.get("minimo_20_dias"), "promedio_200_dias": mercado.get("promedio_200_dias"), "vuelve_al_rango": mercado.get("techo_que_rompio"),
             "movimiento_de_un_dia": p * (1 - normal / 100), "dia_y_medio": p * (1 - 1.5 * normal / 100)}
    caidas, sal, puestas = tocadas(seis, t), {}, []
    for k, x in nivel.items():          # primero los niveles del mercado; los de movimiento solo si no repiten uno
        if not x: continue
        d = (1 - x / p) * 100; freno = math.ceil(max(d * 1.25, d + .5) * 10) / 10
        if d < normal - 1e-9 or freno > FRENO_MAXIMO or any(abs(d - y) < .4 for y in puestas): continue
        puestas.append(d)
        sal[k] = {"que": f"el precio por debajo de {round(x, 2)}, {NIVELES[k]}", "valor": round(x, 2), "distancia_pct": round(d, 2), "freno_minimo_pct": freno,
                  **{f"se_toco_en_{n}_dias_pct": round(100 * sum(c >= d for c in v) / len(v)) if v else None for n, v in caidas.items()}, "casos_separados_de_7_dias": len(caidas[7]) // 28}
    return sal


def elegidas(ids, activo, freno_pct):
    """(las que sirven con ese freno, por que no sirven las demas)"""
    hay, si, no = activo.get("salidas_que_sirven") or {}, [], []
    for k in dict.fromkeys(ids or []):
        if k not in hay: continue
        if freno_pct < hay[k]["freno_minimo_pct"] - 1e-9: no.append(f"con la salida {k} el freno va a {hay[k]['freno_minimo_pct']}% o más, y pusiste {freno_pct}%: el freno saltaría antes")
        else: si.append({"dato": "precio", "lado": "por debajo", "valor": hay[k]["valor"], "cual": k})
    return si, no if no else [] if si else ["hoy ninguna salida cabe entre el movimiento normal y el freno máximo" if not hay else "no eligió ninguna salida de la lista"]


def vigilar(compra, foto, m):
    """El motivo de venta si alguna salida medible ya ocurrio; si no, None. No pregunta a la IA."""
    for s in compra.get("salidas_medibles") or []:
        if cumplida(s, foto, m):
            return f"ocurrió la salida anotada al comprar: {frase(s)} (ahora {medir(foto, m, s['dato'])})"
    return None
