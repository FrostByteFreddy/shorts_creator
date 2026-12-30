/* What several scenes of this film share: the garden, the hole and its walls */
import { box, ball, lathe, tube, plate, mat, group, rnd, mix, disc, THREE } from 'kit'
export const HOLE = 1.15, C = { sky: '#8ecbf0', grass: '#7cc04f', soil: '#8a5a3a', wall: '#f7ead2', roof: '#e2513f', trunk: '#7b5236', leaf: '#4fa04a', snow: '#eef5fb', ice: '#a9d3ee' }
/** the wall of the tunnel: rings of slightly different earth, darker the deeper */
export function shaft(depth = 140, tones = ['#a56b42', '#8a5535', '#9b6a4a', '#75482f', '#8c6146'], p = null, r = HOLE) {
  const g = group('shaft', p); let z = 0, i = 0
  while (z < depth) { const h = 1.1 + rnd(i * 7 + 3) * 2.2 + z * .05, k = Math.max(0, 1 - z / 75) ** 1.3, c = new THREE.Color(tones[i % tones.length]).multiplyScalar(k), m = mat('earth', '#fff', { rough: .95, side: 'both' }); m.color = c; const o = lathe('ring', [[r, -z - h], [r, -z]], m, g); o.castShadow = false; z += h; i++ }
  disc('end', r, mat('end', '#000000', { flat: true }), g, [0, 0, -z]);
  return g
}
export function tree(x, y, s = 1, p = null) { const g = group('tree', p, [x, y, 0]); tube('trunk', [0, 0, 0], [0, 0, 1.5 * s], .13 * s, mat('trunk', C.trunk), g); const l = mat('leaf', C.leaf, { rough: .9 }); for (const [a, b, c, r] of [[0, 0, 2.3, 1], [.55, .1, 1.9, .7], [-.5, -.2, 2, .75], [.05, -.35, 2.95, .62]]) ball('leaf', r * s, l, g, [a * s, b * s, c * s]); return g }
export function house(p = null) {
  const g = group('house', p), w = mat('wall', C.wall, { rough: .9 }), r = mat('roof', C.roof, { rough: .8 }), d = mat('door', '#5a7fa8'), f = mat('frame', '#ffffff'), glass = mat('glass', '#ffe9a8', { glow: .35 })
  box('walls', [4.6, 3.6, 2.6], w, g, [0, 0, 1.3], .04); plate('gable', [[-2.3, 0], [2.3, 0], [0, 1.75]], 3.6, w, g, [0, 1.8, 2.6])
  for (const s of [-1, 1]) { const q = box('roof', [3.35, 4.3, .18], r, g, [s * 1.32, 0, 3.42], .05); q.rotation.y = s * .651 }
  box('chimney', [.5, .5, 1.4], w, g, [1.2, .6, 4.1]); box('door', [.95, .12, 1.8], d, g, [-.9, -1.82, .9]); ball('knob', .05, f, g, [-.58, -1.92, .9]); for (const x of [.95]) { box('frame', [1.3, .1, 1.1], f, g, [x, -1.81, 1.5]); box('glass', [1.1, .1, .9], glass, g, [x, -1.84, 1.5]); box('bar', [.07, .12, .9], f, g, [x, -1.86, 1.5]) }
  return g
}
export const cloud = (x, y, z, s, p) => { const g = group('cloud', p, [x, y, z]), m = mat('cloud', '#ffffff', { rough: 1, glow: .25 }); for (const [a, b, r] of [[0, 0, 1], [1.1, -.1, .75], [-1.15, -.12, .7], [.45, .4, .7]]) ball('puff', r * s, m, g, [a * s, 0, b * s]).castShadow = false; return g }
/** grass with a hole in the middle, house, trees, fence, hills. ground = other colour for the snow */
export function garden({ grass = C.grass, green = true, home = [5.2, 5.4], hole = true, p = null } = {}) {
  const g = group('garden', p), G = mat('grass', grass, { rough: 1 }), rim = mat('rim', green ? '#6a4630' : '#cfe3f2', { rough: 1 })
  const h0 = hole ? HOLE : 0; lathe('ground', [[h0, 0], [90, 0], [90, -.3], [h0, -.3]], G, g).castShadow = false; if (hole) lathe('rim', [[HOLE - .02, .02], [HOLE + .06, .09], [HOLE + .3, .05], [HOLE + .42, -.02], [HOLE - .02, -.4]], rim, g)
  if (home) { const h = house(g); h.position.set(...home, 0); h.rotation.z = -.42 }
  if (green) {
    tree(-6.5, 6.5, 1.25, g); tree(-9.5, 3.4, 1, g); tree(11.5, 7, 1.5, g); tree(-3.6, 10, 1.1, g); const f = mat('fence', '#ffffff', { rough: .9 })
    for (let i = 0; i < 26; i++) box('post', [.16, .07, .95], f, g, [-13 + i * 1.05, 12.6, .48], .02); for (const z of [.3, .7]) box('rail', [27, .05, .09], f, g, [0, 12.66, z], .01)
    const M = ['#ffffff', '#ffd54a', '#f28aa5'].map((c, i) => mat('flower' + i, c, { rough: .8 })), S = mat('stem', '#5fa03c'); for (let i = 0; i < 70; i++) { const a = rnd(i) * 6.283, r = 2.4 + rnd(i + 900) * 10, x = r * Math.cos(a), y = r * Math.sin(a) - 1; if (Math.hypot(x, y) < 2.1 || home && Math.hypot(x - home[0], y - home[1]) < 3.6) continue; tube('stem', [x, y, 0], [x, y, .16], .012, S, g, 6); ball('flower', .06, M[i % 3], g, [x, y, .2], null, 12) }
    for (const [x, y, r, h, c] of [[-32, 62, 30, 9, '#8fcf66'], [6, 74, 40, 13, '#7fc05c'], [44, 60, 30, 8, '#93d169']]) ball('hill', 1, mat('hill', c, { rough: 1 }), g, [x, y, -1.5], [r, r * .5, h]).castShadow = false
  }
  for (const [x, y, z, s] of [[-17, 44, 17, 2.4], [10, 52, 21, 3], [30, 46, 15, 2]]) cloud(x, y, z, s, g); return g
}
