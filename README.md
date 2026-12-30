# Mathias Jr.

Bot que practica con **dinero de mentira**. No tiene codigo para mover dinero real ni claves de ninguna plataforma.

- **Que mirar:** `PANEL.md`. Se actualiza solo.
- **Que hace:** cada 3 horas revisa 10 monedas. Las reglas buscan la oportunidad y los agentes la aprueban o la frenan.
- **Que ajustar:** `config.json`.
- **Clave de Gemini:** va en Settings > Secrets and variables > Actions, con el nombre `GEMINI_API_KEY`. Nunca en un archivo.
- **Examen con el pasado:** Actions > Mathias Jr > Run workflow > marcar la casilla. Queda en `PASADO.md`.
- **Apagarlo:** Actions > Mathias Jr > Disable workflow.

Los agentes son de [TradingAgents](https://github.com/TauricResearch/TradingAgents) v0.7.1 (licencia Apache-2.0).
