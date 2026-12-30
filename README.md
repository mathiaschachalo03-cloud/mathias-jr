# Mathias Jr.

Bot que practica con **dinero de mentira**. No tiene codigo para mover dinero real ni claves de ninguna plataforma.

- **Que mirar:** el panel web (Settings > Pages dice la direccion) o `PANEL.md`. Los dos se actualizan solos despues de cada turno.
- **Panel web:** la pagina esta en `web/`. Lee lo que el bot guarda en `estado/` y pide a Coinbase el precio del momento, sin clave, solo para mostrarlo. No decide ni guarda nada.
- **IA principal:** cada hora (la despierta cron-job.org) analiza Bitcoin, Ethereum y oro con Gemini. Los limites del codigo deciden si compra. Son 4 versiones, todas con dinero de mentira. Guarda y califica cada prediccion en `estado/`.
- **Que hacen las 4 alcancias rivales:** revisan 10 monedas. Las reglas buscan la oportunidad y los agentes la aprueban o la frenan.
- **Que ajustar:** `config.json`.
- **Avisos al celular:** por ntfy, al canal guardado en el secreto `NTFY_CANAL`. Solo si compra, vende, falla o hay que cambiar una clave.
- **Clave de Gemini:** va en Settings > Secrets and variables > Actions, con el nombre `GEMINI_API_KEY`. La de repuesto, del mismo proyecto de Google, se llama `GEMINI_API_KEY_REPUESTO`: se usa siempre que la principal se cancele, falle o se quede sin cupo, pero no si el servicio está ocupado. Nunca en un archivo.
- **Examen con el pasado:** se repite solo una vez al mes y cuando cambian las reglas. Sale en el panel y en `PASADO.md`, aunque salga mal. Para pedirlo: Actions > Mathias Jr > Run workflow > marcar la casilla.
- **Aprender:** cada compra, venta u oportunidad frenada tiene un boton "Explicame" con un ejemplo de $100. Son frases fijas (`web/explica.js`) que se llenan con los numeros guardados; no gastan IA.
- **Probar a mano:** Actions > Probar a mano > Run workflow. "agentes" pide un voto real a Gemini para una moneda, sin comprar ni tocar las alcancias. "panel" abre el panel publicado en computadora y celular.
- **Seguridad:** TradingAgents es codigo de terceros. Corre en un trabajo aparte que puede leer pero no escribir en el repositorio; el bot revisa sus votos antes de usarlos.
- **Apagarlo:** Actions > Mathias Jr > Disable workflow.

Los agentes son de [TradingAgents](https://github.com/TauricResearch/TradingAgents) v0.7.1 (licencia Apache-2.0).

La letra del panel es [Hanken Grotesk](https://github.com/marcologous/hanken-grotesk) (licencia OFL, en `web/fuentes/OFL.txt`).
