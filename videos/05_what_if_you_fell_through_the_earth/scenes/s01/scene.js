/* He does not fly: the ticket, torn, no. Then down */
import { use, light, look, ss, hump, mix, group, mat, at, turn, show, plate, V3 } from 'kit'
import { garden, cloud, C } from 'film/parts.js'
import { earth, line, stars, pin, place, SPACE, YEL } from 'film/earth.js'
import { ARTHUR, reach, headOf, suitcase, ticket, plane, hand } from 'film/props.js'
const MAN = await use('stickman')
export default ({ cut }) => {
  const L = light({ from: [-9, -10, 15], reach: 9, centre: [0, 1, 0], sky: '#cfe6ff', ground: '#8a9a62', fill: 1.4, power: 3, soft: 4 }), me = new MAN.Man('me', { color: ARTHUR })
  const yard = group('yard'); garden({ hole: false, p: yard }); const bag = suitcase(yard), card = ticket(yard, .5), jet = plane(yard), dark = mat('shade', '#1d3a1a', { flat: true, alpha: .42 }), shade = group('shade', yard, [0, 0, .03])
  for (const q of [[[-3.4, .28], [-3.1, .5], [3, .45], [3.5, 0], [3, -.45], [-3.1, -.5], [-3.4, -.28]], [[-.7, .4], [.7, .4], [1.5, 3.6], [.95, 3.6]], [[-.7, -.4], [.95, -3.6], [1.5, -3.6], [.7, -.4]], [[2.4, .4], [2.9, 1.3], [3.3, 1.3], [3.2, .4]], [[2.4, -.4], [3.2, -.4], [3.3, -1.3], [2.9, -1.3]]]) { const o = plate('shade', q, .01, dark, shade); turn(o, 90, 0, 0); o.receiveShadow = false }
  const near = group('near', null, [0, 0, 40]), big = ticket(near, 1.15), H = [-1, 1].map(() => hand(near)); for (const [x, z, s] of [[-3.4, .5, .8], [3.6, -.6, 1], [.8, 1.7, .6]]) cloud(x, 9, z, s, near)
  const space = group('space'); stars(space); const E = earth(3, space), A = [-.16, 0, .987]; E.face(place(40, -4), A, place(90, 0), [.7, 0, .7]); E.slice([0, -1, 0], 1); const a = k => A.map((v, i) => i === 1 ? -.06 : v * k), way = line('way', a(3), a(-3), .06, YEL, space), P = pin('Spain', a(3), A, '#ff5a4a', space, .85, 1.25), Q = pin('New Zealand', a(-3), a(-1), '#ff5a4a', space, .85, 2)
  const t0 = cut.down.start
  return {
    shots: {
      ticket: [[1.1, -7.2, 1.35], [.7, -6.5, 1.35], [.5, 0, 1.55], [.35, 0, 1.45], 34], tear: [[.1, -2.9, 40], [0, -2.6, 40], [0, 0, 39.98], [0, 0, 39.96], 37],
      stubborn: [[-.5, -3.9, 1.2], [-.35, -3.1, 1.35], [0, 0, 1.3], [0, 0, 1.38], 42], down: [[.7, -4.5, 1.3], [.65, -4.4, 1.3], [.05, 0, 1.08], [.05, 0, 1.08], 38], line: [[-.3, -8.6, .8], [0, -14.6, .3], [-.2, 0, 1.3], [.3, 0, 0], 36],
    },
    sound: [],
    draw(t, { shot, k }) {
      show(yard, shot === 0 || shot === 2 || shot === 3); show(me.root, shot === 0 || shot === 2 || shot === 3); show(near, shot === 1); show(space, shot === 4); look.background = shot === 4 ? SPACE : C.sky; look.bloom = shot === 4 ? .2 : .1; look.bloomFrom = .95; show(jet, shot === 0); show(shade, shot === 0); show(card, shot === 0); show(bag, shot !== 3 || true)
      if (shot === 0) {                                                    // the plane comes from behind us, its shadow first
        const y = -13 + 34 * (t - .62), d = hump(t, .72, 1.75, .22), up = ss(t, 1.5, 1.9); at(jet, .8 + .04 * y, y, 7.2 + .07 * y); turn(jet, 0, 0, -88); at(shade, .7 + .04 * y, y + 1, .03); turn(shade, 0, 0, -88); L.sun.intensity = 3 - 1.5 * hump(t, .85, 1.3, .12)
        me.play('stand', t, [0, 0, 0], 14, { torso: [2 + 26 * d, 0, 0], neck: [10 - 24 * up + 8 * d, 0, 6 * up], legL: [-52 * d, 6, 0], legR: [-46 * d, -6, 0], kneL: 92 * d, kneR: 86 * d, eyes: [mix(-14, 14, up), 0, MAN.blink(t) * (1 - .8 * d)] })
        const q = headOf(me, [.34, -.42, -.3 + .1 * d]); reach(me, 'R', [q.x, q.y, q.z]); reach(me, 'L', d > .02 ? headOf(me, [-.15 * d, .02, .24 * d - .5 * (1 - d)]) : [-.2, -.05, .82], [-1, 0, 0]); at(card, q.x + .16, q.y - .02, q.z + .08); turn(card, -8, -6 + 3 * Math.sin(t * 2), 4); at(bag, -.72, -.1, bag.foot); turn(bag, 0, 0, 8)
      }
      if (shot === 1) {
        const q = t - cut.tear.start, r = ss(q, .33, .62), pull = ss(q, .1, .34) * .012, gone = ss(q, 1.2, 1.75), j = .004 * Math.sin(q * 90) * hump(q, .15, .5, .1)
        big.torn(q > .33); big.halves.forEach((h, i) => { const s = i ? 1 : -1; at(h, s * (pull * .5 + .3 * r) + j, 0, -.05 * r - 1.6 * gone * gone); turn(h, 0, s * (14 * r + 20 * gone), s * 14 * r) })
        near.updateWorldMatrix(true, true); H.forEach((h, i) => { const s = i ? 1 : -1, q = big.halves[i], p = near.worldToLocal(q.localToWorld(V3(s * .6, .05, -.07))); at(h, p.x, p.y, p.z); turn(h, 0, s * (14 * r + 20 * gone - 44), s * 14 * r); h.scale.set(s, 1, 1); h.pinch() }); L.sun.intensity = 2.4
      }
      if (shot === 2) { const q = t - cut.stubborn.start, n = Math.sin(q * 7.5) * hump(q, .35, 1.75, .25); L.sun.intensity = 3; me.play('stand', t, [0, 0, 0], 4, { torso: [-3, 0, 0], neck: [-9, 0, 26 * n], eyes: [7, 6 * n, .55] }); at(bag, .62, -.05, bag.foot); turn(bag, 0, 0, -12); reach(me, 'L', [.15, -.15, 1.25], [-1, -.35, -.9]); reach(me, 'R', [-.15, -.22, 1.22], [1, -.35, -.9]) }
      if (shot === 3) {                                                    // up? no. Down
        L.sun.intensity = 3; const q = t - t0, up = hump(q, .05, 1.05, .2), th = hump(q, .95, 2.05, .2), dn = ss(q, 2.12, 2.3), hit = Math.exp(-Math.max(0, q - 2.3) * 9) * Math.sin(Math.max(0, q - 2.3) * 40) * .03
        me.play('stand', t, [0, 0, 0], 8, { torso: [-3 * up + 3 * th + 7 * dn, 0, 0], neck: [-22 * up + 6 * th + 24 * dn, 9 * th, -10 * th], eyes: [14 * up + 8 * th - 14 * dn, 12 * th, MAN.blink(t + .4)] }); at(bag, -.66, .05, bag.foot); turn(bag, 0, 0, 10)
        const rest = [.17, -.06, .84], U = [.2, -.16, 1.93], K = [.06, -.24, 1.44], D = [.27, -.34, .86 + hit], w = [1 - Math.max(up, th, dn), up, th, dn], s = w.reduce((x, y) => x + y), to = [0, 1, 2].map(i => (rest[i] * w[0] + U[i] * w[1] + K[i] * w[2] + D[i] * w[3]) / s); reach(me, 'R', to, [1, .2, -.6]); reach(me, 'L', mix([-.17, -.03, .83], [.0, -.2, 1.13], th), [-1, .1, -.5])
      }
      if (shot === 4) { const q = t - cut.line.start; L.sun.intensity = 2.3; way.grow(ss(q, .02, .85)); show(P, true); show(Q, q > .85); const s = .85 * ss(q, .85, 1.05) * (1 + .3 * Math.sin(Math.min(1, Math.max(0, q - .9) * 3) * 3.14)); Q.scale.setScalar(s + 1e-3) }
    },
  }
}
