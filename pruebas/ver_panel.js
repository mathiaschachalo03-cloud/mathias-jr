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
  await Promise.all([['pc', 1440, 900], ['cel', 390, 844]].flatMap(([n, w, h]) => ['resumen', 'metricas', 'mercados', 'aprender'].map(async v => {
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
    if (/NaN|undefined|Infinity/.test(y.todo)) fallas.push(`${donde}: hay un dato roto a la vista`);
    if (v === 'resumen') console.log(donde, JSON.stringify(x), y.ahora.replace(/\s+/g, ' '));
    await p.screenshot({ path: path.join(fotos, donde + '.jpg'), type: 'jpeg', quality: 70 });
    await p.close();
  })));
  await b.close(); srv?.close();
  if (fallas.length) { console.error('FALLAS\n' + fallas.join('\n')); process.exit(1); }
  console.log('Panel bien en computadora y celular.');
})();
