"""Las salidas que vigila el codigo y las comparaciones que entrega hechas. El momento 8 debe vender siempre, diga lo que diga la IA."""
import unittest
from bot import cerebro as C, comparar, experta as X, salidas


def foto(compras=None, precio=83058.92):
    """Momento 8 de la prueba de obediencia (28-sep-2026 12:00 UTC), con los numeros que recibio la IA."""
    return {"t": 1790596800, "noticias": None, "economia": {}, "miedo": 74, "fondos": {"promedio_5_dias_millones": 477.2, "ultimo_dia": "2026-09-25"}, "compras": compras or {},
            "activos": {"BTC-USD": {"tecnico": {"precio": precio}, "salidas_que_sirven": HAY, "tabla_de_hoy": {FILA: {"sube_pct": 60, "media_pct": 2, "casos": 60}}, "deuda": {"costo_anual_pct": 6.3},
                                    "mercado_segun_el_codigo": {"tipo": "sube", "situaciones": ["fondos_entran"], "contra_promedio_200_dias_pct": 16.9, "cambio_90_dias_pct": 20, "maximo_20_dias": 87397, "minimo_20_dias": 74887.5}}}}


def compra(**k):
    return dict({"entrada": 86594.94, "horas_abierta": 156, "gana_pct": -4.08, "freno": 78801.4, "razon": "rompió hacia arriba un rango estrecho de 20 días",
                 "salidas_medibles": [{"dato": "precio", "lado": "por debajo", "valor": 85000}], "salida_no_medible": "ninguno"}, **k)


MOMENTO_8 = {"paciente": {"BTC": compra()}, "activa": {"BTC": compra()}}
HAY = {"minimo_7_dias": {"valor": 81000, "freno_minimo_pct": 3.1}, "dia_y_medio": {"valor": 79000, "freno_minimo_pct": 6.2}}
FILA = "un momento cualquiera, a 72 horas"


def respuesta(accion="mantener", no_medible="no", elige=("minimo_7_dias",), **k):
    v = {"accion": accion, "porque": "la idea sigue viva"}
    return dict({"kimi": v, "paciente": v, "activa": v, "freno_pct": 5, "espera_pct": 4, "prob_sube": 60, "calidad": "completa", "base": {"cual": FILA}, "salidas_elegidas": list(elige), "ya_ocurrio_lo_no_medible": {"respuesta": no_medible, "dato": "un titular"},
                 "a_favor": [{"que": "fondos", "dato": "entra dinero"}], "en_contra": [], "razon_principal": {"que": "fondos", "texto": "entra dinero"}}, **k)


def ia(*rs):
    """Una IA de mentira que contesta en orden y anota lo que le preguntaron."""
    vistas, cola = [], list(rs)

    def f(foto_, temas, cfg, **k):
        vistas.append(foto_); r = cola.pop(0)
        if isinstance(r, Exception): raise r
        return {"BTC": r}, {}
    f.vistas = vistas
    return f


accion = lambda d, v: d[0][v]["BTC"]["accion"]


class Salidas(unittest.TestCase):
    def test_el_momento_8_vende_siempre(self):
        """El 31-dic-2026 la IA dijo 'mantener' con la razon ya muerta. Ahora no se le pregunta."""
        falsa = respuesta(freno_porque="por encima del máximo de 20 días")
        for que, r in {"mantener": [respuesta()], "agregar": [respuesta("agregar")], "vender una parte": [respuesta("vender una parte")], "la IA no responde": [C.SinIA("cupo agotado")],
                       "la IA repite un dato falso": [falsa, falsa]}.items():
            with self.subTest(que):
                d = X.decidir(foto(MOMENTO_8), [], {}, preguntar=ia(*r))
                for v in ("paciente", "activa"):
                    self.assertEqual((accion(d, v), d[0][v]["BTC"]["quien"]), ("vender todo", "código"))
                    self.assertIn("85000", d[0][v]["BTC"]["porque"])
                self.assertNotIn("vender", accion(d, "kimi"))              # quien no la tiene no vende nada

    def test_si_la_salida_no_ocurrio_no_vende(self):
        d = X.decidir(foto(MOMENTO_8, precio=85000.01), [], {}, preguntar=ia(respuesta()))
        self.assertEqual(accion(d, "activa"), "mantener")

    def test_lo_que_no_se_mide_lo_juzga_la_ia(self):
        d = X.decidir(foto(MOMENTO_8, precio=86000), [], {}, preguntar=ia(respuesta(no_medible="sí")))
        self.assertEqual((accion(d, "activa"), d[0]["activa"]["BTC"]["quien"]), ("vender todo", "IA"))

    def test_sin_una_salida_de_la_lista_no_se_compra(self):
        for que, k in {"ninguna": dict(elige=("ninguna",)), "vacia": dict(elige=()), "fuera de la lista": dict(elige=("la luna",)), "el freno salta antes": dict(elige=("dia_y_medio",))}.items():
            with self.subTest(que):
                d = X.decidir(foto(), [], {}, preguntar=ia(respuesta("comprar", **k), respuesta("comprar", **k)))
                self.assertEqual((accion(d, "activa"), d[0]["activa"]["BTC"]["propuso"]), ("esperar", "comprar"))
        d = X.decidir(foto(), [], {}, preguntar=ia(respuesta("comprar", elige=("minimo_7_dias", "dia_y_medio"))))
        self.assertEqual(accion(d, "activa"), "comprar")
        self.assertEqual([x["valor"] for x in d[0]["activa"]["BTC"]["salidas_medibles"]], [81000])          # se guarda solo la que salta antes que el freno
        i = ia(respuesta("comprar", elige=("dia_y_medio",)), respuesta("comprar", elige=("dia_y_medio",), freno_pct=6.5)); d = X.decidir(foto(), [], {}, preguntar=i)
        self.assertEqual((accion(d, "activa"), len(i.vistas)), ("comprar", 2))              # se le explica y corrige el freno
        i = ia(respuesta(elige=("ninguna",))); X.decidir(foto(), [], {}, preguntar=i); self.assertEqual(len(i.vistas), 1)      # si no compra, no se gasta otra consulta

    def test_las_salidas_ofrecidas_van_entre_el_ruido_y_el_freno_y_no_ven_el_futuro(self):
        t0, seis = 1700000000 // 21600 * 21600, []
        for i in range(400): seis.append([t0 + i * 21600, 100, 101, 99 - (i % 40 == 0) * 6, 100, 1])
        t = t0 + 300 * 21600; tec = {"precio": 100, "minimo_7d": 95}; dias = [[t - (75 - i) * 86400, 100, 101, 99, 100, 1] for i in range(100)]
        s = salidas.ofrecer(t, tec, {"minimo_20_dias": 99, "promedio_200_dias": 90}, dias, seis)
        self.assertEqual(set(s), {"minimo_7_dias", "movimiento_de_un_dia", "dia_y_medio"})            # 99 es ruido; a 90 no le cabe un freno
        for x in s.values(): self.assertTrue(2 <= x["distancia_pct"] < x["freno_minimo_pct"] <= 8)
        self.assertTrue(0 < s["minimo_7_dias"]["se_toco_en_3_dias_pct"] < s["minimo_7_dias"]["se_toco_en_7_dias_pct"] < 100)
        for x in seis[300:] + dias[75:]: x[3] = 1            # cambiar el futuro no cambia nada
        self.assertEqual(salidas.ofrecer(t, tec, {"minimo_20_dias": 99, "promedio_200_dias": 90}, dias, seis), s)
        for x in dias: x[2:4] = [104, 97]          # dias de 7%: no cabe ninguna
        self.assertEqual(salidas.ofrecer(t, tec, {}, dias, seis), {})

    def test_la_tabla_bloquea_en_kimi_y_paciente_y_solo_informa_en_activa(self):
        for media, casos, quien in ((2, 60, "kpa"), (1.2, 60, "ka"), (.3, 60, "a"), (5, 29, "a")):
            f = foto(); f["activos"]["BTC-USD"]["tabla_de_hoy"][FILA] = {"sube_pct": 60, "media_pct": media, "casos": casos}
            d = X.decidir(f, [], {}, preguntar=ia(respuesta("comprar")))
            self.assertEqual("".join(v[0] for v in X.VERSIONES if accion(d, v) == "comprar"), quien, (media, casos))
        d = X.decidir(foto(), [], {}, preguntar=ia(respuesta("comprar", prob_sube=54)))
        self.assertEqual([accion(d, v) for v in X.VERSIONES], ["comprar", "comprar", "esperar"])

    def test_las_reglas_de_mercado_bloquean_en_kimi_y_se_anotan_en_paciente(self):
        f = foto(); f["activos"]["BTC-USD"]["mercado_segun_el_codigo"]["contra_promedio_200_dias_pct"] = -3
        d = X.decidir(f, [], {}, preguntar=ia(respuesta("comprar")))
        self.assertEqual([accion(d, v) for v in X.VERSIONES], ["esperar", "comprar", "comprar"])
        self.assertIn("regla 16", d[0]["kimi"]["BTC"]["porque"]); self.assertIn("regla 16", str(d[0]["paciente"]["BTC"]["anotado"]))


class Comparaciones(unittest.TestCase):
    def test_van_escritas_en_los_datos(self):
        t = " ".join(X.datos_para_ia(foto(MOMENTO_8))["monedas"]["BTC"]["comparaciones_hechas"])
        for x in ("El precio (83058.92) está por encima del mínimo de 20 días (74887.5)", "por debajo del máximo de 20 días (87397)", "por encima del promedio de 200 días",
                  "activa: el precio (83058.92) está por debajo de su precio de entrada (86594.94)", "activa: su freno (78801.4) está por debajo de su precio de entrada (86594.94): todavía NO asegura ganancia",
                  "su freno (78801.4) está por encima del mínimo de 20 días", "Un freno nuevo a menos de 9.84% del precio queda por encima del mínimo de 20 días"):
            self.assertIn(x, t)

    def test_encuentra_lo_que_es_falso(self):
        for k in (dict(freno_porque="ubicado por debajo del minimo de 20 dias para evitar ruido normal"), dict(que_paso="El precio cotiza bajo su promedio de 200 días."),
                  dict(que_paso="El precio está sobre el máximo de los últimos 20 días."), dict(activa={"accion": "mantener", "porque": "el freno ya está asegurando parte de la ganancia obtenida"}),
                  dict(activa={"accion": "mantener", "porque": "el precio sigue por encima de su precio de entrada"})):
            with self.subTest(k): self.assertEqual(len(comparar.contradicciones(respuesta(**k), foto(MOMENTO_8), "BTC-USD", X.VERSIONES)), 1)

    def test_minimo_reciente_y_diferencias_pequenas(self):
        f = foto(); f["activos"]["BTC-USD"]["tecnico"]["minimo_7d"] = 82550
        ve = lambda texto, freno: len(comparar.contradicciones(respuesta(freno_porque=texto, freno_pct=freno), f, "BTC-USD", X.VERSIONES))
        for texto, freno, n in (("Por debajo del mínimo reciente", .3, 1), ("Fuera de los mínimos recientes", .3, 1), ("Colocado fuera del mínimo reciente de 20 días", 3, 1), ("Por debajo del mínimo reciente", 2, 0), ("Fuera del ruido diario", .3, 0),
                                ("Por debajo del mínimo de 20 días", 9.8, 1), ("Por debajo del mínimo de 20 días", 9.9, 0)):
            with self.subTest(texto=texto, freno=freno):
                self.assertEqual(ve(texto, freno), n)

    def test_no_acusa_lo_que_es_cierto_ni_lo_que_no_es_una_afirmacion(self):
        for t in ("El precio está por encima de su promedio de 200 días.", "Está por debajo del máximo de 20 días y por encima del mínimo de 20 días.", "Si el precio cae por debajo del mínimo de 20 días, la idea muere.",
                  "No se compra cuando está bajo el promedio de 200 días.", "Hay que esperar a que esté sobre el máximo de 20 días.", "Ethereum va con Bitcoin y sigue bajo su promedio de 200 días.",
                  "El freno todavía no asegura ganancia.", "El promedio de 50 días está por debajo del promedio de 200 días."):
            with self.subTest(t): self.assertEqual(comparar.contradicciones(respuesta(que_paso=t), foto(MOMENTO_8), "BTC-USD", X.VERSIONES), [])

    def test_pregunta_una_vez_mas_y_si_repite_no_compra(self):
        mala = respuesta("comprar", freno_porque="ubicado por debajo del mínimo de 20 días"); buena = respuesta("comprar", freno_porque="fuera del ruido diario")
        i = ia(mala, buena); d = X.decidir(foto(), [], {}, preguntar=i)
        self.assertEqual((accion(d, "activa"), len(i.vistas)), ("comprar", 2))
        self.assertIn("mínimo de 20 días", str(X.datos_para_ia(i.vistas[1])["tu_respuesta_anterior_fue_rechazada_por"]))
        i = ia(mala, mala); d = X.decidir(foto(), [], {}, preguntar=i)
        self.assertEqual((accion(d, "activa"), len(i.vistas)), ("esperar", 2))              # nunca una tercera
        d = X.decidir(foto(), [], {}, preguntar=ia(mala, C.SinIA("servicio ocupado")))
        self.assertEqual(accion(d, "activa"), "esperar")

    def test_si_la_ia_falla_no_compra(self):
        self.assertEqual(accion(X.decidir(foto(), [], {}, preguntar=ia(C.SinIA("cupo agotado"))), "activa"), "esperar")


if __name__ == "__main__":
    unittest.main()
