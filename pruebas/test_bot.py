import contextlib, io, json, math, os, pathlib, random, tempfile, unittest
from unittest import mock
from bot import aprende as P, archivos as A, aviso, contexto as X, cuenta as Q, fuentes as F, regla as G, turno as T

CFG = json.loads((pathlib.Path(__file__).resolve().parent.parent / "config.json").read_text("utf-8"))
VELA = G.VELA
T0 = 1700006400 // 86400 * 86400


def camino(deriva, n=2000, ruido=.01, semilla=1, p=100.0):
    r, sal = random.Random(semilla), []
    for _ in range(n):
        p *= math.exp(deriva + r.gauss(0, ruido)); sal.append(p)
    return sal


class Regla(unittest.TestCase):
    def test_sube_y_baja(self):
        self.assertGreater(G.senal(camino(.004), T0)[-1], .6)
        self.assertLess(G.senal(camino(-.004), T0)[-1], -.6)

    def test_no_mira_el_futuro(self):
        c = camino(.0005, 1500); todo = G.senal(c, T0)
        for i in (900, 1201, 1333):
            self.assertAlmostEqual(G.senal(c[:i + 1], T0)[-1], todo[i], places=9)

    def test_nunca_mas_de_lo_que_tiene(self):
        s = {m: camino(.003 * (1 if i % 2 else -1), semilla=i) for i, m in enumerate(CFG["monedas"])}
        w, sen, _ = G.pesos(s, T0, {**CFG, "riesgo": 5})
        self.assertLessEqual(sum(map(abs, w.values())), 1 + 1e-9)
        self.assertTrue(all(abs(x) <= CFG["tope_moneda"] + 1e-9 for x in w.values()))
        self.assertTrue(all(w[m] * sen[m] > 0 for m in w))

    def test_lo_que_se_mueve_mas_recibe_menos(self):
        w, _, _ = G.pesos({"A": camino(.004, ruido=.005), "B": camino(.012, ruido=.02)}, T0, {**CFG, "tope_moneda": 9, "tope_total": 9})
        self.assertGreater(w["A"], w["B"])


def cuadra(t, c, px):
    """Todo centavo tiene explicacion: lo cerrado mas lo que va en lo abierto es exactamente lo que cambio la cuenta."""
    parcial = sum(p["ganado"] - p["comisiones"] - p["mantener"] for p in c["posiciones"].values())
    t.assertAlmostEqual(c["efectivo"] - c["dinero"], sum(x["neto"] for x in c["cerradas"]) + parcial, places=7)
    t.assertAlmostEqual(c["comisiones"], sum(x["comisiones"] for x in c["cerradas"]) + sum(p["comisiones"] for p in c["posiciones"].values()), places=7)


class Cuenta(unittest.TestCase):
    def test_gana_cuando_baja(self):
        c = Q.nueva(0, 200); Q.mover(c, "BTC", -.001, 50000, 0, 1)
        self.assertAlmostEqual(Q.valor(c, {"BTC": 45000}), 205)
        Q.mover(c, "BTC", .001, 45000, 0, 2)
        self.assertEqual(c["posiciones"], {}); self.assertAlmostEqual(c["cerradas"][0]["neto"], 5); self.assertEqual(c["cerradas"][0]["lado"], "baja")

    def test_comision_exacta(self):
        c = Q.nueva(0, 200); Q.mover(c, "ETH", .05, 2000, .00045, 1); Q.mover(c, "ETH", -.05, 2100, .00045, 2)
        self.assertAlmostEqual(c["cerradas"][0]["neto"], 5 - 100 * .00045 - 105 * .00045); cuadra(self, c, {})

    def test_darse_la_vuelta_cierra_y_abre(self):
        c = Q.nueva(0, 200); Q.mover(c, "SOL", 1, 60, .00045, 1); Q.mover(c, "SOL", -1.5, 66, .00045, 2)
        self.assertEqual([o["que"] for o in c["ordenes"]], ["abre", "cierra", "abre"])
        self.assertAlmostEqual(c["posiciones"]["SOL"]["cantidad"], -.5); self.assertEqual(c["posiciones"]["SOL"]["entrada"], 66); cuadra(self, c, {})

    def test_mil_movimientos_al_azar_cuadran(self):
        r, c, px = random.Random(7), Q.nueva(0, 200), {m: 100.0 for m in "ABCD"}
        for t in range(1000):
            px = {m: p * math.exp(r.gauss(0, .03)) for m, p in px.items()}
            for m in list(c["posiciones"]):
                Q.cobrar(c, m, c["posiciones"][m]["cantidad"] * px[m] * 1e-5)
            Q.ajustar(c, {m: r.uniform(-.25, .25) * (r.random() > .2) for m in px}, px, CFG, t, {m: p * 1.001 for m, p in px.items()}, {m: p * .999 for m, p in px.items()}, {m: 3 for m in px})
            cuadra(self, c, px)
        self.assertGreater(len(c["cerradas"]), 100)

    def test_no_hace_ordenes_chicas(self):
        c, px = Q.nueva(0, 200), {"A": 10.0}
        self.assertEqual(Q.ajustar(c, {"A": .03}, px, CFG, 1), 0)            # 6 dolares: no llega al minimo
        self.assertEqual(Q.ajustar(c, {"A": .10}, px, CFG, 1), 1)
        self.assertEqual(Q.ajustar(c, {"A": .14}, px, CFG, 2), 0)            # falta 8: no vale la comision
        self.assertEqual(Q.ajustar(c, {"A": -.01}, px, CFG, 3), 1); self.assertEqual(c["posiciones"], {})      # cambio de lado: sale

    def test_junta_las_fuertes_y_llega_al_minimo(self):
        w = Q.juntar({"A": .045, "B": -.04, "C": .03, "D": -.01, "E": 0}, 200, 10)      # 25 dolares en total: caben dos operaciones
        self.assertEqual([m for m in w if w[m]], ["A", "B"]); self.assertAlmostEqual(sum(map(abs, w.values())), .125); self.assertTrue(w["B"] < 0)
        self.assertEqual(Q.juntar({"A": .02, "B": .01}, 200, 10), {"A": 0.0, "B": 0.0})
        w = {"A": .1, "B": -.2}; self.assertEqual(Q.juntar(w, 200, 10), w)               # si todas alcanzan, no cambia nada

    def test_dia_malo_solo_reduce(self):
        c, px = Q.nueva(0, 200), {"A": 10.0, "B": 10.0}; Q.ajustar(c, {"A": .2}, px, CFG, 1)
        Q.ajustar(c, {"A": .5, "B": .5}, px, CFG, 2, solo_reducir=True); self.assertEqual(list(c["posiciones"]), ["A"]); self.assertAlmostEqual(c["posiciones"]["A"]["cantidad"], 4)
        Q.ajustar(c, {"A": -.5}, px, CFG, 3, solo_reducir=True); self.assertEqual(c["posiciones"], {})


class Falso:
    """Un mercado inventado para probar el turno sin internet."""
    FALLAS = F.FALLAS
    def __init__(s): s.p, s.roto, s.sin_historia, s.tasas, s.velas = 1.0, False, False, [], []
    def ahora(s, ms):
        if s.roto: raise OSError("sin internet")
        return {m: {"precio": 50 * s.p, "compra": 50.01 * s.p, "vende": 49.99 * s.p, "decimales": 3} for m in ms}
    def historia(s, m, hasta, dias):
        if s.sin_historia: raise ValueError("no hay")
        return camino(-.004, dias * 4, semilla=len(m), p=50)
    def minutos(s, m, desde, hasta): return [v for v in s.velas if v[0] >= desde]
    def costo_horas(s, m, desde): return [(t, x) for t, x in s.tasas if t > desde]


class Turno(unittest.TestCase):
    def setUp(s):
        s.d = tempfile.TemporaryDirectory(); s.addCleanup(s.d.cleanup); r = pathlib.Path(s.d.name); (r / "estado").mkdir(); (r / "config.json").write_text(json.dumps(CFG), "utf-8")
        p = mock.patch.object(A, "RAIZ", r); p.start(); s.addCleanup(p.stop); s.f, s.t = Falso(), T0 + 7 * 3600
    def corre(s, horas=0):
        s.t += horas * 3600
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): T.main(s.t, s.f)
        return A.leer("cuenta.json")

    def test_abre_a_la_baja_y_gana_si_baja(s):
        c = s.corre(); s.assertTrue(c["posiciones"]); s.assertTrue(all(p["cantidad"] < 0 for p in c["posiciones"].values()))
        s.f.p = .9; d = s.corre(1); s.assertGreater(d["historia"][-1][1], 200)

    def test_en_la_misma_vela_no_repite(s):
        n = len(s.corre()["ordenes"]); s.assertEqual(len(s.corre(1)["ordenes"]), n); s.assertEqual(len(s.corre(1)["ordenes"]), n)

    def test_sin_precios_no_toca_nada(s):
        antes = s.corre(); s.f.roto = True; s.assertEqual(s.corre(1), antes)
        s.assertFalse(A.leer("salud.json")["ok"]); s.f.roto = False; s.corre(1); s.assertTrue(A.leer("salud.json")["ok"])

    def test_sin_historia_no_inventa(s):
        s.f.sin_historia = True; c = s.corre(); s.assertEqual(c["ordenes"], []); s.f.sin_historia = False; s.assertTrue(s.corre(1)["ordenes"])

    def test_cobra_cada_hora_una_sola_vez(s):
        s.corre(); s.f.tasas = [(s.t + 1800, 1e-4)]; a = s.corre(1); b = s.corre(1)
        s.assertLess(a["mantener"], 0); s.assertEqual(a["mantener"], b["mantener"])      # tasa positiva: cobra el que opera a que baja

    def test_freno_total_cierra_y_no_vuelve(s):
        s.corre(); s.f.p = 2.0; c = s.corre(1); s.assertEqual(c["posiciones"], {}); s.assertTrue(c["parado"]); s.assertEqual(s.corre(6)["posiciones"], {})

    def test_moneda_abierta_sin_precio(s):
        antes = s.corre(); falta = next(iter(antes["posiciones"])); viejo = s.f.ahora
        s.f.ahora = lambda ms: {k: v for k, v in viejo(ms).items() if k != falta}; s.assertEqual(s.corre(1), antes)


class Freno(unittest.TestCase):
    def abre(s, lado=1, px=100.0):
        c = Q.nueva(0, 1000); Q.mover(c, "A", lado, px, 0, 1); Q.poner_frenos(c, {"A": .04 * 365 ** .5}, CFG); return c      # se mueve 4% al dia: freno a 12%

    def test_cierra_en_el_freno_en_los_dos_sentidos(s):
        for l in (1, -1):
            c = s.abre(l); f = 100 - l * 12; s.assertAlmostEqual(c["posiciones"]["A"]["freno"], f)
            s.assertFalse(Q.vigilar(c, "A", [(100, 105, 95)], CFG, 2)); s.assertTrue(Q.vigilar(c, "A", [(100, 113, 87)], CFG, 3))
            s.assertAlmostEqual(c["cerradas"][0]["salida"], f * (1 - l * .001)); s.assertEqual(c["vetadas"], {"A": l}); cuadra(s, c, {})

    def test_si_el_precio_salta_sale_peor(s):
        c = s.abre(); Q.vigilar(c, "A", [(80, 81, 79)], CFG, 2); s.assertAlmostEqual(c["cerradas"][0]["salida"], 80 * .999)

    def test_persigue_solo_con_ganancia_grande_y_no_retrocede(s):
        c = s.abre(); p = c["posiciones"]["A"]; Q.vigilar(c, "A", [(100, 131, 99)], CFG, 2); s.assertAlmostEqual(p["freno"], 88)
        Q.vigilar(c, "A", [(131, 150, 130)], CFG, 3); s.assertAlmostEqual(p["freno"], 132); Q.vigilar(c, "A", [(150, 151, 140)], CFG, 4); s.assertGreaterEqual(p["freno"], 132)
        s.assertTrue(Q.vigilar(c, "A", [(140, 141, 120)], CFG, 5)); s.assertGreater(c["cerradas"][0]["neto"], 30)

    def test_no_vuelve_hasta_que_cambia_la_tendencia(s):
        c = s.abre(); Q.vigilar(c, "A", [(80, 81, 79)], CFG, 2)
        s.assertEqual(Q.sin_vetadas(c, {"A": .2}), {"A": 0.0}); s.assertEqual(Q.sin_vetadas(c, {"A": -.2}), {"A": -.2}); s.assertEqual(Q.sin_vetadas(c, {"A": .2}), {"A": .2})


class FrenoEnElTurno(Turno):
    def test_toda_operacion_tiene_freno(s):
        c = s.corre(); s.assertTrue(c["posiciones"]); s.assertTrue(all(p["freno"] > p["entrada"] for p in c["posiciones"].values()))

    def test_salta_aunque_el_bot_dormia(s):
        s.corre(); s.f.velas = [(s.t + 600, 50, 100, 50), (s.t + 660, 50, 50, 50)]; c = s.corre(1)      # subio y volvio antes de despertar
        s.assertEqual(c["posiciones"], {}); s.assertTrue(all(o["porque"] == "freno" for o in c["ordenes"] if o["que"] == "cierra")); n = len(c["ordenes"])
        s.f.velas = []; s.assertEqual(len(s.corre(6)["ordenes"]), n)

    def test_cuenta_de_antes_recibe_freno(s):
        c = s.corre()
        for p in c["posiciones"].values():
            for k in ("freno", "mejor", "paso"): p.pop(k)
        A.guardar("cuenta.json", c); s.assertTrue(all("freno" in p for p in s.corre(1)["posiciones"].values()))

    def test_si_falta_una_moneda_espera(s):
        v = s.f.historia
        def falla(m, h, d):
            if m == "BTC": raise ValueError("no hay")
            return v(m, h, d)
        s.f.historia = falla; s.assertEqual(s.corre()["ordenes"], []); s.assertTrue(s.corre(3)["ordenes"])

    def test_noticia_grave_evita_abrir_pero_no_cierra(s):
        ctx = lambda: A.guardar("contexto.json", {"noticias": {"t": s.t, "lista": [{"moneda": "TODAS", "empuja": "sube", "grave": True, "texto": "x", "fuente": "y", "t": s.t}]}})
        ctx(); c = s.corre(); s.assertEqual(c["posiciones"], {}); s.assertTrue(c["filtradas"]); s.t += 12 * 3600; a = s.corre(); s.assertTrue(a["posiciones"])
        s.t += 6 * 3600; ctx(); s.assertEqual(set(s.corre()["posiciones"]), set(a["posiciones"]))


class Aprende(Turno):
    def test_las_copias_no_tocan_al_bot(s):
        c = s.corre(); e = A.leer("aprende.json"); s.assertEqual(set(e["copias"]), set(P.COPIAS)); s.assertTrue(all(x["cuenta"]["posiciones"] for x in e["copias"].values()))
        s.assertEqual(c["posiciones"].keys(), e["copias"]["sin_datos"]["cuenta"]["posiciones"].keys()); s.assertAlmostEqual(c["efectivo"], e["copias"]["sin_datos"]["cuenta"]["efectivo"])

    def test_si_aprender_falla_el_turno_sigue(s):
        with mock.patch.object(P, "paso", side_effect=ZeroDivisionError): c = s.corre()
        s.assertTrue(c["posiciones"]); s.assertTrue(A.leer("salud.json")["ok"])

    def test_exige_tiempo_y_que_no_sea_suerte(s):
        r = random.Random(1); igual = lambda: {"dias": [[str(i), 200, 200] for i in range(90)]}
        v, d = 200.0, []
        for i in range(90): d.append([str(i), 200, v]); v *= 1 + .002 + r.gauss(0, .003)
        e = {"copias": {n: igual() for n in P.COPIAS}}; s.assertIsNone(P.revisar(e, 0)); e["copias"]["lenta"]["dias"] = d; s.assertEqual(P.revisar(e, 0), "lenta")
        e["copias"]["lenta"]["dias"] = d[:40]; s.assertIsNone(P.revisar(e, 0))      # gana, pero es poco tiempo

    def test_adopta_el_cambio_y_empieza_de_nuevo(s):
        s.corre(); e = A.leer("aprende.json"); v, d, r = 200.0, [], random.Random(1)
        for i in range(71): d.append([f"d{i}" if i < 70 else T.dia_ecuador(s.t + 86400), 200, v]); v *= 1 + .002 + r.gauss(0, .003)
        for x in e["copias"].values(): x["dias"] = [[k, 200, 200] for k, _, _ in d]
        e["copias"]["lenta"]["dias"] = d; A.guardar("aprende.json", e); s.corre(24)
        e = A.leer("aprende.json"); s.assertEqual(e["adoptado"], {"plazos": 1.5}); s.assertEqual(P.ajustada(CFG)["plazos"], 1.5); s.assertEqual(e["cambios"][0]["copia"], "lenta"); s.corre(1); s.assertEqual(set(A.leer("aprende.json")["copias"]), set(P.COPIAS))


class Contexto(unittest.TestCase):
    def test_revisa_lo_que_dice_la_ia(s):
        t = [{"fuente": "D", "t": 5, "titulo": "x"}]; b = {"numero": 0, "moneda": "SOL", "empuja": "baja", "grave": True, "texto": "Robo <b>grande</b>"}
        r = X.revisar({"noticias": [b, {**b, "numero": 7}, {**b, "moneda": "PEPE"}, {**b, "empuja": "compra"}]}, t, CFG["monedas"]); s.assertEqual(len(r), 1); s.assertEqual(r[0]["texto"], "Robo grande")

    def test_cuando_frena(s):
        g = lambda a, b: {"grandes": {"t": 100, "monedas": {"BTC": {"sube": a, "baja": b}}}}
        s.assertIn("9 de 10", X.frena("BTC", -1, g(9, 1), CFG, 200)); s.assertIsNone(X.frena("BTC", 1, g(9, 1), CFG, 200)); s.assertIsNone(X.frena("BTC", -1, g(6, 1), CFG, 200)); s.assertIsNone(X.frena("BTC", -1, g(9, 1), CFG, 100 + 9 * 3600)); s.assertIsNone(X.frena("BTC", -1, {}, CFG, 9))

    def test_usa_la_de_repuesto_si_la_principal_no_tiene_cupo(s):
        rss = b"<item><title>Hackean Solana</title><pubDate>Thu, 01 Jan 1970 00:00:50 GMT</pubDate></item>"; usadas = []
        def envia(modelo, llave, cuerpo):
            usadas.append(llave)
            if llave == "una": raise X.urllib.error.HTTPError("u", 429, "", {}, io.BytesIO(b""))
            return {"candidates": [{"content": {"parts": [{"text": json.dumps({"noticias": [{"numero": 0, "moneda": "SOL", "empuja": "baja", "grave": True, "texto": "Robo"}]})}]}}]}
        with mock.patch.dict(os.environ, {"GOOGLE_API_KEY": "una", "GEMINI_API_KEY_REPUESTO": "dos"}), contextlib.redirect_stderr(io.StringIO()):
            r = X.noticias(100, CFG, envia, lambda u: rss, lambda _: None)
        s.assertEqual(usadas, ["una", "dos"]); s.assertEqual(r[0]["moneda"], "SOL")


class Fuentes(unittest.TestCase):
    def test_rellena_huecos_chicos_y_rechaza_grandes(s):
        hasta, quita = T0, {T0 - 5 * VELA}
        pedir = lambda u: [[t, 1, 1, 1, 7.0] for t in range(T0 - 400 * VELA, T0 + 1, VELA) if t not in quita]
        s.assertEqual(F.historia("X", hasta, 50, pedir, lambda _: None), [7.0] * 200)
        quita = {T0 - i * VELA for i in range(5, 20)}
        with s.assertRaises(ValueError): F.historia("X", hasta, 50, pedir, lambda _: None)
        quita = {T0}
        with s.assertRaises(ValueError): F.historia("X", hasta, 50, pedir, lambda _: None)

    def test_sin_un_minuto_entero_no_pregunta(s):
        s.assertEqual(F.minutos("BTC", 1000, 1050, None), [])

    def test_descarta_precios_raros(s):
        r = [{"universe": [{"name": "BTC", "szDecimals": 5}, {"name": "ETH", "szDecimals": 4}]}, [{"midPx": "100", "markPx": "100", "impactPxs": ["99.9", "100.1"]}, {"midPx": "10", "markPx": "10", "impactPxs": ["9", "11"]}]]
        s.assertEqual(list(F.ahora(["BTC", "ETH"], lambda *_: r)), ["BTC"])


class Avisos(unittest.TestCase):
    def cuenta(s):
        c = Q.nueva(0, 200); Q.mover(c, "BTC", -.001, 50000, 0, 100); c["posiciones"]["BTC"]["precio"] = 49000
        c["historia"], c["revisado"] = [[T0 + 11 * 3600, 200, 1], [T0 + 12 * 3600 + 420, 201, 1]], T0 + 12 * 3600 + 420
        return c

    def test_abre_y_cierra(s):
        c = s.cuenta(); s.assertIn("Abrí Bitcoin, a que baja: $50,00", aviso.de_ordenes(c, 100)[0]); s.assertEqual(aviso.de_ordenes(c, 99), [])
        Q.mover(c, "BTC", .001, 49000, 0, 200); s.assertIn("Cerré Bitcoin: +$1,00", aviso.de_ordenes(c, 200)[0])

    def test_diario_una_vez_a_las_ocho(s):
        c = s.cuenta(); s.assertEqual(aviso.toca_diario(c, c["revisado"]), T0 + 13 * 3600); c["historia"].append([T0 + 13 * 3600, 201, 1]); s.assertIsNone(aviso.toca_diario(c, T0 + 13 * 3600))
        s.assertIn("1 (0 a que sube, 1 a que baja), con $49,00 en juego", aviso.diario(c))

    def test_el_canal_no_se_imprime(s):
        def falla(q, timeout): raise OSError("canal-secreto")
        o = io.StringIO()
        with contextlib.redirect_stderr(o), contextlib.redirect_stdout(o): s.assertFalse(aviso.enviar("x", "canal-secreto", abrir=falla, dormir=lambda _: None))
        s.assertNotIn("canal-secreto", o.getvalue())

    def test_una_falla_sola_no_molesta(s):
        c = s.cuenta(); s.assertEqual(aviso.juntar(c, {"ok": False, "seguidas": 1}), []); s.assertEqual(len(aviso.juntar(c, {"ok": False, "seguidas": 3})), 1)


if __name__ == "__main__":
    unittest.main()
