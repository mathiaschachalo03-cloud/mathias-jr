import json, math, os, pathlib, re, random, shutil, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from bot import agentes, aprendizaje, archivos as A, cartera as K, datos, medida, mercado, motor, panel, pasado, salud, sitio, turno
from bot.estrategia import senales, velas_necesarias

SEG, CFG = datos.SEG, json.loads((pathlib.Path(__file__).resolve().parent.parent / "config.json").read_text())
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
        self.d = pathlib.Path(tempfile.mkdtemp()); shutil.copy(pathlib.Path(__file__).resolve().parent.parent / "config.json", self.d)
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
                if "pip install" in t or "agentes opinar" in t or "agentes probar" in t or "secrets.GEMINI_API_KEY }}" in t:
                    ajeno[f.stem + "/" + n] = t
        self.assertEqual(set(ajeno), {"mathias-jr/agentes", "probar/agentes", "comprobar/agentes"})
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


if __name__ == "__main__":
    unittest.main()
