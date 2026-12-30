/* Falling: a tunnel that never melts, one minute, no weight */
import { use, light, look, ss, hump, mix, V3, group, mat, ball, box, lathe, tube, text, counter, show, size, turn, at, rnd, lamp, clamp } from 'kit'
import { shaft, HOLE, C } from 'film/parts.js'
import { wall, streaks, drift, flap, R } from 'film/tunnel.js'
import { YEL } from 'film/earth.js'
const MAN = await use('stickman')
export default ({ T, lines }) => {
  const [l0, l1, l2] = lines.map(l => l.start - .15), L = light({ from: [-3, -5, 14], reach: 6, sky: '#e8edff', ground: '#6a4c3c', fill: 1.5, power: 1.6 })
  // the lining slides in, ring by ring
  const pipe = group('pipe'), rough = shaft(60, undefined, pipe, 1.9), metal = mat('lining', '#cfdcf0', { metal: .15, rough: .35, side: 'both' }), blue = mat('blue', '#6f9fd8', { rough: .4, side: 'both' }), lit = mat('lit', '#e8c878', { flat: true }), rings = Array.from({ length: 22 }, (_, i) => { const g = group('lining', pipe); lathe('sleeve', [[1.72, -1.5], [1.72, 0]], i % 2 ? metal : blue, g).castShadow = false; lathe('lip', [[1.6, -.06], [1.86, -.06], [1.86, .06], [1.6, .06]], metal, g).castShadow = false; lathe('band', [[1.62, -.78], [1.7, -.78], [1.7, -.7], [1.62, -.7]], lit, g).castShadow = false; return g }), glowing = [0, 1, 2].map(i => lamp('l' + i, '#ffe7b0', 9, pipe, [0, 0, -3 - i * 7]))
  // the fall
  const fall = group('fall'), W = wall(fall), S = streaks(fall), me = new MAN.Man('me', { color: '#f4f6fa' }), near = lamp('near', '#ffe2b8', 7, fall, [-1, -1.2, 1.2]), low = lamp('low', '#ffb87a', 14, fall, [0, 0, -5])
  const speed = counter('speed', 3, .4, '#ffffff', fall, [0, 0, 0], { front: true, align: 'left' }), depth = counter('depth', 3, .4, YEL, fall, [0, 0, 0], { front: true, align: 'left' }), sign = group('sign', fall); lathe('belt', [[R - .09, -.24], [R + .1, -.24], [R + .1, .24], [R - .09, .24]], mat('belt', YEL, { glow: .25 }), sign).castShadow = false; const word = text('word', '12 km', .62, '#ffffff', sign, [0, 1.4, .05], { front: true })
  const hat = group('hat', fall), H = mat('hat', '#e2513f', { rough: .7 }); lathe('brim', [[0, 0], [.27, 0], [.27, .025], [0, .025]], H, hat); lathe('crown', [[0, 0], [.155, 0], [.14, .2], [0, .22]], H, hat); lathe('ribbon', [[.1, .03], [.16, .03], [.157, .075], [.1, .075]], mat('ribbon', '#ffffff'), hat); const apple = group('apple', fall); ball('apple', .095, mat('apple', '#7ac143', { rough: .35 }), apple, null, [1, 1, .92]); tube('stalk', [0, 0, .07], [.02, 0, .14], .009, mat('stalk', C.trunk), apple); const flower = group('flower', fall); tube('stem', [0, 0, -.2], [0, 0, .05], .012, mat('stem', '#5fa03c'), flower); ball('bud', .05, mat('bud', YEL), flower, [0, 0, .08]); for (let i = 0; i < 6; i++) ball('leaf', .05, mat('petal', '#ffffff'), flower, [.075 * Math.cos(i * 1.047), .075 * Math.sin(i * 1.047), .08], [1, 1, .5], 16)
  const cam = (t, k) => V3(mix(-.5, .5, k), -2.15, 2.05), aim = V3(0, .25, -.55), mark = l1 + 4.62
  return {
    shots: [[0, [.45, -.7, .6], [.1, -.3, -1.2], [0, .1, -8], [0, .1, -12], 24, 'lining'], [l1, [-.75, -2.05, 2.5], [.65, -2.1, 2.2], [0, .3, -.75], [0, .3, -.7], 21, 'minute'], [l2, [-1.7, -1.45, .6], [1.4, -1.8, .75], [0, 0, .24], [0, 0, .26], 18, 'float']],
    sound: [...Array.from({ length: 9 }, (_, i) => ['clink', l0 + .9 + i * .3, .1]), ['psh', mark, .25]],
    draw(t, { shot }) {
      show(pipe, shot === 0); show(fall, shot > 0); show(me.root, shot > 0); look.background = '#0b0a10'; look.bloom = shot ? .3 : .12; L.sun.intensity = shot === 0 ? .5 : .9; L.sky.intensity = shot === 0 ? .85 : 1.15
      if (shot === 0) { rings.forEach((g, i) => { const k = ss(t, l0 + .55 + i * .15, l0 + 1.15 + i * .15); g.position.z = mix(6 , -i * 1.5, 1 - (1 - k) ** 2); show(g, k > .001) }); glowing.forEach((o, i) => o.intensity = 1.6 * ss(t, l0 + 1.5 + i * .6, l0 + 2 + i * .6)); return }
      const q = t - l1, sec = clamp(q / 5.6) * 60, km = 17.7 * (sec / 60) ** 2, v = 2120 * sec / 60, run = shot === 1 ? 3 * q + 2.6 * q * q : 4.2 * t; W.run(run); W.tint(shot === 1 ? '#a56b42' : '#6d7fb0', '#7b4430', shot === 1 ? sec / 60 : 0); S.draw(run * 1.6, .4 + .35 * q, shot === 1 ? .4 * ss(q, 1.5, 4) : 0)
      for (const o of [speed, depth, sign]) show(o, shot === 1); for (const o of [hat, apple, flower]) show(o, shot === 2)
      if (shot === 1) { me.pose([-.45 + .05 * Math.sin(t * 2), 0, 0], [-34 + 5 * Math.sin(t * 1.7), 8 * Math.sin(t * 1.3), 14 + 10 * Math.sin(t * .8)], flap(t, 9)); me.look(-4, 0, 1.15); speed.write(`${Math.round(v / 10) * 10} km/h`); depth.write(`${km.toFixed(1)} km deep`); at(speed, 2, .5, .3); at(depth, 2, .5, -.08); const z = (t - mark) * 15; sign.position.z = z - 3; show(sign, z > -22 && z < 9) }
      else { const c = t - l2; me.pose([0, 0, -.05 + .05 * Math.sin(c * .9)], [-30 + 22 * Math.sin(c * .45), 16 * Math.sin(c * .5), 20 + 24 * c], drift(t)); me.look(2, 0, MAN.blink(t)); at(hat, .5 + .06 * Math.sin(c * .5), -.2, .7 + .04 * Math.sin(c * .8)); turn(hat, 34 + 10 * Math.sin(c * .7), 22 * Math.sin(c * .6 + 1), 0); at(apple, -.68 + .05 * c * .5, -.35, .25 + .06 * Math.sin(c)); turn(apple, 40 * c, 20 * c, 0); at(flower, .74, -.28, .22 - .03 * c); turn(flower, 30 * Math.sin(c * .5), 35 + 14 * c, 0) }
    },
  }
}
