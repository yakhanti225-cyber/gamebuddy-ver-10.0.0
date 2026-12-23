// Headless check: every effect renders, every material shader compiles; writes screenshots to the folder given.
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const out = process.argv[2] || '.';
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 });
  const errors = [];
  p.on('pageerror', (e) => errors.push(e.message)); p.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
  await p.goto('file://' + path.resolve(__dirname, '../preview/index.html'));
  await p.waitForFunction(() => window.FF && window.FF.ready, null, { timeout: 60000 }).catch(() => {});
  if (!(await p.evaluate(() => !!window.FF))) { console.log('NOT READY', await p.textContent('#err'), errors); process.exit(1); }
  for (let i = 0; i < 24; i++) {
    await p.evaluate((i) => { FF.selectFx(i); const e = DATA.effects[i]; FF.S.playing = false; FF.S.t = Math.min(e.hit + .14, e.length); }, i);
    await p.waitForTimeout(500);
    await p.locator('#stage').screenshot({ path: `${out}/fx${String(i).padStart(2, '0')}.png` });
  }
  await p.evaluate(() => FF.setTab('s'));
  for (let i = 0; i < 12; i++) {
    const err = await p.evaluate((i) => { try { FF.labProgram(DATA.materials[i]); FF.selectMat(i); return null; } catch (e) { return DATA.materials[i].name + ': ' + e.message; } }, i);
    if (err) { errors.push(err); continue; }
    await p.waitForTimeout(600);
    await p.locator('#stage').screenshot({ path: `${out}/mat${String(i).padStart(2, '0')}.png` });
  }
  console.log('errors:', errors.length); errors.slice(0, 20).forEach((e) => console.log(e.slice(0, 900)));
  await b.close(); process.exit(errors.length ? 1 : 0);
})();
