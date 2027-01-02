// Abre el panel ya armado en un Chrome de verdad, en computadora y celular, con precios en vivo.
// Falla si hay errores, si algo se sale de la pantalla, si no llegan precios o si el dinero no cuadra.
// Uso: node pruebas/ver_panel.js _sitio carpeta_de_fotos   (o una direccion https:// en vez de _sitio)
const http = require('http'), fs = require('fs'), path = require('path'), { chromium } = require('playwright-core');
const [, , sitio, fotos] = process.argv, TIPO = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', woff2: 'font/woff2' };
(async () => {
  fs.mkdirSync(fotos, { recursive: true }); let url = sitio, srv = null; const fallas = [];
  if (!/^https?:/.test(sitio)) {
    srv = http.createServer((q, r) => { const f = path.join(sitio, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html')); fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200, { 'content-type': TIPO[f.split('.').pop()] || 'text/plain' }); r.end(b); }); }).listen(0);
    url = `http://127.0.0.1:${srv.address().port}/`;
  }
  const b = await chromium.launch(process.env.CHROME_CANAL ? { channel: process.env.CHROME_CANAL } : {});
  for (const [n, w, h] of [['pc', 1440, 900], ['cel', 390, 844], ['chico', 320, 640]]) for (const v of ['hoy', 'esperar']) {
    const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 2 }), donde = `${n}-${v}`;
    p.on('pageerror', e => fallas.push(`${donde}: ${e.message}`)); p.on('console', m => m.type() === 'error' && fallas.push(`${donde}: ${m.text()}`));
    await p.goto(`${url}#${v}`); await p.waitForFunction(() => document.body.dataset.vivo === 'si', null, { timeout: 25000 }).catch(() => fallas.push(`${donde}: no llegaron precios en vivo`)); await p.waitForTimeout(1500);
    const x = await p.evaluate(async () => { const c = await (await fetch('estado/cuenta.json')).json(), t = q => document.querySelector(q).innerText; return { sale: document.documentElement.scrollWidth - innerWidth, valor: t('#valor'), real: c.historia.at(-1)[1], abiertas: Object.keys(c.posiciones).length, filas: document.querySelectorAll('#lista details').length, aviso: t('#aviso'), mentira: document.querySelector('.mentira').getBoundingClientRect().top >= 0 }; });
    console.log(donde, JSON.stringify(x)); const num = parseFloat(x.valor.replace(/[$.]/g, '').replace(',', '.'));
    if (x.sale > 0) fallas.push(`${donde}: se sale ${x.sale} px`); if (v === 'hoy' && Math.abs(num / x.real - 1) > .03) fallas.push(`${donde}: dice ${x.valor} y el bot tiene ${x.real}`);
    if (x.filas !== x.abiertas) fallas.push(`${donde}: muestra ${x.filas} de ${x.abiertas} operaciones`); if (x.aviso) fallas.push(`${donde}: aviso: ${x.aviso}`); if (!x.mentira) fallas.push(`${donde}: no se ve "Dinero de mentira"`);
    if (v === 'hoy' && x.filas && n === 'cel') { await p.click('#lista summary'); if (!/en 20 y/.test(await p.innerText('#lista .porque'))) fallas.push(`${donde}: no explica la operacion`); }
    if (v === 'hoy') {                        // el personaje se mueve, ve velas reales y cambia de moneda
      const mano = () => p.evaluate(() => ['m1', 'm2'].map(q => document.querySelector('#r-' + q).getAttribute('cy')).join()), vistos = new Set(), primera = await p.textContent('#r-moneda');
      for (let i = 0; i < 20; i++) { vistos.add(await mano()); await p.waitForTimeout(130); } if (vistos.size < 6) fallas.push(`${donde}: el personaje no se mueve`);
      if (x.abiertas && !await p.waitForFunction(() => document.querySelectorAll('#r-velas rect').length > 10, null, { timeout: 30000 }).then(() => 1, () => 0)) fallas.push(`${donde}: sin velas en su pantalla`);
      if (x.abiertas > 1) await p.waitForFunction(m => document.querySelector('#r-moneda').textContent !== m, primera, { timeout: 15000 }).catch(() => fallas.push(`${donde}: no cambia de moneda`));
      console.log(donde, 'posturas', vistos.size, await p.innerText('#dice'));
    }
    await p.screenshot({ path: path.join(fotos, donde + '.png'), fullPage: n !== 'pc' }); await p.close();
  }
  await b.close(); srv?.close(); if (fallas.length) { console.error(fallas.join('\n')); process.exit(1); } console.log('Panel bien.');
})();
