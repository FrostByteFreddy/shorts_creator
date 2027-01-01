/* Why toast lands on the butter. One unit = 10 cm, so the slice is 1 wide. The fall is calculated: slide, tip over the edge, then free fall with an even turn */
import { THREE, look, mat, box, ball, lathe, tube, mesh, group, light, lamp, at, turn, show, ss, hump, mix, rnd, text } from 'kit'
const TIP = 34, W = 385, GRAV = 98, FLAT = .11                                 // degrees when it leaves the edge, degrees a second, units/s2, half thickness with butter
export default ({ cut }) => {
  const names = Object.keys(cut), N = n => cut[n].start
  const wood = mat('wood', '#a8703f', { rough: .55 }), dark = mat('leg', '#6d4527', { rough: .6 }), crumb = mat('crumb', '#e9c687', { rough: .95 }), crust = mat('crust', '#a5682f', { rough: .9 }), butter = mat('butter', '#ffd84d', { rough: .22 }), white = mat('china', '#eef0ee', { rough: .25 }), ink = mat('ink', '#33261c', { rough: .9 })
  // a slice: outline of bread, crust round it, soft edges. Butter or the letter on its upper side
  const shape = k => { const s = new THREE.Shape(), a = .5 * k; s.moveTo(-a * .86, -a); s.lineTo(a * .86, -a); s.quadraticCurveTo(a * .96, -a, a * .94, -a * .8); s.lineTo(a * .9, a * .22); s.bezierCurveTo(a * 1.2, a * .5, a * .95, a, a * .5, a); s.lineTo(-a * .5, a); s.bezierCurveTo(-a * .95, a, -a * 1.2, a * .5, -a * .9, a * .22); s.lineTo(-a * .94, -a * .8); s.quadraticCurveTo(-a * .96, -a, -a * .86, -a); return s }
  const slab = (k, d, z, m, p, b = .02) => { const g = new THREE.ExtrudeGeometry(shape(k), { depth: d, bevelEnabled: true, bevelSize: b, bevelThickness: b, bevelSegments: 4, curveSegments: 20 }); g.translate(0, 0, z); return mesh('slice', g, m, p) }
  const letterB = p => { const g = group('B', p), s = (a, b) => box('stroke', [Math.abs(b[0] - a[0]) + .07, Math.abs(b[1] - a[1]) + .07, .012], ink, g, [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, .092], .004); s([-.14, -.24], [-.14, .24]); for (const [y, r, x] of [[.125, .115, .02], [-.12, .12, .03]]) { const o = mesh('bow', new THREE.TorusGeometry(r, .035, 8, 30, Math.PI), ink, g, [x, y, .092]); o.rotation.z = -Math.PI / 2; for (const e of [-1, 1]) s([-.14, y + e * r], [x, y + e * r]) } return g }
  const slice = (p, kind = 'butter') => { const g = group('toast', p); slab(.96, .1, -.05, crust, g); slab(.84, .15, -.075, crumb, g, .012); g.b = group('top', g); if (kind === 'butter') { slab(.7, .018, .082, butter, g.b, .014); ball('pat', .1, butter, g.b, [.07, .05, .1], [1, .8, .35]) } if (kind === 'B') letterB(g.b); return g }
  // the kitchen
  const room = group('room'), tile = [mat('t0', '#dfe3dc', { rough: .35 }), mat('t1', '#9fb4b0', { rough: .35 })]
  for (let i = -7; i < 9; i++) for (let j = -5; j < 9; j++) box('tile', [2.94, 2.94, .2], tile[i + j & 1], room, [i * 3, j * 3, -.1], .04)
  box('ground', [140, 140, .2], mat('t1', '#9fb4b0', { rough: .35 }), room, [0, -40, -.35], 0); for (let i = -7; i < 9; i++) for (let j = -14; j < -5; j++) box('tile', [2.94, 2.94, .2], tile[i + j & 1], room, [i * 3, j * 3, -.1], 0)
  box('wall', [60, .4, 60], mat('wall', '#54757c', { rough: .95 }), room, [0, 16, 29], 0); box('skirting', [60, .3, 1.2], white, room, [0, 15.7, .6], .05)
  const table = (h, p) => { const g = group('table', p); box('top', [11, 8, .35], wood, g, [-5.5, 0, h - .175], .1); box('frame', [9.6, 6.6, .8], dark, g, [-5.5, 0, h - .7], .05); for (const x of [-10.2, -.8]) for (const y of [-3.2, 3.2]) box('leg', [.55, .55, h - .4], dark, g, [x, y, (h - .4) / 2], .06); return g }
  const norm = table(7.5), high = table(30), set = (g, h) => { const s = group('breakfast', g, [0, 0, h]); lathe('plate', [[0, 0], [.8, 0], [1.25, .14], [1.22, .18], [.78, .05], [0, .05]], white, s, [-3.4, 1.4, 0]); lathe('mug', [[0, 0], [.38, 0], [.42, .95], [.36, .95], [.33, .08], [0, .08]], mat('mug', '#d2603c', { rough: .3 }), s, [-2.0, 2.2, 0]); const k = mesh('ear', new THREE.TorusGeometry(.24, .06, 10, 30), mat('mug', '#d2603c'), s, [-1.5, 2.2, .5]); k.rotation.x = Math.PI / 2; return s }
  set(norm, 7.5); set(high, 30)
  const chair = (x, y, r) => { const g = group('chair', room, [x, y, 0]); turn(g, 0, 0, r); box('seat', [4, 4, .3], mat('chair', '#c9a06a', { rough: .6 }), g, [0, 0, 4.5], .1); for (const a of [-1.7, 1.7]) for (const b of [-1.7, 1.7]) box('leg', [.35, .35, b > 0 ? 9 : 4.4], mat('chair', '#c9a06a'), g, [a, b, b > 0 ? 4.5 : 2.2], .05); for (const z of [6.4, 7.5, 8.6]) box('bar', [3.4, .2, .5], mat('chair', '#c9a06a'), g, [0, 1.7, z], .05); return g }, seat = chair(3.6, 5, -25)
  const door = group('door', room, [-4.2, 15.4, 0]); box('leaf', [8.2, .4, 20], mat('door', '#e8ddc8', { rough: .6 }), door, [0, 0, 10], .05); for (const z of [5.4, 14.4]) box('panel', [5.8, .2, 7.2], mat('panel', '#d6c8ae', { rough: .6 }), door, [0, -.22, z], .15); for (const x of [-4.5, 4.5]) box('post', [.8, .7, 20.8], white, door, [x, 0, 10.4], .05); box('lintel', [9.8, .7, .8], white, door, [0, 0, 20.8], .05); ball('knob', .32, mat('brass', '#d9a441', { rough: .2, metal: .6 }), door, [3.3, -.6, 9.8])
  const A = slice(null), B = slice(null, 'B'), ten = Array.from({ length: 10 }, () => slice(null)), DOWN = [1, 0, 1, 1, 0, 1, 1, 0, 1, 0], ghosts = Array.from({ length: 7 }, () => slice(null)), smear = group('smear', null, [0, 0, 7.5]), lastCrumb = ball('crumb', .05, crumb)
  for (let i = 0; i < 60; i++) { const u = i / 59, y = rnd(i + 3) - .5; ball('butter', .5, butter, smear, [-1.75 + 1.72 * u, .56 * y * (1 - .35 * u), 0], [.34 + .2 * rnd(i), .07 + .09 * rnd(i + 50), .03 + .02 * rnd(i + 90)], 16) }
  const key = lamp('window', '#ffe0b0', 60, null, [6, -8, 16]), { sun, sky } = light({ from: [9, -10, 22], centre: [0, 0, 5], reach: 26, sun: '#fff0d6', power: 3.1, sky: '#cfe2ff', ground: '#6a5a48', fill: 1.25 })
  /* where the slice is. p < 0 slides (p = -1 start), 0..1 tips, above 1 = 1 + seconds of free fall */
  const way = (o, p, h, up = 1) => { const th0 = TIP * Math.PI / 180, off = .1; let x, z, a; const edge = (c, t) => [c * Math.cos(t) + FLAT * Math.sin(t) * .6, h + FLAT * .6 * Math.cos(t) - c * Math.sin(t)]
    if (p < 0) { x = mix(off, -1.5, -p); z = h + FLAT * .6; a = 0 } else if (p <= 1) { a = TIP * p * p; [x, z] = edge(off + .05 * p, a * Math.PI / 180) } else { const s = p - 1, [x0, z0] = edge(off + .05, th0), zf = q => z0 - 1.6 * q - GRAV / 2 * q * q, low = q => .5 * Math.abs(Math.sin((TIP + W * q) * Math.PI / 180)) + FLAT * .6; let hit = s; if (zf(s) < low(s)) { let l = 0, r = s; for (let i = 0; i < 30; i++) { const m = (l + r) / 2; zf(m) < low(m) ? r = m : l = m } hit = l } const e = s - hit, a1 = TIP + W * hit, a2 = Math.round(a1 / 180) * 180, k = e > 0 ? 1 - Math.exp(-e * 26) * Math.cos(e * 40) : 0; a = mix(a1, a2, k); x = x0 + .9 * hit + .12 * (1 - Math.exp(-e * 9)); z = e > 0 ? .5 * Math.abs(Math.sin(a * Math.PI / 180)) + FLAT * .6 : zf(s) }
    at(o, x, -1.2, z); turn(o, 0, a + (up > 0 ? 0 : 180), 0); return [x, z, a] }
  const dummy = new THREE.Object3D(), fall = q => q < .9 ? -1 + q / .9 : q < 1.35 ? (q - .9) / .45 : 1 + (q - 1.35) * .5                 // half speed in the air
  const hi = q => 1 + q * .33
  // the camera goes down with the slice, from above the table to the floor
  const chase = (n, d, near = 0) => { const wait = near ? 2.3 : 0, k = t => { let z = 0; for (let i = -4; i < 5; i++) z += way(dummy, fall(Math.max(0, t + i * .035 - N(n) - wait)), 7.5)[1] / 9; return 1 - Math.min(1, z / 7.5) }, c = t => near ? 1 - ss(t, N(n) + .6, N(n) + d) : 0; return [t => mix([mix(3.1, 2.7, k(t)), mix(-7.6, -7.4, k(t)), mix(9.6, 3.1, k(t))], [-.9, -3.3, 10.2], c(t)), 0, t => mix([mix(-.5, .75, k(t)), -1.2, mix(7.3, .7, k(t))], [-1.5, -1.2, 7.55], c(t)), 0, 34] }
  return {
    shots: {
      slip: [...chase('slip', .62)], count: [[.3, -4.6, 9.6], [.1, -4.2, 10.6], [0, -.15, 0], [0, -.15, 0], 34], suspect: [[1.2, -4.6, 9.3], [.4, -3.5, 8.6], [-1.2, -1.2, 7.7], [-1.2, -1.2, 7.7], 40],
      letter: [...chase('letter', 2.9, 1)], tip: [[1.2, -5.6, 8.2], [.6, -4.2, 7.7], [.1, -1.2, 7.35], [.1, -1.2, 7.3], 38], half: [[1.5, -14.5, 5.2], [1.1, -13.2, 4.4], [.5, -1, 4.3], [.6, -1, 3.9], 36],
      high: [t => { const k = ss(t, N('high') + .8, N('high') + 2.6); return [mix(3.4, 2.6, k), mix(-17, -9, k), mix(26, 3.6, k)] }, 0, t => { const k = ss(t, N('high') + .8, N('high') + 2.6); return [mix(0, .9, k), 0, mix(22.5, 1.0, k)] }, 0, 34],
      tall: [t => { const k = ss(t, N('tall') + .2, cut.tall.end + .6); return [mix(12, 7, k), mix(-22, -15, k), mix(3, 37, k)] }, 0, t => { const k = ss(t, N('tall') + .2, cut.tall.end + .6); return [mix(1.5, -1.5, k), mix(3, 0, k), mix(5, 28.6, k)] }, 0, 32],
      plan: [[1.8, -4.4, 9.6], [.6, -3.6, 8.7], [-1.2, -1.2, 7.65], [-1.1, -1.2, 7.6], 40], works: [...chase('works', .62)], smear: [[1.5, -4.4, 10.0], [1.0, -4.0, 9.5], [-.75, -1.2, 7.5], [-.7, -1.2, 7.5], 38] }, sound: [],
    draw(t, { shot }) {
      const n = names[shot], q = t - N(n); Object.assign(look, { background: '#3d585e', blur: .25, focus: 0, bloom: .12, bloomFrom: .95 })
      show(norm, n !== 'count' && n !== 'high' && n !== 'tall'); show(high, n === 'tall'); show(seat, n === 'tall'); show(door, n === 'high'); show(A, !['count', 'letter', 'half'].includes(n)); show(B, n === 'letter'); ten.forEach(o => show(o, n === 'count')); ghosts.forEach(o => show(o, n === 'half')); show(smear, n === 'smear'); show(lastCrumb, n === 'smear')
      sun.position.set(9, -10, n === 'tall' ? 40 : 22); key.intensity = n === 'tall' ? 0 : 60
      if (n === 'slip') way(A, fall(q), 7.5)
      if (n === 'works') way(A, fall(q), 7.5, -1)
      if (n === 'letter') way(B, fall(Math.max(0, q - 2.3)), 7.5)
      if (n === 'count') ten.forEach((o, i) => { const s = .3 + .6 * Math.floor(i / 2) + .09 * (i % 2), e = Math.max(0, q - s), d = Math.max(0, s - q), x = (i % 2 ? .95 : -.95) + .12 * (rnd(i) - .5), y = 2.7 - 1.38 * Math.floor(i / 2); show(o, d < .35); at(o, x, y, .08 + 49 * d * d + .12 * Math.abs(Math.sin(e * 22)) * Math.exp(-e * 11)); turn(o, 0, (DOWN[i] ? 180 : 0) + 260 * d, 30 * (rnd(i + 5) - .5)) })
      if (n === 'suspect') { at(A, -1.2, -1.2, 7.5 + FLAT * .6); turn(A, 0, 0, 14 + 5 * q) }
      if (n === 'plan') { at(A, -1.2, -1.2, 7.5 + FLAT * .9); turn(A, 0, 180, 8 + 3 * q) }
      if (n === 'tip') way(A, q < 3.0 ? -1 + ss(q, .4, 3.0) : ss(q, 3.2, 8.2) * .97, 7.5)
      if (n === 'half') ghosts.forEach((o, i) => { const s = [0, .09, .17, .235, .29, .34, .6][i], w = .9 + .36 * i; way(o, 1 + s, 7.5); o.position.x += [0, .28, .5, .68, .84, .98, 1.15][i]; show(o, q > w); o.scale.setScalar(1 + .25 * hump(q, w, w + .3, .1)) })
      if (n === 'high') { const p = hi(Math.max(0, q - .8)); way(A, p, 25); A.position.x += 1.2 }
      if (n === 'tall') { at(A, -.9, -1.2, 30 + FLAT * .6); turn(A, 0, 0, 0) }
      if (n === 'smear') { show(A, false); const k = Math.max(0, q - .85); at(lastCrumb, .02 + .25 * k, -1.2 + .1, 7.55 - 40 * k * k); show(lastCrumb, k < .5); smear.position.set(0, -1.2, 7.5) }
    },
  }
}
