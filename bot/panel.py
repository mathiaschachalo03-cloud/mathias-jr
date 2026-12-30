"""PANEL.md: lo unico que hay que mirar. GitHub lo muestra solo."""
import datetime
from . import archivos as A, cartera as K

NOMBRES = {"reglas": "Solo reglas", "ia": "Reglas + agentes", "rapida": "Rapida", "grandes": "Copia a los grandes", "hold": "Comprar Bitcoin y no tocarlo"}
COLOR = {"reglas": "#1769aa", "ia": "#b4460f", "rapida": "#6b3fa0", "grandes": "#2e7d32", "hold": "#666666"}
ALC = ("reglas", "ia", "rapida", "grandes")
pc = lambda x: f"{x * 100:+.1f}%"
dia = lambda t: datetime.datetime.fromtimestamp(t - 5 * 3600, datetime.timezone.utc).strftime("%d/%m/%Y %H:%M")


def puerta(c, hold, cfg):
    r, g = K.resumen(c), cfg["puerta"]
    return [(f"{g['operaciones']} operaciones cerradas", r["operaciones"] >= g["operaciones"], str(r["operaciones"])),
            ("Ganancia despues de comisiones", r["retorno"] > 0, pc(r["retorno"])),
            ("Mejor que comprar Bitcoin y no tocarlo", r["retorno"] > hold, f"{pc(r['retorno'])} contra {pc(hold)}"),
            (f"Nunca cayo mas de {g['caida_maxima']:.0%}", r["caida"] <= g["caida_maxima"], f"peor caida {r['caida']:.1%}")]


def grafica(h):
    if len(h) < 2:
        return None
    W, H, iz, de, ar, ab = 760, 300, 50, 200, 20, 30
    ys = [f[k] * 100 for f in h for k in COLOR if k in f]
    lo, hi = min(ys + [0]), max(ys + [0]); hi += (hi - lo or 1) * .05
    X = lambda i: iz + (W - iz - de) * i / (len(h) - 1)
    Y = lambda v: ar + (H - ar - ab) * (hi - v) / (hi - lo or 1)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="sans-serif" font-size="12"><rect width="{W}" height="{H}" fill="#fff"/>',
         f'<line x1="{iz}" x2="{W-de}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" stroke="#ccc"/><text x="8" y="{Y(0)+4:.1f}" fill="#444">0%</text>']
    fin = sorted((k for k in COLOR if k in h[-1]), key=lambda k: -h[-1][k]); y_ant = -99
    for k in fin:
        s.append(f'<polyline fill="none" stroke="{COLOR[k]}" stroke-width="2" points="' + " ".join(f"{X(i):.1f},{Y(f[k]*100):.1f}" for i, f in enumerate(h) if k in f) + '"/>')
        y = max(Y(h[-1][k] * 100) + 4, y_ant + 15); y_ant = y
        s.append(f'<text x="{W-de+8}" y="{y:.1f}" fill="{COLOR[k]}">{NOMBRES[k].replace("Comprar Bitcoin y no tocarlo","Bitcoin sin tocar")} {pc(h[-1][k])}</text>')
    s.append(f'<text x="{iz}" y="{H-8}" fill="#444">{dia(h[0]["t"])[:10]}</text><text x="{W-de}" y="{H-8}" text-anchor="end" fill="#444">{dia(h[-1]["t"])[:10]}</text></svg>')
    return "".join(s)


def escribir():
    cfg, e = A.config(), A.leer("estado.json")
    hold, h = e["hold"], e["historia"]
    L = [f"# {cfg['nombre']}", "", f"**Dinero de mentira.** Ultima revision: {dia(e['revisado'])} (hora de Ecuador).", "",
         "| Alcancia | Resultado | Peor caida | Operaciones | Aciertos |", "|---|---|---|---|---|"]
    for k in ALC:
        r = K.resumen(e["carteras"][k])
        L.append(f"| {NOMBRES[k]} | {pc(r['retorno'])} | {r['caida']:.1%} | {r['operaciones']} | {r['aciertos']:.0%} |")
    L += [f"| {NOMBRES['hold']} | {pc(hold)} | {e['hold_caida']:.1%} | 0 | |", ""]
    g = grafica(h)
    if g:
        (A.RAIZ / "estado" / "grafica.svg").write_text(g, "utf-8"); L += ["![Resultado de cada alcancia](estado/grafica.svg)", ""]
    for k in ALC:
        i = e.get("inicios", {}).get(k)      # cada una se compara con Bitcoin desde el dia que empezo
        pasos = puerta(e["carteras"][k], (1 + hold) * e["hold_inicio"] / i["btc"] - 1 if i else hold, cfg)
        L += [f"## Puerta a dinero real: {NOMBRES[k]}", "", "**LISTA**" if all(p[1] for p in pasos) else "**CERRADA**", ""]
        L += [f"- {'Cumple' if ok else 'Falta'}: {n} ({v})" for n, ok, v in pasos] + [""]
    L += ["## Abiertas ahora", ""]
    ab = [f"- {NOMBRES[k]}: {m}, {pc(p['ultimo'] / p['entrada'] - 1)}" for k in ALC for m, p in e["carteras"][k]["posiciones"].items()]
    L += (ab or ["Ninguna."]) + ["", "## Ultimas cerradas", ""]
    ce = sorted(((o["cierra"], k, o) for k in ALC for o in e["carteras"][k]["cerradas"]), key=lambda x: -x[0])[:10]
    L += [f"- {dia(t)} · {NOMBRES[k]} · {o['moneda']}: {pc(o['resultado'])}, {o['motivo_salida']}" for t, k, o in ce] or ["Ninguna todavia."]
    L += ["", "## Que opinaron los agentes", ""] + ([f"- {dia(o['t'])} · {o['moneda']}: {o['voto']}, {'compro' if o['compro'] else 'no compro'}" for o in e["opiniones"][-10:][::-1]] or ["Nada todavia."])
    L += ["", "## Que ha aprendido", ""] + ([f"- {dia(o['t'])} · {o['texto']}" for o in e["aprendizaje"][-10:][::-1]] or ["Nada todavia. Revisa una vez por semana."])
    (A.RAIZ / "PANEL.md").write_text("\n".join(L) + "\n", "utf-8")
