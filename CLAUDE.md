# Mathias Jr.

## La meta (única meta de este proyecto, la puso Matías)
Generar ganancias. Practicar y perfeccionar con dinero de mentira hasta que falle muy poco y pueda funcionar solo.
Después Matías decidirá si pone una cuenta real, por ejemplo con $50. La aspiración es multiplicar por más de 200 lo depositado.

Cómo se persigue, para no perder el dinero en el camino:
- 200 veces es una aspiración, no una promesa ni un plazo. En el mejor examen de 5 años el bot multiplicó por 1,6.
- No se sube el riesgo, ni se usa deuda, ni se ajustan reglas al pasado para "llegar" a 200.
- Un cambio se queda solo si gana en práctica, con precios que no conocía.
- Dinero real: solo si se cumplen todas las condiciones del panel y Matías lo decide.

## Reglas que no se cambian sin preguntarle
- Solo dinero simulado: nada de conectar cuentas ni enviar órdenes.
- Todo en porcentajes, nunca según el monto. El dinero del panel es solo una cuenta para mirar.
- El mismo motor para el pasado y para el día a día. Las alcancías y su memoria (`estado/`) no se tocan a mano.
- Gemini: `GEMINI_API_KEY` y, si falla o se acaba su cupo (429), `GEMINI_API_KEY_REPUESTO`, del mismo proyecto. Con 503 no se cambia de clave. Sin más claves, proyectos ni cuentas. Nunca se muestran.
- Si la IA falla o se acaba el cupo, no compra.
- Avisos por ntfy con el secreto `NTFY_CANAL` (nunca se muestra): compra, venta, turno fallido o clave por cambiar. Si no pasó nada, no se avisa.
- TradingAgents fijo en su versión, en un trabajo sin permiso de escritura. Todo gratis.

## Cómo hablarle
Español simple, sin tecnicismos. Lo malo primero. No decir "listo" sin haberlo visto funcionar.
Pedir permiso solo para borrar, gastar, tocar claves o publicar.
