/* The other side: not China, the Indian Ocean. Spain comes out in New Zealand, so the garden is in Spain */
import { use, light, look, ss, hump, mix, V3, group, mat, ball, disc, lathe, text, show, size, turn, at, tube, box, THREE } from 'kit'
import { garden, house, tree, shaft, C } from 'film/parts.js'
import { earth, line, pin, place, stars, sheep, SPACE, YEL } from 'film/earth.js'
const MAN = await use('stickman')
export default ({ T, lines }) => {
  const L = light({ from: [-7, -12, 9], reach: 9, sky: '#cfe0ff', ground: '#53608a', fill: 1.5, power: 2.6 }), [l0, l1, l2, l3] = lines.map(l => l.start - .15), sea = l1 + 3.75, hill = l2 + 1.75
  const space = group('space'); stars(space); const E = earth(3, space), up = V3(-.42, 0, .91), down = up.clone().negate(), N = [0, -1, 0]
  const china = pin('China?', [0, 0, 0], [0, -.5, 1], '#ff5a4a', space), cross = text('cross', '✕', 3.4, '#ff4a3d', space, [0, -3.4, .4], { front: true })
  const make = (a, b) => { const A = pin(a, up.clone().multiplyScalar(3), up, YEL, space), B = pin(b, down.clone().multiplyScalar(3), down, YEL, space, 1, 1.9), l = line('way', up.clone().multiplyScalar(3), down.clone().multiplyScalar(3), .06, '#fff3b0', space); return { A, B, l } }, usa = make('USA', 'Indian Ocean'), esp = make('Spain', 'New Zealand'), dot = ball('dot', .15, mat('dot', '#ffffff', { flat: true }), space)
  // the sea
  const ocean = group('ocean', null, [0, 0, 0]), water = mat('water', '#3b93c9', { rough: .35 }); lathe('water', [[.75, 0], [60, 0], [60, -.2], [.75, -.2]], water, ocean); lathe('inside', [[.75, -3], [.75, 0]], mat('deep', '#2a6f9f', { side: 'both' }), ocean); const rings = [0, 1, 2].map(i => lathe('ring', [[.96, 0], [1, .05], [1.04, 0]], mat('foam', '#e6f6ff', { rough: .5 }), ocean)), drops = Array.from({ length: 34 }, (_, i) => ball('drop', .05 + .05 * ((i * 7) % 5) / 5, mat('drop', '#bfe6fa', { rough: .3 }), ocean, null, null, 14))
  const field = group('field'); garden({ p: field, home: null }); shaft(30, undefined, field); const S = sheep(field, [-1.75, .4, 0], 62)
  // the garden on top of the globe
  const top = group('top'); stars(top); const E2 = earth(20, top); E2.g.position.set(-.1, .1, -20); E2.face(place(40, -4), [0, 0, 1], [0, 0, 1], [0, .4, 1]); const h = house(top); h.position.set(.95, .5, -.06); h.scale.setScalar(.28); h.rotation.z = -.3; for (const [x, y, s] of [[-1.05, .75, .3], [-.35, 1.15, .34], [-1.25, .1, .22]]) { const q = tree(x, y, s, top); q.position.z = -(x * x + y * y) / 40 - .01 } disc('hole', .3, mat('dark', '#24170f', { flat: true }), top, [-.25, -.3, .02]); lathe('rim', [[.29, .0], [.31, .05], [.4, -.01]], mat('rim', '#6a4630'), top, [-.25, -.3, .01])
  const board = group('board', top, [.45, -.75, 0]); tube('stick', [0, 0, -.1], [0, 0, .5], .025, mat('stick', C.trunk), board); box('plank', [.95, .05, .34], mat('plank', '#f3dfb8'), board, [0, 0, .62]); text('spain', 'Spain', .27, '#5a3b22', board, [0, -.06, .62], { front: true })
  const me = new MAN.Man('me', { color: '#f4f6fa' })
  const chinaAt = place(34, 104)
  return {
    shots: [[0, [1.2, -11.5, 2.6], [.3, -10.2, 1.9], [0, 0, .25], [0, 0, .35], 36, 'china'], [l1, [-1, -12.4, 9.6], [-.4, -11.8, 8.7], [0, 0, .1], [0, 0, .1], 34, 'usa'], [sea, [3.6, -6, 2.2], [3, -5.2, 1.9], [0, 0, .5], [0, 0, .9], 35, 'sea'], [l2, [-.4, -11.8, 8.9], [-1, -12.2, 9.4], [0, 0, .1], [0, 0, .1], 34, 'spain'], [hill, [3.8, -4.4, 2], [3.1, -3.9, 1.7], [-.6, .2, .4], [-.7, .2, .4], 36, 'sheep'], [l3, [.2, -5.2, 1.5], [1.2, -10.5, 6.5], [.1, 0, .5], [0, 0, -.2], 35, 'home']],
    sound: [['hit', l0 + 1.75, .35], ['clink', l1 + .3], ['hyd', l1 + .9, l1 + 2.6, true, .05], ['psh', sea + .35, .4], ['clink', l2 + .3], ['hyd', l2 + .5, l2 + 1.6, true, .05]],
    draw(t, { shot }) {
      const inSpace = shot === 0 || shot === 1 || shot === 3; show(space, inSpace); show(ocean, shot === 2); show(field, shot === 4); show(top, shot === 5); look.background = shot === 2 ? '#9fd4f2' : shot === 4 ? C.sky : SPACE; look.bloom = inSpace ? .2 : .1; show(me.root, shot === 2 || shot === 5)
      if (inSpace) {
        const q = shot === 3 ? esp : usa, s0 = shot === 3 ? l2 : l1; for (const w of [usa, esp]) for (const k in w) show(w[k], shot && w === q)
        show(china, shot === 0); show(cross, shot === 0 && t > l0 + 1.75); show(dot, shot > 0)
        if (shot === 0) { const a = mix(-60, 12, ss(t, 0, 1.5)); E.face([0, 0, 1], [0, -.3, 1], chinaAt, [Math.sin(a / 57.3), -Math.cos(a / 57.3), 0]); E.slice(N, 0); const p = chinaAt.clone().applyQuaternion(E.ball.quaternion); china.position.copy(p).multiplyScalar(3); size(china, ss(t, .5, .9)); china.visible = p.y < .1 && t > .5; const k = 1 + .5 * (1 - ss(t, l0 + 1.75, l0 + 2)); cross.scale.set(3.4 * k * .8, 3.4 * k, 1); cross.position.copy(p).multiplyScalar(3.4) }
        else {
          const A = shot === 3 ? place(40, -4) : place(39, -98); E.face(A, up, [0, 0, 1], shot === 3 ? [.3, .5, 1] : [.3, .7, 1]); E.slice(N, ss(t, s0 - (shot === 3 ? .6 : 0), s0 + (shot === 3 ? .5 : 1.1)))
          const from = s0 + (shot === 3 ? .5 : .9), k = ss(t, from, from + (shot === 3 ? .9 : 1.7)); q.l.grow(k); dot.position.copy(up).multiplyScalar(3 - 6 * k); dot.position.y -= .1; size(q.A, ss(t, s0 + .1, s0 + .4)); size(q.B, ss(t, from + (shot === 3 ? .8 : 1.6), from + (shot === 3 ? 1.1 : 2))); show(dot, k > 0 && k < 1)
        }
      }
      if (shot === 2) { const q = t - sea - .3, z = q < 0 ? -2 : -1 + 3.9 * q - 2.5 * q * q, w = Math.max(z, -.32 + .05 * Math.sin(t * 5)), late = ss(t, sea + 1.5, sea + 1.8), f = Math.sin(t * 13); me.pose([0, 0, q > .8 ? w : z], [0, 0, 20], { torso: 2, neck: -6, armL: [-10, 100 + 40 * f * (1 - late * .6), 0], armR: [-10, -100 + 40 * f * (1 - late * .6), 0], elbL: -10, elbR: -10, legL: [20 * f, 8, 0], legR: [-20 * f, -8, 0], kneL: 20, kneR: 20 }); me.look(10, 0, 1.15)
        rings.forEach((o, i) => { const k = Math.max(0, t - sea - .3 - i * .32); size(o, .8 + k * 2); o.scale.z = Math.max(.01, 1 - k * .5); o.visible = k > 0 }); drops.forEach((o, i) => { const a = i * 2.4, v = 1 + (i * 37 % 11) / 7, u = 3 + (i * 53 % 13) / 6, z = u * q - 4.9 * q * q; at(o, Math.cos(a) * (.6 + v * q), Math.sin(a) * (.6 + v * q), z); show(o, q > 0 && z > -.05) }) }
      if (shot === 4) { const k = ss(t, hill + .2, hill + .7); turn(S.head, 38 * k + 4 * Math.sin(t * 7), 0, 6 * Math.sin(t * 3)) }
      if (shot === 5) { me.root.scale.setScalar(.42); const k = hump(t, l3 + .6, l3 + 2.4, .3); me.pose([-.72, -.35, .355], [0, 0, 10], { torso: 1, neck: [0, 6 * k, 0], armL: [-3, 8, 0], armR: [-3, -8 - 128 * k, 0], elbL: -8, elbR: [0, (-26 + 24 * Math.sin(t * 11)) * k, 0], legL: [0, 6, 0], legR: [0, -6, 0], kneL: 0, kneR: 0 }); me.look(0, 0, MAN.blink(t)) } else me.root.scale.setScalar(1)
    },
  }
}
