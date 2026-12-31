// Abre el panel ya armado (_sitio) en un Chrome de verdad, en computadora y celular, con los precios vivos reales.
// Falla si hay errores, si algo se sale de la pantalla, si no llegan precios o si los numeros no cuadran con estado/.
// Uso: node pruebas/ver_panel.js _sitio carpeta_de_fotos   (o una direccion https:// en vez de _sitio)
const http = require('http'), fs = require('fs'), path = require('path'), { chromium } = require('playwright-core');
const [, , sitio, fotos] = process.argv, TIPO = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', woff2: 'font/woff2' };
(async () => {
  fs.mkdirSync(fotos, { recursive: true });
  let url = sitio, srv = null; const fallas = [];
  if (!/^https?:/.test(sitio)) {
    srv = http.createServer((q, r) => { const f = path.join(sitio, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html')); fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200, { 'content-type': TIPO[f.split('.').pop()] || 'text/plain' }); r.end(b); }); }).listen(0);
    url = `http://127.0.0.1:${srv.address().port}/`;
  }
  const b = await chromium.launch(process.env.CHROME_CANAL ? { channel: process.env.CHROME_CANAL } : {});
  await Promise.all([['pc', 1440, 900], ['cel', 390, 844]].flatMap(([n, w, h]) => ['inicio', 'ia', 'resumen', 'metricas', 'mercados', 'aprender'].map(async (v, i) => {
    await new Promise(r => setTimeout(r, (i * 2 + (n === 'cel')) * 900));      // de a una: Coinbase limita las conexiones que llegan juntas
    const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 2 }), donde = `${n}-${v}`;
    p.on('pageerror', e => fallas.push(`${donde}: ${e.message}`)); p.on('console', m => m.type() === 'error' && fallas.push(`${donde}: ${m.text()}`));
    await p.goto(`${url}#${v}`);
    await p.waitForFunction(() => document.querySelector('#vivo').classList.contains('si'), null, { timeout: 25000 }).catch(() => fallas.push(`${donde}: no llegaron precios en vivo`));
    await p.waitForTimeout(1500);
    const x = await p.evaluate(async () => { const t = q => document.querySelector(q).textContent, j = async n => (await fetch(n)).json(); return { sale: document.documentElement.scrollWidth - innerWidth, est: t('#est'), tot: t('#tot'), frase: t('#frase'), vivo: t('#vivo'), puerta: t('#puerta-n'), valor: (await j('estado/estado.json')).carteras.reglas.valor }; });
    if (x.sale > 0) fallas.push(`${donde}: se sale ${x.sale} px`);
    const visto = parseFloat(x.tot.replace('−', '-').replace(',', '.')), real = (x.valor - 1) * 100;
    if (!(Math.abs(visto - real) < 8)) fallas.push(`${donde}: dice ${x.tot} y el bot tiene ${real.toFixed(1)}%`);      // solo el movimiento desde la ultima revision
    const y = await p.evaluate(() => ({ voces: document.querySelectorAll('.voz').length, ahora: document.querySelector('#ahora').innerText, todo: document.body.innerText }));
    if (y.voces !== 6) fallas.push(`${donde}: el diccionario tiene ${y.voces} palabras`);
    if (v === 'resumen' && !/Qué está esperando[\s\S]+Con \$100/.test(y.ahora)) fallas.push(`${donde}: falta explicar que espera`);
    if (v === 'inicio') {                     // las tres en prueba arriba, cada una con lo que pidio Matias, y abajo las cuatro rivales
      const z = await p.evaluate(() => [...document.querySelectorAll('.ver')].map(d => d.innerText.replace(/\s+/g, ' '))), r = await p.evaluate(() => document.querySelectorAll('#rivales tbody tr').length); console.log(donde, JSON.stringify(z), (await p.textContent('#i-aviso')) || 'sin avisos');
      if (z.length !== 3 || z.some(t => !/en prueba.*\$.*Tiene comprado.*Última hora.*(comprar|compró|comprado|Compró)/i.test(t))) fallas.push(`${donde}: a una version le falta algo: ${z}`);
      if (r !== 4) fallas.push(`${donde}: hay ${r} rivales`);
      for (const q of ['activa', 'paciente', 'kimi']) { await p.click(`[data-x="n:h:${q}"]`); if (!await p.evaluate(() => document.querySelector('#explica').open && document.querySelectorAll('#x-hoja .pasos li').length > 2)) fallas.push(`${donde}: no explica ${q}`); await p.click('.cerrar'); }
      await p.evaluate(() => scrollTo(0, 0)); await p.screenshot({ path: path.join(fotos, donde + '-entera.png'), fullPage: true });
    }
    if (v === 'mercados') {                   // graficas con velas de Coinbase, el camino y las cuentas grandes
      for (const m of ['ETH-USD', 'PAXG-USD', 'BTC-USD']) for (const t of [7, 30, 1]) { await p.click(`[data-m3="${m}"]`); await p.click(`[data-t="${t}"]`); await p.waitForFunction(() => +document.querySelector('#velas').dataset.n > 90, null, { timeout: 9000 }).catch(() => fallas.push(`${donde}: sin velas de ${m} en ${t} días`)); await p.waitForTimeout(250); }
      const z = await p.evaluate(() => [document.querySelectorAll('#camino li').length, document.querySelectorAll('.bolas i').length, document.querySelector('#camino').innerText.replace(/\s+/g, ' ')]); console.log(donde, JSON.stringify(z)); if (z[0] !== 5 || !z[1]) fallas.push(`${donde}: falta el camino o los grandes`);
    }
    if (v === 'ia') { const n = await p.evaluate(() => [document.querySelectorAll('#v-ia .compara tbody tr').length, document.querySelectorAll('#v-ia .cree').length]); if (n[0] !== 4 || n[1] < 1) fallas.push(`${donde}: faltan versiones o predicciones: ${n}`); }
    if (!await p.evaluate(() => { scrollTo(0, 1e6); const r = document.querySelector('.mentira').getBoundingClientRect(); return r.width > 0 && r.top >= 0 && r.bottom < innerHeight; })) fallas.push(`${donde}: no se ve "Dinero de mentira"`);
    if (v === 'resumen') {                    // la tabla con las cuatro alcancias, y cada una se puede abrir
      const t = await p.evaluate(() => [...document.querySelectorAll('#tabla tbody tr')].map(r => r.innerText.replace(/\s+/g, ' '))); console.log(donde, t.join(' | ')); if (t.length !== 4) fallas.push(`${donde}: la tabla tiene ${t.length} alcancías`);
      if (await p.evaluate(() => /Reglas \+ agentes|Cuidadosa|Sube y baja/.test(document.body.innerText))) fallas.push(`${donde}: se ve una archivada`);
      for (const q of ['rapida', 'grandes', 'reglas']) { await p.click(`.quien [data-k=${q}]`); if (/NaN|undefined|Infinity/.test(await p.evaluate(() => document.body.innerText))) fallas.push(`${donde}: dato roto en ${q}`); }
    }
    if (/NaN|undefined|Infinity/.test(y.todo)) fallas.push(`${donde}: hay un dato roto a la vista`);
    if (v === 'resumen') console.log(donde, JSON.stringify(x), y.ahora.replace(/\s+/g, ' '));
    await p.evaluate(() => scrollTo(0, 0)); await p.screenshot({ path: path.join(fotos, donde + '.jpg'), type: 'jpeg', quality: 70 });
    await p.close();
  })));
  await b.close(); srv?.close();
  if (fallas.length) { console.error('FALLAS\n' + fallas.join('\n')); process.exit(1); }
  console.log('Panel bien en computadora y celular.');
})();
