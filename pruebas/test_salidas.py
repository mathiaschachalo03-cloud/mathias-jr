"""Las salidas que vigila el codigo y las comparaciones que entrega hechas. El momento 8 debe vender siempre, diga lo que diga la IA."""
import unittest
from bot import cerebro as C, comparar, experta as X, salidas


def foto(compras=None, precio=83058.92):
    """Momento 8 de la prueba de obediencia (28-sep-2026 12:00 UTC), con los numeros que recibio la IA."""
    return {"t": 1790596800, "noticias": None, "economia": {}, "miedo": 74, "fondos": {"promedio_5_dias_millones": 477.2, "ultimo_dia": "2026-09-25"}, "compras": compras or {},
            "activos": {"BTC-USD": {"tecnico": {"precio": precio}, "deuda": {"costo_anual_pct": 6.3},
                                    "mercado_segun_el_codigo": {"tipo": "sube", "situaciones": ["fondos_entran"], "contra_promedio_200_dias_pct": 16.9, "maximo_20_dias": 87397, "minimo_20_dias": 74887.5}}}}


def compra(**k):
    return dict({"entrada": 86594.94, "horas_abierta": 156, "gana_pct": -4.08, "freno": 78801.4, "razon": "rompió hacia arriba un rango estrecho de 20 días",
                 "salidas_medibles": [{"dato": "precio", "lado": "por debajo", "valor": 85000}], "salida_no_medible": "ninguno"}, **k)


MOMENTO_8 = {"paciente": {"BTC": compra()}, "activa": {"BTC": compra()}}
BUENA = [{"dato": "precio", "lado": "por debajo", "valor": 81000}]


def respuesta(accion="mantener", no_medible="no", medibles=BUENA, **k):
    v = {"accion": accion, "porque": "la idea sigue viva"}
    return dict({"kimi": v, "paciente": v, "activa": v, "freno_pct": 5, "salidas_medibles": medibles, "ya_ocurrio_lo_no_medible": {"respuesta": no_medible, "dato": "un titular"},
                 "a_favor": [], "en_contra": [], "razon_principal": {"que": "fondos", "texto": "entra dinero"}}, **k)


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

    def test_sin_salida_medible_que_sirva_no_se_compra(self):
        s = lambda dato, lado, valor: [{"dato": dato, "lado": lado, "valor": valor}]
        malas = {"ninguna": [], "ya se cumple": s("precio", "por debajo", 90000), "igual al precio": s("precio", "por debajo", 83058.92), "el freno salta antes": s("precio", "por debajo", 78000),
                 "ganar no es equivocarse": s("precio", "por encima", 95000), "valor imposible": s("fondos_promedio_5_dias_millones", "por debajo", -999999), "sin numero": s("precio", "por debajo", None),
                 "no es un numero": s("precio", "por debajo", float("nan")), "dato inventado": s("la luna", "por debajo", 1), "promedio debajo del freno": s("contra_promedio_200_dias_pct", "por debajo", 0)}
        for que, x in malas.items():
            with self.subTest(que): self.assertEqual(accion(X.decidir(foto(), [], {}, preguntar=ia(respuesta("comprar", medibles=x))), "activa"), "esperar")
        buenas = [BUENA, s("fondos_promedio_5_dias_millones", "por debajo", -100), s("costo_deuda_anual_pct", "por encima", 30), s("contra_promedio_200_dias_pct", "por debajo", 14)]
        for x in buenas + [malas["ya se cumple"] + BUENA]:
            d = X.decidir(foto(), [], {}, preguntar=ia(respuesta("comprar", medibles=x)))
            self.assertEqual(accion(d, "activa"), "comprar")
            self.assertEqual(d[0]["activa"]["BTC"]["salidas_medibles"], x[-1:])          # se guarda solo la que sirve

    def test_si_hoy_falta_el_dato_no_se_compra_con_esa_salida_ni_se_vende_por_ella(self):
        f = foto(); f["fondos"] = None; s = {"dato": "fondos_promedio_5_dias_millones", "lado": "por debajo", "valor": -100}
        self.assertEqual(accion(X.decidir(f, [], {}, preguntar=ia(respuesta("comprar", medibles=[s]))), "activa"), "esperar")
        self.assertIsNone(salidas.vigilar({"salidas_medibles": [s]}, f, "BTC-USD"))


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
