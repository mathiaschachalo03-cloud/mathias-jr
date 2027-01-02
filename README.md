# Mathias Jr.

Un bot que practica con **dinero de mentira**. Sigue tendencias de 10 criptomonedas en los dos sentidos: gana si lo que sube sigue subiendo, o si lo que baja sigue bajando.

**Panel:** https://mathiaschachalo03-cloud.github.io/mathias-jr/

- Despierta cada hora. Cada 6 horas vuelve a medir las tendencias y ajusta sus operaciones.
- **Toda operación tiene freno.** Cuando la ganancia es grande, el freno persigue al precio. Se revisa minuto a minuto, aunque el bot despierte cada hora.
- Mira noticias graves y 20 cuentas grandes de Hyperliquid como un dato más: solo pueden evitar que abra una operación.
- Aprende despacio: 4 copias de mentira prueban un cambio cada una. Solo lo adopta si le gana 60 días o más y no parece suerte.
- Empezó con $200. Nunca opera con más de lo que tiene: no usa deuda.
- Cobra los costos reales del mercado (Hyperliquid): precio de compra o venta del momento, 0,045 % de comisión y el costo por hora de mantener cada operación.

| Carpeta | Qué hay |
|---|---|
| `bot/` | La regla (`regla.py`), la cuenta (`cuenta.py`), los precios, el turno y los avisos |
| `web/` | El panel |
| `estado/` | La memoria: cuánto tiene, qué hizo y el examen con el pasado |
| `laboratorio/` | El examen de 2021 a 2026, que usa la misma cuenta del bot |
| `pruebas/` | Lo que se comprueba antes de cada turno |

La versión anterior está completa en la rama `respaldo-version-1`.
