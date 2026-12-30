/* The jump: garden, he walks to the hole, looks in, jumps, falls away from us. Characters from cast/ */
import { use, light, look, ss, hump, mix, clamp } from 'kit'
import { garden, shaft, HOLE, C } from 'film/parts.js'
const MAN = await use('stickman')
export default ({ T, lines }) => {
  Object.assign(look, { background: C.sky, bloom: .12, bloomFrom: .95, exposure: .95 }); garden(); shaft(); const L = light({ from: [-9, -10, 15], reach: 17, centre: [0, 2, 0], sky: '#cfe6ff', ground: '#8a9a62', fill: 1.5, power: 3.1, soft: 4 }), me = new MAN.Man('me', { color: '#f4f6fa' })
  const b = lines[1].start - .15, c = lines[2].start - .35, jump = b + 1.75, EDGE = -HOLE - .42, v = MAN.SPEED.walk, stop = b - .5
  return {
    shots: [[0, [11, -15, 9.5], [4.6, -9.6, 3.6], [1.5, 3, 1.2], [.2, 1, .9], 30, 'garden'], [b, [3.4, -6.3, 1.5], [2.9, -5.7, 1.7], [-.5, 0, .75], [-.4, 0, .7], 38, 'jump'], [c, [.2, -.6, 3.4], [.05, -.4, 1.7], [0, .15, -20], [0, 0, -20], 26, 'fall']],
    sound: [['wind', c, T, .16], ['psh', jump + .3, .12]],
    draw(t, { shot }) {
      if (t < jump) {
        const x = EDGE - Math.max(0, stop - t) * v, k = ss(t, stop - .35, stop), peek = hump(t, b + .15, jump - .25, .4), dip = hump(t, jump - .42, jump + .1, .22)
        if (k < .5) me.play('walk', (t - stop) + 10 * Math.PI / 6.2 * 2, [x, 0, 0], 90); else me.play('stand', t, [EDGE, 0, 0], 90, { torso: 2 + 26 * peek + 24 * dip, neck: 18 * peek, armL: [-6 + 34 * dip, 10, 0], armR: [-6 + 34 * dip, -10, 0], legL: [-48 * dip, 5, 0], legR: [-48 * dip, -5, 0], kneL: 88 * dip, kneR: 88 * dip, eyes: [-22 * peek, 0, MAN.blink(t)] })
      } else {
        const q = t - jump, x = EDGE + Math.min(1, q / .62) * -EDGE, z = MAN.L * 2 + 3.3 * q - (shot === 2 ? 0 : 4.9 * q * q), late = t - c, deep = -1.5 - 1.3 * Math.max(0, late) - .8 * Math.max(0, late) ** 2, w = Math.sin(t * 7), s = ss(q, .1, .6)
        me.pose(shot === 2 ? [.12 * Math.sin(t), .1 * Math.cos(t * .8), deep] : [x, 0, z], shot === 2 ? [-58 + 8 * Math.sin(t * .9), 10 * Math.sin(t * .7), 30 + 34 * late] : [-14 * s, 0, 90], { torso: [6, 0, 0], neck: [-8, 0, 0], armL: [-20 - 60 * s, 95 * s + 9 * w, 0], armR: [-20 - 60 * s, -95 * s + 9 * w, 0], elbL: -20, elbR: -20, legL: [-26 * s + 9 * w, 14, 0], legR: [16 * s - 9 * w, -14, 0], kneL: 40 * s, kneR: 48 * s }); me.look(shot === 2 ? 6 : -10, 0, 1)
      }
    },
  }
}
