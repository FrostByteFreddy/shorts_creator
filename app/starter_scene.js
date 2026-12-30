/* Starter scene, replace it with your own. Shows what a scene needs: parts, light, shots, and draw(t) = where everything is at second t.
Characters are in the folder cast, see use() in kit/kit.js */
import { box, mat, light, turn, look } from 'kit'
export default ({ T }) => {
  Object.assign(look, { background: '#20262f' }); light()
  box('floor', [40, 40, .2], mat('floor', '#39404a'), null, [0, 0, -.1], 0); const part = box('part', [1.6, 1.6, 1.6], mat('part', '#e07a2c'), null, [0, 0, 1], .12)
  const shots = [[0, [6, -7, 3.4], [5, -7.6, 3], [0, 0, 1], [0, 0, 1], 40]]; if (T > 3) shots.push([T / 2, [-5, -5, 1.6], [-4, -5.6, 1.9], [0, 0, 1], [0, 0, 1.1], 50])
  return { shots, sound: [], draw(t) { turn(part, 0, 0, t * 28) } }
}
