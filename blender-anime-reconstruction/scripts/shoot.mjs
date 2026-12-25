// Photographs a page made by onepage.mjs with the cameras of the drawings (views.json), freely, or with the fixed set for reviewers.
//   node shoot.mjs page.html outdir --views views.json [name …] [--zoom 2]
//   node shoot.mjs page.html outdir --free "left=90,2,1.5,1.4" --free "top=0,80,1.5,1.4" [--size 800x800]      yaw, pitch, height (m), distance (m)[, sideways (m)]
//   node shoot.mjs page.html outdir --review 1.47      height of the irises (m). Writes contact sheets sheet_*.png, the single pictures go to outdir/cells
//   --weight 0.5  with --expr, set the selected key to this weight (0..1, default 1). Keep each batch in its own directory.
//   --expr all | moods | 閉眼,微笑      every --free picture is taken once calm (left_calm.png) and once per shape key (left_閉眼.png)
// The first two take [--mode toon|clay|wire|normal|mask], all three [--do "setExpr({blink:1})"] [--browser msedge|chrome]
// Needs playwright-core in the folder you call it from (`npm install playwright-core`) and an installed Edge or Chrome. It downloads no browser.
import { existsSync, mkdirSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const { chromium } = createRequire(pathToFileURL(join(process.cwd(), 'x.js')))('playwright-core'), free = [], opt = { zoom: 2, mode: 'toon', size: '800x800', browser: 'msedge', free: [], do: [] }, args = process.argv.slice(2);
for (let i = 0; i < args.length; i++) if (!args[i].startsWith('--')) free.push(args[i]); else { const k = args[i].slice(2), v = args[++i]; if (Array.isArray(opt[k])) opt[k].push(v); else opt[k] = v; }
const [page, out, ...names] = free, jobs = [], stop = why => { console.error(why); process.exit(2); };
const weight = Object.hasOwn(opt, 'weight') ? Number(opt.weight) : 1;
if (Object.hasOwn(opt, 'weight') && (!opt.expr || !opt.weight?.trim() || !Number.isFinite(weight) || weight < 0 || weight > 1))
  stop('--weight requires --expr and a number in [0,1]');
if (opt.views) for (const [n, v] of Object.entries(JSON.parse(readFileSync(opt.views, 'utf8')))) {
  if (names.length && !names.includes(n)) continue; const [x, y, w, h] = v.crop;
  jobs.push([n, `lock(${v.yaw}, ${(x + w / 2 - v.u0) / v.scale}, ${(v.v0 - y - h / 2) / v.scale}, ${h / v.scale})`, Math.round(w * opt.zoom), Math.round(h * opt.zoom)]);
}
for (const f of opt.free) { const [n, v] = f.split('='), [w, h] = opt.size.split('x').map(Number); jobs.push([n, `view([${v}], true)`, w, h]); }
if (opt.expr && !opt.free.length) stop('--expr needs at least one --free camera');
if (!page || !out || !jobs.length && opt.review === undefined) stop('nothing to photograph: give --views views.json, --free name=yaw,pitch,height,distance or --review eye-height');
if (!existsSync(page)) stop(`page not found: ${page}`);
if (!['toon', 'clay', 'wire', 'normal', 'mask'].includes(opt.mode)) stop('--mode toon, clay, wire, normal or mask');
if (opt.review !== undefined && !(+opt.review > 0)) stop('--review needs the height of the irises in metres');

// The set for reviewers never changes, so that two reviews can be compared. t = top of the hair, e = height of the irises, f = distance that fits the head.
// name, columns, width, height of a picture, cameras, mode, shape key per picture
function reviewSet(t, e, keys) {
  const f = 8 * (t - e), at = (list, ...rest) => list.map(v => [...[v].flat(), ...rest]), part = (...list) => list.map(([yaw, pitch, ...m]) => [yaw, pitch, ...m.map(q => q * t)]);
  return [
    ['body', 4, 520, 1000, at([0, 45, 90, 135, 180, -135, -90, -45], 4, .52 * t, 2.6 * t)],
    ['head_1', 4, 700, 700, at([[0, 0], [30, 0], [-30, 0], [60, 0], [-60, 0], [90, 0], [-90, 0], [135, 5]], e, f)],
    ['head_2', 4, 700, 700, at([[180, 5], [-135, 5], [20, 35], [-20, 35], [0, -25], [40, -25], [150, 40], [0, 80]], e, f)],
    ['parts_1', 3, 700, 700, part([0, 0, .7, .77], [45, 5, .7, .77], [-45, 5, .7, .77], [180, 5, .7, .77], [100, 0, .7, .77], [30, 10, .36, .9])],
    ['parts_2', 3, 700, 700, [...part([62, 4, .47, .53, .14], [-62, 4, .47, .53, -.14], [120, 4, .47, .53, .14], [40, 12, .08, .65], [160, 12, .08, .65]), [25, 0, e, .33 * f]]],
    ['expressions', 5, 620, 620, keys.map(() => [12, 0, e, .54 * f]), 'toon', keys],
    ['clay', 4, 620, 620, at([[0, 4], [35, 4], [90, 4], [135, 4], [180, 4], [-135, 4], [-90, 4], [0, 80]], e, f), 'clay'],
  ].filter(s => s[4].length);
}

mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ channel: opt.browser, headless: true, args: ['--enable-gpu', '--ignore-gpu-blocklist', '--force-color-profile=srgb', ...(process.platform === 'win32' ? ['--use-angle=d3d11'] : [])] }), bad = [];
async function open() {
  const p = await browser.newPage(); let broken = false; p.on('pageerror', e => { broken = true; bad.push(String(e)); }); p.on('console', c => c.type() === 'error' && bad.push(c.text().slice(0, 400)));
  await p.goto(pathToFileURL(resolve(page)).href); for (let i = 0; i < 600 && !broken && !await p.evaluate('window.READY === true'); i++) await p.waitForTimeout(100);
  if (!await p.evaluate('window.READY === true')) throw new Error('page not ready: ' + (bad.join('\n') || 'waited 60 seconds'));
  await p.evaluate(`bare(); setMode(${JSON.stringify(opt.mode)}); ${opt.do.join(';')}; 0`); return p;
}
async function photo(p, js, width, height, path) { await p.setViewportSize({ width, height }); await p.evaluate(js + '; 0'); await p.waitForTimeout(250); await p.screenshot({ path }); }
const written = new Set();
function pictureName(name) {
  // Keep the neutral frame even for a key called "calm". Treat case-only
  // collisions alike on all platforms. Labels from the GLB are never paths.
  const stem = name.normalize('NFC').replace(/[\\/:*?"<>|\x00-\x1f]/g, '_').replace(/[ .]+$/g, '') || 'view';
  const base = /^(?:con|nul|prn|aux|com\d|lpt\d)(?:\.|$)/i.test(stem) ? '_' + stem : stem;
  let candidate = base;
  for (let i = 2; written.has(candidate.toLowerCase()); i++) candidate = base + '__' + i;
  written.add(candidate.toLowerCase());
  return candidate;
}
try {
  for (const locked of [true, false]) {      // a locked camera changes the lens, so free pictures get a fresh page
    const some = jobs.filter(j => j[1].startsWith('lock') === locked); if (!some.length) continue;
    const p = await open(); let list = some;
    if (!locked && opt.expr) {      // the names go through the page, so a key that does not exist is an error and not a calm face
      const { keys, moods = keys } = await p.evaluate('info()'), want = opt.expr === 'all' ? keys : opt.expr === 'moods' ? moods : opt.expr.split(','), no = want.filter(k => !keys.includes(k)); if (no.length) throw new Error(`the model has no shape key ${no.join(', ')}. It has: ${keys.join(', ')}`);
      list = some.flatMap(([n, js, w, h]) => ['', ...want].map(k => [`${n}_${k || 'calm'}`, `setExpr(${JSON.stringify(Object.fromEntries(keys.map(q => [q, q === k ? weight : 0])))}); ${js}`, w, h]));
    }
    for (const [n, js, w, h] of list) { const file = pictureName(n); await photo(p, js, w, h, join(out, file + '.png')); console.log(file, `${w}x${h}`); }
    await p.close();
  }
  if (opt.review !== undefined) {
    const p = await open(), { size, low, keys, moods = keys } = await p.evaluate('info()'); if (!size || !keys) throw new Error('this page does not tell its measurements, make it with the onepage.mjs of this folder');
    const top = low + size[1], eye = +opt.review;
    if (eye > top - .01 || eye < top / 2) throw new Error(`--review ${eye}: the irises cannot be there, the hair ends at ${top.toFixed(3)} m`);
    mkdirSync(join(out, 'cells'), { recursive: true });
    for (const [name, columns, w, h, cameras, mode = 'toon', key = []] of reviewSet(top, eye, moods)) {
      const cells = []; for (const [i, v] of cameras.entries()) {
        const path = join(out, 'cells', `${name}_${i + 1}.png`), rest = Object.fromEntries(keys.map(k => [k, +(k === key[i])]));
        await photo(p, `setMode('${mode}'); ${key.length ? `setExpr(${JSON.stringify(rest)}); ` : ''}view(${JSON.stringify(v)}, true)`, w, h, path); cells.push([path, key[i] ?? `轉 ${v[0]}　俯 ${v[1]}`]);
      }
      if (key.length) await p.evaluate(`setExpr(${JSON.stringify(Object.fromEntries(keys.map(k => [k, 0])))}); 0`);
      const s = await browser.newPage({ viewport: { width: columns * (w + 8) - 8, height: Math.ceil(cells.length / columns) * (h + 28) } }), text = q => String(q).replace(/[&<>]/g, c => `&#${c.charCodeAt(0)};`);
      await s.setContent(`<style>body{margin:0;background:#fff;color:#222;font:17px/28px "Microsoft JhengHei UI","Noto Sans TC","PingFang TC",sans-serif;display:grid;grid-template-columns:repeat(${columns},${w}px);gap:0 8px}img{display:block}</style>${cells.map(([file, label], i) => `<div>${i + 1}　${text(label)}<img src="data:image/png;base64,${readFileSync(file, 'base64')}"></div>`).join('')}`);
      await s.screenshot({ path: join(out, `sheet_${name}.png`) }); await s.close(); console.log(`sheet_${name}`, cells.length);
    }
    await p.close();
  }
} finally { await browser.close(); }
if (bad.length) { console.log([...new Set(bad)].join('\n')); process.exitCode = 1; }
