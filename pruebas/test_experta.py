"""El cerebro nuevo: que llegue completo y que la clave de repuesto reciba exactamente lo mismo."""
import io, json, os, unittest, urllib.error
from unittest import mock
from bot import archivos as A, cerebro as C, experta as X

FOTO = {"t": 1798700000, "activos": {}, "noticias": None, "economia": {}}


class Cerebro(unittest.TestCase):
    def test_la_clave_de_repuesto_recibe_exactamente_lo_mismo(self):
        """Regla de Matias (31-dic-2026): las indicaciones van igualitas con las dos claves."""
        for error in (429, 403, 400):
            visto = []

            def enviar(modelo, llave, cuerpo):
                visto.append((llave, modelo, json.dumps(cuerpo, sort_keys=True)))
                if llave == "una":
                    raise urllib.error.HTTPError("u", error, "x", {}, io.BytesIO(b"API key"))
                return {"candidates": [{"content": {"parts": [{"text": "{}"}]}}]}
            with mock.patch.dict(os.environ, {"GOOGLE_API_KEY": "una", "GEMINI_API_KEY_REPUESTO": "otra"}):
                for f in (lambda: X.pensar(FOTO, ["calma"], {"modelo": "m"}, enviar=enviar, dormir=lambda s: 0),
                          lambda: X.criticar(dict(FOTO, activos={"BTC-USD": {}}), "BTC-USD", {}, {"modelo": "m"}, enviar=enviar, dormir=lambda s: 0)):
                    visto.clear()
                    self.assertEqual(f()[1]["clave"], "repuesto")
                    self.assertEqual([v[0] for v in visto], ["una", "otra"])
                    self.assertEqual(visto[0][1:], visto[1][1:])

    def test_el_cerebro_va_completo_y_sin_las_notas(self):
        t = (A.RAIZ / "biblioteca" / "CEREBRO_MATHIAS_JR.md").read_text("utf-8")
        i = X.instruccion()
        antes, notas = t.split("## NOTAS PARA QUIEN LO PROGRAMA")
        for linea in antes.splitlines():
            self.assertIn(linea, i)
        self.assertNotIn("NOTAS PARA QUIEN LO PROGRAMA", i)

    def test_cada_situacion_trae_sus_reglas_y_sus_casos_sin_fechas(self):
        for k, (reglas, casos) in X.REPARTO.items():
            i = X.instruccion([k])
            for n in reglas:
                self.assertIn(f"### Regla {n}\n", i)
            self.assertEqual(i.count("Ejemplo (no es prueba)"), len(casos))
            self.assertNotIn("Pregunta del examen", i)


if __name__ == "__main__":
    unittest.main()
