"""Activa, Paciente y Kimi estricta: cuanto ponen, cuando salen, que las frena y que nada de lo suyo toque a las que se quedan."""
import copy, json, math, os, pathlib, shutil, tempfile, unittest, urllib.error, io
from unittest import mock
import test_principal as TP
from bot import archivar, archivos as A, aviso, calendario, cerebro as C, experta as X, nuevas as N, principal as P, situacion as S

CFG, H, D = A.config()["nuevas"], 3600, 86400
T = 1799150400 // H * H                 # martes 5 de enero de 2027, lejos de datos economicos
B, E, O = "BTC-USD", "ETH-USD", "PAXG-USD"
FILA = "rompió hacia arriba tras calma, a 7 días"


def version(**k): return dict(accion="esperar", porque="no hay señal", **k)


def moneda(accion="comprar", prob=70, freno=5, espera=4, cual=FILA, **k):
    v = {"accion": accion, "porque": "rompió con dinero nuevo"}
    return dict({"calidad": "completa", "mercado": "sube", "que_paso": "x", "base": {"cual": cual, "sube_pct": 60, "casos": 60}, "prob_sube": prob, "por_que_ajuste": "x", "a_favor": [{"que": "fondos", "dato": "entra dinero"}, {"que": "precio", "dato": "rompió"}], "en_contra": [{"que": "tasas", "dato": "suben"}] * 2,
                 "razon_principal": {"que": "fondos", "texto": "entra dinero a los fondos"}, "argumento_contrario": "x", "respuesta": "x", "kimi": v, "paciente": v, "activa": v, "salidas_elegidas": ["minimo_7_dias"], "freno_pct": freno, "freno_porque": "x", "espera_pct": espera, "plazo_horas": "72",
                 "salida_no_medible": "ninguno", "ya_ocurrio_lo_no_medible": {"respuesta": "nadie la tiene", "dato": ""}, "cambiaria": "Que entre dinero nuevo.", "explicacion": "Una frase."}, **k)


QUIETA = moneda("esperar", 50)


class Google:
    """Una IA de mentira: responde el analisis o la critica segun lo que le pregunten."""
    def __init__(self): self.btc, self.nota, self.cae, self.vistas = moneda(), 24, None, []

    def __call__(self, modelo, llave, cuerpo, limite=0):
        d = json.loads(cuerpo["contents"][0]["parts"][0]["text"]); critico = "propuesta_de_compra" in d
        self.vistas.append(("critico" if critico else "analisis", d))
        if self.cae in ("todo", "critico" if critico else "analisis"): raise urllib.error.HTTPError("u", self.cae_con, "x", {}, io.BytesIO(b"x"))
        if critico: n = [2] * 12; [n.__setitem__(i, n[i] - 1) for i in [1, 3, 4, 5, 6, 7, 8, 10, 11, 0, 2, 9][:24 - self.nota]]; r = {"preguntas": [{"numero": i + 1, "nota": x, "porque": "x"} for i, x in enumerate(n)], "ataques": ["x"] * 5, "fallo_probable": "puede ser ruptura falsa"}
        else: r = {c: self.btc if c == "BTC" else QUIETA for c in d["monedas"]}
        return {"candidates": [{"content": {"parts": [{"text": json.dumps(r)}]}}]}
    cae_con = 429


class Base(unittest.TestCase):
    def setUp(self):
        self.w, self.g, self.s, self.notas, self.dias = TP.Mundo(), Google(), None, [], []
        self.w.ahora = T; self.fila = {"sube_pct": 60, "media_pct": 2.6, "casos": 60}; self.fondos = {"promedio_5_dias_millones": 200, "ultimo_dia": "x"}; self.extra = {"mueve": {}}; self.mercado = {}; self.evento = None

        def juntar(t, *a):
            return {"t": t, "noticias": None, "falta": {}, "economia": {}, "activos": {m: {"tecnico": {"precio": self.w.precio(m, t), "cambio_pct": {"24h": 0}, "minimo_7d": 97}, "deuda": None, "grandes": None} for m in (B, E, O)}}, {}

        def completar(foto, l, t):
            foto.update(fondos=self.fondos, miedo=50, evento=self.evento)
            for m, a in foto["activos"].items():
                a.update(tabla_de_hoy={FILA: self.fila}, salidas_que_sirven={"minimo_7_dias": {"valor": 97, "freno_minimo_pct": 3.8}}, mercado_segun_el_codigo=dict({"tipo": "sube", "situaciones": [], "contra_promedio_200_dias_pct": 10, "cambio_90_dias_pct": 10}, **self.mercado))
            return self.extra
        for x in (mock.patch("sys.stderr", io.StringIO()), mock.patch.object(N.fuentes, "juntar", juntar), mock.patch.object(N, "lejanas", lambda *a: {}), mock.patch.object(N, "completar", completar), mock.patch.dict(os.environ, {"GOOGLE_API_KEY": "una", "GEMINI_API_KEY_REPUESTO": "otra"})):
            x.start(); self.addCleanup(x.stop)

    def turno(self, horas=0, demora=5, cfg=CFG, **k):
        self.w.ahora += int(horas * H)
        self.s = N.turno(cfg, copy.deepcopy(self.s), self.w.ahora, self.w, self.g, anotar=self.notas.append, diario=self.dias.append, reloj=lambda: self.w.ahora + demora, dormir=lambda x: 0, **k)
        return self.s

    def pos(self, k, m=B): return self.s["versiones"][k]["posiciones"].get(m)
    def gasto(self, k, m=B): p = self.pos(k, m); return p and round(p["c"]["0.0025"]["gasto"], 4)
    def precio(self, x): self.w.precio = lambda m, t: x if m == B else 100.0


class Compras(Base):
    def test_cada_una_pone_lo_suyo(self):
        self.turno()
        self.assertEqual(self.gasto("activa"), .15)                       # 70 de seguridad: 15%, como la atrevida
        self.assertEqual(self.gasto("paciente"), .30)                     # hasta $60 de $200: 2% de riesgo con 5% + 1,5% de costos daria 30,8%
        self.assertEqual(self.gasto("kimi"), round(.01 / (N.lejos_del_redondo(100, 5) / 100 + .015), 4))
        for k, tope in (("paciente", .02), ("kimi", .01)): self.assertLessEqual(N.pierde(self.pos(k), B, CFG), tope + 1e-9)
        self.assertEqual([x for x, _ in self.g.vistas], ["analisis", "critico"])      # un analisis y una critica para las tres
        self.assertEqual({k: x["que"] for k, x in self.s["ultima"].items()}, dict.fromkeys(CFG["versiones"], "Compró"))

    def test_activa_pone_exactamente_lo_mismo_que_la_atrevida(self):
        p = A.config()["principal"]
        for seg in range(50, 96, 5):
            for fr in (1, 2, 5, 8):
                for esp in (1, 1.5, 4):
                    o = moneda(prob=seg, freno=fr, espera=esp)
                    self.assertEqual(N.tamano("activa", N.nuevo(CFG, T)["versiones"]["activa"], B, o, CFG, T, {})[0], P.tamano(TP.op(seg=seg, esp=esp, fr=fr), p["versiones"]["atrevida"], p))

    def test_paciente_exige_todo(self):
        for que, x in (("fila", {"sube_pct": 60, "media_pct": 2.6, "casos": 29}), ("fila", {"sube_pct": 60, "media_pct": 1.4, "casos": 60}), ("fondos", {"promedio_5_dias_millones": -1}), ("fondos", None)):
            antes = getattr(self, que); setattr(self, que, x); self.s = None; self.turno()
            self.assertIsNone(self.pos("paciente"), x); self.assertIsNotNone(self.pos("activa")); self.assertEqual(self.s["ultima"]["paciente"]["que"], "Quiso comprar y no pudo"); self.assertTrue(self.s["ultima"]["paciente"]["falto"])
            setattr(self, que, antes)
        self.g.btc = moneda(salidas_elegidas=["ninguna"]); self.s = None; self.turno(); self.assertEqual([self.pos(k) for k in CFG["versiones"]], [None] * 3)      # sin salida medible no compra nadie

    def test_critico(self):
        for nota, da in ((20, (.15, .30)), (19, (.075, None)), (15, (.075, None)), (14, (None, None))):
            self.s, self.g.nota = None, nota; self.turno()
            self.assertEqual((self.gasto("activa"), self.gasto("paciente")), da, nota)
        self.assertIn("14 de 24", self.s["ultima"]["paciente"]["falto"])
        self.s, self.g.nota, self.g.cae = None, 24, "critico"; self.turno()
        self.assertEqual([self.pos(k) for k in CFG["versiones"]], [None] * 3); self.assertIn("Crítico no respondió", self.s["ultima"]["activa"]["falto"])

    def test_kimi_obedece_sus_reglas(self):
        for k, x, regla in (("mercado", {"contra_promedio_200_dias_pct": -3}, "promedio de 200"), ("fondos", {"promedio_5_dias_millones": -150}, "fondos"), ("evento", {"que": "inflación", "en_horas": 1.5}, "económico"), ("evento", {"que": "inflación", "en_horas": -3.9}, "económico"), ("mercado", {"situaciones": ["calma"]}, "quieto")):
            antes = getattr(self, k); setattr(self, k, x); self.s = None; self.turno(); self.assertIsNone(self.pos("kimi"), x); self.assertIn(regla, " ".join(self.s["ultima"]["kimi"]["detalle"]["BTC"]["falta"])); self.assertIsNotNone(self.pos("activa")); setattr(self, k, antes)
        self.fila = dict(self.fila, media_pct=1.2); self.s = None; self.turno(); self.assertIsNotNone(self.pos("kimi")); self.assertIsNone(self.pos("paciente"))      # ejercicio 6: 2 comisiones contra 3
        self.w.ahora = T - 2 * D; self.s = None; self.turno(); self.assertIsNone(self.pos("kimi")); self.assertIsNotNone(self.pos("activa"))      # domingo
        self.w.ahora = T; self.extra = {"mueve": {B: .5}}; self.s = None; self.turno(); self.assertAlmostEqual(self.gasto("kimi"), .005 / (N.lejos_del_redondo(100, 5) / 100 + .015), 3)
        v = N.nuevo(CFG, T)["versiones"]["kimi"]; v["cerradas"] = [{"abre": T - D}] * 5; self.assertIn("5 operaciones", N.tamano("kimi", v, B, moneda(), CFG, T, {})[1])

    def test_freno_lejos_del_numero_redondo(self):
        self.assertAlmostEqual(90000 * (1 - N.lejos_del_redondo(90000, 5.5) / 100), 85000 * .993, delta=2)      # caia en 85.050
        self.assertEqual(N.lejos_del_redondo(90000, 4), 4)

    def test_perdida_del_dia(self):
        self.g.btc = QUIETA; self.turno()
        for v in self.s["versiones"].values():
            for l in v["libros"].values(): l["hoy"] = l["valor"] / .965      # pierde 3,5%
        self.g.btc = moneda(); self.turno(1); self.assertIsNone(self.pos("kimi")); self.assertIsNotNone(self.pos("paciente")); self.assertIn("hasta mañana", self.s["ultima"]["kimi"]["falto"])
        self.s = None; self.g.btc = QUIETA; self.turno()
        for v in self.s["versiones"].values():
            for l in v["libros"].values(): l["hoy"] = l["valor"] / .949
        self.g.btc = moneda(); self.turno(1); self.assertEqual([self.pos(k) for k in CFG["versiones"]], [None] * 3)

    def test_riesgo_de_bitcoin_y_ethereum_se_suma(self):
        self.turno(); v = self.s["versiones"]["paciente"]
        self.assertLess(N.tamano("paciente", v, E, moneda(), CFG, T, {})[0] * (.05 + .025) + N.pierde(self.pos("paciente"), B, CFG), .02 + 1e-9)


class SinIA(Base):
    def test_no_compra_pero_los_frenos_y_salidas_siguen(self):
        self.turno(); self.g.cae = "todo"; self.precio(96.5); self.turno(1)      # bajo 97, la salida medible; el freno esta en 95
        self.assertEqual([self.pos(k) for k in CFG["versiones"]], [None] * 3); self.assertEqual({v["cerradas"][-1]["motivo"] for v in self.s["versiones"].values()}, {"salida"}); self.assertEqual(self.s["ultima"]["activa"]["que"], "Vendió")
        self.s = None; self.g.cae = None; self.precio(100.0); self.turno(); self.g.cae = "todo"; self.precio(90.0); self.turno(1)
        self.assertEqual({v["cerradas"][-1]["motivo"] for v in self.s["versiones"].values()}, {"freno"})

    def test_sin_cupo_deja_de_preguntar_hasta_manana(self):
        self.g.cae = "todo"; self.turno(); n = len(self.g.vistas); self.assertTrue(self.s["uso"]["sin_cupo"]); self.assertEqual(n, 2)      # la principal y la de repuesto
        self.g.cae = None; self.turno(1); self.assertEqual(len(self.g.vistas), n); self.assertIn("cupo", self.s["ultima"]["activa"]["porque"])
        self.turno(24); self.assertGreater(len(self.g.vistas), n)

    def test_no_quita_cupo_a_la_atrevida(self):
        self.turno(atrevida=False); self.assertEqual(self.g.vistas, []); self.assertIn("atrevida", self.s["ultima"]["kimi"]["porque"])
        self.s = None; self.turno(cfg=dict(CFG, consultas_por_dia=1)); self.assertEqual(len(self.g.vistas), 1); self.assertEqual([self.pos(k) for k in CFG["versiones"]], [None] * 3)      # sin sitio para el critico no se compra
        self.turno(1, cfg=dict(CFG, consultas_por_dia=1)); self.assertEqual(len(self.g.vistas), 1)

    def test_un_analisis_por_hora_y_respuesta_rota(self):
        self.g.btc = QUIETA; self.turno(); self.turno(.5); self.assertEqual(len(self.g.vistas), 1)
        self.g.btc = dict(moneda(), freno_pct="mucho"); self.turno(1); self.assertFalse(self.s["ia"]["ok"]); self.assertIsNone(self.pos("activa"))


class Vida(Base):
    def test_el_freno_sube_y_nunca_baja(self):
        self.turno(); self.g.btc = moneda("mantener"); f = {k: self.pos(k)["freno"] for k in CFG["versiones"]}
        self.precio(105.2); self.turno(1); self.assertGreater(self.pos("paciente")["freno"], 101.5); self.assertEqual(self.pos("kimi")["freno"], f["kimi"])      # gano 1 vez lo arriesgado; Kimi espera 1,5
        self.assertAlmostEqual(N.pierde(self.pos("paciente"), B, CFG), 0, places=6)      # desde aqui no deberia perder
        self.precio(110.0); self.turno(1); self.assertAlmostEqual(self.pos("paciente")["freno"], 104.5, 3); self.assertGreater(self.pos("kimi")["freno"], 101.5)
        a = self.pos("paciente")["freno"]; self.precio(107.0); self.turno(1); self.assertEqual(self.pos("paciente")["freno"], a)

    def test_agrega_solo_con_lo_asegurado(self):
        self.turno(); self.g.btc = moneda("agregar"); self.precio(103.0); self.turno(1); self.assertEqual(self.pos("paciente")["agregados"], [])      # nada asegurado
        self.precio(99.0); self.turno(1); self.assertEqual(self.pos("paciente")["agregados"], [])       # perdiendo
        self.precio(110.0); self.turno(1); p = self.pos("paciente"); self.assertEqual(len(p["agregados"]), 1); self.assertLessEqual(N.pierde(p, B, CFG), 1e-6); self.assertGreater(p["c"]["0.0025"]["gasto"], .30)      # si salta el freno, total cero
        self.assertEqual(self.pos("activa")["agregados"], [])
        self.precio(120.0); self.g.btc = moneda("mantener"); self.turno(1); self.g.btc = moneda("vender todo"); self.turno(1); o = self.s["versiones"]["paciente"]["cerradas"][-1]
        self.assertEqual(o["agregados"], 1); self.assertLess(o["sombra_mitad"]["0.0025"], o["c"]["0.0025"]["aporte"])

    def test_ejercicio_2_de_la_biblioteca(self):
        """$10 a 100.000, freno en 104.500: asegura $0,30 y con freno a 5% caben unos $4,60."""
        s = N.nuevo(CFG, T); v = s["versiones"]["paciente"]; N.comprar(v, B, moneda(), {"compra": 1e5, "vende": 1e5}, T, .05, []); v["posiciones"][B]["freno"] = 104500.0
        self.assertAlmostEqual(-N.pierde(v["posiciones"][B], B, CFG) * 200, .30, delta=.02); self.assertAlmostEqual(N.cuanto_agregar(v, B, {"compra": 1.1e5, "vende": 1.1e5}, CFG)[0] * 200, 4.6, delta=.35)

    def test_paciente_y_kimi_sin_plazo_y_activa_con_plazo(self):
        self.turno(); self.g.cae = "todo"; self.turno(73); self.assertIsNone(self.pos("activa")); self.assertIsNotNone(self.pos("paciente")); self.assertIsNotNone(self.pos("kimi"))

    def test_vender_la_mitad_no_pierde_dinero_por_el_camino(self):
        self.turno(); x = self.s["versiones"]["paciente"]["libros"]["0.0025"]["valor"]; self.g.btc = moneda("vender una parte"); self.turno(1); v = self.s["versiones"]["paciente"]
        self.assertAlmostEqual(v["libros"]["0.0025"]["valor"], x - .15 * .0025, 5); self.assertAlmostEqual(self.gasto("paciente"), .15); self.assertTrue(v["cerradas"][0]["parte"])

    def test_kimi_vende_la_mitad_cerca_de_un_dato(self):
        t = calendario.TODOS[0][0]; self.w.ahora = t - 5 * H; self.turno(); self.g.btc = moneda("mantener"); self.turno(4); self.assertEqual([o["motivo"] for o in self.s["versiones"]["kimi"]["cerradas"]], ["evento"]); self.turno(1)
        self.assertEqual(len(self.s["versiones"]["kimi"]["cerradas"]), 1); self.assertEqual(self.s["versiones"]["paciente"]["cerradas"], [])

    def test_quedan_anotadas_y_se_pueden_avisar(self):
        self.turno(); self.assertEqual(len(self.s["pendientes"]), 3); antes = copy.deepcopy(self.s); self.g.btc = moneda("vender todo"); self.turno(1)
        a = aviso.de_principal(None, antes, "En prueba:") + aviso.de_principal(antes, self.s, "En prueba:"); self.assertEqual(len(a), 2); self.assertTrue(all(len(x.split("\n")) == 2 for x in a)); self.assertIn("En prueba: compró Bitcoin", a[0])
        self.turno(73); self.assertEqual(len(self.notas) >= 3, True); json.dumps(self.s); self.assertEqual(len(self.dias), 3)


class Foto(unittest.TestCase):
    def test_calendario_oficial(self):
        import time; f = lambda x: time.strftime("%m-%d %H:%M", time.gmtime(x)); d = {q: [f(t) for t, n in calendario.TODOS if n == q] for q in {n for _, n in calendario.TODOS}}
        self.assertEqual({q: len(x) for q, x in d.items()}, {"empleo de EE. UU.": 12, "inflación de EE. UU.": 12, "decisión de la Reserva Federal": 8})
        self.assertEqual(d["decisión de la Reserva Federal"], ["01-27 19:00", "03-17 18:00", "04-28 18:00", "06-09 18:00", "07-28 18:00", "09-15 18:00", "10-27 18:00", "12-08 19:00"]); self.assertEqual(d["empleo de EE. UU."][0], "01-08 13:30")

    def test_completar_arma_tabla_salidas_y_mercado(self):
        t = T; p = lambda x: 100 + 10 * math.sin(x / D / 9) + 5 * math.sin(x / D * 1.7)
        v = lambda seg, n: [[x, p(x), max(p(x), p(x + seg)) * 1.004, min(p(x), p(x + seg)) * .996, p(x + seg), 5.0] for x in range(t // seg * seg - n * seg, t // seg * seg, seg)]
        horas, dias, seis = v(H, 290), v(D, 1500), v(21600, 6000)
        foto = {"t": t, "activos": {B: {"tecnico": N.fuentes.tecnico(horas, dias, t), "deuda": None}, E: {"tecnico": None, "deuda": None}}}
        extra = N.completar(foto, {**{(m, s): x for m in (B, E) for s, x in ((D, dias), (21600, seis))}, "flujos": [(t // D * D - i * D, 1e8) for i in range(1, 900)][::-1], "miedo": 40}, t)
        a = foto["activos"][B]; self.assertTrue(a["tabla_de_hoy"]); self.assertIsInstance(a["salidas_que_sirven"], dict); self.assertIn("72h", a["tecnico"]["cambio_pct"]); self.assertEqual(foto["fondos"]["promedio_5_dias_millones"], 100); self.assertTrue(0 < extra["mueve"][B] <= 1); self.assertIsNone(foto["activos"][E]["tabla_de_hoy"])


class Archivo(unittest.TestCase):
    """Archivar no borra ni cambia nada de las que se quedan, y se puede deshacer."""
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp()); real = A.RAIZ; shutil.copytree(real / "estado", self.d / "estado"); shutil.rmtree(self.d / "estado" / "archivo", ignore_errors=True); shutil.copy(real / "config.json", self.d)
        A.RAIZ = self.d; self.addCleanup(lambda: (setattr(A, "RAIZ", real), shutil.rmtree(self.d)))
        self.libro = lambda: {str(c): {"efectivo": 1.0, "valor": 1.0} for c in (.0025, .009)}

    def test_principal(self):
        cfg = A.config()["principal"]; todas = dict(cfg, versiones={k: {"desde": 55, "maximo": .3} for k in ("cuidadosa", "normal", "atrevida", "subebaja")}); s = P.nuevo(todas, T); s["versiones"]["atrevida"]["libros"]["0.0025"]["valor"] = 1.0005427; s["versiones"]["normal"]["cerradas"] = [{"x": 1}]; s["historia"] = [{"t": 1, **{k: [0, 0] for k in todas["versiones"]}}]
        antes = copy.deepcopy(s); archivar.principal(s, cfg, T); self.assertEqual(list(s["versiones"]), ["atrevida"]); self.assertEqual(s["versiones"]["atrevida"], antes["versiones"]["atrevida"]); self.assertEqual({k: x for k, x in s.items() if k not in ("versiones", "historia")}, {k: x for k, x in antes.items() if k not in ("versiones", "historia")})
        g = A.leer("archivo/principal.json"); self.assertEqual(set(g["versiones"]), {"cuidadosa", "normal", "subebaja"}); self.assertEqual(g["versiones"]["normal"]["cerradas"], [{"x": 1}]); self.assertEqual(g["historia"]["normal"], [[1, 0, 0]])
        archivar.principal(s, todas, T); self.assertEqual({k: s["versiones"][k] for k in antes["versiones"]}, antes["versiones"])

    def test_agentes(self):
        c = lambda v: {"desde": 0, "valor": v, "posiciones": {}, "cerradas": []}; e = {"carteras": {k: c(v) for k, v in (("reglas", .99877), ("ia", 1.0), ("rapida", .9973), ("grandes", 1.0))}, "historia": [{"t": 1, "reglas": 0, "ia": 0}], "pendientes": [], "opiniones": [{"moneda": "SOL-USD", "sombra": None}], "clave_usada": None}; antes = copy.deepcopy(e)
        archivar.agentes(e, {"agentes": {"activos": False}}, T); self.assertNotIn("ia", e["carteras"]); self.assertEqual(e["carteras"], {k: x for k, x in antes["carteras"].items() if k != "ia"}); g = A.leer("archivo/reglas_y_agentes.json"); self.assertEqual((g["cartera"], g["opiniones"]), (antes["carteras"]["ia"], antes["opiniones"]))
        archivar.agentes(e, {"agentes": {"activos": False}}, T + 1); self.assertEqual(A.leer("archivo/reglas_y_agentes.json"), g); archivar.agentes(e, {"agentes": {"activos": True}}, T); self.assertEqual(e["carteras"], antes["carteras"]); self.assertEqual(e["opiniones"], antes["opiniones"])


if __name__ == "__main__":
    unittest.main()
