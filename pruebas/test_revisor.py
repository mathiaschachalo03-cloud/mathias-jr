"""El revisor capaz: si no responde a tiempo no se compra, y las compras abiertas siguen con su freno."""
import json, os, unittest
from unittest import mock
from bot import cerebro as C, revisor as V
from pruebas.test_salidas import compra, foto, respuesta

CFG = {"modelo_revisor": "m"}
TITULAR = "Una casa de cambio grande congela los retiros de sus clientes"
notas = lambda *malas, base=2: {"preguntas": [{"numero": i, "nota": 0 if i in malas else base, "porque": "p"} for i in range(1, 13)], "ataques": [], "fallo_probable": "x"}
dice = lambda r: lambda *a: {"candidates": [{"content": {"parts": [{"text": json.dumps(r)}]}}], "usageMetadata": {"totalTokenCount": 9}}


@mock.patch.dict(os.environ, {"GOOGLE_API_KEY": "una", "GEMINI_API_KEY_REPUESTO": ""})
class Revisor(unittest.TestCase):
    def pide(self, r, **k):
        o = dict(respuesta("comprar"), plazo_horas="72", salida_no_medible="ninguno")
        return V.compra(foto(), "BTC-USD", o, CFG, enviar=dice(r), dormir=lambda s: 0, **k)[0]

    def test_el_codigo_suma_y_decide(self):
        self.assertEqual([(x["pasa"], x["mitad"]) for x in (self.pide(notas()), self.pide(notas(2, 4, 5, 6)), self.pide(notas(2, 4, 5, 6, 7)), self.pide(notas(1)), self.pide(notas(3)), self.pide(notas(10)))],
                         [(True, False), (True, True), (False, True), (False, False), (False, False), (False, False)])

    def test_si_no_responde_a_tiempo_o_responde_mal_no_se_compra(self):
        reloj = iter([0, 1, 700]).__next__
        x = self.pide(notas(), reloj=reloj); self.assertEqual((x["pasa"], x["sin_respuesta"]), (False, True)); self.assertIn("a tiempo", x["porque"])
        self.assertFalse(self.pide({"preguntas": notas()["preguntas"][:11], "fallo_probable": "x"})["pasa"])

    def test_la_noticia_solo_cuenta_si_el_titular_existe(self):
        f = foto({"activa": {"BTC": compra(salida_no_medible="que una casa de cambio grande congele los retiros")}, "paciente": {"BTC": compra()}})
        f["noticias"] = [{"fuente": "x", "hace_horas": 1, "titulo": TITULAR}]
        for ocurrio, titular, vende in (("sí", TITULAR, True), ("sí", "Un titular que nadie publicó hoy", False), ("sí", "", False), ("no", TITULAR, False)):
            r, _ = V.noticias(f, CFG, enviar=dice({"activa-BTC": {"ocurrio": ocurrio, "titular": titular, "porque": "p"}}), dormir=lambda s: 0)
            self.assertEqual({k: x["ocurrio"] for k, x in r.items()}, {"activa-BTC": vende})
        r, uso = V.noticias(f, CFG, enviar=dice({}), dormir=lambda s: 0, reloj=iter([0, 601]).__next__); self.assertEqual(r, {}); self.assertIn("a tiempo", uso["sin_respuesta"])
        f["noticias"] = None; self.assertEqual(V.noticias(f, CFG, enviar=lambda *a: self.fail("gastó un uso")), ({}, None))


if __name__ == "__main__":
    unittest.main()
