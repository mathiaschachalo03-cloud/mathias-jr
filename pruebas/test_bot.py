import io, json, math, os, pathlib, re, random, shutil, sys, tempfile, unittest, urllib.error
from unittest import mock
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from bot import agentes, aprendizaje, archivos as A, aviso, cartera as K, clave, datos, grandes, medida, mercado, motor, panel, pasado, salud, sitio, turno
from bot.estrategia import senales, velas_necesarias

SEG, CFG = datos.SEG, json.loads((pathlib.Path(__file__).resolve().parent.parent / "config.json").read_text())
CFG["agentes"]["activos"] = True      # Reglas + agentes esta archivada, pero su codigo se sigue probando: es la forma de volver atras
FIN = 1_798_000_000 // SEG * SEG


def camino(semilla, n, tend=0.0):
    r, p, v = random.Random(semilla), 100.0, []
    for i in range(n):
        c = p * math.exp(r.gauss(tend + 0.004 * math.sin(i / 150), 0.012))
        v.append([FIN - (n - 1 - i) * SEG, p, max(p, c) * 1.002, min(p, c) * .998, c]); p = c
    return v


TODO = {m: camino(i, 4600) for i, m in enumerate(CFG["monedas"])}


def traer(monedas, cuantas, ahora=None):
    fin = ahora // SEG * SEG
    # la vela en curso solo revela su apertura
    return {m: [x if x[0] < fin else [x[0]] + [x[1]] * 4 for x in TODO[m] if fin - cuantas * SEG < x[0] <= fin] for m in monedas}


class Base(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp()); (self.d / "config.json").write_text(json.dumps(CFG))
        self.antes, A.RAIZ = A.RAIZ, self.d

    def tearDown(self):
        A.RAIZ = self.antes; shutil.rmtree(self.d)


class Pruebas(Base):
    def test_no_mira_el_futuro(self):
        v = TODO["BTC-USD"]; a = senales(v, CFG["reglas"], 4); b = senales(v[:3000], CFG["reglas"], 4)
        self.assertTrue(b); [self.assertEqual(a[t], x) for t, x in b.items() if 1]

    def test_cuentas_exactas(self):
        c = K.nueva(0); K.comprar(c, "X", 100, 10, 0, CFG, dict(CFG["reglas"], riesgo=.01), "m")
        self.assertAlmostEqual(c["posiciones"]["X"]["gasto"], .10)       # 1% de riesgo con freno al 10%
        K.vender(c, "X", 90, 1, CFG, "m"); self.assertAlmostEqual(c["efectivo"], .9 + .1 * .9975 * .9 * .9975)
        self.assertEqual(K.resumen(c)["aciertos"], 0)

    def test_nunca_gasta_lo_que_no_tiene(self):
        c = motor.probar_pasado(TODO, CFG["reglas"], CFG, 4)
        self.assertGreater(len(c["cerradas"]), 20); self.assertGreaterEqual(c["efectivo"], -1e-9)
        self.assertAlmostEqual(c["efectivo"], 1 + sum(o["aporte"] for o in c["cerradas"]) - sum(p["gasto"] for p in c["posiciones"].values()))

    def test_turnos_atrasados_dan_lo_mismo(self):
        def correr(pasos):
            (self.d / "estado" / "estado.json").unlink(missing_ok=True)
            cfg = turno.aprender; turno.aprender = lambda *a: None
            try:
                t = FIN - 400 * SEG
                e = turno.turno(traer, t + 60)
                for p in pasos: t += p * SEG; e = turno.turno(traer, t + 60)
            finally: turno.aprender = cfg
            return e["carteras"]["reglas"]
        a, b, c = correr([1] * 390), correr([13] * 30), correr([1, 1, 0, 0, 200, 188])
        self.assertTrue(a["cerradas"])
        for x in (b, c):
            self.assertEqual([(o["moneda"], o["abre"], o["cierra"]) for o in a["cerradas"]], [(o["moneda"], o["abre"], o["cierra"]) for o in x["cerradas"]])
            self.assertAlmostEqual(a["valor"], x["valor"], 6)

    def test_ia_caida_no_compra_y_sigue_igual(self):
        turno.turno(traer, FIN - 60 * SEG + 60); e = A.leer("estado.json")
        e["pendientes"] = [{"moneda": "BTC-USD", "t": e["ultimo"], "freno": 5, "precio": 100}]; A.guardar("estado.json", e)
        def cae(*a): raise RuntimeError("429")
        agentes.correr(cae, lambda m: 100., FIN); e = A.leer("estado.json")
        self.assertEqual((len(e["pendientes"]), e["carteras"]["ia"]["posiciones"]), (1, {}))
        agentes.correr(lambda *a: ("Hold", "x"), lambda m: 100., FIN); e = A.leer("estado.json")
        self.assertEqual((e["pendientes"], e["carteras"]["ia"]["posiciones"]), ([], {}))
        e["pendientes"] = [{"moneda": "BTC-USD", "t": e["ultimo"], "freno": 5, "precio": 100}] * 1; A.guardar("estado.json", e)
        agentes.correr(lambda *a: ("Buy", "x"), lambda m: 100., FIN); e = A.leer("estado.json")
        self.assertIn("BTC-USD", e["carteras"]["ia"]["posiciones"])
        e["pendientes"] = [{"moneda": "ETH-USD", "t": e["ultimo"], "freno": 5, "precio": 100}]; A.guardar("estado.json", e)
        agentes.correr(lambda *a: self.fail("paso el cupo diario"), lambda m: 100., FIN)

    def test_un_ano_completo(self):
        t = FIN - 365 * 4 * SEG
        while t < FIN:
            turno.turno(traer, t + 60); t += 4 * SEG
        e = A.leer("estado.json"); panel.escribir()
        self.assertTrue(e["aprendizaje"]); self.assertIn("Puerta", (self.d / "PANEL.md").read_text())

    def test_datos_pide_por_partes(self):
        veces = []
        def pedir(u):
            q = dict(x.split("=") for x in u.split("?")[1].split("&")); a, b = int(q["start"]), int(q["end"]); veces.append(1)
            self.assertLessEqual((b - a) // SEG + 1, 300)
            return [[t, 9, 12, 10, 11, 1] for t in range(b, a - 1, -SEG)]
        v = datos.velas("BTC-USD", 700, FIN + 5, pedir)
        self.assertEqual((len(v), v[-1][0], len(veces), v[0][1:]), (700, FIN, 3, [10, 12, 9, 11]))


class Revision(Base):
    """Errores hallados al revisar el codigo. Cada prueba fallaba antes de su arreglo."""
    def correr(self, pasos, inicio=400, traer=traer):
        (self.d / "estado" / "estado.json").unlink(missing_ok=True)
        antes, turno.aprender = turno.aprender, lambda *a: None
        try:
            t = FIN - inicio * SEG; e = turno.turno(traer, t + 60)
            for p in pasos: t += p * SEG; e = turno.turno(traer, t + 60)
        finally: turno.aprender = antes
        return e

    def test_atraso_no_esconde_caidas_ni_huecos(self):
        a, b = self.correr([1] * 390), self.correr([13] * 30)
        self.assertEqual(len(a["historia"]), len(b["historia"]))
        for x, y in ((a["carteras"]["reglas"]["caida_maxima"], b["carteras"]["reglas"]["caida_maxima"]), (a["hold_caida"], b["hold_caida"])):
            self.assertAlmostEqual(x, y, 9)

    def test_atraso_no_perjudica_a_la_copia(self):
        def correr(pasos):
            self.correr([]); e = A.leer("estado.json")
            e["copia"] = {"reglas": e["reglas"], "cartera": K.nueva(e["ultimo"]), "base": 1.0, "pico_principal": 1.0, "caida_principal": 0.0,
                          "cambio": "freno_atr", "antes": 3, "despues": 3}
            A.guardar("estado.json", e); t = FIN - 400 * SEG; antes, turno.aprender = turno.aprender, lambda *a: None
            try:
                for p in pasos: t += p * SEG; e = turno.turno(traer, t + 60)
            finally: turno.aprender = antes
            return e["copia"]
        for c in (correr([1] * 299), correr([13] * 23), correr([37] * 5)):
            self.assertAlmostEqual(c["caida_principal"], c["cartera"]["caida_maxima"], 9)   # mismas reglas = misma caida

    def test_cambiar_config_si_tiene_efecto(self):
        self.correr([]); cfg = A.config(); cfg["reglas"]["riesgo"] = 0.005
        (self.d / "config.json").write_text(json.dumps(cfg)); e = turno.turno(traer, FIN - 399 * SEG + 60)
        self.assertEqual(e["reglas"]["riesgo"], 0.005); self.assertTrue(any("config.json" in x["texto"] for x in e["aprendizaje"]))

    def test_config_no_borra_lo_aprendido(self):
        self.correr([]); e = A.leer("estado.json"); e["reglas"] = dict(e["reglas"], entrada_dias=27); A.guardar("estado.json", e)
        cfg = A.config(); cfg["reglas"]["riesgo"] = 0.005; (self.d / "config.json").write_text(json.dumps(cfg))
        e = turno.turno(traer, FIN - 399 * SEG + 60); self.assertEqual(e["reglas"]["entrada_dias"], 27)

    def test_moneda_retirada_se_sigue_vigilando(self):
        self.correr([]); e = A.leer("estado.json")
        K.comprar(e["carteras"]["reglas"], "DOT-USD", 1e6, 1, e["ultimo"], CFG, e["reglas"], "m"); A.guardar("estado.json", e)
        cfg = A.config(); cfg["monedas"].remove("DOT-USD"); (self.d / "config.json").write_text(json.dumps(cfg))
        e = turno.turno(traer, FIN - 398 * SEG + 60); r = e["carteras"]["reglas"]
        self.assertNotIn("DOT-USD", r["posiciones"]); self.assertEqual(r["cerradas"][-1]["moneda"], "DOT-USD")

    def test_si_falla_el_estudio_no_se_pierde_el_turno(self):
        def cae(monedas, cuantas, ahora=None):
            if cuantas > 3000: raise OSError("sin red")
            return traer(monedas, cuantas, ahora)
        e = turno.turno(cae, FIN - 100 * SEG + 60)
        self.assertEqual((A.leer("estado.json")["ultimo"], e["semana"]), (FIN - 101 * SEG, 0))   # se guardo y lo reintenta

    def test_si_falla_el_precio_tras_el_voto_no_compra_ni_se_cae(self):
        self.correr([]); e = A.leer("estado.json")
        e["pendientes"] = [{"moneda": "BTC-USD", "t": e["ultimo"], "freno": 5, "precio": 100}]; A.guardar("estado.json", e)
        def sin_precio(m): raise OSError("sin red")
        agentes.correr(lambda *a: ("Buy", "x"), sin_precio, FIN); e = A.leer("estado.json")
        self.assertEqual((len(e["pendientes"]), e["carteras"]["ia"]["posiciones"], e["fallas_ia"]), (1, {}, 1))

    def pedir(self, hay):
        def f(u):
            q = dict(x.split("=") for x in u.split("?")[1].split("&"))
            return [[t, 9, 12, 10, 11, 1] for t in range(int(q["end"]), int(q["start"]) - 1, -SEG) if hay((FIN - t) // SEG)]
        return f

    def test_moneda_congelada_avisa(self):
        with self.assertRaisesRegex(RuntimeError, "ETH-USD"):
            datos.traer(["ETH-USD"], 200, ahora=FIN + 5, pedir=self.pedir(lambda i: i > 8))
        self.assertTrue(datos.traer(["ETH-USD"], 200, ahora=FIN + 5, pedir=self.pedir(lambda i: i > 0)))   # falta solo la vela en curso

    def test_no_pega_precios_de_antes_y_despues_de_una_suspension(self):
        v = datos.velas("XRP-USD", 900, FIN + 5, self.pedir(lambda i: i < 300 or i > 700))
        self.assertEqual((len(v), v[0][0]), (300, FIN - 299 * SEG))
        self.assertEqual(len(datos.velas("XRP-USD", 900, FIN + 5, self.pedir(lambda i: not 300 < i < 310))), 891)   # hueco corto: normal

    def test_velas_perdidas_no_apagan_el_freno(self):
        faltan = lambda m, n, ahora=None: {k: [x for i, x in enumerate(v) if i % 12 or i > len(v) - 4] for k, v in traer(m, n, ahora).items()}
        (self.d / "estado").mkdir(exist_ok=True)
        self.correr([], traer=faltan); e = A.leer("estado.json")
        K.comprar(e["carteras"]["reglas"], "DOT-USD", 1e6, 1, e["ultimo"], CFG, e["reglas"], "m"); A.guardar("estado.json", e)
        e = turno.turno(faltan, FIN - 399 * SEG + 60); self.assertNotIn("DOT-USD", e["carteras"]["reglas"]["posiciones"])

    def test_la_entrega_de_los_agentes_no_es_de_fiar(self):
        e = self.correr([]); e["pendientes"] = [{"moneda": "BTC-USD", "t": e["ultimo"], "freno": 5, "precio": 100}]; A.guardar("estado.json", e)
        v = lambda **k: dict({"moneda": "BTC-USD", "voto": "Buy", "razon": "x"}, **k)
        for malo in (None, [], {"votos": 3}, {"votos": [3], "falla": False}, {"votos": [v(voto="Comprar todo")], "falla": False}, {"votos": [v(razon=5)], "falla": False}, {"votos": [v(moneda="INVENTADA-USD")], "falla": False}):
            agentes.aplicar(malo, lambda m: 100., FIN); e = A.leer("estado.json")
            self.assertEqual((len(e["pendientes"]), e["opiniones"], e["carteras"]["ia"]["posiciones"]), (1, [], {}), malo)
        agentes.aplicar({"votos": [v(razon="r" * 9999, precio=1), v(), v()], "falla": False}, lambda m: 100., FIN); e = A.leer("estado.json")
        self.assertEqual((len(e["opiniones"]), len(e["opiniones"][0]["razon"]), e["carteras"]["ia"]["posiciones"]["BTC-USD"]["entrada"]), (1, 1500, 100.))

    def test_cada_operacion_guarda_los_numeros_para_explicarla(self):
        c = motor.probar_pasado(TODO, CFG["reglas"], CFG, 4); vistos = set()
        for o in c["cerradas"]:
            a, z = o["vio_entrada"], o["vio_salida"]; vistos.add(o["motivo_salida"])
            v = {x[0]: x for x in TODO[o["moneda"]]}
            self.assertEqual((v[o["abre"]][4], v[o["cierra"]][4]), (a["cierre"], z["cierre"]))
            self.assertTrue(a["cierre"] > a["maximo"] and a["cierre"] > a["promedio"])
            self.assertTrue(z["cierre"] <= o["freno"] if o["motivo_salida"] == "salto el freno" else z["cierre"] < z["minimo"])
            plan = (o["gasto"] - o["cantidad"] * o["freno"]) / o["total"]      # lo que se pierde si salta el freno
            self.assertLess(plan, CFG["reglas"]["riesgo"] + CFG["costo_por_lado"] * o["gasto"] / o["total"] + 1e-9)
        self.assertEqual(vistos, {"salto el freno", "se acabo la tendencia"})

    def test_opinion_frenada_guarda_por_que_no_se_compro(self):
        for voto, precio, por in (("Hold", 100., "voto"), ("Buy", 4., "freno"), ("Buy", 100., None)):
            e = self.correr([]); e["pendientes"] = [{"moneda": "BTC-USD", "t": e["ultimo"], "freno": 5, "precio": 100}]; A.guardar("estado.json", e)
            agentes.correr(lambda *a: (voto, "x"), lambda m: precio, FIN); o = A.leer("estado.json")["opiniones"][0]
            self.assertEqual((o["porque_no"], o["compro"], bool(o["sombra"])), (por, por is None, por == "voto"))

    def test_frenada_termina_igual_que_si_se_hubiera_comprado(self):
        """La sombra tiene que vender el mismo dia, al mismo precio y por el mismo motivo que una compra real."""
        fin = {}
        for voto in ("Buy", "Hold"):
            t0 = FIN - 700 * SEG; (self.d / "estado" / "estado.json").unlink(missing_ok=True); turno.turno(traer, t0 + 60)
            e = A.leer("estado.json"); px = next(x[1] for x in TODO["BTC-USD"] if x[0] > e["ultimo"])
            e["pendientes"] = [{"moneda": "BTC-USD", "t": e["ultimo"], "freno": px * .06, "precio": px}]; A.guardar("estado.json", e)
            antes = json.dumps(e["carteras"]); agentes.correr(lambda *a: (voto, "x"), lambda m: px, t0 + 60)
            if voto == "Hold":
                self.assertEqual(json.dumps(A.leer("estado.json")["carteras"]), antes)
            for k in (150, 151, 400, 699):      # turnos puntuales y atrasados
                e = turno.turno(traer, t0 + k * SEG + 60)
            c = e["carteras"]["ia"] if voto == "Buy" else e["opiniones"][0]["sombra"]
            self.assertEqual((c["posiciones"], len(c["cerradas"])), ({}, 1)); fin[voto] = c["cerradas"][0]
        for k in ("moneda", "abre", "cierra", "motivo_salida", "vio_salida"):
            self.assertEqual(fin["Buy"][k], fin["Hold"][k], k)
        for k in ("entrada", "salida", "resultado", "aporte", "gasto", "freno"):
            self.assertAlmostEqual(fin["Buy"][k], fin["Hold"][k], 9, k)

    def test_medida_cuenta_reintentos_y_limites(self):
        m = medida.Medida(); ok = {"usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 7, "thoughtsTokenCount": 3}, "modelVersion": "g"}
        m.anotar(200, ok, 0); m.anotar(429, {"error": {"details": [{"violations": [{"quotaId": "PorDia", "quotaValue": "20"}]}]}}, 30); m.anotar(200, ok, 59); m.anotar(200, ok, 61); m.anotar(503, [], 200)
        r = m.resumen(); self.assertEqual((r["peticiones"], r["respondidas"], r["rechazadas"], r["palabras_entran"], r["palabras_salen"]), (5, 3, {"429": 1, "503": 1}, 300, 30))
        self.assertEqual((r["maximo_por_minuto"], r["maximo_entrada_por_minuto"], r["limites_que_dijo_google"], r["modelo_que_respondio"]), (3, 200, ["PorDia = 20"], ["g"]))

    def test_probar_agentes_a_mano_no_toca_nada(self):
        self.correr([]); foto = lambda: {f.name: f.read_bytes() for f in (self.d / "estado").iterdir()}; antes = foto()
        self.assertEqual(agentes.probar("BTC-USD", lambda *a: ("Buy", "x"))["voto"], "Buy"); self.assertEqual(foto(), antes)
        with self.assertRaises(RuntimeError): agentes.probar("BTC-USD", lambda *a: ("Quizas", "x"))

    def test_opinar_no_escribe_la_memoria(self):
        e = self.correr([]); e["pendientes"] = [{"moneda": "BTC-USD", "t": e["ultimo"], "freno": 5, "precio": 100}]; A.guardar("estado.json", e)
        f = self.d / "estado" / "estado.json"; antes = f.read_bytes()
        self.assertEqual(agentes.opinar(lambda *a: ("Buy", "x"), FIN)["votos"][0]["voto"], "Buy"); self.assertEqual(f.read_bytes(), antes)

    def test_codigo_de_terceros_no_puede_escribir_en_el_repositorio(self):
        ajeno = {}
        for f in (pathlib.Path(__file__).resolve().parent.parent / ".github" / "workflows").glob("*.yml"):
            y = f.read_text("utf-8"); self.assertRegex(y, r"(?m)^permissions:( \{\}.*|\n  contents: read)$", f.name)
            p = re.split(r"(?m)^  ([\w-]+):", y[y.index("\njobs:"):])[1:]
            for n, t in zip(p[::2], p[1::2]):
                if "pip install" in t or "agentes opinar" in t or "agentes probar" in t or "secrets.GEMINI_API_KEY }}" in t or "secrets.GEMINI_API_KEY_REPUESTO }}" in t:
                    ajeno[f.stem + "/" + n] = t
        self.assertEqual(set(ajeno), {"mathias-jr/agentes", "mathias-jr/claves", "mathias-jr/principal", "mathias-jr/nuevas", "probar/agentes", "probar/ensayo", "probar/fuentes", "probar/obediencia", "probar/principal", "comprobar/agentes"})
        for t in ajeno.values():
            self.assertNotIn(": write", t); self.assertIn("persist-credentials: false", t); self.assertNotIn("guardar.sh", t)

    def test_examen_se_guarda_aunque_salga_mal_y_se_repite_si_cambian_las_reglas(self):
        self.assertTrue(pasado.toca(CFG, FIN)); x = pasado.examen(CFG, TODO, FIN); x["filas"][0]["caida"] = .333; pasado.escribir(x, CFG)
        self.assertIn("NO pasa", (self.d / "PASADO.md").read_text("utf-8")); self.assertEqual(len(A.leer("examen.json")["filas"]), 5)
        self.assertFalse(pasado.toca(CFG, FIN + 86400)); self.assertTrue(pasado.toca(CFG, FIN + 31 * 86400))
        self.assertTrue(pasado.toca(dict(CFG, reglas=dict(CFG["reglas"], riesgo=.005)), FIN))

    def test_el_turno_deja_precios_para_el_panel(self):
        e = self.correr([1]); mercado.traer(CFG, e, traer, e["revisado"])
        z = A.leer("mercado.json"); self.assertEqual(set(z["monedas"]), set(CFG["monedas"]))
        for m, x in z["monedas"].items():
            v = [y for y in TODO[m] if y[0] < z["t"] // SEG * SEG]
            self.assertAlmostEqual(x["maximo"], max(y[2] for y in v[-80:])); self.assertAlmostEqual(x["tendencia"], sum(y[4] for y in v[-200:]) / 200)
            self.assertEqual(x["velas"][-1][0], z["t"] // SEG * SEG)

    def test_sitio_lleva_solo_lo_necesario(self):
        web = pathlib.Path(__file__).resolve().parent.parent / "web"
        d = sitio.armar(web); self.assertFalse((d / "estado" / "estado.json").exists())      # sin datos no se cae
        e = self.correr([1]); mercado.traer(CFG, e, traer, e["revisado"]); (self.d / "estado" / "memoria_agentes.md").write_text("x"); d = sitio.armar(web)
        self.assertEqual(sorted(x.name for x in (d / "estado").iterdir()), ["estado.json", "mercado.json"])
        self.assertTrue((d / "index.html").exists() and (d / "config.json").exists())

    def test_salud_recuerda_el_ultimo_turno_bueno(self):
        salud.anotar(True, ahora=100); salud.anotar(False, "x" * 999, ahora=200); s = A.leer("salud.json")
        self.assertEqual((s["ok"], s["t"], s["ultimo_bueno"], len(s["detalle"])), (False, 200, 100, 300))


class Claves(Base):
    LLAVES = {"GOOGLE_API_KEY": "principal-falsa-1", "GEMINI_API_KEY_REPUESTO": "repuesto-falso-2"}

    def opinar(self, fallas):
        """fallas = {clave: error}. Devuelve lo que entrega el trabajo de los agentes y que claves se usaron."""
        usadas = []
        def pregunta(*a):
            c = os.environ["GOOGLE_API_KEY"]; usadas.append(c)
            if c in fallas: raise fallas[c]
            return "Buy", "bien " + c
        turno.turno(traer, FIN - 60 * SEG + 60); e = A.leer("estado.json")
        e["pendientes"] = [{"moneda": "BTC-USD", "t": e["ultimo"], "freno": 5, "precio": 100}]; A.guardar("estado.json", e)
        with mock.patch.dict(os.environ, self.LLAVES), mock.patch("sys.stderr", io.StringIO()) as sal:
            r = agentes.opinar(pregunta, FIN)
            self.assertNotIn("-falsa-1", sal.getvalue() + json.dumps(r)); self.assertNotIn("-falso-2", sal.getvalue() + json.dumps(r))
            agentes.aplicar(r, lambda m: 100., FIN)
        return usadas, A.leer("estado.json")

    def error(self, n, texto=""):
        x = RuntimeError(f"{n} {texto} principal-falsa-1"); x.code = n
        y = ValueError("la libreria lo envolvio"); y.__cause__ = x
        return y

    def test_cuando_cambia_de_clave_y_cuando_no(self):
        P, R = self.LLAVES.values(); mala = self.error(400, "API_KEY_INVALID")
        for fallas, claves_usadas, compra, uso in (
                ({}, [P], True, {"uso": "principal", "motivo": None}), ({P: mala}, [P, R], True, {"uso": "repuesto", "motivo": "cancelada"}),
                ({P: self.error(403)}, [P, R], True, {"uso": "repuesto", "motivo": "cancelada"}), ({P: OSError("raro")}, [P, R], True, {"uso": "repuesto", "motivo": "fallo"}),
                ({P: self.error(429)}, [P, R], True, {"uso": "repuesto", "motivo": "cupo"}), ({P: self.error(429), R: self.error(429)}, [P, R], False, None), ({P: self.error(503)}, [P], False, None), ({P: mala, R: mala}, [P, R], False, None)):
            (self.d / "estado" / "estado.json").unlink(missing_ok=True)
            usadas, e = self.opinar(fallas)
            self.assertEqual((usadas, "BTC-USD" in e["carteras"]["ia"]["posiciones"], len(e["pendientes"])), (claves_usadas, compra, 0 if compra else 1), fallas)
            u = e.get("clave_usada"); self.assertEqual(u and {k: u[k] for k in ("uso", "motivo")}, uso)
            self.assertEqual(e.get("fallas_ia", 0), 0 if compra else 1)

    def test_mirar_si_la_clave_sirve(self):
        def google(n, cuerpo=b""):
            def abrir(q, timeout):
                self.assertNotIn("falsa", q.full_url)
                if n == 0: raise OSError("sin red")
                if n == 200: return io.BytesIO(b"{}")
                raise urllib.error.HTTPError(q.full_url, n, "x", {}, io.BytesIO(cuerpo))
            return clave.mirar("falsa", abrir)
        self.assertEqual([google(200), google(400, b"API_KEY_INVALID"), google(403), google(429), google(503), google(0), clave.mirar("")], ["bien", "mala", "mala", "duda", "duda", "duda", "falta"])
        e = {"claves": {"principal": "mala"}}; turno.claves(e, {"CLAVE_PRINCIPAL": "duda", "CLAVE_REPUESTO": "bien"}, 5)
        self.assertEqual(e["claves"], {"principal": "mala", "repuesto": "bien", "t": 5})


class Nuevas(Base):
    G = CFG["grandes"]

    def turnos(self, n, copiar=None, desde=400):
        with mock.patch.object(turno, "aprender", lambda *a: None):
            for i in range(n):
                e = turno.turno(traer, FIN - (desde - i) * SEG + 60, copiar)
        return e

    def test_se_suman_en_cero_y_no_tocan_a_las_de_antes(self):
        a = self.turnos(300); (self.d / "estado" / "estado.json").unlink()
        self.turnos(200); e = A.leer("estado.json")      # como si el estado fuera de antes de tenerlas
        for k in ("rapida", "grandes"): del e["carteras"][k]; del e["inicios"][k]
        for h in e["historia"]: h.pop("rapida", 0), h.pop("grandes", 0)
        A.guardar("estado.json", e); b = self.turnos(1, desde=200)
        self.assertEqual((b["carteras"]["rapida"]["valor"], b["carteras"]["rapida"]["posiciones"], b["carteras"]["rapida"]["desde"]), (1.0, {}, b["ultimo"]))
        b = self.turnos(99, desde=199)
        self.assertEqual((a["carteras"]["reglas"], a["carteras"]["ia"], a["reglas"]), (b["carteras"]["reglas"], b["carteras"]["ia"], b["reglas"]))
        self.assertTrue(b["carteras"]["rapida"]["cerradas"]); self.assertNotIn("rapida", b["historia"][150]); self.assertIn("rapida", b["historia"][-1])

    def test_la_rapida_es_el_mismo_motor(self):
        e = self.turnos(380); x = motor.probar_pasado(TODO, CFG["rapida"], CFG, 4, e["inicio"], e["ultimo"])
        self.assertGreater(len(x["cerradas"]), 5); self.assertAlmostEqual(e["carteras"]["rapida"]["valor"], x["valor"], 9)

    def gente(self, n=60, **k):
        base = lambda i: dict(valor=2e6 + i, mes=1000 * (i + 1), total=1e5, rota=3, btc=1.0, deuda=.5, ordenes=5, rol="user")
        return {f"0x{i:03d}": dict(base(i), **{a: f(i) for a, f in k.items()}) for i in range(n)}

    def hyper(self, g):
        def pedir(q):
            if q is None: return {"leaderboardRows": [{"ethAddress": a, "accountValue": str(x["valor"]), "windowPerformances": [["month", {"pnl": str(x["mes"]), "roi": "0", "vlm": str(x["rota"] * x["valor"])}], ["allTime", {"pnl": str(x["total"]), "roi": "0", "vlm": "0"}]]} for a, x in g.items()]}
            x = g[q["user"]]
            if q["type"] == "userRole": return {"role": x["rol"], "data": {"master": "0xdueno"}} if x["rol"] == "subAccount" else {"role": x["rol"]}
            if q["type"] == "userFillsByTime": return [{"oid": i} for i in range(x["ordenes"])]
            return {"marginSummary": {"totalNtlPos": str(x["deuda"] * x["valor"])}, "assetPositions": [{"position": {"coin": "BTC", "szi": str(x["btc"]), "positionValue": str(.1 * x["valor"])}}] if x["btc"] else []}
        return pedir

    def test_elige_20_variadas_y_descarta_lo_que_no_sirve(self):
        malas = {0: ("valor", 9e5), 1: ("mes", -1), 2: ("total", -1), 3: ("rota", 500), 4: ("rota", 0), 5: ("deuda", 3), 6: ("ordenes", 900), 7: ("rol", "vault"), 8: ("btc", 0), 9: ("ordenes", 0)}
        g = self.gente()
        for i, (a, v) in malas.items(): g[f"0x{i:03d}"][a] = v
        for i in (20, 21, 22): g[f"0x{i:03d}"]["rol"] = "subAccount"      # tres cuentas de la misma persona
        x = grandes.elegir([], CFG, FIN, self.hyper(g)); c = [y["cuenta"] for y in x["cuentas"]]
        self.assertEqual((len(c), len(set(c)), [sum(y["grupo"] == q for y in x["cuentas"]) for q in (1, 2, 3, 4)]), (20, 20, [5, 5, 5, 5]))
        self.assertFalse(set(c) & {f"0x{i:03d}" for i in malas}); self.assertLessEqual(len(set(c) & {"0x020", "0x021", "0x022"}), 1)
        self.assertNotEqual(set(c), {f"0x{i:03d}" for i in range(40, 60)})      # no son las 20 primeras
        otra = grandes.elegir(x["cuentas"], CFG, FIN + 7 * 86400, self.hyper(g)); self.assertEqual({y["cuenta"] for y in otra["cuentas"]}, set(c))
        with self.assertRaises(RuntimeError): grandes.elegir([], CFG, FIN, self.hyper(self.gente(15)))

    def test_copia_compra_y_vende_segun_la_regla(self):
        e = self.turnos(1); g = self.gente(20); v = traer(CFG["monedas"], 500, FIN - 400 * SEG + 60); t = FIN; c = e["carteras"]["grandes"]
        def paso(horas, falla=False):
            nonlocal t
            t += int(horas * 3600); e["ultimo"] += SEG
            def pedir(q):
                if falla: raise OSError("caida")
                return self.hyper(g)(q)
            with mock.patch("sys.stderr", io.StringIO()): grandes.paso(e, CFG, v, t, pedir, lambda m: v[m][-1][4])
            return A.leer("grandes.json"), set(c["posiciones"])
        otras = json.dumps([e["carteras"][k] for k in ("reglas", "ia", "rapida")])
        for i, x in enumerate(g.values()): x["btc"] = 1.0 if i < 9 else -1.0
        h, p = paso(0); self.assertEqual((h["conteo"]["BTC-USD"], p), ({"alza": 9, "baja": 11, "nuevas": 0}, set()))      # la primera lectura no compra
        ids = list(g); g[ids[9]]["btc"] = 1.0; g[ids[0]]["btc"] = 1.2; g[ids[1]]["btc"] = 1.01      # 1% mas no es aumentar
        h, p = paso(3); self.assertEqual((h["conteo"]["BTC-USD"]["nuevas"], p), (2, set()))
        g[ids[10]]["btc"] = 1.0
        h, p = paso(3, falla=True); self.assertEqual((bool(h["falla_t"]), p), (True, set()))
        h, p = paso(3); self.assertEqual((h["conteo"]["BTC-USD"], p, h["falla_t"]), ({"alza": 11, "baja": 9, "nuevas": 3}, {"BTC-USD"}, None))
        self.assertAlmostEqual((c["posiciones"]["BTC-USD"]["gasto"] * (1 - c["posiciones"]["BTC-USD"]["freno"] / c["posiciones"]["BTC-USD"]["entrada"])), .004, 4)
        for x in list(g.values())[3:]: x["btc"] = -1.0
        h, p = paso(3); self.assertEqual((h["conteo"]["BTC-USD"]["alza"], p), (3, {"BTC-USD"}))      # con 3 se queda
        g[ids[0]]["btc"] = 0
        h, p = paso(3); self.assertEqual((h["conteo"]["BTC-USD"]["alza"], p, c["cerradas"][-1]["motivo_salida"]), (2, set(), "quedaron pocos grandes"))
        h, p = paso(40); self.assertEqual(h["conteo"]["BTC-USD"]["nuevas"], 0)      # sin lectura del ultimo dia no se inventa
        self.assertEqual(json.dumps([e["carteras"][k] for k in ("reglas", "ia", "rapida")]), otras)

    def test_si_hyperliquid_falla_el_turno_sigue_y_el_freno_tambien(self):
        def caido(e, cfg, v, ahora): grandes.paso(e, cfg, v, ahora, mock.Mock(side_effect=OSError("caida")))
        with mock.patch("sys.stderr", io.StringIO()):
            e = self.turnos(200, caido); c = e["carteras"]["grandes"]
            self.assertEqual((c["valor"], c["posiciones"]), (1.0, {})); self.assertTrue(e["carteras"]["reglas"]["cerradas"])
            v = traer(CFG["monedas"], 500, FIN - 200 * SEG + 60); K.comprar(c, "BTC-USD", v["BTC-USD"][-1][1], v["BTC-USD"][-1][1] * .02, e["ultimo"], CFG, self.G["reglas"], "m"); A.guardar("estado.json", e)
            e = self.turnos(190, caido, 200)
        self.assertEqual([o["motivo_salida"] for o in e["carteras"]["grandes"]["cerradas"]], ["salto el freno"])


class Ritmo(Base):
    def test_los_grandes_siguen_cada_3_horas_aunque_el_bot_corra_cada_hora(self):
        miradas = []
        def paso(e, cfg, v, ahora): miradas.append(ahora); A.guardar("grandes.json", {"t": ahora})
        with mock.patch.object(grandes, "paso", paso):
            for h in range(10): grandes.si_toca({}, CFG, {}, 1000000 + h * 3600 + h % 3 * 40)
        self.assertEqual([round((x - 1000000) / 3600) for x in miradas], [0, 3, 6, 9])


class Avisos(Base):
    def estado(self, **k):
        return dict({"carteras": {n: K.nueva(0) for n in ("reglas", "ia", "rapida", "grandes")}, "claves": {"principal": "bien", "repuesto": "bien"}}, **k)

    def test_dos_lineas_por_compra_y_venta_y_nada_si_no_paso_nada(self):
        a, b = self.estado(), self.estado(); r = CFG["rapida"]; self.assertEqual(aviso.movimientos(a, b, .0025), [])
        K.comprar(b["carteras"]["rapida"], "BTC-USD", 48626.15, 4862.6, 5, CFG, r, "m")
        x = aviso.movimientos(a, b, .0025); self.assertEqual(x, ["Rápida compró Bitcoin a $48.626.\nCon $100 en la alcancía: puso $4,00. Si sale mal, pierde cerca de $0,42."])
        d = json.loads(json.dumps(b)); self.assertEqual(aviso.movimientos(b, d, .0025), [])      # una compra vieja no se repite
        K.vender(d["carteras"]["rapida"], "BTC-USD", 58351.38, 9, CFG, "se acabo la tendencia")
        x = aviso.movimientos(b, d, .0025); self.assertEqual(x, ["Rápida vendió Bitcoin a $58.351: ganó 19,4%.\nCon $100 en la alcancía: ganó $0,78. Se acabó la subida."])
        f = json.loads(json.dumps(b)); K.vender(f["carteras"]["rapida"], "BTC-USD", 43000, 9, CFG, "salto el freno"); K.comprar(f["carteras"]["rapida"], "BTC-USD", 44000, 4000, 12, CFG, r, "m")
        x = aviso.movimientos(b, f, .0025); self.assertEqual(len(x), 2); self.assertIn("perdió 12,0%", x[0]); self.assertIn("Saltó el freno", x[0]); self.assertIn("compró", x[1])
        viejo = self.estado(); del viejo["carteras"]["rapida"]; self.assertEqual(len(aviso.movimientos(viejo, b, .0025)), 1)
        for t in x: self.assertEqual(len(t.split("\n")), 2)

    def test_claves_y_fallas(self):
        c = lambda p, r, **k: self.estado(claves={"principal": p, "repuesto": r}, **k); d = aviso.de_claves
        self.assertEqual(d(c("bien", "bien"), c("bien", "bien")), []); self.assertIn("principal", d(c("bien", "bien"), c("mala", "bien"))[0]); self.assertEqual(d(c("mala", "bien"), c("mala", "bien")), [])
        self.assertIn("ninguna", d(c("mala", "bien"), c("mala", "mala"))[0]); self.assertIn("REPUESTO", d(c("bien", "bien"), c("bien", "falta"))[0])
        u = lambda m: c("bien", "bien", clave_usada={"uso": "repuesto", "motivo": m, "t": 9})
        self.assertIn("Revisa", d(c("bien", "bien"), u("fallo"))[0]); self.assertEqual(d(c("bien", "bien"), u("cupo")), []); self.assertEqual(d(u("fallo"), u("fallo")), [])
        self.assertEqual(aviso.de_fallas({"TURNO": "success", "CIERRE": "success", "PUBLICAR": "success"}), [])
        for k in ("TURNO", "CIERRE", "PUBLICAR"): self.assertEqual(len(aviso.de_fallas({k: "failure"})), 1)

    def test_avisa_7_dias_antes_de_que_venza_la_clave_del_despertador(self):
        vence = aviso.hora_ecuador("2027-03-30"); D = 86400; h = lambda x: {"revisado": vence - x}; d = lambda a, b: aviso.de_vencimiento(h(a), h(b), "2027-03-30")
        self.assertEqual(d(8 * D, 7 * D + 1), []); self.assertIn("en 7 días (30-03-2027)", d(7 * D + 1, 7 * D - 3600)[0]); self.assertEqual(d(7 * D - 3600, 7 * D - 7200), [])
        self.assertIn("en 3 días", d(9 * D, 3 * D - 9)[0]); self.assertIn("mañana", d(D + 5, D - 5)[0]); self.assertEqual(len(d(9 * D, D - 5)), 1)      # si durmio dias, avisa una sola vez
        self.assertEqual(aviso.de_vencimiento(h(9 * D), h(0), None), []); self.assertEqual(len(d(7 * D + 1, 7 * D - 1)[0].split("\n")), 2)

    def test_si_ntfy_falla_no_se_cae_ni_muestra_el_canal(self):
        def red(*r):
            r = list(r)
            def abrir(q, timeout):
                self.assertNotIn("secreto", q.full_url); self.assertEqual(json.loads(q.data)["topic"], "canal-secreto"); x = r.pop(0)
                if x == 200: return io.BytesIO(b"{}")
                raise urllib.error.HTTPError(q.full_url, x, "canal-secreto", {}, io.BytesIO(b"canal-secreto")) if x else OSError("canal-secreto")
            return abrir
        with mock.patch("sys.stderr", io.StringIO()) as s, mock.patch("sys.stdout", io.StringIO()) as o:
            e = lambda *r: aviso.enviar("x", "canal-secreto", None, red(*r), lambda n: 0)
            self.assertEqual([e(200), e(429, 0, 200), e(503, 503, 503, 503), e(403), e(0, 0, 0, 0)], [True, True, False, False, False])
            self.assertFalse(aviso.main({}, "")); self.assertFalse(aviso.main({"NTFY_CANAL": "canal secreto con espacios"}, ""))
            self.assertTrue(aviso.main({"NTFY_CANAL": " https://ntfy.sh/canal-secreto\n"}, "prueba", lambda t, c, k: c == "canal-secreto"))
            self.assertTrue(aviso.main({"NTFY_CANAL": "canal-secreto", "ANTES": "noexiste"}, "", None))      # sin comparacion no inventa avisos
        self.assertNotIn("secreto", (s.getvalue() + o.getvalue()).replace("El secreto NTFY", "").replace("el secreto NTFY", ""))


if __name__ == "__main__":
    unittest.main()
