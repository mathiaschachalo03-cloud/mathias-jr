"""Prueba la clave de repuesto con TradingAgents de verdad y un Google simulado, con claves falsas.
Uso: python pruebas/claves_reales.py cancelada|cupo|cupo_las_dos|ocupado|dos_canceladas|todas"""
import collections, difflib, json, os, pathlib, subprocess, sys
RAIZ = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(RAIZ))
CASOS = ("cancelada", "cupo", "cupo_las_dos", "ocupado", "dos_canceladas")
P, R = "falsa-principal-0123456789", "falsa-repuesto-0123456789"
MALA = (400, "INVALID_ARGUMENT", "API key expired. Please renew the API key.", [{"@type": "type.googleapis.com/google.rpc.ErrorInfo", "reason": "API_KEY_INVALID"}])
CUPO = (429, "RESOURCE_EXHAUSTED", "You exceeded your current quota.", [])
LLENO = (503, "UNAVAILABLE", "The model is overloaded.", [])
RESPUESTA = {"cancelada": {P: MALA}, "cupo": {P: CUPO}, "cupo_las_dos": {P: CUPO, R: CUPO}, "ocupado": {P: LLENO}, "dos_canceladas": {P: MALA, R: MALA}}


def ejemplo(s, defs):
    """Un dato cualquiera que cumpla la forma que pide la libreria."""
    if "$ref" in s: return ejemplo(defs[s["$ref"].split("/")[-1]], defs)
    if s.get("anyOf"): return ejemplo(s["anyOf"][0], defs)
    if s.get("allOf"): return ejemplo(s["allOf"][0], defs)
    if s.get("enum"): return "Buy" if "Buy" in s["enum"] else s["enum"][0]
    t = str(s.get("type", "string")).lower()
    return {k: ejemplo(v, defs) for k, v in s.get("properties", {}).items()} if t == "object" else [] if t == "array" else 1 if t in ("number", "integer") else False if t == "boolean" else "Texto de prueba"


def google(q):
    """Contesta como Gemini: texto, un JSON o una funcion, segun lo que pidan."""
    g, defs = q.get("generationConfig", {}), {}
    s = g.get("responseSchema") or g.get("responseJsonSchema")
    forzada = (q.get("toolConfig", {}).get("functionCallingConfig", {}) or {}).get("mode") == "ANY"
    if s: parte = {"text": json.dumps(ejemplo(s, s.get("$defs", {})))}
    elif forzada:
        f = q["tools"][0]["functionDeclarations"][0]; s = f.get("parameters") or f.get("parametersJsonSchema") or {}
        parte = {"functionCall": {"name": f["name"], "args": ejemplo(s, s.get("$defs", {}))}}
    else: parte = {"text": "Texto de prueba.\n\nRating: Buy"}
    return {"candidates": [{"content": {"role": "model", "parts": [parte]}, "finishReason": "STOP", "index": 0}], "usageMetadata": {"promptTokenCount": 1, "candidatesTokenCount": 1, "totalTokenCount": 2}, "modelVersion": "falso"}


def caso(n):
    import httpx
    try: import httpx2
    except ImportError: httpx2 = None
    from bot import agentes, archivos as A, clave
    clave.tapar_salidas()
    os.environ.update(GOOGLE_API_KEY=P, GEMINI_API_KEY_REPUESTO=R)
    pedidos, hechos = collections.Counter(), collections.defaultdict(list)
    for lib in filter(None, (httpx, httpx2)):
        def enviar(self, pedido, *a, _real=lib.Client.send, _lib=lib, **k):
            if pedido.url.host != "generativelanguage.googleapis.com": return _real(self, pedido, *a, **k)
            c = pedido.headers.get("x-goog-api-key"); pedidos[c] += 1; q = json.loads(pedido.content)
            hechos[c].append((str(pedido.url), q))
            m = RESPUESTA[n].get(c)
            j = {"error": dict(code=m[0], status=m[1], message=m[2] + " " + c, details=m[3])} if m else google(q)      # a proposito trae la clave: no debe salir
            return _lib.Response(m[0] if m else 200, json=j, request=pedido)
        lib.Client.send = enviar
    agentes.ENTREGA.mkdir(exist_ok=True)
    try: r = agentes.con_claves("BTC-USD", A.config(), agentes.preguntar)
    except RuntimeError as x: r = str(x)
    print(n, "| pedidos con la principal:", pedidos[P], "| con el repuesto:", pedidos[R], "|", r if isinstance(r, str) else (r[1], r[2]))
    if n in ("cancelada", "cupo"):
        assert r[1] in agentes.VOTOS and r[2] == {"uso": "repuesto", "motivo": n} and pedidos[P] and pedidos[R] > 5, (r, pedidos)
        # Los analistas parten a la vez, asi que el orden cambia: cada pedido con la principal busca su pareja con el repuesto.
        fijo = lambda u, q: json.dumps([u] + [q.get(x) for x in ("generationConfig", "tools", "toolConfig", "safetySettings")], sort_keys=True)
        texto = lambda q: json.dumps([q.get("systemInstruction"), q["contents"]], ensure_ascii=False).split()
        assert all(A.config()["agentes"]["modelo"] in u for u, _ in hechos[P] + hechos[R])
        vistos = []
        for u, q in hechos[P]:                # mismo modelo y ajustes exactos; en el texto solo cambian precios y noticias en vivo
            libre = not q.get("tools") and "response" not in json.dumps(q.get("generationConfig", {}))
            if libre and any(texto(q)[:60] == v[:60] for v in vistos): continue      # reintento de la libreria: el mismo pedido, sin formato
            if any(v == texto(q) for v in vistos): continue      # reintento identico
            vistos.append(texto(q))
            igual = max((difflib.SequenceMatcher(None, texto(q), texto(z), False).ratio() for w, z in hechos[R] if fijo(w, z) == fijo(u, q)), default=0)
            print(f"pedido con las mismas instrucciones: {igual:.1%}"); assert igual > .9, igual
        assert len(vistos) == 3               # los tres analistas
    else: assert isinstance(r, str)
    if n == "ocupado": assert pedidos[P] and not pedidos[R], pedidos      # no cambio de clave
    if n in ("dos_canceladas", "cupo_las_dos"): assert pedidos[P] and pedidos[R]


if __name__ == "__main__":
    if sys.argv[1] != "todas": caso(sys.argv[1]); sys.exit()
    ps = [(c, subprocess.Popen([sys.executable, __file__, c], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)) for c in CASOS]
    mal = 0
    for c, p in ps:
        t = p.communicate(timeout=600)[0]; fuga = P in t or R in t; mal += bool(p.returncode or fuga)
        print("\n".join(t.strip().splitlines()[-6:]) if not p.returncode else t[-3000:], "\n  ->", "BIEN" if not p.returncode and not fuga else "MAL", "(se vio una clave)" if fuga else "")
    sys.exit(bool(mal))
