/* kit/kit.js   the three.js side of the kit, same habits as kit/bl.py: metres, Z up, angles in degrees, shots bound to the voice.
A scene is scene.js:   import { box, mat, ... } from 'kit'
export default ({ TM, T }) => { ...build once...; return { shots: [[second, from, to, look from, look to, lens]], sound: [['hit', 1.2]], draw(t) { ...place everything for second t... } } }
With a shot list in the script the times come from there: export default ({ cut }) => ..., shots: { ticket: [from, to, look from, look to, lens] }, and cut.ticket.start, cut.ticket.end, cut.ticket.t(now) = 0..1 for the movement.
draw(t) must give the same picture whenever it is asked for t: no counting up, no Math.random (use rnd), no clock. */
import * as THREE from 'three'
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js'
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js'
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js'
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js'
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'
export { THREE }
const { PI, sin, cos, min, max, abs, round } = Math, B = globalThis.BUNDLE
export const FPS = B.fps, V3 = (x, y, z) => x.isVector3 ? x : Array.isArray(x) ? new THREE.Vector3(...x) : new THREE.Vector3(x, y, z), rad = d => d * PI / 180
// ---- moments, the same functions as in bl.py
export const clamp = (x, a = 0, b = 1) => min(b, max(a, x)), ss = (t, a, b) => { const x = clamp((t - a) / (b - a)); return x * x * (3 - 2 * x) }
export const hump = (t, a, b, e = .35) => ss(t, a, a + e) - ss(t, b - e, b), mix = (a, b, k) => Array.isArray(a) ? a.map((v, i) => v + (b[i] - v) * k) : a + (b - a) * k
export const rnd = n => { let x = Math.imul(n | 0, 374761393) + 668265263 | 0; x = Math.imul(x ^ x >>> 13, 1274126177); return ((x ^ x >>> 16) >>> 0) / 4294967296 }          // 0..1, always the same for the same n
// ---- things
export const scene = new THREE.Scene()
const add = (o, n, p, loc) => { o.name = n; o.rotation.order = 'ZYX'; if (loc) o.position.copy(V3(loc)); (p || scene).add(o); return o }
export const color = c => Array.isArray(c) ? new THREE.Color().setRGB(...c) : new THREE.Color(c)          // [r, g, b] is linear like in Blender, '#rrggbb' like everywhere else
export function mat(n, c, o = {}) {
  const { rough = .7, metal = 0, glow = 0, flat = false, alpha = 1, side } = o, k = color(c), m = flat ? new THREE.MeshBasicMaterial({ color: k }) : new THREE.MeshStandardMaterial({ color: k, roughness: rough, metalness: metal, emissive: k, emissiveIntensity: glow })
  m.name = n; if (alpha < 1) Object.assign(m, { transparent: true, opacity: alpha, depthWrite: false }); if (side === 'both') m.side = THREE.DoubleSide; if (side === 'in') m.side = THREE.BackSide; return m
}
export const group = (n, p, loc) => add(new THREE.Group(), n, p, loc)
export function mesh(n, geo, m, p, loc, shade = true) { const o = add(new THREE.Mesh(geo, m), n, p, loc); o.castShadow = shade && !m.transparent && !m.isMeshBasicMaterial; o.receiveShadow = shade; return o }
export const ball = (n, r, m, p, loc, s, seg = 40) => { const o = mesh(n, new THREE.SphereGeometry(r, seg, seg * .7 | 0), m, p, loc); if (s) o.scale.set(...s); return o }
export const box = (n, size, m, p, loc, round_ = .03) => mesh(n, round_ ? new RoundedBoxGeometry(...size, 3, min(round_, min(...size) / 2.01)) : new THREE.BoxGeometry(...size), m, p, loc)
export const disc = (n, r, m, p, loc, seg = 96) => mesh(n, new THREE.CircleGeometry(r, seg), m, p, loc)
/** closed profile [[radius, height]] turned round Z, from angle a0 to a1 (degrees). Two points only = an open wall */
export const lathe = (n, prof, m, p, loc, a0 = 0, a1 = 360, seg = 96) => { if (prof.length > 2) { if (prof.reduce((s, q, i) => { const w = prof[(i + 1) % prof.length]; return s + q[0] * w[1] - w[0] * q[1] }, 0) < 0) prof = [...prof].reverse(); prof = prof.flatMap((q, i) => [q, prof[(i + 1) % prof.length]]) } return mesh(n, new THREE.LatheGeometry(prof.map(q => new THREE.Vector2(...q)), seg, rad(a0 + 90), rad(a1 - a0)).rotateX(PI / 2), m, p, loc) }
export function tube(n, a, b, r, m, p, seg = 20) { const A = V3(a), d = V3(b).clone().sub(A), o = mesh(n, new THREE.CapsuleGeometry(r, d.length(), 6, seg), m, p); o.position.copy(A).addScaledVector(d, .5); o.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); return o }
/** flat shape from 2D points, w thick, standing in the X-Z plane */
export function plate(n, pts, w, m, p, loc) { const g = new THREE.ExtrudeGeometry(new THREE.Shape(pts.map(q => new THREE.Vector2(...q))), { depth: w, bevelEnabled: false }).rotateX(PI / 2); return mesh(n, g, m, p, loc) }
export function text(n, s, size, c, p, loc, o = {}) {                      // a sign that always looks to the camera
  const k = 200, x = document.createElement('canvas').getContext('2d'), f = `${o.weight || 700} ${k * .7}px sans-serif`; x.font = f; const w = x.canvas.width = Math.ceil(x.measureText(s).width) + 60; x.canvas.height = k; x.font = f; x.fillStyle = c; x.textBaseline = 'middle'; x.fillText(s, 30, k / 2)
  const t = new THREE.CanvasTexture(x.canvas); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; const q = add(new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthTest: !o.front, toneMapped: false })), n, p, loc); q.scale.set(size * w / k, size, 1); return q
}
export const at = (o, x, y, z) => o.position.set(x, y, z), turn = (o, x, y, z) => o.rotation.set(rad(x), rad(y), rad(z), 'ZYX'), size = (o, k) => { o.visible = k > .001; o.scale.setScalar(max(k, 1e-4)) }
export const show = (o, on) => { o.visible = !!on }, glow = (m, v) => { m.emissiveIntensity = v }, fade = (m, a) => { m.transparent = true; m.opacity = a; m.visible = a > .004 }
/** a sign whose words change: c = counter('n', 9, 1, '#fff', parent, [0, 0, 2]), then c.write('12 km') in draw(). wide = room for the words, in the unit of size */
export function counter(n, wide, size, c, p, loc, o = {}) {
  const k = 160, x = document.createElement('canvas').getContext('2d'); x.canvas.width = Math.ceil(k * wide / size); x.canvas.height = k; const t = new THREE.CanvasTexture(x.canvas); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8
  const q = add(new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthTest: !o.front, toneMapped: false })), n, p, loc); q.scale.set(wide, size, 1); let old
  q.write = s => { if (s === old) return; old = s; x.clearRect(0, 0, x.canvas.width, k); x.font = `${o.weight || 700} ${k * .7}px sans-serif`; x.textAlign = o.align || 'center'; x.textBaseline = 'middle'; x.fillStyle = c; x.fillText(s, o.align === 'left' ? 4 : x.canvas.width / 2, k / 2); t.needsUpdate = true }; return q
}
/** sun with soft shadows round `centre`, plus light from the sky. Everything can be moved in draw() */
export function light({ sun = '#fff1dc', power = 3, from = [6, -8, 12], centre = [0, 0, 0], reach = 12, sky = '#bcd3ff', ground = '#4a4038', fill = 1.1, soft = 5 } = {}) {
  const h = add(new THREE.HemisphereLight(color(sky), color(ground), fill), 'sky'); h.position.set(0, 0, 1); const s = add(new THREE.DirectionalLight(color(sun), power), 'sun', null, from); s.target.position.set(...centre); scene.add(s.target); s.castShadow = true
  Object.assign(s.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: .1, far: 200 }); s.shadow.mapSize.set(4096, 4096); s.shadow.radius = soft; s.shadow.bias = -.0004; s.shadow.normalBias = .02; return { sun: s, sky: h }
}
export const lamp = (n, c, power, p, loc, far = 0) => add(new THREE.PointLight(color(c), power, far, 1.6), n, p, loc)
export const look = { background: '#1b2130', bloom: .35, bloomFrom: .85, exposure: 1, fog: null, blur: 0, focus: 0 }          // a scene changes it with Object.assign(look, {...}), also in draw(). blur = depth of field (0 off, 1 like a close camera), focus = metres, 0 = what the camera looks at
// ---- characters from cast/
export async function use(id) { const c = B.cast[id]; if (!c) throw Error(`cast: ${id} is not known here. Write use('${id}') with the name in quotes and render through ./studio`); return (await import(`/files/cast/${id}.js`)).default(c.values) }

// depth of field: every point gathers its neighbours, as wide as it is out of focus. Glass and glowing dust count as what is behind them
const LENS = { uniforms: { tDiffuse: { value: null }, tDepth: { value: null }, near: { value: .05 }, far: { value: 4000 }, focus: { value: 5 }, amount: { value: 1 }, aspect: { value: 1.78 } }, vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: `
varying vec2 u; uniform sampler2D tDiffuse, tDepth; uniform float near, far, focus, amount, aspect; const float R = .016;
float deep(vec2 p){ float n = texture2D(tDepth, p).x * 2. - 1.; return 2. * near * far / (far + near - n * (far - near)); }
float wide(float z){ return R * clamp(abs(1. - focus / z) * amount, 0., 1.); }
void main(){ float z = deep(u), c = wide(z), n = 1.; vec3 s = texture2D(tDiffuse, u).rgb; for (int i = 0; i < 72; i++) { float r = R * sqrt((float(i) + .5) / 72.), a = float(i) * 2.39996; vec2 p = u + r * vec2(cos(a), sin(a) * aspect); float q = deep(p), w = wide(q); if (q > z) w = min(w, c * 1.5); w = smoothstep(r - .0012, r + .0012, w); s += texture2D(tDiffuse, p).rgb * w; n += w; }
  s /= n; s *= 1. - .3 * smoothstep(.35, .85, length((u - .5) * vec2(1.1, .9)) * 1.25); gl_FragColor = vec4(s, 1.); }` }

// ---- what the studio calls. Words on layer 1 (o.layers.set(1)) are drawn after the depth of field: always sharp, always in front
function listed(cams, list) {                                              // cameras by the name of the shot, times from the shot list
  const lost = list.filter(s => !cams[s.name]).map(s => s.name), more = Object.keys(cams).filter(n => !list.some(s => s.name === n)); if (lost.length || more.length) throw Error([lost.length && `no camera for the shots ${lost.join(', ')}`, more.length && `cameras for shots that are not in the shot list: ${more.join(', ')}`].filter(Boolean).join('. '))
  return list.map(s => { const c = cams[s.name]; return [s.start, ...c.slice(0, 4), c[4] || 35, s.name] })
}
export async function open(canvas, W, H, scale = 1) {
  THREE.Object3D.DEFAULT_UP.set(0, 0, 1); const r = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' }), w = W * scale, h = H * scale
  r.setPixelRatio(1); r.setSize(w, h, false); r.shadowMap.enabled = true; r.shadowMap.type = THREE.VSMShadowMap; r.toneMapping = THREE.NeutralToneMapping; r.localClippingEnabled = true
  const list = B.timing.shots || [], cut = Object.fromEntries(list.map(s => [s.name, { ...s, long: s.end - s.start, t: now => clamp((now - s.start) / (s.end - s.start)) }]))
  const made = await (await import('/files/scene.js')).default({ TM: B.timing, T: B.timing.total, lines: B.timing.lines, cut }), total = round(B.timing.total * FPS), S = Array.isArray(made.shots) ? made.shots : listed(made.shots, list), cam = new THREE.PerspectiveCamera(40, W / H, .05, 4000); cam.up.set(0, 0, 1)
  const first = S.map(s => round(s[0] * FPS) + 1), comp = new EffectComposer(r, new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: 4, depthTexture: new THREE.DepthTexture(w, h, THREE.FloatType) })), glowing = new UnrealBloomPass(new THREE.Vector2(w, h), .3, .6, .85); comp.addPass(new RenderPass(scene, cam)); const lens_ = new ShaderPass(LENS), pass = lens_.render.bind(lens_); lens_.render = (a, to, from, ...x) => { lens_.uniforms.tDepth.value = from.depthTexture; pass(a, to, from, ...x) }; comp.addPass(lens_); comp.addPass({ enabled: true, needsSwap: false, clear: false, renderToScreen: false, setSize() {}, dispose() {}, render(a, to, from) { const b = scene.background, f = scene.fog, c = a.autoClear; scene.background = scene.fog = null; a.autoClear = false; cam.layers.set(1); a.setRenderTarget(from); a.clearDepth(); a.render(scene, cam); cam.layers.set(0); scene.background = b; scene.fog = f; a.autoClear = c } }); comp.addPass(glowing); comp.addPass(new OutputPass())
  function frame(f) {
    const i = max(0, first.findLastIndex(x => x <= f)), [, p0, p1, l0, l1, lens = 35] = S[i], last = i + 1 < S.length ? first[i + 1] - 1 : total, k = (f - first[i]) / max(1, last - first[i]), t = (f - 1) / FPS
    made.draw(t, { shot: i, k }); const p = typeof p0 === 'function' ? V3(p0(t, k)) : V3(p0).clone().lerp(V3(p1), k), q = typeof l0 === 'function' ? V3(l0(t, k)) : V3(l0).clone().lerp(V3(l1), k); cam.position.copy(p); cam.lookAt(q); cam.near = max(.05, (p0.near || 0) * p.distanceTo(q)); lens_.uniforms.near.value = cam.near // flat pictures: layers lie close together far away, a near plane further out keeps them apart
    const mm = 36 / 2 / lens; cam.fov = 2 * Math.atan(W >= H ? mm * H / W : mm) * 180 / PI; cam.updateProjectionMatrix()
    scene.background = look.background?.isTexture ? look.background : color(look.background); scene.fog = look.fog ? new THREE.Fog(color(look.fog[0]), look.fog[1], look.fog[2]) : null; r.toneMappingExposure = look.exposure; lens_.enabled = look.blur > 0; lens_.uniforms.amount.value = look.blur * 1.6; lens_.uniforms.aspect.value = W / H; lens_.uniforms.focus.value = look.focus || p.distanceTo(q); glowing.strength = look.bloom; glowing.threshold = look.bloomFrom; glowing.enabled = look.bloom > 0; comp.render()
  }
  return { r, frame, total, info: { first: 1, last: total, fps: FPS, shots: S.map((s, i) => ({ name: s[6] || `S${i}`, first: first[i], last: i + 1 < S.length ? first[i + 1] - 1 : total })).filter(s => s.last >= s.first) }, events: { shots: S.map(s => s[0]), sound: made.sound || [] } }
}
