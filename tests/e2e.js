/* Проверка в браузере: сначала dotnet publish src/OverPuzzle.Web -c Release -o publish, потом node tests/e2e.js [папка для снимков] */
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..', 'publish', 'wwwroot'), shots = process.argv[2], assert = require('assert');
const MT = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.ttf': 'font/ttf', '.webmanifest': 'application/json', '.wasm': 'application/wasm', '.json': 'application/json' };
const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html')); fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': MT[path.extname(f)] || 'application/octet-stream' }); r.end(d); }); });
const wait = ms => new Promise(r => setTimeout(r, ms));
async function run(br, label, opt) {
  const cx = await br.newContext(opt), p = await cx.newPage(), errs = [], miss = new Set();
  p.on('pageerror', e => errs.push(e.message)); p.on('response', r => r.status() >= 400 && miss.add(path.basename(r.url())));
  const url = `http://localhost:${srv.address().port}/index.html#dev`, snap = n => shots && p.screenshot({ path: `${shots}/${label}_${n}.png` });
  const st = () => p.evaluate(() => OP.state()), ready = async () => { await p.waitForSelector('#mGo', { timeout: 60000 }); await p.waitForFunction(() => window.OP, null, { timeout: 20000 }); await wait(900); };
  const idle = async () => { for (let i = 0; i < 80 && (await st()).busy; i++) await wait(60); };
  await p.goto(url); await ready(); await snap('01_menu');
  await p.click('#mGo'); await wait(2500); await snap('02_board');
  for (let i = 0; i < 9 && (await st()).phase === 'Board'; i++) { await p.keyboard.press('ArrowUp'); await wait(420); }
  await wait(1700); assert.equal((await st()).phase, 'World'); await wait(900); await snap('03_world');
  // шаг касанием по клетке
  const y0 = (await st()).y, box = p.viewportSize();
  await p.evaluate(() => OP.calm()); await idle();
  for (let y = box.height * 0.8; y > box.height * 0.2 && (await st()).y === y0; y -= 12) { await p.mouse.click(box.width / 2, y); }
  assert.ok((await st()).y > y0, 'касание не сработало'); await wait(500);
  const C = s => p.click(`#card [data-s="${s}"]`), B = t => p.locator('#card .pbtn', { hasText: new RegExp('^' + t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '$') }).first().click();
  const seq = async l => { for (const m of l) { await C(m.slice(0, 2)); await C(m.slice(2)); await wait(750); } };
  const spin = async w => { const u = p.locator('#card > div .dials:visible .dial'); for (let i = 0; i < 4; i++) for (let n = w.charCodeAt(i) - 65; n--;) await u.nth(i).locator('button').first().click(); };
  const solve = [
    () => seq(['b3b8', 'd1d8']),
    async () => { for (let i = 0; i < 3; i++) await B('▶'); await B('Это ответ'); },
    async () => { await spin('KING'); await B('Открыть'); },
    async () => { for (const c of 'ШАХТА') await B(c); },
    async () => { for (const s of ['e1', 'c2', 'f4', 'a8', 'g7', 'e3', 'b8', 'd6']) await C(s); },
    async () => { for (const s of await p.$$eval('#card .sq:has(img)', a => a.map(x => x.dataset.s))) { if (await p.locator('#card .sq.good').count()) break; await C(s); } },
    async () => { const pos = () => p.$$eval('#card .jt', a => a.map(e => +e.dataset.v)); for (let i = 0; i < 12; i++) { const o = await pos(); if (o[i] !== i) { await p.locator('#card .jt').nth(i).click(); await p.locator('#card .jt').nth(o.indexOf(i)).click(); await wait(40); } } },
    async () => { const fix = await p.$$eval('#card .sq.fix', a => a.map(x => x.dataset.s)); const s = await p.evaluate(f => OP.queens(f.join(',')), fix); for (const q of s) if (!fix.includes(q)) await C(q); },
    async () => { for (const s of ['c2', 'a3', 'b1', 'd2', 'b3', 'c1', 'd3', 'b2', 'd1', 'c3', 'a2']) await C(s); },
    async () => { await spin('MATE'); await B('Дальше'); await seq(['b3g8', 'h6f7']); }
  ];
  for (let k = 0; k < 10; k++) {
    await idle(); await p.evaluate(k => { OP.go(4000, k * 800 + 47); OP.calm(); }, k); await wait(250);
    assert.equal((await st()).gate, k); await p.keyboard.press('ArrowUp'); await wait(350); await snap(`10_gate${k}`);
    await solve[k](); await wait(1700); assert.ok((await st()).opened.includes(k), 'ворота ' + k);
    if (k === 0) await snap('20_reward');
    await p.locator('#card .gift').first().click(); await wait(300);
    if (await p.getByText('Инвентарь полон').count()) await B('Оставить как есть'); await wait(200);
    if (k === 0) await snap('21_portal'); await B('Войти в портал'); await wait(1500);
    assert.equal((await st()).y, k < 9 ? (k + 1) * 800 : 7944);
  }
  // каждая загадка сундука открывается и решается хотя бы ключом
  for (let i = 0; i < 6; i++) { const n = (await st()).puzzles; await p.evaluate(i => { OP.bag('Key'); OP.chest(i); }, i); await wait(500); await snap(`30_chest${i}`); await B('Открыть ключом 64'); await wait(450); assert.equal((await st()).puzzles, n + 1); }
  await p.evaluate(() => { OP.bag('Knight,Queen,Shield,Key'); OP.go(1234, 1634); }); await wait(700); await snap('40_play');
  await p.locator('#inv button').first().click(); await wait(200); await snap('41_item'); await p.locator('#bubble .main').click(); await wait(500); assert.equal((await st()).form, 'n'); await snap('42_knight');
  await p.evaluate(() => document.getElementById('bWait').click()); await wait(1200); const X = (await st()).x; await p.reload(); await ready(); assert.equal(await p.locator('#mGo').textContent(), 'Продолжить'); await p.click('#mGo'); await wait(500); assert.equal((await st()).x, X); console.log(label, 'кадр, мс:', (await st()).ms);
  await p.evaluate(() => { OP.go(4000, 7998); OP.calm(); }); await wait(300); await p.keyboard.press('ArrowUp'); await wait(1500); await snap('50_win'); assert.ok(await p.getByText('Победа!').count());
  console.log(label, 'OK', 'ошибок:', errs.length, errs.slice(0, 3), 'не найдено файлов:', miss.size, [...miss].slice(0, 5)); await cx.close(); if (errs.length) process.exitCode = 1;
}
srv.listen(0, async () => {
  const br = await chromium.launch();
  try { await Promise.all([run(br, 'pc', { viewport: { width: 1280, height: 720 } }), run(br, 'phone', { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true })]); }
  catch (e) { console.error(e); process.exitCode = 1; } await br.close(); srv.close();
});
