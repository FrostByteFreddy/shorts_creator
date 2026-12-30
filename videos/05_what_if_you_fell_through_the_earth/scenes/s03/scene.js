/* The pipe: it drops, he jumps, he falls, the air gets thick, he floats */
import { use, light, look, ss, hump, mix, clamp, group, mat, box, ball, disc, lathe, at, turn, size, show, rnd, lamp, color } from 'kit'
import { garden, shaft, C, HOLE } from 'film/parts.js'
import { wall, streaks, drift } from 'film/tunnel.js'
import { ARTHUR, reach, stretch, handOf, headOf, suitcase, pipe, sign, mouth } from 'film/props.js'
const MAN = await use('stickman')
export default ({ cut }) => {
  const L = light({ from: [-9, -10, 15], reach: 9, centre: [0, 1, 0], sky: '#cfe6ff', ground: '#8a9a62', fill: 1.4, power: 3, soft: 4 }), me = new MAN.Man('me', { color: ARTHUR }), M = mouth(me), bag = suitcase(), RIM = .62
  const yard = group('yard'); garden({ p: yard }); shaft(40, undefined, yard); const tube_ = pipe(yard, HOLE + .06, -9, 0), label = sign('DO NOT ASK', 1.25, .34, tube_, [0, -HOLE - .15, -.3]), puff = Array.from({ length: 22 }, (_, i) => ball('puff', .16 + .14 * rnd(i), mat('dust', '#b98f68', { rough: 1 }), yard, null, null, 14))
  const inn = group('inn'), W = wall(inn, { from: 20 }), S = streaks(inn, 70, '#e8f3ff'); lamp('near', '#fff4e0', 7, inn, [-1, -1.4, 1]); lamp('high', '#cfe4ff', 14, inn, [0, 0, 6])
  const am = mat('air', '#dcebff', { flat: true, alpha: .5 }), dots = (p, n, r, h, big) => { const q = Array.from({ length: n }, (_, i) => { const o = ball('air', big * (.7 + .6 * rnd(i + 9)), am, p, null, null, 8); o.castShadow = false; return o }); return (z, share, z0) => q.forEach((o, i) => { const a = i * 2.39996, d = .45 + (r - .45) * rnd(i + 200) ** .6; show(o, i < n * share && d * Math.sin(a) > -.9); at(o, d * Math.cos(a), d * Math.sin(a), ((rnd(i + 400) * h + z) % h + h) % h + z0) }) }, airIn = dots(inn, 420, 1.9, 6, .016)
  const deep = group('deep'), dm = mat('deep', '#5a6f92', { rough: .5, side: 'both' }); for (let i = 0; i < 26; i++) { const z = -5 + i * 2.2; lathe('ring', [[2.4, z], [2.4, z + 2.2]], mat('d' + i, color('#6a80a6').clone().multiplyScalar(.16 + .9 * (i / 26) ** 1.6).toArray(), { rough: .5, side: 'both' }), deep, null, 0, 360, 64).castShadow = false; lathe('step', [[2.36, z - .03], [2.5, z - .03], [2.5, z + .03], [2.36, z + .03]], dm, deep, null, 0, 360, 64).castShadow = false } const day = disc('day', 2.4, mat('day', '#eaf6ff', { flat: true, side: 'both' }), deep, [0, 0, 52]); lamp('glow', '#bcd8ff', 26, deep, [0, .3, 7]); lamp('front', '#c4d8ff', 9, deep, [.6, -1.7, -1.2])
  const airDeep = dots(deep, 520, 2.2, 9, .017)
  const p0 = cut.pipe.start + .95, j = cut.jump.start + 1.5, a = cut.fall1.start, b = cut.thick.start, c = cut.stuck.start, run = t => t < b ? 34 * (t - a) : 34 * (b - a) + 34 * (t - b) - 31.5 * (t - b) ** 2 / (2 * (c - b)), v = t => t < b ? 1 : 1 - .93 * clamp((t - b) / (c - b))
  return {
    shots: { pipe: [[1.6, -7.6, 1.5], [1.35, -7.2, 1.6], [-.1, 0, 1.5], [-.1, 0, 1.25], 30], jump: [[.9, -5.4, 1.75], [.8, -5, 1.5], [-.3, 0, 1.55], [-.1, 0, 1.0], 36], fall1: [[.28, -1.75, .25], [.16, -1.55, .3], [0, 0, .72], [0, 0, .74], 34], thick: [[.9, -2.15, -.5], [.3, -2.2, -.2], [.2, 0, .4], [.2, 0, .3], 22], stuck: [[.6, -1.2, -2.0], [.7, -1.35, -3.3], [.2, -.32, 1], [.2, -.3, 1], 21] }, sound: [],
    draw(t, { shot, k }) {
      show(yard, shot < 2); show(inn, shot === 2 || shot === 3); show(deep, shot === 4); look.background = shot < 2 ? C.sky : '#0a0f1a'; look.bloom = shot === 4 ? .35 : .1; look.bloomFrom = .9; L.sun.intensity = [3, 3, 1.1, .9, .12][shot]; L.sky.intensity = [1.4, 1.4, 1.15, .95, .3][shot]; M.open(0); me.j.neck.children[0].scale.set(1, 1, 1)
      if (shot === 0) {
        const q = t - p0, z = q < 0 ? RIM + 30 * q * q + 3 * -q : RIM + .1 * Math.exp(-q * 7) * Math.abs(Math.sin(q * 26)); at(tube_, 0, 0, z); turn(tube_, 0, 0, q > 0 ? 1.2 * Math.exp(-q * 5) * Math.sin(q * 50) : 0); const hop = q > 0 ? .2 * Math.max(0, Math.sin(Math.min(1, q / .3) * 3.14)) : 0, sc = hump(q, -.05, .9, .1)
        me.play('stand', t, [-2.35, -.3, hop], 62, { torso: [2 - 10 * sc, 0, 0], neck: [mix(-20, 2, ss(q, -.3, 0)), 0, 0], eyes: [mix(14, 0, ss(q, -.3, 0)), 0, 1 + .3 * sc] }); if (sc > .02) { reach(me, 'L', mix([-2.4, -.35, .85], [-2.15, -.7, 1.25 + hop], sc), [-1, -1, 0]); reach(me, 'R', mix([-2.3, -.2, .85], [-1.95, -.35, 1.35 + hop], sc), [0, 1, -1]) } at(bag, -3.15, -.2, bag.foot + hop * .7); turn(bag, 0, 10 * hop, 12)
        puff.forEach((o, i) => { const n = i * 2.4, x = Math.max(0, q), r = 1.5 + (1.4 + rnd(i + 3)) * (1 - Math.exp(-x * 3)); at(o, r * Math.cos(n), r * Math.sin(n), .1 + .5 * Math.sin(Math.min(1, x) * 3)); size(o, q > 0 ? Math.max(0, 1 - x * 1.0) : 0) })
      }
      if (shot === 1) {                                                    // stands on the rim, holds his nose, one step
        const q = t - j, s = ss(q, -.16, .22), n = ss(t, cut.jump.start + .35, cut.jump.start + .75), f = Math.max(0, q - .02), z = RIM + .24 * Math.sin(Math.min(1, f / .3) * 3.14) * (f < .3) - 6 * Math.max(0, f - .16) ** 2, x = mix(-HOLE - .02, -.1, s); at(tube_, 0, 0, RIM); turn(tube_, 0, 0, 0); puff.forEach(o => size(o, 0)); me.play('stand', t, [x, 0, z], 82, { torso: [-3 + 5 * s, 0, 0], neck: [mix(8, -3, n), 0, 0], legL: [-34 * s, 5, 0], legR: [6 * s, -5, 0], kneL: 22 * s, kneR: 8 * s, eyes: [-8, 0, 1 - .95 * n] })
        const h = headOf(me, [0, -.2, -.05]); reach(me, 'L', mix([x + .1, -.18, z + .9], [h.x, h.y, h.z], n), [.3, -1, -.6]); const g = reach(me, 'R', [x - .05, .34 + .04 * s, z + .82 + .5 * ss(q, .15, .6)], [-1, .3, 0]); at(bag, g.x - .02, g.y, g.z); turn(bag, 0, 10 * Math.sin(t * 3) + 25 * ss(q, .2, .6), 80)
      }
      if (shot === 2 || shot === 3) {
        const q = v(t), z = run(t), f = Math.sin(t * 34), g = Math.sin(t * 27 + 1), slow = shot === 3 ? clamp((t - b) / (c - b)) : 0; W.run(z); W.tint('#9fb2cf', '#3d4f70', slow, .12 * (1 - slow)); airIn(z, shot === 3 ? .04 + .96 * slow ** 1.4 : .03, -2.6); S.draw(z * 1.5, mix(.12, 3, q), .75 * q ** .7); const D = drift(t, 1)
        me.pose([0, .05, shot === 2 ? 0 : .03 * f * q], [-8 * q + 4 * Math.sin(t * 2), 0, shot === 2 ? 6 : 14 + 16 * slow], { torso: D.torso, neck: [-6 + 2 * f * q, 0, 2 * g * q], legL: mix([-26 + 12 * f, 16, 0], D.legL, slow), legR: mix([-6 - 12 * g, -16, 0], D.legR, slow), kneL: mix(52, 30, slow), kneR: mix(46, 26, slow) })
        const wob = q * (shot === 2 ? 1 : 1 - slow); me.j.neck.children[0].scale.set(1 - .1 * wob + .025 * f * wob, 1, 1 + .26 * wob + .04 * g * wob); me.look(0 + 10 * wob, 3 * g * wob, mix(1, .35 + .12 * f, wob)); M.open(wob * (1.35 + .3 * g))
        stretch(me, 'L', mix([-.44 + .03 * f, -.05, 1.08 + .03 * g], [-.5, -.1, .55 + .05 * Math.sin(t)], slow), [-1, .2, 0]); const h = stretch(me, 'R', mix([.42 + .03 * g, 0, 1.08 + .03 * f], [.56, -.05, .66 + .05 * Math.sin(t * .9)], slow), [1, .2, 0]); at(bag, h.x, h.y, h.z); turn(bag, 0, mix(188 + 6 * f, 292 + 8 * Math.sin(t * 1.1), slow), 10 * g * q)
      }
      if (shot === 4) { airDeep(.06 * (t - c), 1, -2.4); const q = t - c, y = .035 * Math.sin(t * 1.2); me.pose([-.3, .1, y - .1], [-10, 7 * Math.sin(t * .6), 20 + 7 * q], { ...drift(t, 1.2), neck: [30 + 4 * Math.sin(t * .7), 0, 0] }); me.look(-8, 14 * Math.sin(q * 1.3), MAN.blink(t)); at(bag, .75 + .02 * q, .15, .55 + .05 * Math.sin(t * .9 + 1)); turn(bag, 8 * Math.sin(t * .5), -18 + 7 * q, 20) }
    },
  }
}
