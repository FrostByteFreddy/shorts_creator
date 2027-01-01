/* kit/teller.js   somebody who tells the story on screen: a drop of water with a face. The mouth follows the real voice.
import { teller, loud } from '/files/teller.js';  const N = teller(parent, .1);  at(N, x, y, z); N.face(camera position); N.pose(t, { look: [x, z], brow: 0, smile: 1, lift: [0, 0], talk: 1 })
For moments when there is nothing to show but a thought. Not for the worst moments of a story, and never in front of what one should look at. N stands on its z, looks to -Y, is 1.5 * size tall. */
import { THREE, ss, hump, mix, clamp, group, ball, lathe, mat, turn, at, show } from 'kit'
import { skin, halo } from '/files/micro.js'
const { sin, cos, PI, max, abs } = Math
/** how loud the voice is at second t, 0..1. pipeline/three_frames.py measures it, one number per picture. Without a voice 0 */
export const loud = t => { const B = globalThis.BUNDLE, L = B?.timing?.loud; if (!L || t < 0) return 0; const x = t * B.fps, i = x | 0; return mix(L[i] ?? 0, L[i + 1] ?? 0, x - i) }
export function teller(p, k = 1, { c = '#2f9fe0', rim = '#e8f8ff' } = {}) {
  const g = group('teller', p), b = group('drop', g); g.scale.setScalar(k)
  const prof = Array.from({ length: 41 }, (_, i) => { const u = PI * (1 - i / 40), v = cos(u); return [max(0, .64 * sin(u) * sin(u / 2) ** 1.25), .5 + .5 * v + .42 * max(0, v) ** 3] })
  const body = lathe('water', prof, skin('teller' + c, c, { rim, gain: .95, edge: 1.9, rough: .08, glow: .16, alpha: .82 }), b, null, 0, 360, 72); body.renderOrder = 1
  const white = mat('teller white', '#ffffff', { rough: .2, glow: .25 }), black = mat('teller black', '#0b1626', { rough: .12 }), shine = mat('teller shine', '#ffffff', { flat: true }), put = (o, n = 3) => { o.castShadow = false; o.renderOrder = n; return o }
  put(ball('light', .07, shine, b, [-.24, -.3, .78], [.5, .4, 1.5], 20)).rotation.y = .45
  const eyes = [-1, 1].map(s => { const e = group('eye', b, [s * .17, -.4, .56]); put(ball('white', .125, white, e, null, [1, .55, 1.18], 32)); const q = group('pupil', e); put(ball('pupil', .07, black, q, [0, -.052, 0], [1, .5, 1.15], 28), 4); put(ball('spark', .02, shine, q, [-.022, -.09, .03], null, 12), 5); e.pupil = q; return e })
  const brows = [-1, 1].map(s => { const o = put(new THREE.Mesh(new THREE.CapsuleGeometry(.018, .13, 4, 10).rotateZ(PI / 2), black)); o.name = 'brow'; b.add(o); o.side_ = s; return o })
  const mouth = put(ball('mouth', .1, black, b, [0, -.475, .3], [1, .35, 1], 30)), tongue = put(ball('tongue', .055, mat('teller tongue', '#e46a72', { rough: .5 }), b, null, [1, .3, .5], 20), 4), smile = put(new THREE.Mesh(new THREE.TorusGeometry(.1, .014, 8, 30, PI * .7).rotateZ(PI * 1.15).rotateX(PI / 2), black)); smile.name = 'smile'; b.add(smile)
  const hands = [-1, 1].map(s => { const o = ball('hand', .085, body.material, g, null, null, 26); o.side_ = s; return o })
  g.face = q => { g.updateWorldMatrix(true, false); const w = g.getWorldPosition(new THREE.Vector3()); g.rotation.z = Math.atan2(q[0] - w.x, w.y - q[1]) }
  g.pose = (t, { look = [0, 0], brow = 0, smile: happy = 1, lift = [0, 0], talk = 1, squash = 0, shut = 0 } = {}) => {
    const l = talk * loud(t), w = .018 * sin(t * 2.3) + .03 * l + squash, blink = max(.06, (1 - hump(t % 3.4, 2.9, 3.1, .08)) * (1 - shut)); b.scale.set(1 - w * .6, 1 - w * .6, 1 + w); turn(b, 0, 3.5 * sin(t * 1.1) + 2 * l * sin(t * 5), 5 * sin(t * .7) + 9 * look[0])
    eyes.forEach(e => { e.scale.set(1, 1, blink); at(e.pupil, .045 * look[0], 0, .045 * look[1]) }); brows.forEach(o => { at(o, o.side_ * .18, -.43, .745 + .045 * max(0, brow) + .02 * l); turn(o, 0, o.side_ * (6 + 16 * brow), 0) })
    const o = ss(l, .1, .75), wide = .75 + .4 * sin(t * 6.1) * sin(t * 3.7); show(mouth, o > .05); show(tongue, o > .35); show(smile, o <= .05); mouth.scale.set(wide, .35, .18 + .95 * o); at(tongue, 0, -.505, .3 - .055 * o); at(smile, 0, -.475, happy > 0 ? .37 : .21); smile.rotation.y = happy > 0 ? 0 : PI
    hands.forEach((h, i) => { const k = clamp(lift[i]); at(h, h.side_ * (.56 + .1 * k), -.16 - .12 * k, .3 + .38 * k + .025 * sin(t * 3.1 + i * 2) + .06 * l * k) })
  }
  return g
}
