/* Straight through: visor shut, one step, the glowing middle, and out at the South Pole, where somebody is on holiday */
import { use, light, look, ss, hump, mix, clamp, group, mat, ball, at, turn, size, show, rnd, lamp, disc, color } from 'kit'
import { HOLE } from 'film/parts.js'
import { snowfall, YEL } from 'film/earth.js'
import { wall, streaks, drift } from 'film/tunnel.js'
import { ARTHUR, RIM, reach, handOf, headOf, suitcase, helmet, boots, pole, tourist, idle } from 'film/props.js'
const MAN = await use('stickman')
export default ({ cut }) => {
  const L = light({ from: [-6, -9, 12], reach: 7, sky: '#e4ebff', ground: '#8794a8', fill: 1.35, power: 2.5 }), me = new MAN.Man('me', { color: ARTHUR }), hat = helmet(me.j.neck, [0, 0, .175]), bag = suitcase(); boots(me)
  const ice = group('ice'); pole(ice, { n: 0, flag: [2.6, 1.6, 0] }); const snow = snowfall(ice, 260, 20, 8), birds = [[-3.3, .2, 62, 1.15], [-2.45, 1.7, 40, .95], [2.5, 1.5, -48, 1.0], [3.4, .1, -66, 1.2], [4.5, 1.9, -50, .9]].map(([x, y, a, k], i) => tourist(ice, [x, y, 0], a, k, i))
  const world = group('world'), fall = group('fall', world), W = wall(fall, { from: 26, light: false }), S = streaks(fall, 40, '#fff2d0'), warm = lamp('warm', '#ffb060', 10, fall, [0, -.4, -3]), near = lamp('near', '#fff0dc', 7, fall, [-.8, -1.6, .8]), sun = ball('sun', 1.7, mat('sun', '#fffbe6', { flat: true }), fall)
  const c = cut.core.start, f = cut.flip.start, s = cut.south.start, MID = c + 2.6, step = cut.step.start + 1.2
  return {
    shots: { step: [[-.5, -4.7, 1.55], [-.45, -4.2, 1.5], [-.75, 0, 1.2], [-.6, 0, 1.15], 36], dive: [[.5, -2.15, .75], [.2, -2.2, .6], [.12, 0, .45], [.12, 0, .4], 17], core: [[.8, -2.0, 2.0], [.3, -2.1, .9], [.1, 0, .2], [.05, 0, .05], 19], flip: [[.1, -2.2, .1], [.1, -2.2, .05], [.05, 0, .1], [.05, 0, .05], 20], south: [[.7, -9.2, 1.75], [.6, -8.7, 1.75], [.35, 0, 1.4], [.35, 0, 1.45], 34] }, sound: [],
    draw(t, { shot, k }) {
      const out = shot === 0 || shot === 4, wide = shot === 4; show(ice, out); show(fall, !out); birds.forEach(g => show(g, wide)); (out ? ice : world).add(me.root); (out ? ice : world).add(bag); turn(world, 0, 0, 0); look.background = out ? '#b4cfe6' : '#120a08'; look.bloom = out ? .06 : .16; look.bloomFrom = .92; look.exposure = 1; L.sun.intensity = out ? 2.5 : .9; L.sky.intensity = out ? 1.35 : 1.1; hat.visor(1); warm.intensity = 10; near.intensity = 7; show(sun, false)
      if (shot === 0) {
        const q = t - step, sh = ss(t, .5 - .2, .5), m = ss(q, -.22, .1), g = Math.max(0, q - .04), x = mix(-HOLE - .42, -.1, m), z = RIM * hump(q, -.24, .12, .14) - 7 * g * g, nod = hump(t, .62, .98, .15); hat.visor(sh); snow.draw(t); me.play('stand', t, [x, 0, z], 74 * ss(q, -.34, -.12) + 6, { torso: [1, 0, 0], neck: [2 + 12 * nod, 0, 0], legL: [-40 * hump(q, -.25, .3, .15), 4, 0], legR: [8 * m, -4, 0], kneL: 40 * hump(q, -.25, .3, .15), kneR: 6, eyes: [0, 0, MAN.blink(t + .9)] })
        const up = hump(t, .12, .75, .18); reach(me, 'R', mix([x + .16, -.05, z + .84], headOf(me, [.14, -.28, -.02]).toArray(), up), [1, .2, -.4]); const h = reach(me, 'L', [x - .17, 0, z + .82 + .5 * ss(q, .1, .4)], [-1, .3, 0]); at(bag, h.x - .02, h.y, h.z); turn(bag, 0, 25 * ss(q, .05, .35), 78)
      }
      if (shot > 0 && shot < 4) {
        const T0 = cut.dive.start, a = clamp((t - T0) / (MID - T0)), b = clamp((t - MID) / (s - MID)), z = t < MID ? 46 * (t - T0) : 46 * (MID - T0) + 46 * (t - MID) - 38 * (t - MID) ** 2 / (2 * (s - MID)), v = 1 - .8 * b; W.run(z); const stops = [[0, '#7a5238', 0], [.24, '#a0452f', .12], [.42, '#d9622c', .45], [.62, '#f5a13a', .85], [.86, '#ffcb62', .8], [1, '#ffe39a', .85]], p = t < MID ? a : 1 - b * .97, i = Math.max(0, stops.findLastIndex(x => x[0] <= p)), A = stops[i], B = stops[Math.min(i + 1, 5)], w = B === A ? 0 : (p - A[0]) / (B[0] - A[0]); W.tint(A[1], B[1], w, mix(A[2], B[2], w)); S.draw(z * 1.4, mix(.6, 3, v), .5 * v)
        warm.color.set('#ffb060'); warm.intensity = 8 + 6 * p; near.intensity = 7 - 5 * p ** 2; L.sky.intensity = 1.1 - .75 * p ** 2; L.sun.intensity = .9 - .6 * p ** 2; look.bloom = .14 + .16 * p ** 3; look.background = '#' + color('#120a08').lerp(color('#ffe7a8'), p ** 2).getHexString()
        const dz = (t - MID) * 26; show(sun, Math.abs(dz) < 24); at(sun, 0, 2.6, dz); const w2 = Math.sin(t * 7); me.pose([0, .1, .52 + .04 * w2], [180 + 3 * w2, 4 * Math.sin(t * 3), 180 + 14 * Math.sin(t * 1.1)], { torso: [2, 0, 0], neck: [-12, 0, 0], armL: [4, 9 + 2 * w2, 0], armR: [4, -9 - 2 * w2, 0], elbL: -4, elbR: -4, legL: [2 + 3 * w2, 3, 0], legR: [2 - 3 * w2, -3, 0], kneL: 6, kneR: 9 })
        if (shot === 3) { const r = ss(t, f + .05, f + 1.05); turn(world, 0, 180 * r, 0); const D = drift(t, .6); me.pose([0, .1, .52 - .3 * r], [180 + 3 * w2, 0, 180 + 10 * Math.sin(t * 1.1)], { torso: D.torso, neck: D.neck, armL: mix([4, 9, 0], D.armL, r * .7), armR: mix([4, -9, 0], D.armR, r * .7), elbL: -12, elbR: -12, legL: mix([2, 3, 0], D.legL, r * .7), legR: mix([2, -3, 0], D.legR, r * .7), kneL: 20 * r, kneR: 24 * r }) }
        me.look(0, 0, MAN.blink(t + .3)); world.updateWorldMatrix(true, true); const h = reach(me, 'L', (shot === 3 ? world.localToWorld(me.root.position.clone().add({ x: .42, y: -.12, z: -.1 })) : [.36, -.12, .5 + .02 * w2]), [1, 0, 0]); const l = world.worldToLocal(h.clone()); at(bag, l.x, l.y, l.z); turn(bag, 0, mix(196, 214, .5 + .5 * Math.sin(t * 2.3)), 12)
      }
      if (shot === 4) {                                                    // slower and slower, up to the very top
        const q = t - s, H = cut.south.long, u = clamp((q - 1.35) / (H - 1.35)), z = q < 1.35 ? -6 : mix(-3.2, 1.05, 1 - (1 - u) ** 2.1); snow.draw(t); const D = drift(t, .7); me.pose([0, 0, z], [0, 0, 12 * Math.sin(q * .6)], { ...D, neck: [2, 0, 34 * hump(q, 3.6, 4.7, .3) - 34 * hump(q, 5.0, 6.4, .3)] }); hat.visor(1 - ss(q, 4.6, 4.95)); me.look(0, 0, MAN.blink(t)); const h = reach(me, 'R', [.45, -.12, z + .42], [1, .2, 0]); at(bag, h.x + .06, h.y, h.z); turn(bag, 0, -14 + 5 * Math.sin(t), 8)
        const see = ss(q, 1.9, 2.4); birds.forEach((g, i) => { const to = [0, 10, 0, -8, 0][i], pic = [5.35, 99, 5.75, 6.2, 99][i]; idle(g, t, i, mix([50, -40, 30, -55, 20][i] * Math.sin(q * 1.1 + i), to, see), mix(-6, 4 + 13 * u, see), hump(q, 2.0 + i * .07, 2.7 + i * .07, .12), hump(q, 2.0 + i * .07, 2.6, .12)); at(g.camera, 0, -.33 - .03 * hump(q, pic - .3, pic + .3, .15), mix(.46, .8, hump(q, pic - .4, pic + .5, .2))); const F = hump(q, pic, pic + .13, .04); size(g.flash, 1 + 6 * F * (F > .05) - (F <= .05)) })
      }
    },
  }
}
