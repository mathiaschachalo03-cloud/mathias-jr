"""La tabla de probabilidades: sin datos futuros, casos que no se pisan y una sola compra por ruptura."""
import copy, random, unittest
from bot import situacion as S, tabla as T

D = 86400


def velas(n=900, semilla=4):
    r, p, sal = random.Random(semilla), 100., []
    for i in range(n):
        c = p * (1 + r.gauss(0, .025 if i // 40 % 2 else .008)); sal.append([T.DESDE - 180 * D + i * D, p, max(p, c) * 1.005, min(p, c) * .995, c, 1]); p = c
    return sal


class Tabla(unittest.TestCase):
    def test_no_usa_nada_que_pase_despues(self):
        d = velas(); t = d[700][0] + D; todas = [k for k in T.TITULO if not k.startswith("fondos")]
        antes = T.filas(d, t, todas); otro = copy.deepcopy(d)
        for x in otro[701:]: x[1:5] = [1, 1000, .1, 500]
        self.assertEqual(T.filas(otro, t, todas), antes)
        self.assertGreater(len(antes), 10)
        self.assertNotEqual(T.filas(otro, otro[-1][0] + D, todas), antes)

    def test_la_calma_es_la_misma_que_ve_el_bot(self):
        d = velas(); c = T.calmas(d)
        self.assertEqual([c[i] for i in range(20, len(d) + 1, 7)], [S.calma(d, i) for i in range(20, len(d) + 1, 7)])

    def test_los_casos_no_se_pisan_y_una_ruptura_cuenta_una_vez(self):
        self.assertEqual(T.separados([1, 2, 3, 4, 9], 3), [1, 4, 9])
        d = velas(); o = T.ocurre(d)["rompe_arriba"]
        self.assertGreater(len(o), 2)
        for h in (1, 7):
            v = [x for x, _ in T.casos(d, o, h, d[-1][0] + D, "rompe_arriba")]
            self.assertTrue(all(b - a >= 20 * D for a, b in zip(v, v[1:])))

    def test_las_cifras(self):
        self.assertEqual(T.cifras([1, -1, 4, 0]), {"sube_pct": 50, "media_pct": 1.0, "mediana_pct": .5, "casos": 4, "margen_pct": 49})
        self.assertIsNone(T.cifras([]))
        f = lambda media, casos: {"media_pct": media, "casos": casos}
        self.assertIsNone(T.alcanza(f(1.0, 30), 2)); self.assertIn("pocos casos", T.alcanza(f(9, 29), 2)); self.assertIn("pide 1.5%", T.alcanza(f(1.2, 60), 3)); self.assertTrue(T.alcanza(None, 2))


if __name__ == "__main__":
    unittest.main()
