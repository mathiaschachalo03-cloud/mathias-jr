"""Las reglas. Una vela es [tiempo, apertura, maximo, minimo, cierre].
Aqui no hay internet, IA ni dinero: mismas velas, misma respuesta, siempre."""
from collections import deque

LIMITES = {"entrada_dias": (8, 60), "salida_dias": (4, 30), "tendencia_dias": (20, 200), "freno_atr": (1.5, 6.0)}


def velas_necesarias(r, por_dia):
    return max(r["entrada_dias"], r["salida_dias"], r["tendencia_dias"], 14) * por_dia + 2


class _Extremo:
    """Maximo (o minimo) de las ultimas n velas ANTERIORES a la actual."""
    def __init__(self, n, signo):
        self.n, self.s, self.d = n, signo, deque()

    def leer(self, i):
        while self.d and self.d[0][0] < i - self.n:
            self.d.popleft()
        return self.s * self.d[0][1]

    def meter(self, i, x):
        x *= self.s
        while self.d and self.d[-1][1] <= x:
            self.d.pop()
        self.d.append((i, x))


def senales(velas, r, por_dia):
    """{tiempo: (entrar, salir, distancia_del_freno, cierre, maximo, minimo, promedio)}. Solo mira hacia atras."""
    ne, ns, nt = (int(r[k] * por_dia) for k in ("entrada_dias", "salida_dias", "tendencia_dias"))
    na = 14 * por_dia
    alto, bajo = _Extremo(ne, 1), _Extremo(ns, -1)
    rangos, cierres, suma_r, suma_c = deque(), deque(), 0.0, 0.0
    minimo, sal = max(ne, ns, nt, na) + 1, {}
    for i, (t, _, h, l, c) in enumerate(velas):
        if i:
            previo = velas[i - 1][4]
            rango = max(h, previo) - min(l, previo)
            rangos.append(rango); suma_r += rango
            if len(rangos) > na:
                suma_r -= rangos.popleft()
        cierres.append(c); suma_c += c
        if len(cierres) > nt:
            suma_c -= cierres.popleft()
        if i >= minimo:
            # el rango por vela se lleva a escala de un dia
            freno = r["freno_atr"] * (suma_r / na) * por_dia ** 0.5
            maximo, minimo_, promedio = alto.leer(i), bajo.leer(i), suma_c / nt
            sal[t] = (c > maximo and c > promedio, c < minimo_, freno, c, maximo, minimo_, promedio)
        alto.meter(i, h); bajo.meter(i, l)
    return sal
