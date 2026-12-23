"use strict";
const fill = (sel, names, value) => { const el = $(sel); el.innerHTML = names.map((n) => `<option value="${Array.isArray(n) ? n[0] : n}">${Array.isArray(n) ? n[1] : n}</option>`).join(''); if (value !== undefined) el.value = value; return el; };
const num = ['wet','snow','rain','fall','dens','shake','flash','power'];
function readUi() { for (const k of num) ui[k] = +$('#' + k).value; for (const k of ['light','bg','tier','tierB','mlight']) ui[k] = $('#' + k).value; }
function selectFx(i) {
  S.i = (i + DATA.effects.length) % DATA.effects.length; S.t = 0; S.hidden.clear(); const e = fx(); $('#fx').value = S.i; $('#time').max = e.length;
  const stage = { anticipation: 'ก่อนโจมตี', trail: 'รอยอาวุธ', contact: 'ปะทะ', impact: 'แรงกระแทก', residual: 'ตกค้าง', decal: 'รอยบนพื้น', recovery: 'คืนท่า' };
  $('#layers').innerHTML = e.layers.map((l, i) => `<label class="layer"><input type="checkbox" data-l="${i}" checked> ${l.n}<small>${stage[l.s]} · ${l.t.toFixed(2)}s${l.p === 0 ? ' · สัญญาณสำคัญ' : ''}</small></label>`).join('');
  $('#info').innerHTML = `<b>${e.id} · ${e.th}</b><br>คลาส ${e.cls} · ธาตุ ${e.element}<br>Notify: เริ่มออกท่า ${e.windup}s · โดนเป้า ${e.hit}s · จบ ${e.length}s<br>ซิงก์: ${e.sync}`;
}
function selectMat(i) {
  ST.i = i; const m = DATA.materials[i], vals = matValues(m);
  $('#params').innerHTML = Object.entries(vals).filter(([, v]) => !Array.isArray(v)).map(([k, v]) => { const [a, b] = RANGE[k] || [0, 1];
    return `<label>${k} <span>${+v.toFixed(3)}</span><input type="range" data-p="${k}" min="${a}" max="${b}" step="${(b - a) / 200}" value="${v}"></label>`; }).join('');
  $('#minfo').innerHTML = `<b>${m.id} · ${m.name}</b><br>${m.category} · ${m.shading} · ${m.blend}<br>${m.notes}<br>A (ซ้าย) = ${COMPARE[m.name][0]} · B (ขวา) = ค่าเต็ม<br>แสงในหน้านี้เป็นการประมาณ ไม่ใช่ shading model ของ Unreal`;
}
function setTab(t) {
  S.tab = t; $('#pv').hidden = t !== 'v'; $('#ps').hidden = t !== 's'; $('#pt').hidden = t !== 't'; $('#stage').hidden = t === 't';
  for (const [id, k] of [['#tabV','v'],['#tabS','s'],['#tabT','t']]) $(id).classList.toggle('on', k === t);
}
let last = 0, fps = 0, cpu = 0, gpu = null, timerExt, query = null, pending = null;
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(.1, (now - (last || now)) / 1000); last = now; if (dt > 0) fps = fps ? fps * .93 + .07 / dt : 1 / dt;
  if (S.tab === 't') return;
  readUi();
  const dpr = Math.min(devicePixelRatio || 1, 2), W = Math.round(cv.clientWidth * dpr) & ~1, H = Math.round(cv.clientHeight * dpr);
  if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
  if (pending && gl.getQueryParameter(pending, gl.QUERY_RESULT_AVAILABLE)) { if (!gl.getParameter(timerExt.GPU_DISJOINT_EXT)) gpu = gl.getQueryParameter(pending, gl.QUERY_RESULT) / 1e6; gl.deleteQuery(pending); pending = null; }
  if (timerExt && !pending) { query = gl.createQuery(); gl.beginQuery(timerExt.TIME_ELAPSED_EXT, query); }
  const c0 = performance.now(); stats.particles = 0; stats.draws = 0;
  if (S.tab === 'v') {
    const e = fx();
    if (S.playing) { S.t += dt * S.speed; if (S.t > e.length + .35) S.t = 0; }
    const t = Math.min(S.t, e.length);
    $('#time').value = t; $('#tl').textContent = `${t.toFixed(3)}s · เฟรม ${Math.round(t * 60)}/${Math.round(e.length * 60)}`;
    if (ui.tierB) {
      const half = cv.width / 2;
      renderVfx(ui.tier, t, [0, half - 2]); const p1 = stats.particles; stats.particles = 0;
      renderVfx(ui.tierB, t, [half, half]);
      $('#abl').innerHTML = `<span>${ui.tier}: ${p1}</span><span>${ui.tierB}: ${stats.particles}</span>`; stats.particles += p1;
    } else { renderVfx(ui.tier, t, null); $('#abl').textContent = ''; }
  } else {
    renderLab((now - ST.t0) / 1000);
    $('#abl').innerHTML = ST.cmp ? '<span>A</span><span>B</span>' : '';
  }
  if (query) { gl.endQuery(timerExt.TIME_ELAPSED_EXT); pending = query; query = null; }
  cpu = cpu ? cpu * .9 + (performance.now() - c0) * .1 : performance.now() - c0;
  $('#hud').textContent = `อุปกรณ์นี้ (WebGL)\nFPS ${fps.toFixed(0)}  CPU ${cpu.toFixed(1)} ms\nGPU ${gpu === null ? 'วัดไม่ได้' : gpu.toFixed(1) + ' ms'}\nparticles ${stats.particles}  draws ${stats.draws}`;
}
(async () => {
  try {
    await loadTextures(); initVfx(); initLab();
    timerExt = gl.getExtension('EXT_disjoint_timer_query_webgl2');
    fill('#fx', DATA.effects.map((e, i) => [i, `${e.cls} · ${e.th}`]));
    fill('#light', Object.keys(LIGHTS), 'แสงจันทร์'); fill('#mlight', Object.keys(LIGHTS), 'กลางวัน'); fill('#bg', Object.keys(BGS), 'ลานหิน');
    fill('#tier', Object.keys(TIERS).map((k) => [k, 'คุณภาพ ' + k]), 'High');
    fill('#tierB', [['', 'ไม่เทียบ'], ...Object.keys(TIERS).map((k) => [k, 'เทียบกับ ' + k])], '');
    fill('#mat', DATA.materials.map((m, i) => [i, `${m.id} ${m.name}`]));
    $('#fx').onchange = (e) => selectFx(+e.target.value);
    $('#prev').onclick = () => selectFx(S.i - 1); $('#next').onclick = () => selectFx(S.i + 1);
    const playing = (v) => { S.playing = v; $('#play').textContent = v ? '⏸ หยุด' : '▶ เล่น'; };
    $('#play').onclick = () => playing(!S.playing); $('#replay').onclick = () => { S.t = 0; playing(true); };
    const step = (d) => { playing(false); S.t = clamp((Math.round(S.t * 60) + d) / 60, 0, fx().length); };
    $('#back').onclick = () => step(-1); $('#fwd').onclick = () => step(1);
    $('#speed').onchange = (e) => { S.speed = +e.target.value; };
    $('#time').oninput = (e) => { playing(false); S.t = +e.target.value; };
    $('#layers').onchange = (e) => { const i = +e.target.dataset.l; e.target.checked ? S.hidden.delete(i) : S.hidden.add(i); };
    $('#other').onclick = (e) => { S.other = !S.other; e.target.classList.toggle('on', S.other); e.target.textContent = S.other ? 'มุมมอง: เอฟเฟกต์ของผู้เล่นคนอื่น (ลดรูป)' : 'มุมมอง: เอฟเฟกต์ของเรา'; };
    $('#mat').onchange = (e) => selectMat(+e.target.value);
    $('#cmp').onclick = (e) => { ST.cmp = !ST.cmp; e.target.classList.toggle('on', ST.cmp); };
    $('#params').oninput = (e) => { const k = e.target.dataset.p; matValues(DATA.materials[ST.i])[k] = +e.target.value; e.target.previousElementSibling.textContent = +(+e.target.value).toFixed(3); };
    $('#tabV').onclick = () => setTab('v'); $('#tabS').onclick = () => setTab('s'); $('#tabT').onclick = () => setTab('t');
    $('#texgrid').innerHTML = Object.entries(DATA.textures).map(([n, u]) => `<figure style="margin:0"><img src="${u}" alt="${n}" style="width:100%;background:#000;border-radius:6px"><figcaption style="font-size:11px">${n}</figcaption></figure>`).join('');
    selectFx(0); selectMat(0);
    window.FF = { S, ST, selectFx, selectMat, setTab, labProgram, ready: true };
    requestAnimationFrame(frame);
  } catch (err) { $('#err').textContent = 'เกิดข้อผิดพลาด: ' + err.message; console.error(err); }
})();
