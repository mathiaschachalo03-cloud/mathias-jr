# Mathias Jr., versión 2 (1-ene-2027)

Matías pidió desechar lo anterior y rehacer todo con una sola meta: **ganar dinero**. Lo viejo está en la rama `respaldo-version-1`. No se mezcla con esto.

## Por qué es así
- La versión 1 solo ganaba si el precio subía. En 2026 Bitcoin cayó 44 %: por eso no operaba.
- Pagaba 0,25 % por lado. Con esa comisión casi ninguna ventaja sobrevive. Ahora simula Hyperliquid: 0,045 %.
- Una IA opinando cada hora no mostró ventaja. Decide una regla con cuentas, la misma siempre.
- Se probaron en el pasado: seguir tendencias (ganó), comprar fuertes y vender débiles (perdió), rebotes entre monedas de 1 a 3 días (perdió), comprar después de caídas fuertes (13 variantes, 1-ene-2027: ninguna mejoró), y la misma regla en oro, petróleo, bolsas y divisas desde 2011 (no ganó después de costos). Por eso solo cripto.
- Resultado del examen (abr-2021 a dic-2026, $200): `estado/examen.json`. La regla se eligió mirando parte de ese pasado: en la vida real se espera menos, para planificar la mitad.

## Reglas fijas
- Solo dinero simulado. Nada de conectar cuentas ni enviar órdenes. El dinero real lo decide Matías.
- Nada de deuda: la suma de las apuestas nunca pasa de lo que hay en la cuenta (`tope_total: 1`).
- El examen y el día a día usan el mismo `bot/cuenta.py`. Si cambia la regla, `python3 -m laboratorio.examen` debe correr y coincidir.
- No cambiar la regla por una mala racha: lo normal es fallar 7 de cada 10 y tener la mitad de los meses en rojo. Revisar solo si la caída pasa 27 %. Con 35 % se detiene sola.
- Una idea nueva se prueba en el laboratorio con años que no se usaron para elegirla. Se cuenta cuántas se probaron.
- `estado/` no se toca a mano.
- Las claves de Gemini y `bot/clave.py` son de Matías y **no se tocan**. Esta versión no las usa.
- `NTFY_CANAL` es secreto: nunca se imprime.
- cron-job.org llama a `mathias-jr.yml` cada hora con la entrada `origen`. No cambiar el nombre del archivo ni sus entradas.

## El panel
Negro puro con dorado, sobrio (lo pidió Matías, 1-ene-2027; nada de azul). El personaje (`web/robot.js`) es propio, siempre en movimiento, y lo que muestra es real: velas de un minuto de la moneda que vigila y cuánto va ganando. No copiar personajes de otros.
Poco y claro. Página "Hoy": cuánto tiene, qué apuestas están abiertas, lo último que hizo y si va bien. Página "Qué esperar": el examen. Antes de agregar algo, preguntarse qué se quita.

## Cómo hablarle
Español simple, sin tecnicismos ni tono infantil. Lo malo primero. Partir de la meta y proponer el mejor camino, aunque no sea lo que pidió. No decir "listo" sin haberlo visto funcionar.
