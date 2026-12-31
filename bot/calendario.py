"""Los datos economicos de EE. UU. que mas mueven los precios, con su hora (UTC). Fechas oficiales de 2027, leidas el 31-dic-2026:
inflacion y empleo de bls.gov/schedule/2027 (8:30 de Nueva York) y Reserva Federal de federalreserve.gov (segundo dia de la reunion, 14:00).
Faltan Europa y Japon, que Kimi tambien nombra. En diciembre de 2027 hay que cargar 2028: sin fechas, avisa "sin dato"."""
import datetime

EMPLEO = "01-08 02-05 03-05 04-02 05-07 06-04 07-02 08-06 09-03 10-08 11-05 12-03"
INFLACION = "01-13 02-11 03-10 04-13 05-12 06-10 07-14 08-11 09-14 10-14 11-10 12-10"
FED = "01-27 03-17 04-28 06-09 07-28 09-15 10-27 12-08"
ANIO, VERANO = 2027, ("03-14", "11-07")      # entre esas fechas Nueva York va una hora mas adelante


def _t(dia, h, m):
    h += 4 if VERANO[0] <= dia < VERANO[1] else 5
    return int(datetime.datetime(ANIO, int(dia[:2]), int(dia[3:]), h, m, tzinfo=datetime.timezone.utc).timestamp())


TODOS = sorted([(_t(d, 8, 30), "empleo de EE. UU.") for d in EMPLEO.split()] + [(_t(d, 8, 30), "inflación de EE. UU.") for d in INFLACION.split()] + [(_t(d, 14, 0), "decisión de la Reserva Federal") for d in FED.split()])


def cerca(t):
    """El evento de las ultimas 4 horas o, si no, el proximo de las siguientes 72. None = ninguno."""
    x = next((x for x in TODOS if x[0] >= t - 4 * 3600), None)
    return {"que": x[1], "en_horas": round((x[0] - t) / 3600, 1)} if x and x[0] - t <= 72 * 3600 else None
