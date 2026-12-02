import os, sys, json, unittest, threading
from datetime import date, time
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ); sys.path.insert(0, os.path.join(RAIZ, "servicio"))
import servidor as S
from nucleo.dominio import separar_para_dibujo, signo_de, casa_de


def carta(f, h, lugar, **kw):
    return S.calcular(dict(fecha=f, hora=h, lugar=lugar, **kw))


def en(c, cuerpo):
    return next(p for p in c["planetas"] if p["cuerpo"] == cuerpo)


class T(unittest.TestCase):
    def test01_patron(self):
        c = carta("1990-05-15", "14:30", "Buenos Aires, Argentina")
        s = en(c, "sol")
        self.assertEqual((s["signo"], s["grado"], s["minuto"]), ("Tauro", 24, 37))
        self.assertEqual(c["resumen"]["ascendente"]["signo"], "Virgo")
        self.assertAlmostEqual(c["resumen"]["ascendente"]["longitud"], 160.49, delta=0.5)
        self.assertEqual(c["momento"]["utc"], "1990-05-15T17:30:00Z")
        self.assertEqual(c["momento"]["desfase"], "-03:00")
        self.assertEqual(len(c["casas"]), 12)
        self.assertTrue(all(p["casa"] for p in c["planetas"]))

    def test02_luna_borde(self):
        c = carta("1990-05-15", "14:30", "Buenos Aires, Argentina")
        l = en(c, "luna")
        self.assertEqual((l["signo"], l["grado"]), ("Capricornio", 29))
        self.assertTrue(any("Luna está muy cerca" in a for a in c["avisos"]))

    def test03_valor_fijo_j2000(self):
        c = carta("2000-01-01", "12:00", "Greenwich, Reino Unido") if S.LUGARES.buscar("Greenwich, Reino Unido") else carta("2000-01-01", "12:00", "Londres, Reino Unido")
        # sol 280,37° a 12:00 UTC; en invierno Londres = UTC
        self.assertAlmostEqual(en(c, "sol")["longitud"], 280.37, delta=0.1)

    def test04_verano_historico(self):
        c = carta("1990-01-15", "14:30", "Buenos Aires, Argentina")
        self.assertEqual(c["momento"]["desfase"], "-02:00")
        self.assertEqual(c["momento"]["utc"], "1990-01-15T16:30:00Z")

    def test05_hora_inexistente(self):
        c = carta("2007-12-30", "00:30", "Buenos Aires, Argentina")
        self.assertTrue(any("no existió" in a for a in c["avisos"]))

    def test06_hora_repetida(self):
        c = carta("2008-03-15", "23:30", "Buenos Aires, Argentina")
        self.assertTrue(any("dos veces" in a for a in c["avisos"]))
        c2 = carta("2008-03-16", "00:30", "Buenos Aires, Argentina")
        self.assertFalse(any("dos veces" in a or "no existió" in a for a in c2["avisos"]))

    def test07_huso_antiguo(self):
        c = carta("1920-06-01", "12:00", "Buenos Aires, Argentina")
        self.assertEqual(c["momento"]["desfase"], "-04:00")
        self.assertTrue(any("1970" in a for a in c["avisos"]))

    def test08_sin_hora(self):
        c = carta("1990-05-15", None, "Buenos Aires, Argentina")
        self.assertIsNone(c["resumen"]["ascendente"])
        self.assertEqual(c["casas"], [])
        self.assertIsNotNone(c["resumen"]["luna_rango"])
        self.assertTrue(all(p["casa"] is None for p in c["planetas"]))

    def test09_lugar_ambiguo(self):
        with self.assertRaises(S.ErrorCarta) as e:
            carta("1990-05-15", "14:30", "Córdoba")
        self.assertEqual(e.exception.estado, 409)
        nombres = [c["nombre"] for c in e.exception.extra["candidatos"]]
        self.assertTrue(any("Argentina" in n for n in nombres) and any("España" in n or "Spain" in n for n in nombres))
        ar = next(c for c in e.exception.extra["candidatos"] if "Argentina" in c["nombre"])
        c = carta("1990-05-15", "14:30", "Córdoba", lugar_elegido=ar["id"])
        self.assertEqual(c["momento"]["zona"], "America/Argentina/Cordoba")

    def test10_lugar_inexistente(self):
        with self.assertRaises(S.ErrorCarta) as e:
            carta("1990-05-15", "14:30", "Xyzpueblo")
        self.assertEqual(e.exception.estado, 404)

    def test11_latitud_alta(self):
        c = carta("1990-05-15", "14:30", "Tromsø, Noruega")
        self.assertEqual(c["momento"]["casas_sistema"], "signos_enteros")
        self.assertTrue(any("signos enteros" in a for a in c["avisos"]))
        u = carta("1990-05-15", "14:30", "Ushuaia, Argentina")
        self.assertEqual(u["momento"]["casas_sistema"], "placidus")

    def test12_bisiesto(self):
        carta("1988-02-29", "10:00", "Rosario, Argentina")

    def test13_fechas_invalidas(self):
        for f in ("1990-02-31", "2090-05-15", "1850-01-01", "basura"):
            with self.assertRaises(S.ErrorCarta) as e:
                carta(f, "10:00", "Buenos Aires, Argentina")
            self.assertEqual(e.exception.estado, 400)
        with self.assertRaises(S.ErrorCarta):
            carta("1990-05-15", "25:99", "Buenos Aires, Argentina")

    def test14_dibujo_separado(self):
        c = carta("1990-05-15", "14:30", "Buenos Aires, Argentina")
        a = sorted(c["dibujo"]["angulo_dibujo"].values())
        gaps = [(a[(i + 1) % len(a)] - a[i]) % 360 for i in range(len(a))]
        self.assertGreaterEqual(min(gaps), 6.9)

    def test15_stellium(self):
        d = separar_para_dibujo({"a": 100, "b": 101, "c": 102, "d": 103, "e": 104})
        v = sorted(d.values())
        self.assertGreaterEqual(min(b - a for a, b in zip(v, v[1:])), 6.9)

    def test16_cruce_359_0(self):
        self.assertEqual(signo_de(359.99)["signo"], "Piscis")
        self.assertEqual(signo_de(360.0)["signo"], "Aries")
        cus = [i * 30 + 350 for i in range(12)]
        self.assertEqual(casa_de(355, cus), 1)
        self.assertEqual(casa_de(5, cus), 1)

    def test17_aspecto_real(self):
        c = carta("1990-05-15", "14:30", "Buenos Aires, Argentina")
        for a in c["aspectos"]:
            self.assertLessEqual(a["orbe"], S.MARCA["orbes"][a["tipo"]])

    def test18_sin_nombre_en_respuesta(self):
        c = carta("1990-05-15", "14:30", "Buenos Aires, Argentina", nombre="CANARIO")
        self.assertNotIn("CANARIO", json.dumps(c))

    def test19_paralelo(self):
        res = []
        def f():
            res.append(en(carta("1990-05-15", "14:30", "Buenos Aires, Argentina"), "sol")["longitud"])
        ts = [threading.Thread(target=f) for _ in range(12)]
        [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(len(set(res)), 1)


if __name__ == "__main__":
    unittest.main()
