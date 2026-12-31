"""Comparaciones que hace el codigo y no la IA: si el precio y el freno estan por encima o por debajo de cada nivel.
Se entregan ya escritas. Si la respuesta afirma lo contrario, contradicciones() lo encuentra."""
import re

SI, NO = "por encima", "por debajo"
lado = lambda x, y: SI if x > y else NO if x < y else "justo en el mismo nivel"
# si no esta claro que sea una afirmacion sobre hoy (una condicion, una regla, un deseo), no se juzga
CONDICION = re.compile(r"\b(si|cuando|hasta|vuelv\w+|recuper\w+|podr[ií]a\w*|esper\w+|salvo|no|nunca|ni|sin|condici[oó]n\w*|reglas?|exig\w+|requier\w+|deb\w+|romp\w+|mientras|para que|antes|estaba|estuvo)\b", re.I)
ARRIBA, ABAJO = r"(?:por )?encima de(?:l)?|arriba de(?:l)?|sobre|superior(?:es)? a(?:l)?|supera(?: a(?:l)?)?", r"(?:por )?debajo de(?:l)?|bajo|inferior(?:es)? a(?:l)?"
_dias = lambda n, l: rf"(?:\s+\w+){{0,2}}?\s+(?:de\s+)?(?:los\s+)?(?:[uú]ltimos\s+)?(?:{n}|{l})\s+d[ií]as"
NIVELES = {"minimo_20_dias": ("mínimo de 20 días", r"m[ií]nimos?" + _dias(20, "veinte")), "maximo_20_dias": ("máximo de 20 días", r"m[aá]ximos?" + _dias(20, "veinte")),
           "minimo_7_dias": ("mínimo de 7 días", r"m[ií]nimos?" + _dias(7, "siete")), "maximo_7_dias": ("máximo de 7 días", r"m[aá]ximos?" + _dias(7, "siete")),
           "promedio_200_dias": ("promedio de 200 días", r"(?:promedio|media)" + _dias(200, "doscientos")),
           "entrada": ("precio de entrada", r"precio\s+de\s+(?:entrada|compra)|(?:su|la)\s+entrada(?!\s+(?:de|a)\b)"),
           "minimo_reciente": ("mínimo reciente", r"m[ií]nimos?\s+recientes?")}
AFIRMA = re.compile(rf"\b(?:(?P<a>{ARRIBA})|(?P<b>{ABAJO})|(?P<fuera>fuera\s+de(?:l)?))\s+(?:(?:el|la|los|su|sus)\s+)?(?:" + "|".join(f"(?P<{k}>{r})" for k, (_, r) in NIVELES.items()) + ")", re.I)
ASEGURA = re.compile(r"\bfreno\b[^.;]{0,45}?\b(?:asegur\w+|proteg\w+)\s+(?:ya\s+)?(?:(?:una\s+)?parte\s+de\s+)?(?:la\s+|las\s+|su\s+)?ganancias?", re.I)
NOMBRES = {"BTC-USD": r"\bbitcoin\b|\bBTC\b", "ETH-USD": r"\bethereum\b|\bETH\b", "PAXG-USD": r"\bPAXG\b|\boro\b"}


def niveles(foto, m):
    a = foto["activos"].get(m) or {}
    s, t = a.get("mercado_segun_el_codigo") or {}, a.get("tecnico") or {}
    p, c = t.get("precio"), s.get("contra_promedio_200_dias_pct")
    n = {"minimo_20_dias": s.get("minimo_20_dias"), "maximo_20_dias": s.get("maximo_20_dias"), "minimo_7_dias": t.get("minimo_7d"), "maximo_7_dias": t.get("maximo_7d"),
         "promedio_200_dias": s.get("promedio_200_dias") or (p / (1 + c / 100) if p and c is not None else None)}
    return {k: v for k, v in n.items() if v}


def abiertas(foto, m):
    c = m.split("-")[0]
    return {v: x[c] for v, x in (foto.get("compras") or {}).items() if c in x}


def hechas(foto, m):
    """Las frases que recibe la IA. Ella no compara nada."""
    p = ((foto["activos"].get(m) or {}).get("tecnico") or {}).get("precio")
    if not p: return []
    n, r = niveles(foto, m), lambda x: round(x, 2)
    f = [f"El precio ({r(p)}) está {lado(p, x)} del {NIVELES[k][0]} ({r(x)})." for k, x in n.items()]
    for v, c in abiertas(foto, m).items():
        f.append(f"{v}: el precio ({r(p)}) está {lado(p, c['entrada'])} de su precio de entrada ({c['entrada']}).")
        f.append(f"{v}: su freno ({c['freno']}) está {lado(c['freno'], c['entrada'])} de su precio de entrada ({c['entrada']}): " + ("ya asegura parte de la ganancia." if c["freno"] > c["entrada"] else "todavía NO asegura ganancia."))
        f += [f"{v}: su freno ({c['freno']}) está {lado(c['freno'], x)} del {NIVELES[k][0]} ({r(x)})." for k, x in n.items()]
    for k, x in n.items():
        f.append(f"Un freno nuevo a menos de {round((1 - x / p) * 100, 2)}% del precio queda por encima del {NIVELES[k][0]}; a más distancia, por debajo." if x < p else f"Cualquier freno nuevo queda por debajo del {NIVELES[k][0]}.")
    return f


def _textos(o, versiones):
    """(campo, texto, version). No se miran las salidas ni 'cambiaria': hablan de lo que podria pasar."""
    for k in ("que_paso", "por_que_ajuste", "respuesta", "freno_porque"): yield k, o.get(k), None
    yield "razon_principal", (o.get("razon_principal") or {}).get("texto"), None
    for k in ("a_favor", "en_contra"):
        for x in o.get(k) or []: yield k, x.get("dato"), None
    for v in versiones: yield v, (o.get(v) or {}).get("porque"), v
    e = o.get("explicacion"); yield "explicacion", " ".join(e) if isinstance(e, list) else e, None


def contradicciones(o, foto, m, versiones):
    """Afirmaciones de la respuesta que las cuentas del codigo desmienten."""
    mal, tiene = [], abiertas(foto, m)
    p = ((foto["activos"].get(m) or {}).get("tecnico") or {}).get("precio")
    if not p: return mal
    for campo, texto, v in _textos(o, versiones):
        for f in re.split(r"(?<=[.;!?])\s+", texto or ""):
            for z in AFIRMA.finditer(f):
                antes = f[:z.start()]
                if CONDICION.search(antes): continue
                otra = [(y.start(), k) for k, r in NOMBRES.items() for y in re.finditer(r, antes, re.I)]
                if any(k != m for _, k in otra): continue            # nombra otra moneda: no esta claro de cual habla
                quien = [(y.start(), y[1].lower()) for y in re.finditer(r"\b(freno|precio)\b", antes, re.I)]
                sujeto = max(quien)[1] if quien else "freno" if campo == "freno_porque" else "precio"
                desde = max(quien)[0] if quien else 0
                if re.search(r"\b(?:promedio|media|m[ií]nimo|m[aá]ximo)\b", antes[desde:], re.I): continue      # compara dos niveles entre si
                k = next(q for q in NIVELES if z[q]); dice, n = SI if z["a"] else NO, niveles(foto, m)
                if z["fuera"] and (sujeto != "freno" or "minimo" not in k): continue       # un freno fuera del minimo va por debajo
                if k == "minimo_reciente":                           # solo es falso si queda por encima de los dos minimos que conocemos
                    if z["a"] or not {"minimo_20_dias", "minimo_7_dias"} <= set(n): continue
                    n = dict(n, minimo_reciente=max(n["minimo_20_dias"], n["minimo_7_dias"]))
                suyas = {v: tiene[v]} if v in tiene else tiene
                valores = [p] if sujeto == "precio" else _frenos(o, p, tiene, v, campo)
                contra = [c["entrada"] for c in suyas.values()] if k == "entrada" else [n[k]] if k in n else []
                pares = [(x, y) for x in valores for y in contra]
                if pares and all(abs(x / y - 1) > .0001 and lado(x, y) != dice for x, y in pares):
                    x, y = pares[0]
                    mal.append(f"{campo}: escribiste «{f.strip()}», pero el {sujeto} ({round(x, 2)}) está {lado(x, y)} del {NIVELES[k][0]} ({round(y, 2)}).")
            z = ASEGURA.search(f)
            if z and tiene and not CONDICION.search(f[:z.end()]):
                es = [tiene[v]] if v in tiene else list(tiene.values())
                pares = [(x, c["entrada"]) for c in es for x in _frenos(o, p, tiene, v, campo)]
                if all(x <= y for x, y in pares):
                    mal.append(f"{campo}: escribiste «{f.strip()}», pero el freno ({round(pares[0][0], 2)}) está por debajo del precio de entrada ({pares[0][1]}): no asegura ganancia.")
    return mal


def _frenos(o, p, tiene, v, campo):
    """De que freno habla: el de la compra de esa version, el que propone ahora, o cualquiera de los dos si no se sabe."""
    nuevo = [p * (1 - o["freno_pct"] / 100)]
    return [tiene[v]["freno"]] if v in tiene else nuevo if v or campo == "freno_porque" else nuevo + [c["freno"] for c in tiene.values()]
