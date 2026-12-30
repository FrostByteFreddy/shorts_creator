/* The stickman for scenes in three.js: same body, joints and moves as build.py. Metres, stands on Z = 0, looks to -Y. V = the controls in reel.json */
import { group, ball, tube, mat, rad, ss, hump, V3 } from 'kit'
const { sin, cos, abs, max, PI } = Math
export const blink = t => 1 - .9 * hump(t % 2.6, 1.7, 1.86, .07)
const REST = { armL: [-3, 8, 0], armR: [-3, -8, 0], elbL: -8, elbR: -8, legL: [0, 6, 0], legR: [0, -6, 0], kneL: 0, kneR: 0, torso: 1, neck: 0 }, SWING = 25, WALK = 6.2
const lying = (up = 0, r = 0, breath = 0) => ({ torso: [(15 + breath) * (1 - r) + 68 * up, 15 * r, 0], neck: [4 * (1 - r) - 12 * up, 9 * r, 0], armL: [-3 - 40 * up - 62 * r, 17 * (1 - r), 0], armR: [-3 - 40 * up - 78 * r, -17 * (1 - r), 0], elbL: -4 - 25 * up - 40 * r, elbR: -4 - 25 * up - 30 * r, legL: [-1 - 38 * r, 7 * (1 - r), 0], legR: [-1 - 52 * r, -7 * (1 - r), 0], kneL: 62 * r, kneR: 74 * r })
const MOVES = {
  stand: t => ({ ...REST, torso: 1 + .8 * sin(t * 1.5), neck: .8 * sin(t * 1.5 + 1) }),
  look_around(t) { const k = ss(t, .3, .8) - 2 * ss(t, 1.2, 1.8) + ss(t, 2.3, 2.7); return { ...REST, neck: [3, 0, 48 * k], torso: [1, 0, 12 * k], eyes: [0, 16 * k, blink(t + .6)] } },
  walk(t) { const c = sin(t * WALK), d = cos(t * WALK), b = v => 5 + 46 * max(0, v) ** 1.4; return { torso: [4, 0, 5 * c], neck: [-2, 0, -5 * c], armL: [26 * c, 5, 0], armR: [-26 * c, -5, 0], elbL: -16 - 8 * max(0, -c), elbR: -16 - 8 * max(0, c), legL: -SWING * c, legR: SWING * c, kneL: b(d), kneR: b(-d) } },
  run(t) { const w = t * 9.5, c = sin(w), d = cos(w); return { torso: 14, armL: 42 * c, armR: -42 * c, elbL: -75, elbR: -75, legL: -14 - 44 * c, legR: -14 + 44 * c, kneL: 38 + 34 * d, kneR: 38 - 34 * d } },
  wave(t) { const k = hump(t, .2, 2.5, .5); return { ...REST, armR: [-3, -8 - 128 * k, 0], elbR: [-8 * (1 - k), (-26 + 24 * sin(t * 11)) * k, 0], neck: [0, 7 * k, 0] } },
  lie_down: t => ({ ...lying(1 - ss(t, .3, 1.3), 0, .9 * sin(t * 1.5)), flat: [-90, 0, 0], lift: .02, eyes: [-8, 0, 1 - .9 * ss(t, 1.6, 2.1)] }),
  sit_up: t => ({ ...lying(ss(t, .4, 1.3), 0, .9 * sin(t * 1.5)), flat: [-90, 0, 0], lift: .02, eyes: [-8, 0, .1 + .9 * ss(t, .1, .35)] }),
  roll_over(t) { const r = ss(t, .3, 1.8); return { ...lying(0, r, .9 * sin(t * 1.5)), flat: [-90, -90 * r, 0], lift: .02 + .05 * hump(t, .3, 1.8, .6), eyes: [-8, 0, 1 - .9 * ss(t, 1.7, 2.1)] } },
}
export default V => {
  const TALLNESS = V.height / 176, BIG = V.head / 100, L = .42 * TALLNESS, H = .55 * TALLNESS, R = .036 * V.build / 100
  class Man {
    /** joints are groups: + leans forward for torso and knee, - swings arms, legs and elbows forward */
    constructor(n, o = {}) {
      const c = o.color || V.body, m = Object.fromEntries(['head', 'torso', 'arms', 'legs'].map(k => [k, mat(`${n} ${k}`, c, { rough: .55 })])), a_ = H / .55, eye = mat(`${n} eye`, V.eyes, { rough: .3 }); this.m = m; for (const k in m) m[k].emissive.set('#ff9a1f'); this.j = {}; this.root = group(n)
      const limb = (k, p, loc, len, mt, up) => { const e = group(`${n} ${k}`, p, loc); tube(`${k} rod`, [0, 0, 0], [0, 0, up ? len : -len], R, mt, e); return this.j[k] = e }
      const torso = limb('torso', this.root, [0, 0, 0], H, m.torso, true); this.j.neck = group('neck', torso, [0, 0, H]); ball('head', .165 * BIG, m.head, this.j.neck, [0, 0, .17 * BIG], null, 56); this.gaze = group('gaze', this.j.neck, [0, 0, .17 * BIG]); this.lids = []
      for (const x of [-1, 1]) {
        const e = group('eye', this.gaze); e.rotation.set(rad(-6), 0, rad(21 * x), 'ZYX'); const lid = group('lid', e, [0, -.155 * BIG, 0]); ball('eyeball', .03 * BIG, eye, lid, null, [1, .6, 1.5], 24); this.lids.push(lid)
        const k = x > 0 ? 'R' : 'L', u = limb('arm' + k, torso, [0, 0, .47 * a_], .3 * a_, m.arms); limb('elb' + k, u, [0, 0, -.3 * a_], .28 * a_, m.arms); limb('kne' + k, limb('leg' + k, this.root, [0, 0, 0], L, m.legs), [0, 0, -L], L, m.legs)
      }
    }
    /** his hip at loc, turned by rot, joints in degrees */
    pose(loc, rot, a) { this.root.position.copy(V3(loc)); this.root.rotation.set(...rot.map(rad), 'ZYX'); for (const k in a) if (this.j[k]) { const v = a[k]; this.j[k].rotation.set(...(Array.isArray(v) ? v : [v, 0, 0]).map(rad), 'ZYX') } }
    look(up, side, lids = 1) { this.gaze.rotation.set(rad(-up), 0, rad(side), 'ZYX'); for (const e of this.lids) e.scale.z = max(.12, lids) }
    /** one of the moves at second t. at = the ground under him, turn = degrees he is turned (0 looks to -Y), more = joints that differ */
    play(move, t, at = [0, 0, 0], turn = 0, more = {}) {
      const { eyes = [0, 0, blink(t)], lift = 0, flat, ...a } = { ...MOVES[move](t), ...more }, x = v => Array.isArray(v) ? v[0] : v, up = move === 'run' ? .07 * abs(sin(t * 9.5)) : 0
      if (flat) this.pose([at[0], at[1], at[2] + R * 1.1 + lift], flat, a); else this.pose([at[0], at[1], at[2] + max(...['L', 'R'].map(q => cos(rad(x(a['leg' + q]))) + cos(rad(x(a['leg' + q]) + x(a['kne' + q]))))) * L + R * 1.02 + lift + up], [0, 0, turn], a)
      this.look(...eyes)
    }
    glow(part, v) { this.m[part].emissiveIntensity = v }
  }
  return { Man, REST, L, H, R, blink, TALL: 2 * L + H + .335 * BIG + R, SPEED: { walk: 4 * L * sin(rad(SWING)) * WALK / PI, run: 2.6 * TALLNESS } }
}
