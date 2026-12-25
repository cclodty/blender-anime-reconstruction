// Two-tone preview of ONE character GLB with ink lines and cast shadows. onepage.mjs embeds this file, three.js and the model in a single web page.
// Object and material names are matched with the regular expressions below. Override any of them with a settings file instead of editing this one.
// Materials may carry two extras (Blender custom properties): `light` = sRGB 0..1 colour in light, `shade` = colour in shade divided by colour in light.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

// An entry of the settings file replaces the whole default entry, only `sun` is merged. So copy the default values that are still needed.
const C = Object.assign({
  title: '角色', background: '#c9cbd0',
  hair: '^Hair',                                                                 // hidden by the hair button
  noCast: '^(Eye|Iris|Lash|Brow|Nail|Ear|Hand|Cuff|SkirtFold|HairSide)',         // small parts close to the skin throw long, broken shadows
  noReceive: '^(Hair|SkirtFold)',                                                // painted locks carry their own shade
  noLine: '^(Eye|Iris|Lash|Brow|Nail)',
  unlit: '(^|_)(iris|eye_white|black)(\\.|$)',                                     // material names. Bound to whole words: black_boot is not black, neckwear is not an ear
  edge: [['(^|_)(face|ear)(_|\\.|$)', -.60], ['.', .10]],                         // material name, cosine at which light turns into shade
  line: [['^Head', .6, .011], ['^Ear', .6, .003], ['^Collar$', -2.5, 0], ['.', .6, 0]],      // object name, how far the ink lies behind the edge: in line widths, in metres, and optionally times the width. Negative = one more line in front of close neighbours (cloth on skin)
  thin: [],                                                                      // finer line around a point: [object name, [x, y, z] in metres (glTF axes), radius, share of the width left in the middle]. For the nose
  overFade: null,              // [full yaw, stop yaw, full pitch, stop pitch] in degrees, model facing +Z
  silhouetteOnly: null,        // object regexp: guard all their interiors from their own inverted outlines
  over: null,                                                                    // [material name, metres]: drawn over what lies less than this in front of it. For brows below a fringe: ['^brow_', .04]
  ink: [],                                                                       // material name, linear RGB of the line before it is darkened. Default: the colour in light
  lineShare: .003, lineMax: .0028,                                               // line width: share of the picture height, but never more than this many metres
  lids: '眨眼|閉眼|笑彎|blink',                                                   // shape keys whose moving points get no line
  lidFade: 2e-4,                                                                 // metres: skin that moves this far with those keys has no line at all, less far = thinner. About .004 when the edge of the far cheek has a gap beside the eye
  fine: '_|^(臉紅|blush)$',                                                       // shape keys that are single channels (眉_上抬). When there are any, the panel shows the other keys as buttons and these as sliders in groups
  blink: '^(閉眼|眨眼|blink)$',                                                   // the shape key of the automatic blink
  standIns: [['^Head', { shrink: .009 }]],                                       // object name, invisible copy that throws the shadow instead: shrink (m), halfWidth (m, leaves out the sleeves)
  hem: '^Skirt$',                                                                // pleated skirt: a ring just behind the hem closes the gaps between the panels for the shadow on the legs
  sun: { turn: 21, height: 1.75, away: 2.2 },                                    // degrees to the viewer's left, metres above the middle, metres away
  views: {},                                                                     // name: [yaw, pitch, height, distance, sideways]; added to or replacing the computed ones
}, window.SETTINGS || {}); C.sun = { turn: 21, height: 1.75, away: 2.2, ...C.sun };
function viewBias(angles) {
  if (angles == null) return '1.0';
  if (!Array.isArray(angles) || angles.length !== 4 || !angles.every(Number.isFinite))
    throw new Error('overFade expects four finite angles');
  const [a,b,c,d] = angles;
  if (!(0 <= a && a < b && b <= 90 && 0 <= c && c < d && d <= 90))
    throw new Error('overFade needs increasing yaw and pitch pairs between 0 and 90 degrees');
  // Third row of the view rotation is the camera's local +Z in world space.
  const rad = Math.PI / 180, [ca,cb,sc,sd] = [Math.cos(a*rad),Math.cos(b*rad),Math.sin(c*rad),Math.sin(d*rad)].map(x => x.toFixed(8));
  if (ca === cb || sc === sd) throw new Error('overFade angle interval too small');
  return `smoothstep(${cb}, ${ca}, viewMatrix[2][2] / max(length(vec2(viewMatrix[0][2],viewMatrix[2][2])), 0.00001)) * (1.0-smoothstep(${sc}, ${sd}, abs(viewMatrix[1][2])))`;
}
const browBias = viewBias(C.overFade);
const is = r => { const e = new RegExp(r); return s => e.test(s || ''); }, pick = (table, s) => (table.find(([r]) => new RegExp(r).test(s || '')) || []).slice(1);

document.head.append(Object.assign(document.createElement('style'), { textContent: `
:root{color-scheme:light;--ink:#22313f;--line:#22313f22;--accent:#2f7079;--paper:#fbf8f2ee}
*{box-sizing:border-box}html,body{margin:0;height:100%;overflow:hidden;background:${C.background};color:var(--ink);font:14px/1.5 "Noto Sans TC","Microsoft JhengHei UI","PingFang TC",sans-serif}
body>canvas{position:fixed;inset:0;display:block;touch-action:none}
header{position:fixed;left:20px;top:16px;pointer-events:none}header b{font-size:22px;letter-spacing:.06em;font-weight:600}header span{display:block;font-size:13px;opacity:.72}
nav{position:fixed;left:50%;bottom:12px;transform:translateX(-50%);display:flex;gap:4px 14px;flex-wrap:wrap;justify-content:center;width:max-content;max-width:calc(100vw - 24px);background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:7px 12px}
.g{display:flex;gap:2px;align-items:center;flex-wrap:wrap;justify-content:center}
button{white-space:nowrap;font:inherit;color:inherit;background:none;border:1px solid transparent;border-radius:8px;padding:5px 10px;cursor:pointer}button:hover{background:#22313f12}button:focus-visible,input:focus-visible,summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}button[aria-pressed=true]{background:var(--accent);color:#fff}
aside{position:fixed;right:16px;top:16px;width:236px;max-height:calc(100vh - 120px);overflow:auto;background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:12px 14px}summary{font-weight:600;cursor:pointer;border-radius:6px}details[open] summary{margin-bottom:6px}label{display:grid;grid-template-columns:minmax(52px,auto) 1fr;align-items:center;gap:8px;margin:3px 0}input[type=range]{width:100%;accent-color:var(--accent)}aside button{border-color:var(--line)}aside details+details{border-top:1px solid var(--line);margin-top:8px;padding-top:8px}.moods{display:grid;grid-template-columns:repeat(3,1fr);gap:5px;margin-bottom:6px}.moods button{padding:5px 2px;white-space:normal}.row{display:flex;gap:5px;flex-wrap:wrap;border-top:1px solid var(--line);margin-top:8px;padding-top:9px}.row button{padding:4px 8px;font-size:13px}fieldset{border:0;padding:0;margin:0 0 6px;min-width:0}legend{font-size:12px;opacity:.75;padding:4px 0 0}
#ref{position:fixed;left:20px;bottom:76px;margin:0;width:min(300px,34vw);background:var(--paper);border:1px solid var(--line);border-radius:12px;overflow:hidden}#ref[hidden]{display:none}#ref canvas{position:static;width:100%;display:block}#ref figcaption{display:flex;gap:2px;justify-content:center;flex-wrap:wrap;padding:5px}
@media(max-width:720px){aside{width:auto;padding:8px 12px}aside:has(details[open]){width:196px}nav{gap:4px 10px;padding:7px 8px}button{padding:8px 7px}#ref{bottom:128px}header span{display:none}}` }));

// ---- cast shadows: a wide soft edge, cut at one half, so that every border is one smooth curve.
// The slope of the receiving surface comes from its smooth normal. Screen derivatives change from triangle to triangle and fray the border.
const slopeU = { uLR: { value: new THREE.Vector3() }, uLU: { value: new THREE.Vector3() }, uLF: { value: new THREE.Vector3() } };
{
  const chunk = THREE.ShaderChunk, N = innerWidth < 720 ? 16 : 36, before = chunk.shadowmap_pars_fragment;
  chunk.shadowmap_pars_fragment = before.replace('float texture2DCompare(', 'uniform vec3 uLR, uLU, uLF;\nfloat texture2DCompare(').replace(/#if defined\( SHADOWMAP_TYPE_PCF \)[\s\S]*?#elif/, `#if defined( SHADOWMAP_TYPE_PCF )
    vec3 nw = normalize((vec4(vNormal, 0.) * viewMatrix).xyz) * (gl_FrontFacing ? 1. : -1.);
    float up = -dot(nw, uLF); vec2 slope = vec2(dot(nw, uLR), dot(nw, uLU)) / max(up, .15);
    float lift = .0018 * (1. - smoothstep(.10, .55, up));      // more distance where the light only grazes the surface
    shadow = 0.;
    for (int i = 0; i < ${N}; i++) { float r = sqrt((float(i) + .5) / ${N}.), t = float(i) * 2.39996; vec2 o = r * vec2(cos(t), sin(t)) * shadowRadius / shadowMapSize; shadow += texture2DCompare(shadowMap, shadowCoord.xy + o, shadowCoord.z - lift + clamp(dot(slope, o), -.004, .004)); }
    shadow = smoothstep(.40, .60, shadow / ${N}.);
  #elif`);
  if (!/uLR[\s\S]*nw = normalize/.test(chunk.shadowmap_pars_fragment)) console.warn('This three.js version has another shadow code, the shadow borders stay plain (written for r172).');
}

const R = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, stencil: true }); R.setPixelRatio(Math.min(devicePixelRatio, 2)); R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; document.body.append(R.domElement);
const S = new THREE.Scene(); S.background = new THREE.Color(C.background);
const cam = new THREE.PerspectiveCamera(20, 1, .05, 60), orbit = new OrbitControls(cam, R.domElement); orbit.enableDamping = true; orbit.dampingFactor = .12; orbit.minDistance = .25; orbit.maxDistance = 9;
const sun = new THREE.DirectionalLight(0xffffff, Math.PI); sun.castShadow = true; sun.shadow.mapSize.set(4096, 4096); sun.shadow.bias = -.0003; sun.shadow.normalBias = .003; sun.shadow.radius = 12; S.add(sun, sun.target);
const fill = new THREE.HemisphereLight(0xffffff, 0x8890a0, 0); S.add(fill);
const PX = { value: 1 }, MAX = { value: C.lineMax };

// ---- materials
const toonFn = `uniform float uEdge;
float toonLit(float d){ float w = fwidth(d) * .75 + .012; return smoothstep(uEdge - w, uEdge + w, d); }
vec3 getGradientIrradiance(vec3 normal, vec3 lightDirection){ return vec3(toonLit(dot(normal, lightDirection))); }`;
function toon(src, shade, unlit, edge, light) {      // light = colour of a painted part in full light. Shade painted into the picture and shade from the light are ONE tone (the darker of the two), never multiplied
  const two = src.side === THREE.DoubleSide, m = new THREE.MeshToonMaterial({ color: src.color, map: src.map, side: src.side, shadowSide: two ? THREE.DoubleSide : THREE.FrontSide }); m.name = src.name; if (m.map) m.map.anisotropy = 8;
  const near = C.over && new RegExp(C.over[0]).test(src.name) ? +C.over[1] : 0; if (near) m.side = THREE.FrontSide;      // only the depth moves towards the viewer, the place in the picture stays
  m.onBeforeCompile = s => {
    if (near) s.vertexShader = s.vertexShader.replace('#include <project_vertex>', `#include <project_vertex>\n{ vec4 q = projectionMatrix * vec4(mvPosition.xy, mvPosition.z + ${near.toFixed(4)} * ${browBias}, 1.); gl_Position.z = q.z / q.w * gl_Position.w; }`);
    Object.assign(s.uniforms, slopeU, { uShade: { value: shade }, uEdge: { value: edge }, uDark: { value: light ? light.clone().multiply(shade) : new THREE.Color(9, 9, 9) } });
    s.fragmentShader = s.fragmentShader.replace('#include <gradientmap_pars_fragment>', toonFn).replace('#include <common>', '#include <common>\nuniform vec3 uShade, uDark;')
      .replace('vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + totalEmissiveRadiance;', unlit ? 'vec3 outgoingLight = diffuseColor.rgb;'
        : 'float lit = clamp(dot(reflectedLight.directDiffuse, vec3(1.)) / max(dot(diffuseColor.rgb, vec3(1.)), 1e-4), 0., 1.); vec3 outgoingLight = mix(uDark.r > 5. ? diffuseColor.rgb * uShade : min(diffuseColor.rgb, uDark), diffuseColor.rgb, lit);');
  };
  m.customProgramCacheKey = () => 'toon' + (unlit ? 'u' : 'l') + near; return m;
}
// ink line: back faces pushed outwards along one averaged normal per position, then moved away from the viewer along the line of sight
const outline = (color, sink, back, wide = 1) => new THREE.ShaderMaterial({ side: THREE.BackSide, uniforms: { uPx: PX, uMax: MAX, uCol: { value: color }, uSink: { value: sink }, uBack: { value: back }, uWide: { value: wide } },
  vertexShader: `attribute vec3 sn; uniform float uPx, uMax, uSink, uBack, uWide;
#include <common>
#include <morphtarget_pars_vertex>
void main(){
#include <begin_vertex>
#include <morphtarget_vertex>
vec4 mv = modelViewMatrix * vec4(transformed, 1.); vec3 n = normalMatrix * sn; float w = length(n); n /= max(w, 1e-4); float k = min(-mv.z * uPx, uMax) * uWide * smoothstep(.02, .9, w);
mv.xyz += n * k; mv.xyz *= 1. + (k * uSink + uBack) / -mv.z; gl_Position = projectionMatrix * mv; }`,
  fragmentShader: `uniform vec3 uCol; void main(){ gl_FragColor = vec4(uCol, 1.);
#include <colorspace_fragment>
}` });
function smoothNormals(g, dict, thin) {      // length < 1 = thinner line. Lids get none, their folds would show as scratches when they close
  const p = g.attributes.position, n = g.attributes.normal, sum = new Map(), key = i => `${Math.round(p.getX(i) * 2e5)},${Math.round(p.getY(i) * 2e5)},${Math.round(p.getZ(i) * 2e5)}`;
  for (let i = 0; i < p.count; i++) { const k = key(i), a = sum.get(k) || [0, 0, 0]; a[0] += n.getX(i); a[1] += n.getY(i); a[2] += n.getZ(i); sum.set(k, a); }
  const lid = is(C.lids), moves = Object.entries(dict || {}).filter(([k]) => lid(k)).map(([, i]) => g.morphAttributes.position?.[i]).filter(Boolean), out = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) {
    const a = sum.get(key(i)), far = Math.max(0, ...moves.map(q => Math.hypot(q.getX(i), q.getY(i), q.getZ(i)))), l = (Math.hypot(...a) || 1) / Math.max(.001, Math.min(1, 1 - (far - 5e-5) / C.lidFade));
    const f = thin.reduce((q, [, c, r, k]) => { const d = Math.min(1, Math.hypot(p.getX(i) - c[0], p.getY(i) - c[1], p.getZ(i) - c[2]) / r); return q * (k + (1 - k) * d ** 3); }, 1);
    out[i * 3] = a[0] / l * f; out[i * 3 + 1] = a[1] / l * f; out[i * 3 + 2] = a[2] / l * f;
  }
  g.setAttribute('sn', new THREE.BufferAttribute(out, 3));
}
const clay = Object.assign(new THREE.MeshStandardMaterial({ color: '#c4c6ca', roughness: .92, side: THREE.DoubleSide }), { onBeforeCompile: s => { Object.assign(s.uniforms, slopeU); } }), normal = new THREE.MeshNormalMaterial({ side: THREE.DoubleSide }), mask = new THREE.MeshBasicMaterial({ color: 0, side: THREE.DoubleSide }), paper = new THREE.Color(C.background), wire = new THREE.MeshBasicMaterial({ color: '#23465a', wireframe: true, transparent: true, opacity: .55 }), ghost = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, side: THREE.DoubleSide });

// ---- state that buttons and scripts change
const parts = [], state = { mode: 'toon', hair: true, spin: false }, $ = q => document.querySelector(q), $$ = q => document.querySelectorAll(q);
function setMode(m) {
  state.mode = m;
  for (const p of parts) { p.mesh.material = m === 'toon' ? p.toon : m === 'normal' ? normal : m === 'mask' ? mask : clay; p.mesh.visible = state.hair || !p.hair; for (const l of [p.line, p.near]) if (l) l.visible = m === 'toon' && p.mesh.visible; p.wire.visible = m === 'wire' && p.mesh.visible; }
  S.background = m === 'mask' ? new THREE.Color('#ffffff') : paper; floor.material.visible = m !== 'mask';      // mask: the bare outline in black on white, for measuring
  sun.intensity = m === 'toon' ? Math.PI : 2.6; fill.intensity = m === 'toon' ? 0 : 1.1; $$('[data-mode]').forEach(b => b.setAttribute('aria-pressed', b.dataset.mode === m));
}
function setHair(v) { state.hair = v; setMode(state.mode); $('#hair').setAttribute('aria-pressed', v); }
const mood = { name: '', goal: {}, now: {}, blink: '', next: 0 };      // goal: where a pressed button is heading, now: what every key stands at
function push(k, v) { for (const p of parts) { const i = p.mesh.morphTargetDictionary?.[k]; if (i !== undefined) for (const q of [p.mesh, p.line, p.near, p.wire]) if (q) q.morphTargetInfluences[i] = v; } }
function setExpr(o) { for (const [k, v] of Object.entries(o)) { delete mood.goal[k]; mood.now[k] = v; push(k, v); $$('[data-key]').forEach(e => { if (e.dataset.key === k) e.value = v; }); } }
function live(now, dt) {      // the automatic blink lies on top of the pressed expression, and waits while the eyes are closed anyway
  for (const [k, g] of Object.entries(mood.goal)) { const v = mood.now[k] || 0; if (v !== g) { mood.now[k] = Math.abs(g - v) < .004 ? g : v + (g - v) * (1 - Math.exp(-dt * 16)); push(k, mood.now[k]); } }
  const k = mood.blink; if (!k) return; const rest = mood.now[k] || 0, shut = Object.entries(mood.now).some(([q, v]) => v > .3 && is(C.lids)(q)), s = (now - mood.next) / 1000;
  if (s > .26 || shut) { if (s > 0) { mood.next = now + 1800 + 3200 * Math.random(); push(k, rest); } } else if (s > 0) push(k, Math.max(rest, s < .08 ? s / .08 : s < .12 ? 1 : 1 - (s - .12) / .14));
}
let VIEW = {}, tween = null;
const covered = () => { const n = $('nav'); return !n || getComputedStyle(n).display === 'none' ? 0 : Math.max(0, innerHeight - n.getBoundingClientRect().top - 6); };
function pose([yaw, pitch, height, far, x = 0]) {
  size(); const d = far * innerHeight / (innerHeight - covered()) * Math.max(1, .62 / cam.aspect), a = yaw * Math.PI / 180, b = pitch * Math.PI / 180, t = new THREE.Vector3(x, height, 0);
  return { t, p: new THREE.Vector3(Math.sin(a) * Math.cos(b), Math.sin(b), Math.cos(a) * Math.cos(b)).multiplyScalar(d).add(t) };
}
function view(v, now) { const g = pose(Array.isArray(v) ? v : VIEW[v]); if (now) { cam.position.copy(g.p); orbit.target.copy(g.t); orbit.update(); tween = null; } else tween = { g, s: performance.now(), p0: cam.position.clone(), t0: orbit.target.clone() }; }
function bare() { $$('header,aside,nav,#ref').forEach(e => { e.style.display = 'none'; }); size(); }
function lock(yaw, cx, cy, h) {      // the camera of a drawing: from very far away, h metres high, centre cx to the right of the axis and cy above the floor. For comparison pictures only
  const a = yaw * Math.PI / 180, D = 60, t = new THREE.Vector3(cx * Math.cos(a), cy, -cx * Math.sin(a)); cam.fov = 2 * Math.atan(h / 2 / D) * 180 / Math.PI; cam.near = D - 3; cam.far = D + 3; orbit.maxDistance = 1e3; tween = null;
  cam.position.set(Math.sin(a) * D, 0, Math.cos(a) * D).add(t); orbit.target.copy(t); size(); orbit.update(); floor.visible = false; bare();
}

// ---- invisible shadow casters
function invisible(position, index, matrix) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(position, 3)); g.setIndex(index); const m = new THREE.Mesh(g, ghost); m.castShadow = true; m.frustumCulled = false; if (matrix) { m.matrixAutoUpdate = false; m.matrix.copy(matrix); } S.add(m); }
function standIn(mesh, { shrink = 0, halfWidth = Infinity }) {      // the head shades the neck but not itself, a jacket throws the shadow of its body without the sleeves
  const p = mesh.geometry.attributes.position, n = mesh.geometry.attributes.sn, I = mesh.geometry.index.array, v = new Float32Array(p.count * 3), f = [];
  for (let i = 0; i < p.count; i++) { v[i * 3] = p.getX(i) - n.getX(i) * shrink; v[i * 3 + 1] = p.getY(i) - n.getY(i) * shrink; v[i * 3 + 2] = p.getZ(i) - n.getZ(i) * shrink; }
  for (let i = 0; i < I.length; i += 3) if (Math.abs(v[I[i] * 3] + v[I[i + 1] * 3] + v[I[i + 2] * 3]) / 3 < halfWidth) f.push(I[i], I[i + 1], I[i + 2]);
  mesh.castShadow = false; invisible(v, f, mesh.matrixWorld);
}
function hemRing(mesh) {
  const p = mesh.geometry.attributes.position, N = 120, r = new Array(N).fill(0), q = new THREE.Vector3(), all = []; let low = 1e9;
  for (let i = 0; i < p.count; i++) { q.fromBufferAttribute(p, i).applyMatrix4(mesh.matrixWorld); all.push([Math.atan2(q.x, q.z), q.y, Math.hypot(q.x, q.z)]); low = Math.min(low, q.y); }
  for (const [a, y, d] of all) if (y < low + .006) { const k = Math.floor((a / Math.PI / 2 + 1) * N) % N; r[k] = r[k] ? Math.min(r[k], d) : d; }
  if (r.filter(Boolean).length < 3) return;
  const full = r.map((d, i) => { if (d) return d; let a = 1, b = 1; while (!r[(i + N - a) % N]) a++; while (!r[(i + b) % N]) b++; return (r[(i + N - a) % N] * b + r[(i + b) % N] * a) / (a + b); }), v = [], f = [];
  for (let i = 0; i < N; i++) { const a = (i + .5) / N * Math.PI * 2, d = Math.min(full[i], (full[(i + N - 1) % N] + full[(i + 1) % N]) / 2) - .003; for (const h of [0, .012]) v.push(Math.sin(a) * (d - h * .6), low + h, Math.cos(a) * (d - h * .6)); const b = i * 2, c = (i + 1) % N * 2; f.push(b, c, b + 1, c, c + 1, b + 1); }
  invisible(v, f);
}

// ---- floor, size, loop
const floor = new THREE.Mesh(new THREE.CircleGeometry(.42, 64), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: 'varying vec2 u;void main(){u=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec2 u;void main(){float r=length(u*vec2(1.,1.35));gl_FragColor=vec4(.16,.18,.22,.30*pow(max(0.,1.-r),1.6));}' })); floor.rotation.x = -Math.PI / 2; floor.position.y = .0005; S.add(floor);
function size() { const w = innerWidth, h = innerHeight; R.setSize(w, h); cam.aspect = w / h; const low = covered(), r = $('#ref'); if (r) r.style.bottom = low + 14 + 'px'; if (low) cam.setViewOffset(w, h, 0, low / 2, w, h); else cam.clearViewOffset(); cam.updateProjectionMatrix(); PX.value = Math.max(1.6, h * C.lineShare) * 2 * Math.tan(cam.fov * Math.PI / 360) / h; }
addEventListener('resize', size);
let last = performance.now(), middle = .88;
function draw() {
  const now = performance.now(), dt = Math.min(.05, (now - last) / 1000); last = now;
  if (tween) { let k = Math.min(1, (now - tween.s) / 650); k = k * k * (3 - 2 * k); cam.position.lerpVectors(tween.p0, tween.g.p, k); orbit.target.lerpVectors(tween.t0, tween.g.t, k); if (k >= 1) tween = null; }
  if (state.spin) { const o = cam.position.clone().sub(orbit.target).applyAxisAngle(new THREE.Vector3(0, 1, 0), dt * .45); cam.position.copy(orbit.target).add(o); }
  live(now, dt); orbit.update();
  const y = Math.atan2(cam.position.x - orbit.target.x, cam.position.z - orbit.target.z), a = y + C.sun.turn * Math.PI / 180 * Math.tanh((-Math.sin(y) - .42) * 5);      // from the viewer's left. Seen from the character's right it changes over, so that both profiles are lit from the front
  sun.target.position.set(0, middle, 0); sun.target.updateMatrixWorld(); sun.position.set(Math.sin(a) * C.sun.away, middle + C.sun.height, Math.cos(a) * C.sun.away);
  const c = sun.shadow.camera, f = slopeU.uLF.value.copy(sun.target.position).sub(sun.position).normalize(), r = slopeU.uLR.value.crossVectors(f, new THREE.Vector3(0, 1, 0)).normalize(), d = c.far - c.near; slopeU.uLU.value.crossVectors(r, f).multiplyScalar((c.top - c.bottom) / d); r.multiplyScalar((c.right - c.left) / d);
  R.render(S, cam);
}

// ---- model and buttons
const linear = v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4, text = s => String(s).replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);
new GLTFLoader().parse(window.GLB(), '', g => {
  g.scene.updateMatrixWorld(true); const list = [], keys = new Set(), [hair, noCast, noReceive, noLine, unlit] = [C.hair, C.noCast, C.noReceive, C.noLine, C.unlit].map(is); g.scene.traverse(o => o.isMesh && list.push(o));
  for (const o of list) {
    const node = o.userData.name ? o : o.parent, info = { ...node.userData, ...o.userData }, name = node.name || o.name,      // an object with several materials arrives as a group, its name counts
       src = o.material, mat = src.name || '', dark = unlit(mat), light = src.userData.light ? new THREE.Color(...src.userData.light.map(linear)) : null, shade = new THREE.Color(...(src.userData.shade || [.6, .6, .65]).map(v => v ** 2.2));
    if (!o.geometry.index) o.geometry.setIndex([...Array(o.geometry.attributes.position.count).keys()]); if (!o.geometry.attributes.normal) o.geometry.computeVertexNormals();
    o.castShadow = !noCast(name); o.receiveShadow = !dark && !noReceive(name); o.frustumCulled = false; smoothNormals(o.geometry, o.morphTargetDictionary, C.thin.filter(([r]) => new RegExp(r).test(name))); Object.keys(o.morphTargetDictionary || {}).forEach(k => keys.add(k));
    const p = { mesh: o, name, toon: toon(src, shade, dark, pick(C.edge, mat)[0] ?? .10, src.map ? light : null), hair: hair(name) }, child = material => { const l = new THREE.Mesh(o.geometry, material); l.morphTargetInfluences = o.morphTargetInfluences?.slice(); l.morphTargetDictionary = o.morphTargetDictionary; l.frustumCulled = false; o.add(l); return l; };
    if (info.line !== false && info.line !== 0 && !noLine(name)) { const own = pick(C.ink, mat)[0], c = (own ? new THREE.Color(...own) : src.map ? (light || new THREE.Color(.5, .5, .5)).clone() : src.color.clone()).multiply(shade).multiplyScalar(.13), [sink = .6, back = 0, wide = 1] = pick(C.line, name); p.line = child(outline(c, Math.max(sink, .6), back, wide));
      if (sink < 0) {      // never drawn over the part itself (stencil), otherwise the ink of the far side shows through thin cloth
        p.near = child(outline(c, sink, 0, wide)); p.near.renderOrder = 1; Object.assign(p.toon, { stencilWrite: true, stencilRef: 1, stencilZPass: THREE.ReplaceStencilOp }); Object.assign(p.near.material, { stencilWrite: true, stencilRef: 1, stencilFunc: THREE.NotEqualStencilFunc });
      } }
    if (C.silhouetteOnly && is(C.silhouetteOnly)(name)) {
      // Bit 0 still marks the existing near-ink pass. Reserve bit 1 for this group.
      Object.assign(p.toon, { stencilWrite: true, stencilRef: p.near ? 3 : 2, stencilZPass: THREE.ReplaceStencilOp });
      for (const l of [p.line, p.near]) if (l) {
        l.renderOrder = 1;
        Object.assign(l.material, { stencilWrite: true, stencilRef: 2, stencilFuncMask: 2, stencilWriteMask: 0, stencilFunc: THREE.NotEqualStencilFunc });
      }
    }
    p.wire = child(wire); p.wire.visible = false; parts.push(p);
  }
  const hem = C.hem && parts.find(p => is(C.hem)(p.name)); if (hem) hemRing(hem.mesh);
  for (const p of parts) { const [o] = pick(C.standIns, p.name); if (o) standIn(p.mesh, o); }
  S.add(g.scene);
  const box = new THREE.Box3(); parts.forEach(p => box.expandByObject(p.mesh)); const H = box.max.y - box.min.y, wide = Math.max(H * .62, box.max.x - box.min.x, box.max.z - box.min.z), head = parts.find(p => /^Head/i.test(p.name)), hb = head ? new THREE.Box3().setFromObject(head.mesh) : null, face = hb ? (hb.min.y + hb.max.y) / 2 : box.max.y - H / 14, low = box.min.y + H * .507; middle = box.min.y + H * .52;
  Object.assign(sun.shadow.camera, { left: -wide * .97, right: wide * .97, top: H * .622, bottom: -H * .622, near: .1, far: 6 }); sun.shadow.camera.updateProjectionMatrix();
  VIEW = { 正面: [0, 2, low, H * 3.14], 斜面: [38, 4, low, H * 3.14], 側面: [90, 2, low, H * 3.14], 背面: [180, 2, low, H * 3.14], 臉: [0, 1, face, H * .84], 臉斜面: [35, 2, face, H * .84], ...C.views };
  const all = [...keys], single = is(C.fine), fine = all.filter(single), moods = all.filter(k => !single(k)), lid = all.find(is(C.blink)), refs = window.REFS || [], groups = {}; for (const k of fine) (groups[k.includes('_') ? k.slice(0, k.indexOf('_')) : '其他'] ||= []).push(k);
  const slider = (k, label) => `<label>${text(label)}<input type="range" min="0" max="1" step=".01" value="0" data-key="${text(k)}" aria-label="${text(k)}"></label>`;
  document.body.insertAdjacentHTML('beforeend', `<header><b>${text(C.title)}</b><span>拖曳旋轉，滾輪縮放，右鍵平移</span></header>
${keys.size ? `<aside><details ${innerWidth > 720 ? 'open' : ''}><summary>表情</summary>${fine.length ? `<div class="moods"><button data-mood="" aria-pressed="true">平靜</button>${moods.map(k => `<button data-mood="${text(k)}" aria-pressed="false">${text(k)}</button>`).join('')}</div>
<label>強度<input type="range" min="0" max="1" step=".01" value="1" id="power" aria-label="表情強度"></label></details><details><summary>逐項微調</summary>${Object.entries(groups).map(([g, l]) => `<fieldset><legend>${text(g)}</legend>${l.map(k => slider(k, k.slice(k.indexOf('_') + 1))).join('')}</fieldset>`).join('')}` : moods.map(k => slider(k, k)).join('')}</details>
<div class="row"><button id="reset">全部還原</button><button id="copy">複製數值</button>${lid ? '<button id="blink" aria-pressed="false">自動眨眼</button>' : ''}</div></aside>` : ''}
${refs.length ? `<figure id="ref" hidden><canvas></canvas><figcaption>${refs.map(r => `<button data-ref="${text(r.name)}" aria-pressed="false">${text(r.name)}</button>`).join('')}</figcaption></figure>` : ''}
<nav><div class="g">${Object.keys(VIEW).map(k => `<button data-view="${text(k)}">${text(k)}</button>`).join('')}</div><div class="g">${[['toon', '成品'], ['clay', '白模'], ['wire', '線框'], ['normal', '法線']].map(([k, n]) => `<button data-mode="${k}" aria-pressed="false">${n}</button>`).join('')}</div><div class="g"><button id="hair" aria-pressed="true">頭髮</button><button id="spin" aria-pressed="false">自動轉</button>${refs.length ? '<button id="showref" aria-pressed="false">對照原圖</button>' : ''}</div></nav>`);
  $$('[data-view]').forEach(b => { b.onclick = () => view(b.dataset.view); }); $$('[data-mode]').forEach(b => { b.onclick = () => setMode(b.dataset.mode); }); $$('[data-key]').forEach(e => { e.oninput = () => setExpr({ [e.dataset.key]: +e.value }); });
  if (all.length) {
    const press = m => { mood.name = m; $$('[data-mood]').forEach(b => b.setAttribute('aria-pressed', b.dataset.mood === m)); }, aim = () => { for (const k of moods) mood.goal[k] = k === mood.name ? +$('#power').value : 0; };
    // Match the first displayed pose, including a node overriding its mesh.
    // One common slider cannot represent conflicting per-node defaults.
    const initial = new Map();
    let conflict = false;
    for (const { mesh } of parts) for (const [k,i] of Object.entries(mesh.morphTargetDictionary || {})) {
      const v = mesh.morphTargetInfluences[i];
      if (!Number.isFinite(v) || v < 0 || v > 1 || (initial.has(k) && Math.abs(initial.get(k)-v)>1e-6)) conflict = true;
      initial.set(k,v);
    }
    const fields = $$('aside input, aside button:not(#reset)');
    if (conflict) {
      const label = document.createElement('p');
      label.id = 'weight-warning'; label.textContent = '檔案含不同步或超出 0 至 1 的初始值。按「全部還原」後可一起調校。';
      $('aside').prepend(label); fields.forEach(e => { e.disabled = true; }); press(null);
    } else {
      mood.now = Object.fromEntries(initial);
      $$('[data-key]').forEach(e => { e.value = initial.get(e.dataset.key); });
      const liveMoods = moods.filter(k => initial.get(k) > 0);
      press(liveMoods.length > 1 ? null : liveMoods[0] || '');
      if ($('#power') && liveMoods.length === 1) $('#power').value = initial.get(liveMoods[0]);
    }
    $$('[data-mood]').forEach(b => { b.onclick = () => { press(b.dataset.mood); aim(); }; }); if ($('#power')) $('#power').oninput = aim;
    $('#reset').onclick = () => { $('#weight-warning')?.remove(); fields.forEach(e => { e.disabled = false; }); press(''); mood.goal = {}; if ($('#power')) $('#power').value = 1; setExpr(Object.fromEntries(all.map(k => [k, 0]))); };
    $('#copy').onclick = async () => {
      const s = JSON.stringify(Object.fromEntries(all.map(k => [k, +(mood.goal[k] ?? mood.now[k] ?? 0).toFixed(2)]).filter(([, v]) => v > 0)));
      try { await navigator.clipboard.writeText(s); } catch { const a = document.createElement('textarea'); a.value = s; document.body.append(a); a.select(); document.execCommand('copy'); a.remove(); }
      $('#copy').textContent = '已複製'; setTimeout(() => { $('#copy').textContent = '複製數值'; }, 1200);
    };
    if ($('#blink')) $('#blink').onclick = () => { const on = !mood.blink; mood.blink = on ? lid : ''; mood.next = performance.now() + 700; $('#blink').setAttribute('aria-pressed', on); if (!on) push(lid, mood.now[lid] || 0); };
  }
  if (refs.length) {      // the drawings, cut as in views.json, and the camera turned the same way
    const pictures = {}, show = r => { const [x, y, w, h] = r.crop, c = $('#ref canvas'), i = pictures[r.image] ||= Object.assign(new Image(), { src: window.REF_IMAGES[r.image] }), paint = () => { c.width = w; c.height = h; c.getContext('2d').drawImage(i, x, y, w, h, 0, 0, w, h); };
      i.decode().then(paint); $$('[data-ref]').forEach(b => b.setAttribute('aria-pressed', b.dataset.ref === r.name)); view([r.yaw, 0, (r.v0 - y - h / 2) / r.scale, h / r.scale / .3527 * 1.08]); };
    $$('[data-ref]').forEach((b, i) => { b.onclick = () => show(refs[i]); }); $('#showref').onclick = () => { const f = $('#ref'); f.hidden = !f.hidden; $('#showref').setAttribute('aria-pressed', !f.hidden); if (!f.hidden) show(refs[0]); };
  }
  $('#hair').onclick = () => setHair(!state.hair); $('#spin').onclick = () => { state.spin = !state.spin; $('#spin').setAttribute('aria-pressed', state.spin); }; R.domElement.addEventListener('pointerdown', () => { tween = null; });
  size(); view(Object.keys(VIEW)[0], true); setMode('toon'); R.setAnimationLoop(draw); draw();
  Object.assign(window, { view, lock, bare, setMode, setHair, setExpr, READY: true, info: () => ({ meshes: parts.length, triangles: parts.reduce((a, p) => a + p.mesh.geometry.index.count / 3, 0), size: [box.max.x - box.min.x, H, box.max.z - box.min.z].map(v => +v.toFixed(4)), low: +box.min.y.toFixed(4), names: parts.map(p => p.name), keys: all, moods: moods }) });
}, e => { document.body.insertAdjacentHTML('beforeend', `<p style="position:fixed;inset:45% 0 auto;text-align:center">模型載入失敗：${text(e.message || e)}</p>`); throw e; });
