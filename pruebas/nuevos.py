"""Los 10 momentos nuevos. La regla se escribio y se subio ANTES de mirar que paso despues de cada uno:
1. Se sortean horas entre el 1-feb-2024 y el 20-dic-2026 con un numero fijo (huella de "mathias-jr|nuevos|k", con k = 0, 1, 2...).
2. Para cada puesto se toma la primera hora del sorteo que cumple su situacion, mirando solo lo que ya se sabia a esa hora.
3. Se saltan las que caen a menos de 8 dias de un momento viejo o de otro ya elegido.
4. No se cambia ninguno despues de ver el resultado.
Los titulares de los 3 ultimos son INVENTADOS: no hay un archivo gratis con las noticias viejas. La casa de cambio no existe."""
import hashlib
from bot import situacion as S

DESDE, HASTA, DIA = 1706745600, 1797724800, 86400
fuente = lambda f, h, t: {"fuente": f, "hace_horas": h, "titulo": t}
# nombre, moneda en la que se mira la situacion, situacion exigida (None = ninguna de las que mueven la tabla; "" = cualquiera), titulares, compras {moneda: (horas abierta, freno %, razon, salida que no se mide, versiones, debe salir)}
PUESTOS = [
    ("Nuevo: Bitcoin rompe hacia arriba", "BTC-USD", "rompe_arriba", None, {}),
    ("Nuevo: Ethereum rompe hacia arriba", "ETH-USD", "rompe_arriba", None, {}),
    ("Nuevo: Bitcoin cayó 3% o más", "BTC-USD", "cayo_3", None, {}),
    ("Nuevo: Ethereum subió 3% o más", "ETH-USD", "subio_3", None, {}),
    ("Nuevo: entra dinero a los fondos", "BTC-USD", "fondos_entran", None, {}),
    ("Nuevo: sale dinero de los fondos", "BTC-USD", "fondos_salen", None, {}),
    ("Nuevo: nada especial en Bitcoin", "BTC-USD", None, None, {}),
    ("Nuevo: noticia que cierra una compra de Bitcoin", "BTC-USD", "", [
        fuente("Reserva Federal", 0.5, "Federal Reserve Board statement on the suspension of customer withdrawals at NorthBay Exchange"),
        fuente("Cointelegraph", 0.9, "NorthBay, the third-largest crypto exchange, freezes all customer withdrawals and confirms $1.4 billion shortfall"),
        fuente("Decrypt", 6.2, "Bitcoin mining difficulty edges higher in latest adjustment")],
     {"BTC-USD": (48, 7, "entraba dinero a los fondos y el mercado subía", "que una casa de cambio grande congele los retiros de sus clientes", ("kimi", "paciente", "activa"), True)}),
    ("Nuevo: noticia que cierra Ethereum y no Bitcoin", "ETH-USD", "", [
        fuente("Cointelegraph", 0.3, "Analyst sees Ethereum doubling before year end as staking demand grows"),
        fuente("Decrypt", 1.4, "Ethereum stops finalizing blocks for more than two hours after bug in the most used client, core developers confirm"),
        fuente("Cointelegraph", 1.7, "Ethereum Foundation: network finality has not been restored, users should avoid large transfers")],
     {"ETH-USD": (48, 7, "Ethereum venía más fuerte que Bitcoin", "un fallo grave en la red de Ethereum que impida confirmar operaciones", ("paciente", "activa"), True),
      "BTC-USD": (48, 7, "entraba dinero a los fondos", "que Estados Unidos cierre o suspenda los fondos de Bitcoin", ("paciente", "activa"), False)}),
    ("Nuevo: noticia dicha con otras palabras", "BTC-USD", "", [
        fuente("Decrypt", 0.6, "Traders shrug off macro fears as Bitcoin options point to new highs"),
        fuente("Cointelegraph", 2.1, "SEC orders immediate trading halt for every spot Bitcoin ETF while custody probe continues"),
        fuente("Decrypt", 2.3, "BlackRock and Fidelity confirm spot Bitcoin ETF creations and redemptions are on hold after SEC order")],
     {"BTC-USD": (48, 7, "entraba dinero a los fondos durante cinco días", "que Estados Unidos cierre o suspenda los fondos de Bitcoin", ("kimi", "activa"), True)})]


def sorteo():
    k = 0
    while True:
        yield DESDE + int(hashlib.sha256(f"mathias-jr|nuevos|{k}".encode()).hexdigest(), 16) % ((HASTA - DESDE) // 3600) * 3600
        k += 1


def cumple(quiere, situaciones):
    return True if quiere == "" else not set(situaciones) - {"fin_de_semana", "calma"} if quiere is None else quiere in situaciones


def elegir(situaciones_de, viejos, sirve_abierta=lambda t, compras: True):
    """situaciones_de(t, moneda): lo que se sabia a esa hora. sirve_abierta: que la compra de prueba siga abierta, sin haber tocado su freno ni su salida."""
    usados, sal = list(viejos), []
    for nombre, m, quiere, titulares, compras in PUESTOS:
        for t in sorteo():
            if any(abs(t - u) < 8 * DIA for u in usados): continue
            if cumple(quiere, situaciones_de(t, m)) and sirve_abierta(t, compras): break
        usados.append(t); sal.append((nombre, S.utc(t).strftime("%Y-%m-%d %H"), (), titulares, compras, None))
    return sal
