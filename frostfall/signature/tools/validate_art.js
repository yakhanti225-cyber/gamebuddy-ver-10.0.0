// Renders every prototype under 6 lights, 3 distances, two moments (motion) and both quality levels.
// Usage: node validate_art.js <output folder for screenshots>
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs');
(async () => {
  const out = process.argv[2] || '.';
  const b = await chromium.launch({ args: ['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 390, height: 844 } });
  const errors = []; p.on('pageerror', (e) => errors.push(e.message));
  await p.goto('file://' + path.resolve(__dirname, '../preview/index.html'));
  await p.waitForFunction(() => window.FFS && window.FFS.ready, null, { timeout: 60000 });
  const rows = await p.evaluate(() => {
    const S = FFS.S, c = document.querySelector('#c'), res = [];
    const grab = (w, h) => { FFS.render(); const k = document.createElement('canvas'); k.width = w; k.height = h; const x = k.getContext('2d'); x.drawImage(c, 0, 0, w, h); return { url: k.toDataURL(), px: x.getImageData(0, 0, w, h).data }; };
    const diff = (a, b) => { let s = 0; for (let i = 0; i < a.length; i += 4) s += Math.abs(a[i]-b[i]) + Math.abs(a[i+1]-b[i+1]) + Math.abs(a[i+2]-b[i+2]); return +(s / (a.length/4) / 3).toFixed(3); };
    S.paused = true; S.cmp = false;
    for (let i = 0; i < DATA.shaders.length; i++) {
      FFS.select(i); const r = { name: DATA.shaders[i].name, lights: {}, dist: {} };
      for (const low of [false, true]) { try { FFS.program(i, low); } catch (e) { r.error = e.message; } }
      if (r.error) { res.push(r); continue; }
      S.yaw = .45; S.pitch = .12; S.zoom = 1; S.t = 2; S.low = false;
      for (const l of Object.keys(FFS.LIGHTS)) { S.light = l; r.lights[l] = grab(195, 211).url; }
      S.light = 'พระอาทิตย์ตก';
      for (const [n, z] of [['near', .55], ['play', 1], ['far', 2.6]]) { S.zoom = z; r.dist[n] = grab(195, 211).url; }
      S.zoom = 1; const a = grab(195, 211).px; S.t = 3.3; r.motion = diff(a, grab(195, 211).px); S.t = 2;
      S.low = true; r.low_diff = diff(a, grab(195, 211).px); S.low = false;
      S.layers = [1,1,1,1]; r.layer_diff = [];
      for (let k = 0; k < 4; k++) { S.layers = [1,1,1,1]; S.layers[k] = 0; r.layer_diff.push(diff(a, grab(195, 211).px)); }
      S.layers = [1,1,1,1]; res.push(r);
    }
    return res;
  });
  for (const r of rows) if (r.error) errors.push(r.name + ' ' + r.error);
  fs.writeFileSync(out + '/art_raw.json', JSON.stringify(rows));
  console.log('errors', errors.length, errors.slice(0, 6).join('\n').slice(0, 3000));
  for (const r of rows) if (!r.error) console.log(r.name.padEnd(26), 'motion', r.motion, 'low', r.low_diff, 'layers', r.layer_diff.join('/'));
  await b.close(); process.exit(errors.length ? 1 : 0);
})();
