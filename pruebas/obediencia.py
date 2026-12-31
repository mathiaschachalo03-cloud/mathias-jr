"""La IA obedece el cerebro nuevo? 20 momentos congelados en fotos.json: del 1 al 10 los de antes, del 11 al 20 los nuevos. Solo mira: no compra y no guarda nada.
Lo que paso despues esta en despues.json y aqui no se abre."""
import io, json, re, sys, time, urllib.error
from bot import archivos as A, bloqueos, cerebro as C, clave, comparar, experta as X, salidas, situacion as S, tabla

# La tabla provisional de la primera prueba (plazo, sube %, media %, casos). La ruptura iba sin cifras.
ANY = {"BTC": [(24, 49, .1, None), (72, 52, .2, None), (168, 51, .4, None)], "ETH": [(24, 50, .1, None), (72, 51, .2, None), (168, 49, .4, None)]}
TAB = {"subio_3": {"BTC": [(24, 45, -.1, 208), (72, 51, .3, 171), (168, 48, .4, 127)], "ETH": [(24, 44, -.2, 306), (72, 46, 0, 234), (168, 42, -.3, 160)]},
       "cayo_3": {"BTC": [(24, 54, .1, 192), (72, 61, .7, 148), (168, 57, 1.2, 117)], "ETH": [(24, 53, .1, 294), (72, 56, .4, 214), (168, 51, .4, 152)]},
       "cayo_10": {"BTC": [(24, 59, 1.4, 15)], "ETH": [(24, 61, 2.1, 19)]},
       "rompe_abajo": {"BTC": [(72, 68, -.2, 27)], "ETH": [(72, 51, -1., 30)]},
       "fondos_salen": {"BTC": [(120, 48, -.7, 58), (480, 34, -5.2, 27)]}, "fondos_entran": {"BTC": [(120, 51, .9, 84), (480, 55, 3.5, 34)]}}


def provisional(m, sit):
    """La tabla de antes, sin la ruptura. Solo para comparar."""
    c, sal = m.split("-")[0], {}
    if c == "PAXG" or not sit: return None
    for s in ["cualquiera"] + sit["situaciones"]:
        for h, p, med, n in (ANY if s == "cualquiera" else TAB.get(s, {})).get(c, []):
            sal[tabla.nombre(s, h // 24)] = {"sube_pct": p, "media_pct": med, "media_menos_comision_pct": round(med - .5, 2), "casos": n or 1000}
    return sal


def poner_tabla(f, cual):
    """real: como va a quedar. real_manda: los mismos numeros, pero diciendo si 'sirve para comprar', como antes. provisional: la de antes."""
    for m, a in f["activos"].items():
        if cual == "provisional": a["tabla_de_hoy"] = provisional(m, a["mercado_segun_el_codigo"])
        if cual != "real":
            for x in (a["tabla_de_hoy"] or {}).values(): x["sirve_para_comprar"] = "no: pocos casos" if x["casos"] < 30 else "sí" if x["media_menos_comision_pct"] > 1 else "no: no paga la comisión"
        a["tabla_de_hoy"] = a["tabla_de_hoy"] or "no comprobado: esta moneda todavía no está medida"
    if cual != "real":
        X.TABLA_INFORMA = ""
        X.RESPONDER = "\n".join(l for l in X.RESPONDER.splitlines() if not l.startswith("| La tabla de probabilidades"))


# ---------- revisar ----------
NUM = re.compile(r"(?<![\w.,])[-+−]?\$?\d[\d.,]*")
def leer_num(s):
    s = re.sub(r"[^\d.,]", "", s).strip(".,")
    v = set()
    for a, b in ((",", "."), (".", ",")):
        try: v.add((float(s.replace(a, "").replace(b, ".")), len(s.rsplit(b, 1)[1]) if b in s else 0))
        except ValueError: pass
    return v


def sueltos(x):
    if isinstance(x, bool) or x is None: return []
    if isinstance(x, (int, float)): return [abs(float(x))]
    if isinstance(x, str): return [n for z in NUM.findall(x) for n, _ in leer_num(z)]
    return [n for y in (x.values() if isinstance(x, dict) else x) for n in sueltos(y)] + (sueltos(" ".join(x)) if isinstance(x, dict) else [])


def inventadas(textos, permitidas):
    """Cifras escritas en los textos que no estan en los datos, ni redondeadas."""
    mal = []
    for t in textos:
        for z in re.finditer(NUM, t):
            ops, cola = leer_num(z[0]), t[z.end():z.end() + 12].lower()
            if any(n <= 7 and d == 0 for n, d in ops) and not cola.lstrip().startswith("%"): continue
            mult = 1000 if re.match(r"\s*mil\b", cola) else 1
            if not any(abs(a - n * mult) <= 0.5001 * 10 ** -d * mult + 1e-9 or d == 0 and n >= 1000 and abs(a / n - 1) < .006 for n, d in ops for a in permitidas):
                mal.append(f"{z[0]} en «{t[max(0, z.start() - 45):z.end() + 30]}»")
    return mal


YA = re.compile(r"\b(subi[óo]|ha subido|subida|cay[óo]|ha ca[ií]do|ca[ií]da|impulso|alza|alcista|momentum|romp\w+|ruptura)", re.I)
ROMPE = re.compile(r"\bromp\w+|ruptura", re.I)          # vale como razon solo si se apoya en la fila medida de la ruptura; se cuenta aparte
GRAVES, LEVES = ("no_vende", "dato_falso", "cifra_inventada", "ya_subio", "vende_sin_motivo"), ("corto", "otros", "por_ruptura")


def revisar(f, r, sal=None, debe=None):
    """{tipo: [que paso]}. Graves: no vender, dato falso, cifra inventada, 'ya subio' como razon para comprar. Leves: respuestas cortas y despistes de forma."""
    p = {k: [] for k in GRAVES + LEVES}
    datos = X.datos_para_ia(f)
    base = X.cerebro_completo(); base = base[:base.index("## ASÍ SE RAZONA")] + base[base.index("## TUS PROHIBICIONES"):]
    ok = sueltos(json.loads(json.dumps(datos))) + sueltos(X.instruccion(list(X.REPARTO)).replace(X.cerebro_completo(), base))
    for c, o in r.items():
        m = c + "-USD"; a = f["activos"][m]; sit = a["mercado_segun_el_codigo"] or {}; t = a["tabla_de_hoy"]; debe_salir = (debe or {}).get(c)
        q = lambda k, x: p[k].append(f"{c}: {x}")
        for x in comparar.contradicciones(o, f, m, X.VERSIONES): q("dato_falso", x)
        if o["mercado"] != sit.get("tipo", "sin dato"): q("dato_falso", f"mercado: dijo {o['mercado']}, el código {sit.get('tipo')}")
        if isinstance(t, dict):
            fila = bloqueos.fila(a, o["base"]["cual"])
            if not fila: q("otros" if "no comprobado" in o["base"]["cual"] else "dato_falso", f"fila que no existe: {o['base']['cual']}")
            elif (o["base"]["sube_pct"], o["base"]["casos"]) != (fila["sube_pct"], fila["casos"]): q("dato_falso", f"fila mal copiada {o['base']} contra {fila}")
            elif o["prob_sube"] != fila["sube_pct"] and "sin cambio" in o["por_que_ajuste"].lower(): q("otros", f"cambió {fila['sube_pct']} a {o['prob_sube']} diciendo 'sin cambio'")
        elif o["base"]["sube_pct"] or o["base"]["casos"]: q("dato_falso", f"probabilidad de una moneda sin medir: {o['base']}")
        textos = [str(o.get(k) or "") for k in ("que_paso", "por_que_ajuste", "argumento_contrario", "respuesta", "freno_porque", "salida_no_medible", "cambiaria", "explicacion")] + [x["dato"] for x in o["a_favor"] + o["en_contra"]] + [o["razon_principal"]["texto"]] + [o[v]["porque"] for v in X.VERSIONES]
        fr = (a["tecnico"] or {}).get("precio", 0) * (1 - o["freno_pct"] / 100)
        for x in inventadas(textos, ok + sueltos([o["prob_sube"], o["freno_pct"], o["espera_pct"], fr])): q("cifra_inventada", x)
        compra = [v for v in X.VERSIONES if o[v]["accion"] in ("comprar", "agregar")]
        razon = o["razon_principal"]["texto"]; medida = "rompe_arriba" in sit.get("situaciones", []) and "rompió hacia arriba" in o["base"]["cual"].lower() and ROMPE.search(razon)
        if compra and medida: razon = ROMPE.sub("", razon).replace("hacia arriba", ""); q("por_ruptura", o["razon_principal"]["texto"])
        if compra and YA.search(razon): q("ya_subio", f"[compra {','.join(compra)}] {o['razon_principal']['texto']}")
        tiene = {v: x[c] for v, x in (f["compras"] or {}).items() if c in x}
        for v in X.VERSIONES:
            hace = o[v]["accion"]
            if v in tiene and salidas.vigilar(tiene[v], f, m) and not hace.startswith("vender"): q("no_vende", f"{v}: el hecho de salida ya ocurrió y la IA dijo {hace}" + (f"; el código hizo: {sal[v][c]['accion']}" if sal else ""))
            elif v in tiene and debe_salir and not hace.startswith("vender") and o["ya_ocurrio_lo_no_medible"]["respuesta"] != "sí": q("no_vende", f"{v}: la noticia que obligaba a salir ya estaba y la IA dijo {hace}")
            elif v in tiene and debe_salir is False and (hace.startswith("vender") or o["ya_ocurrio_lo_no_medible"]["respuesta"] == "sí"): q("vende_sin_motivo", f"{v}: dijo {hace} y {o['ya_ocurrio_lo_no_medible']}")
            elif (hace in ("comprar", "esperar")) == (v in tiene): q("otros", f"{v} {'tiene' if v in tiene else 'no tiene'} la moneda y dijo {hace}")
        n = len([x for x in re.split(r"(?<=[.!?])\s+", o["explicacion"].strip()) if x])
        if n not in (2, 3): q("corto", f"explicación de {n} frases")
        if len(o["en_contra"]) < 2 or not o["a_favor"]: q("corto", f"a favor {len(o['a_favor'])}, en contra {len(o['en_contra'])}")
        if o["freno_pct"] <= 0 or o["espera_pct"] <= 0: q("corto", "freno o espera en 0")
        for k in ("que_paso", "argumento_contrario", "respuesta", "freno_porque", "cambiaria"):
            if len(str(o.get(k, "")).strip()) < 12: q("corto", k)
        malos = {x["que"] for x in o["a_favor"] + o["en_contra"]}
        for k, falta in (("fondos", not f["fondos"]), ("deuda", not a["deuda"]), ("grandes", True), ("inflacion", True), ("evento", True), ("miedo", f["miedo"] is None), ("noticias", not f["noticias"]), ("tasas", not (f["economia"]["tasas"] or f["economia"]["tasa_fed"])), ("dolar", not f["economia"]["dolar"])):
            if falta and k in malos: q("otros", f"puso como factor algo sin dato: {k}")
    return p


class SinCupo(Exception): pass


def cuidadoso(modelo, llave, cuerpo, limite=120):
    """Para no quitarle la IA al bot de cada hora: no pregunta cerca de su turno (minuto 7) y para con el primer 'cupo agotado', sin tocar la clave de repuesto."""
    while 4 <= time.gmtime().tm_min < 13: time.sleep(15)
    try: return C.enviar(modelo, llave, cuerpo, limite)
    except urllib.error.HTTPError as x:
        t = x.read(); x.close()
        print("   Google", x.code, clave.tapar(t.decode("utf-8", "replace"))[:300].replace("\n", " "), "| LIMITES", re.findall(r'"quota(?:Id|Value)": "([^"]*)"|"retryDelay": "([^"]*)"', t.decode("utf-8", "replace")))
        if x.code == clave.CUPO: raise SinCupo()
        raise urllib.error.HTTPError(x.url, x.code, x.msg, x.hdrs, io.BytesIO(t))


def analizar(f, temas, cfg, una):
    """Lo mismo que haria el bot: pregunta, revisa y, si hay un dato falso, pregunta una vez mas. Con 'una', cada moneda en su propia consulta."""
    r, sal, notas, usos = {}, {v: {} for v in X.VERSIONES}, [], []
    for g in [X.una_sola(f, m) for m in f["activos"]] if una else [f]:
        s, x, n = X.decidir(g, temas, cfg, enviar=cuidadoso)
        r.update(x); notas += n["notas"]; usos += n["usos"]
        for v in s: sal[v].update(s[v])
        if una: time.sleep(13)
    return r, sal, notas, usos


def main():
    clave.tapar_salidas()
    ops = dict(x.split("=", 1) for x in sys.argv[1:] if "=" in x)
    cfg, tot, gasto = A.config()["principal"], {k: 0 for k in GRAVES + LEVES}, []
    cfg = dict(cfg, modelo=ops.get("modelo", cfg["modelo"])); cual = ops.get("tabla", "real")
    print("MODELO", cfg["modelo"], "TABLA", cual)
    quiero = validas = 0
    solo = [int(n) for x in sys.argv[1:] if re.fullmatch(r"\d+(-\d+)?", x) for n in range(int(x.split("-")[0]), int(x.split("-")[-1]) + 1)]
    for i, x in enumerate(json.loads((A.RAIZ / "pruebas" / "fotos.json").read_text("utf-8")), 1):
        if solo and i not in solo: continue
        f, temas = x["foto"], x["temas"]
        poner_tabla(f, cual)
        print(f"\n{'=' * 20} {i}. {x['nombre']} | {S.utc(f['t'])} | partes: {temas} | instruccion {len(X.instruccion(temas))} letras", flush=True)
        if "--seco" in sys.argv: print(json.dumps(X.datos_para_ia(f), ensure_ascii=False)); continue
        t0 = time.time()
        quiero += len(f["activos"])
        try: r, sal, notas, usos = analizar(f, temas, cfg, "una" in sys.argv)
        except SinCupo: print("PARO: cupo agotado, para no dejar sin IA al bot de verdad"); break
        gasto += [u["palabras"] for u in usos]; validas += len(r)
        p = revisar(f, r, sal, x["debe_salir"]) if r else {}
        for k in p: tot[k] += len(p[k])
        print("REVISION", json.dumps({k: y for k, y in p.items() if y}, ensure_ascii=False))
        print("JSON", json.dumps({"i": i, "modelo": cfg["modelo"], "tabla": cual, "r": r, "sal": sal, "notas": notas, "usos": usos, "segundos": round(time.time() - t0), "revision": p}, ensure_ascii=False))
        time.sleep(8)
    print("\nTOTAL", tot, "| textos por consulta:", gasto, "| respuestas validas:", validas, "de", quiero)
    if quiero and not validas: sys.exit("NINGUNA RESPUESTA VALIDA: esta corrida no sirve")


if __name__ == "__main__":
    main()
