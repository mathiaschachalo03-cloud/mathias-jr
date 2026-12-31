import json, re, unittest
from unittest import mock
from test_bot import CFG, FIN, SEG, TODO, Base, traer
from bot import archivos as A, aviso, cartera as K, panel, pasado, turno, vueltas

D = 86400
EC = aviso.hora_ecuador


def llena(c, n, r=.002):
    """n operaciones cerradas y la alcancia ganando."""
    c["cerradas"] = [{"aporte": r / n, "resultado": .01, "moneda": "X", "cierra": 1, "motivo_salida": "m"}] * n
    c["valor"] = c["efectivo"] = 1 + r


class Vueltas(Base):
    def e(self, **k):
        return dict({"ultimo": 100 * D, "hold": 0.0, "hold_inicio": 100.0, "hold_caida": 0, "copia": None, "historia": [], "carteras": {n: K.nueva(0) for n in ("reglas", "ia", "rapida", "grandes")}}, **k)

    def test_la_que_llega_empieza_de_cero_y_las_demas_siguen(self):
        e = self.e(); llena(e["carteras"]["rapida"], 100); llena(e["carteras"]["ia"], 99); antes = json.dumps(e["carteras"]["ia"])
        self.assertFalse(vueltas.lista(e, "rapida", CFG))                    # llegar una sola vez ya no abre la puerta
        vueltas.revisar(e, CFG, 100 * D, 150.0)
        self.assertEqual(e["carteras"]["rapida"], K.nueva(100 * D)); self.assertEqual(e["inicios"], {"rapida": {"t": 100 * D, "btc": 150.0}})
        self.assertEqual(len(e["vueltas"]["rapida"]["pasadas"][0]["cartera"]["cerradas"]), 100); self.assertEqual(json.dumps(e["carteras"]["ia"]), antes); self.assertEqual(list(e["vueltas"]), ["rapida"])

    def segunda(self, dias, n, r, hold=.4):
        e = self.e(); llena(e["carteras"]["rapida"], 100); vueltas.revisar(e, CFG, 100 * D, 150.0)
        e["ultimo"], e["hold"] = (100 + dias) * D, hold; llena(e["carteras"]["rapida"], n, r); vueltas.revisar(e, CFG, e["ultimo"], 1.0)
        return e, e["vueltas"]["rapida"]

    def test_repetirlo_pide_30_operaciones_y_60_dias_nuevos(self):
        for dias, n in ((59, 300), (300, 29)):
            e, v = self.segunda(dias, n, .1); self.assertFalse(v["juzgada"]); self.assertFalse(vueltas.lista(e, "rapida", CFG))
        e, v = self.segunda(60, 30, .1); self.assertTrue(v["pasadas"][1]["paso"]); self.assertTrue(vueltas.lista(e, "rapida", CFG))
        self.assertEqual(len(e["carteras"]["rapida"]["cerradas"]), 30)       # al aprobar no se reinicia otra vez

    def test_si_no_lo_repite_la_puerta_sigue_cerrada(self):
        e, v = self.segunda(60, 30, -.1); self.assertEqual((v["vuelta"], v["pasadas"][1]["paso"]), (1, False)); self.assertFalse(vueltas.lista(e, "rapida", CFG))
        e, v = self.segunda(60, 30, .1, hold=.9); self.assertFalse(v["pasadas"][1]["paso"])      # gano, pero menos que Bitcoin en ese tiempo (+27%)

    def test_un_duelo_con_la_copia_termina_primero(self):
        e = self.e(copia={"x": 1}); llena(e["carteras"]["reglas"], 100); vueltas.revisar(e, CFG, 100 * D, 1.0); self.assertNotIn("vueltas", e)

    def test_dentro_de_un_turno_de_verdad(self):
        with mock.patch.object(turno, "aprender", lambda *a: None):
            e = turno.turno(traer, FIN - 60 * SEG + 60); llena(e["carteras"]["rapida"], 100, .5); e["hold_inicio"] *= 10; A.guardar("estado.json", e)
            e = turno.turno(traer, FIN - 59 * SEG + 60); self.assertEqual(e["vueltas"]["rapida"]["vuelta"], 2)
            e = turno.turno(traer, FIN - 20 * SEG + 60); panel.escribir()
        self.assertEqual(e["carteras"]["rapida"]["desde"], FIN - 60 * SEG); self.assertLess(e["carteras"]["rapida"]["valor"], 1.4)
        t = (self.d / "PANEL.md").read_text(); self.assertIn("(vuelta 2 de 2)", t); self.assertIn("60 dias nuevos", t)


class Examen(Base):
    def test_se_repite_con_comision_alta_sin_tocar_la_normal(self):
        v = {m: x[-1500:] for m, x in TODO.items()}; x = pasado.examen(CFG, v, FIN)
        for k in ("filas", "rapida"):
            self.assertEqual([{q: z for q, z in f.items() if q != "alta"} for f in x[k]], pasado.filas(CFG, v, FIN, x["con"]["reglas" if k == "filas" else "rapida"]))
            self.assertTrue(all(f["alta"]["bot"] < f["bot"] and f["alta"]["btc"] < f["btc"] for f in x[k]))
        pasado.escribir(x, CFG); t = (self.d / "PASADO.md").read_text(); self.assertIn("Bot con 0,90%", t); self.assertEqual(CFG["costo_por_lado"], .0025)


class CadaDia(Base):
    def datos(self, **k):
        e = {"revisado": EC("2027-01-03") + 7 * 3600 + 540, "carteras": {n: K.nueva(0) for n in ("reglas", "ia", "rapida", "grandes")}}
        libro = lambda a, b: {"0.0025": {"valor": a}, "0.009": {"valor": b}}
        ia = {"revisado": e["revisado"], "inicio": 0, "analisis": {"t": e["revisado"]}, "ia": {"ok": True}, "pendientes": [], "versiones": {n: {"libros": libro(1, 1), "posiciones": {}} for n in ("cuidadosa", "normal", "atrevida", "subebaja")}}
        return e, ia

    def test_una_vez_al_dia_y_a_las_8(self):
        h = lambda f, x: {"revisado": EC(f) + x * 3600}; d = aviso.toca_diario
        self.assertEqual(d(h("2027-01-01", 6.2), h("2027-01-01", 7.2)), EC("2027-01-01") + 8 * 3600)
        self.assertIsNone(d(h("2027-01-01", 7.2), h("2027-01-01", 8.2))); self.assertIsNone(d(h("2027-01-01", 23.9), h("2027-01-02", 6.9)))
        self.assertEqual(d(h("2027-01-01", 6.2), h("2027-01-03", 15)), EC("2027-01-03") + 8 * 3600)      # durmio dos dias: uno solo, y sale enseguida
        horas = [h("2027-01-01", x / 2) for x in range(0, 24 * 2 * 9)]; self.assertEqual(sum(d(a, b) is not None for a, b in zip(horas, horas[1:])), 9)

    def test_cinco_lineas_y_lo_malo_primero(self):
        e, ia = self.datos(); libro = lambda a, b: {"0.0025": {"valor": a}, "0.009": {"valor": b}}
        ia["versiones"] = {"atrevida": ia["versiones"]["atrevida"]}; e["carteras"].pop("ia")
        n = dict(ia, versiones={k: {"libros": libro(1, 1), "posiciones": {}} for k in ("activa", "paciente", "kimi")}, ia={"ok": True})
        t = aviso.diario(e, ia, n); self.assertEqual(len(t.split("\n")), 4); self.assertIn("En prueba: las 3 $0,00.", t); self.assertIn("Rivales: las 4 $0,00.", t); self.assertIn("Comprado ahora: nada.", t); self.assertIn("07:09", t)
        e["carteras"]["rapida"].update(valor=.99, posiciones={"SOL-USD": {}}); e["vueltas"] = {"rapida": {"vuelta": 2}}
        n["versiones"]["kimi"]["libros"] = libro(1.01, .995); n["versiones"]["kimi"]["posiciones"] = {"BTC-USD": {"lado": "sube"}, "ETH-USD": {"lado": "sube"}}; n["ia"]["ok"] = ia["ia"]["ok"] = False
        t = aviso.diario(e, ia, n).split("\n"); self.assertEqual(len(t), 5)
        self.assertIn("Kimi estricta +$2,00 (-$1,00 con comisión de 0,90%); Activa y Paciente $0,00.", t[1]); self.assertIn("Rivales: Rápida (segunda vuelta) -$2,00; Atrevida, Solo reglas y Copia a los grandes $0,00.", t[2])
        self.assertIn("Bitcoin y Ethereum (Kimi estricta); Solana (Rápida).", t[3]); self.assertIn("la IA no contesta para la atrevida y las tres en prueba", t[4]); self.assertLess(len(aviso.diario(e, None).split("\n")), 5)

    def test_domingo_cuenta_cada_nivel(self):
        o = lambda s, t, bien=None: {"moneda": "BTC-USD", "seguridad": s, "t": t, "vence": t + 12, "acerto": bien}
        t = aviso.semanal([o(55, 0, True), o(66, 1, False), o(58, 12, True), o(54, 13, True)], [o(70, 30)]).split("\n")
        self.assertEqual(len(t), 5); self.assertEqual(t[1], "55 o más: 4 veces. Acertó 2 de 3 ya cumplidas; separadas, 2 de 2."); self.assertEqual(t[2], "65 o más: 2 veces. Acertó 0 de 1 ya cumplidas; separadas, 0 de 1."); self.assertEqual(t[3], "75 o más: nunca llegó.")
        e, ia = self.datos(); self.assertEqual(len(aviso.de_cada_dia(e, ia)), 2)      # 3 de enero de 2027 es domingo
        e["revisado"] += D; self.assertEqual(len(aviso.de_cada_dia(e, ia)), 1)

    def test_ntfy_lo_guarda_hasta_las_8(self):
        import io, time
        vio = []
        def abrir(q, timeout): vio.append(json.loads(q.data)); return io.BytesIO(json.dumps({"time": int(vio[-1].get("delay", 0))}).encode())
        with mock.patch("sys.stdout", io.StringIO()):
            for x in (3000, -60): self.assertTrue(aviso.enviar("x", "canal", None, abrir, lambda n: 0, cuando=time.time() + x))
        self.assertAlmostEqual(int(vio[0]["delay"]), time.time() + 3000, delta=5); self.assertNotIn("delay", vio[1])


if __name__ == "__main__":
    unittest.main()
