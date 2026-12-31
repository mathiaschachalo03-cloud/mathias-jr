"""Pasa a respuestas.json lo que contesto la IA con la tabla final. Uso: python3 -m pruebas.guardar registro.txt"""
import json, sys
from bot import archivos as A
from pruebas.perdidas import leer_registro

r = {x["i"]: x for x in leer_registro(sys.argv[1])}
(A.RAIZ / "pruebas" / "respuestas.json").write_text(json.dumps([r[i] for i in sorted(r)], ensure_ascii=False, separators=(",", ":")), "utf-8")
print("guardadas", sorted(r))
