/* Looks a scene over for blunders, runs in the same page as the pictures (pipeline/three_frames.py look).
scan: every frame in tiny, finds arms and legs that go through things, papers cut by fingers, hands that do not get where they should, jumps.
close: big pictures of all hands and faces, because no rule knows how one holds a ticket. A person or an assistant has to look at them. */
import { THREE, scene } from 'kit'
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), LIMB = /^(arm|elb|leg|kne)[LR] rod$/, WHAT = { arm: 'upper arm', elb: 'arm', leg: 'thigh', kne: 'leg' }
let cam; scene.onBeforeRender = (r, s, c) => { if (c.isPerspectiveCamera) cam = c }
const seen = o => { for (; o; o = o.parent) if (!o.visible) return false; return true }
const owner = o => { let q = o; while (q.parent && q.parent !== scene) q = q.parent; return q }
const screen = p => { const q = p.clone().project(cam); return { x: q.x, y: q.y, on: Math.abs(q.x) < 1 && Math.abs(q.y) < 1 && q.z < 1 } }
const ends = o => { const h = o.geometry.parameters.height ?? o.geometry.parameters.length; const a = o.localToWorld(V(0, -h / 2, 0)), b = o.localToWorld(V(0, h / 2, 0)); return [a, b] }
const joint = o => o.parent.getWorldPosition(V())                          // where a limb begins
const limb = o => { const [a, b] = ends(o), j = joint(o); return a.distanceTo(j) < b.distanceTo(j) ? [a, b] : [b, a] }
/** how deep a point is inside a ball, a box or a rod, in metres. Below 0 = outside */
function depth(o, p) {
  const g = o.geometry, q = o.worldToLocal(p.clone()), s = o.getWorldScale(V()), k = Math.min(Math.abs(s.x), Math.abs(s.y), Math.abs(s.z))
  if (g.type === 'SphereGeometry') return (g.parameters.radius - q.length()) * k
  if (g.type === 'CapsuleGeometry') { const h = (g.parameters.height ?? g.parameters.length) / 2; q.y -= Math.max(-h, Math.min(h, q.y)); return (g.parameters.radius - q.length()) * k }
  g.boundingBox || g.computeBoundingBox(); const b = g.boundingBox; return Math.min(...['x', 'y', 'z'].map(i => Math.min(q[i] - b.min[i], b.max[i] - q[i]) * Math.abs(s[i])))
}
const solid = o => ['SphereGeometry', 'CapsuleGeometry', 'BoxGeometry', 'RoundedBoxGeometry'].includes(o.geometry.type) && !o.material.transparent && o.material.side === THREE.FrontSide
function meshes() { const A = []; scene.traverseVisible(o => { if (o.isMesh) A.push(o) }); return A }
const hands = A => A.filter(o => o.name === 'palm').map(o => o.parent)
export async function scan(s, alive = () => 0) {
  let any = false; scene.traverse(o => { any ||= LIMB.test(o.name) || o.name === 'palm' }); if (!any) return []          // flat figures have no round limbs: nothing to measure, the pictures in look.jpg stay
  const found = new Map(), miss = []; globalThis.MISSED = (what, d) => miss.push([what, d])
  const note = (shot, f, kind, text, much) => { const k = `${shot} ${kind} ${text}`, q = found.get(k); if (!q || q.much < much) found.set(k, { shot, frame: f, first: q?.first ?? f, last: f, kind, text, much: +much.toFixed(3) }); else q.last = f }
  for (const S of s.info.shots) {
    await alive(); const way = new Map()
    for (let f = S.first; f <= S.last; f++) {
      miss.length = 0; s.frame(f); scene.updateMatrixWorld(true); const A = meshes(), L = A.filter(o => LIMB.test(o.name))
      for (const o of L) if (/^(elb|kne)/.test(o.name)) { const p = limb(o)[1], q = screen(p); if (!way.has(o)) way.set(o, []); way.get(o).push([f, q.x, q.y, q.on]) }
      for (const [what, d] of miss) if (d > .08) note(S.name, f, 'reach', `the ${what} does not reach its target`, d)
      if ((f - S.first) % 3) continue
      const things = A.filter(o => solid(o) && !/^(puff|dust|snow|smoke|powder|spark|clod)/.test(o.name)), glass = A.filter(o => o.name === 'back' && o.parent.name === 'helmet')
      for (const o of L) {
        const kind = o.name.slice(0, 3), side = o.name[3], me = owner(o), [a, b] = limb(o), P = [.3, .5, .7, .85, 1].map(k => a.clone().lerp(b, k))
        for (const x of things) {
          if (x === o) continue
          const mine = owner(x) === me; let Q = P
          if (mine) { if (!(kind === 'elb' && ['head', 'torso rod'].includes(x.name) || kind === 'arm' && x.name === 'head' || kind === 'elb' && side === 'L' && x.name === 'elbR rod')) continue }
          else Q = kind === 'elb' || kind === 'kne' ? P.slice(0, 4) : P          // a hand may hold a thing, a foot may stand in snow
          let worst = 0; for (const p of Q) if (screen(p).on) worst = Math.max(worst, depth(x, p)); if (worst > .025) note(S.name, f, 'through', `${WHAT[kind]} goes through ${x.name.replace(' rod', '').replace('elbR', 'the other arm')}`, worst)
        }
      }
      for (const x of glass) for (const o of L) if (o.name.startsWith('elb') && owner(o) === owner(x)) { const d = Math.max(...[.7, 1].map(k => { const [a, b] = limb(o); return depth(x, a.lerp(b, k)) })); if (d > .03 && screen(joint(o)).on) note(S.name, f, 'through', 'hand goes through the helmet', d) }
      const papers = A.filter(o => o.geometry.type === 'PlaneGeometry'), rods = [...L, ...hands(A).flatMap(h => { const q = []; h.traverseVisible(o => { if (o.isMesh && o.geometry.type === 'CapsuleGeometry' && 'ab'.includes(o.name)) q.push(o) }); return q })]
      for (const x of papers) { x.geometry.boundingBox || x.geometry.computeBoundingBox(); const B = x.geometry.boundingBox, ax = ['x', 'y', 'z'].reduce((m, i) => B.max[i] - B.min[i] < B.max[m] - B.min[m] ? i : m, 'x'), sc = x.getWorldScale(V())
        for (const o of rods) { const [a, b] = ends(o).map(p => x.worldToLocal(p)), da = a[ax], db = b[ax]; if (da * db >= 0) continue; const c = a.clone().lerp(b, da / (da - db)); if (['x', 'y', 'z'].some(i => i !== ax && (c[i] < B.min[i] || c[i] > B.max[i]))) continue; const d = Math.min(Math.abs(da), Math.abs(db)) * sc[ax]; if (d > .012) note(S.name, f, 'paper', `${LIMB.test(o.name) ? WHAT[o.name.slice(0, 3)] : 'a finger'} goes through paper`, d) } }
    }
    for (const [o, P] of way) for (let i = 2; i < P.length - 1; i++) { const step = j => P[j][0] - P[j - 1][0] === 1 ? Math.hypot((P[j][1] - P[j - 1][1]) * cam.aspect, P[j][2] - P[j - 1][2]) / 2 : 9, d = step(i); if (P[i][3] && d < 9 && d > .07 && d > 5 * Math.max(step(i - 1), step(i + 1))) note(S.name, P[i][0], 'jump', `${o.name[0] === 'e' ? 'hand' : 'foot'} jumps from one frame to the next`, d) }
  }
  return [...found.values()].filter(q => q.kind === 'jump' || q.last - q.first >= 2 || q.much > .06).sort((a, b) => b.much - a.much)
}
/** close-ups: [{ shot, frame, x, y, size }] in pixels of a canvas W x H, y from below */
export function places(s, f, W, H) {
  s.frame(f); scene.updateMatrixWorld(true); const A = meshes(), P = [], rest = []
  for (const o of A) if (/^elb[LR] rod$/.test(o.name)) P.push([limb(o)[1], .2]); else if (o.name === 'head' && o.parent.parent?.parent?.name === 'who') { if (!P.some(q => q[2] === o.parent.parent)) { const w = o.parent.parent.parent; P.push([w.localToWorld(V(0, 0, 1)), .95 * w.scale.y, o.parent.parent]) } } else if (o.name === 'head') (o.parent.name === 'neck' ? P : rest).push([o.getWorldPosition(V()), .24])
  for (const h of hands(A)) P.push([h.localToWorld(V(0, 0, .06)), .3])
  if (!P.length && rest.length) P.push(rest[0])                              // guests only when nobody else is there
  const ray = new THREE.Raycaster(), all = A.filter(o => !o.material.transparent && !o.isPoints), hidden = (p, r) => { const d = p.clone().sub(cam.position), n = d.length(); ray.set(cam.position, d.normalize()); ray.far = Math.max(.1, n - r * 1.2); return ray.intersectObjects(all, false).length > 0 }
  const right = V(1, 0, 0).applyQuaternion(cam.quaternion), R = P.map(([p, r]) => { const a = screen(p), b = screen(p.clone().addScaledVector(right, r)); return { on: a.on, x: (a.x + 1) / 2 * W, y: (a.y + 1) / 2 * H, r: Math.abs(b.x - a.x) / 2 * W } }).filter((q, i) => q.on && q.r > H / 60 && !hidden(...P[i]))
  for (let i = 0; i < R.length; i++) for (let j = i + 1; j < R.length; j++) { const a = R[i], b = R[j], d = Math.hypot(a.x - b.x, a.y - b.y); if (d < (a.r + b.r) * .8) { const r = Math.max(a.r, b.r, (d + a.r + b.r) / 2), k = d ? (r - a.r) / d : 0; R[i] = { on: true, r, x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k }; R.splice(j, 1); i = -1; break } }
  return R.map(q => { const n = Math.round(Math.min(H, q.r * 2.3)); return { x: Math.round(Math.max(0, Math.min(W - n, q.x - n / 2))), y: Math.round(Math.max(0, Math.min(H - n, q.y - n / 2))), n } }).sort((a, b) => b.n - a.n).slice(0, 3)
}
