// Embeds three.js, one GLB and the preview program in a single web page that opens by double click, without a server.
//   node onepage.mjs model.glb page.html --three node_modules/three [--settings look.json] [--title NAME] [--refs views.json] [--main other_preview.mjs]
//   --refs adds a button that shows the drawings of views.json beside the model. The whole picture files go into the page: leave it out when the drawings must not travel with it
// The three package is not part of this skill (MIT licence, its text is copied into the page). `npm install three@0.172` fetches the version this was written for.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const free = [], opt = { main: join(dirname(fileURLToPath(import.meta.url)), '../assets/preview.mjs') }, args = process.argv.slice(2);
for (let i = 0; i < args.length; i++) if (args[i].startsWith('--')) opt[args[i].slice(2)] = args[++i]; else free.push(args[i]);
const [glb, out] = free; if (!glb || !out || !opt.three) { console.error('node onepage.mjs model.glb page.html --three node_modules/three [--settings look.json] [--title NAME] [--refs views.json] [--main preview.mjs]'); process.exit(2); }
for (const [what, f] of [['model', glb], ['three.js (npm install three@0.172)', join(opt.three, 'build/three.module.js')], ...(opt.settings ? [['settings', opt.settings]] : []), ...(opt.refs ? [['views', opt.refs]] : [])]) if (!existsSync(f)) { console.error(`${what} not found: ${f}`); process.exit(2); }

const A = 'three/addons/', J = join(opt.three, 'examples/jsm'), jsm = existsSync(J) ? J : join(opt.three, 'addons'), read = (...p) => readFileSync(join(...p), 'utf8');
const loader = read(jsm, 'loaders/GLTFLoader.js'), files = { three: read(opt.three, 'build/three.module.js'), [A + 'controls/OrbitControls.js']: read(jsm, 'controls/OrbitControls.js'), [A + 'loaders/GLTFLoader.js']: loader };
if (existsSync(join(opt.three, 'build/three.core.js'))) { files['three-core'] = read(opt.three, 'build/three.core.js'); files.three = files.three.replace(/(['"])\.\/three\.core\.js\1/g, "'three-core'"); }
for (const [, name] of loader.matchAll(/['"]\.\.\/utils\/(\w+\.js)['"]/g)) files[A + 'utils/' + name] = read(jsm, 'utils', name);
files[A + 'loaders/GLTFLoader.js'] = loader.replace(/(['"])\.\.\/utils\/(\w+\.js)\1/g, `'${A}utils/$2'`);

const settings = { ...(opt.settings ? JSON.parse(read(opt.settings)) : {}), ...(opt.title ? { title: opt.title } : {}) }, code = read(opt.main), end = '</' + 'script>', safe = o => JSON.stringify(o).replaceAll('<', '\\u003c');
const refs = [], images = {}; if (opt.refs) for (const [name, v] of Object.entries(JSON.parse(read(opt.refs)))) {
  const f = join(dirname(opt.refs), v.image); if (!existsSync(f)) { console.error(`drawing not found: ${f}`); process.exit(2); }
  const id = String(Object.keys(images).length), known = refs.find(r => r.file === f); if (!known) images[id] = `data:image/${/\.jpe?g$/i.test(f) ? 'jpeg' : /\.webp$/i.test(f) ? 'webp' : 'png'};base64,${readFileSync(f, 'base64')}`;
  refs.push({ file: f, name, image: known ? known.image : id, yaw: v.yaw, scale: v.scale, v0: v.v0, crop: v.crop });
}
if (/<\/script/i.test(code)) throw new Error('the preview program must not contain a closing script tag');
const imports = Object.fromEntries(Object.entries(files).map(([k, v]) => [k, 'data:text/javascript;charset=utf-8;base64,' + Buffer.from(v).toString('base64')])), licence = existsSync(join(opt.three, 'LICENSE')) ? read(opt.three, 'LICENSE') : 'three.js, MIT licence, https://threejs.org';
writeFileSync(out, `<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${(settings.title || '角色').replace(/[<&]/g, '')}</title>
<!-- three.js:
${licence.replaceAll('--', '- -')}
--><body>
<script type="importmap">${JSON.stringify({ imports })}${end}
<script type="application/octet-stream" id="glb-data">${readFileSync(glb).toString('base64')}${end}
<script>window.SETTINGS = ${safe(settings)}; window.GLB = () => { const s = atob(document.getElementById('glb-data').textContent), b = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i); return b.buffer; };${refs.length ? ` window.REFS = ${safe(refs.map(({ file, ...r }) => r))}; window.REF_IMAGES = ${safe(images)};` : ''}${end}
<script type="module">
${code}
${end}</body></html>`);
const raw = readFileSync(glb), model = JSON.parse(raw.subarray(20, 20 + raw.readUInt32LE(12)).toString('utf8'));
if (!(model.materials || []).some(m => m.extras?.shade)) console.log('no material carries `shade`: export with custom properties (export_extras=True), otherwise every shade is one general grey');
console.log(out, (readFileSync(out).length / 1e6).toFixed(2) + ' MB');
