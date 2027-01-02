// My Voice: read sentences, one at a time, so that films can speak like you. Records plain sound (no compression, no noise filter), the studio checks every take.
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`)
let V, D, me, at = null, mic, take = null, sound, busy = false, problem = '', mics = [], chosen = localStorage.voiceMic || ''
const api = async (name, body) => { const r = await fetch('/api/' + name, body instanceof Blob ? { method: 'POST', headers: { 'Content-Type': 'audio/wav' }, body } : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }), d = await r.json(); if (!r.ok) throw Error(d.error); return d }
const load = async () => { const r = await fetch('/api/voice'), d = await r.json(); if (!r.ok) throw Error(d.error); V = d; me = V.voices.find(v => v.id === me?.id) || V.voices[0] || null }
const key = (t, i) => `${t.id}-${i}`, all = () => V.tones.flatMap(t => t.lines.map((text, i) => ({ k: key(t, i), t, i, text }))), now = () => all().find(x => x.k === at), clip = k => me.clips[k], good = k => clip(k) && !clip(k).notes.length
const nextOpen = k => { const a = all(), i = a.findIndex(x => x.k === k); return [...a.slice(i + 1), ...a.slice(0, i + 1)].find(x => !good(x.k))?.k || null }

// ---- microphone
const LONGEST = 45                                        // seconds. Nobody needs that long for a sentence, but one can forget to press Stop
let live = false, opening = null, filtered = false, turn = 0            // turn: counts up when the microphone is closed, so a start that was still waiting for the permission knows it is too late
const open = () => mic ? Promise.resolve() : opening ||= start_mic().finally(() => { opening = null })
async function start_mic() {
  if (!navigator.mediaDevices?.getUserMedia) throw Error('This browser gives no access to a microphone here.')
  const mine = turn, plain = { channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: false }
  const stream = await navigator.mediaDevices.getUserMedia({ audio: { ...(chosen ? { deviceId: { ideal: chosen } } : {}), ...plain } }).catch(e => { throw Error({ NotAllowedError: 'The browser may not use the microphone. Click the icon left of the address and allow it. If it is allowed there, look in the settings of your system.', NotFoundError: 'No microphone found.', NotReadableError: 'The microphone does not start. Another program may be using it.' }[e.name] || `The microphone does not start: ${e.message}`) })
  const track = stream.getAudioTracks()[0]; let ctx, from
  try {
    ctx = new AudioContext()
    try { from = ctx.createMediaStreamSource(stream) } catch (e) {                    // Firefox wants the sampling rate of the microphone, others convert by themselves
      const rate = track.getSettings().sampleRate; if (!rate) throw e
      await ctx.close(); ctx = new AudioContext({ sampleRate: rate }); from = ctx.createMediaStreamSource(stream)
    }
    await ctx.audioWorklet.addModule('/static/recorder.js'); if (ctx.state === 'suspended') await ctx.resume()
    if (ctx.sampleRate < 16000) throw Error('This microphone sounds like a telephone. Please choose another one.')
    if (mine !== turn) throw Error('The microphone was closed.')
    const list = (await navigator.mediaDevices.enumerateDevices()).filter(d => d.kind === 'audioinput'), node = new AudioWorkletNode(ctx, 'recorder', { numberOfOutputs: 0, channelCount: 1, channelCountMode: 'explicit' })
    if (mine !== turn) throw Error('The microphone was closed.')
    from.connect(node); mics = list; mic = { stream, ctx, node, peak: 0, id: track.getSettings().deviceId }
    const is = track.getSettings(); filtered = !!(is.echoCancellation || is.noiseSuppression || is.autoGainControl)
    node.port.onmessage = ({ data }) => hear(data)
    track.onended = () => { const was = take; close(); problem = was ? 'The microphone was disconnected. This sentence is not saved, please read it again.' : 'The microphone was disconnected.'; draw() }
  } catch (e) { stream.getTracks().forEach(t => t.stop()); if (ctx && ctx.state !== 'closed') ctx.close(); throw e }
}
function hear(data) {
  if (!mic) return
  let p = 0; for (const x of data) p = Math.max(p, Math.abs(x)); mic.peak = Math.max(p, mic.peak * .86)
  const m = D.querySelector('#vlevel i'); if (m) { const db = 20 * Math.log10(mic.peak + 1e-5); m.style.width = Math.max(0, Math.min(100, (db + 60) / 60 * 100)) + '%'; m.className = db > -1 ? 'hot' : db > -32 ? 'fine' : '' }
  if (take) { take.parts.push(data); take.n += data.length; if (take.n > LONGEST * mic.ctx.sampleRate) record() }
}
function close() { turn++; if (mic) { const m = mic; mic = null; m.stream.getAudioTracks().forEach(t => { t.onended = null; t.stop() }); m.ctx.close() } take = null; sound?.pause() }
function wav(parts, rate) {
  const n = parts.reduce((s, p) => s + p.length, 0), b = new DataView(new ArrayBuffer(44 + n * 2)), s = (o, t) => [...t].forEach((c, i) => b.setUint8(o + i, c.charCodeAt(0)))
  s(0, 'RIFF'); b.setUint32(4, 36 + n * 2, true); s(8, 'WAVEfmt '); b.setUint32(16, 16, true); b.setUint16(20, 1, true); b.setUint16(22, 1, true); b.setUint32(24, rate, true); b.setUint32(28, rate * 2, true); b.setUint16(32, 2, true); b.setUint16(34, 16, true); s(36, 'data'); b.setUint32(40, n * 2, true)
  let o = 44; for (const p of parts) for (const x of p) { b.setInt16(o, Math.max(-1, Math.min(1, x)) * 32767, true); o += 2 } return new Blob([b], { type: 'audio/wav' })
}
async function record() {
  if (busy || opening) return                             // a second press while the browser still asks for permission
  if (!take) { const was = turn; problem = ''; sound?.pause(); try { await open() } catch (e) { if (was !== turn) return; problem = e.message; return draw() } if (page !== 'read' || !mic) return; take = { parts: [], n: 0, k: at }; return draw() }
  const t = take, rate = mic.ctx.sampleRate; take = null; busy = true; draw()
  try { me = await api(`voice_clip?id=${me.id}&key=${t.k}`, wav(t.parts, rate)); V.voices = V.voices.map(v => v.id === me.id ? me : v); if (good(t.k) && at === t.k) { const n = nextOpen(at); if (n) at = n } } catch (e) { problem = e.message }
  busy = false; draw()
}
const play = url => { sound?.pause(); sound = new Audio(`/voice/${me.id}/${url}.wav?${Date.now()}`); sound.play().catch(() => 0) }

// ---- the window
const dots = t => `<span class="vdots">${t.lines.map((_, i) => { const k = key(t, i), c = clip(k); return `<button type="button" data-v="to" data-k="${k}" class="${c ? c.notes.length ? 'redo' : 'done' : ''} ${k === at ? 'on' : ''}" aria-label="${t.label}, sentence ${i + 1}${c ? c.notes.length ? ', read it again' : ', good' : ''}"></button>` }).join('')}</span>`
function start() {
  return `<div class="stack"><h2>My Voice</h2><p>Read short sentences aloud, and your films can speak with your voice. 8 sentences are enough to begin. All ${all().length} give you four ways of speaking and take about 10 minutes.</p>
  <ul class="plain tips"><li>A quiet room with carpet, curtains or a bed is best. Close the window.</li><li>Keep the microphone one hand away from your mouth, a little to the side.</li><li>Speak the way your films should sound. The voice copies your mood too.</li></ul>
  <p class="dim">The recordings stay on this PC. The program that speaks has no access to the internet.</p>
  <label class="up">Name of the voice<input id="vname" maxlength="60" value="My voice"></label>
  <label class="row"><input type="checkbox" id="vown"> This is my own voice, or its owner has agreed.</label>
  ${problem ? `<p class="bad" role="alert">${esc(problem)}</p>` : ''}<div class="row">${V.voices.length ? '<button type="button" data-v="back">Back</button>' : ''}<span class="grow"></span><button type="button" data-v="quit">Cancel</button><button type="button" class="main" data-v="create">Begin</button></div></div>`
}
function read() {
  const x = now(), c = clip(at), n = all().filter(y => good(y.k)).length
  return `<div class="stack"><div class="row"><h2>${esc(me.name)}</h2><span class="dim num">${n} of ${all().length} sentences</span><span class="grow"></span>${mics.length > 1 ? `<select id="vmic" aria-label="Microphone">${mics.map(m => `<option value="${esc(m.deviceId)}" ${m.deviceId === (mic?.id || chosen) ? 'selected' : ''}>${esc(m.label || 'Microphone')}</option>`).join('')}</select>` : ''}</div>
  <div class="vtones">${V.tones.map(t => `<div class="${t.id === x.t.id ? 'on' : ''}"><b>${t.label}</b>${dots(t)}</div>`).join('')}</div>
  <p class="dim">${esc(x.t.how)}</p><p class="vline" aria-live="polite">${esc(x.text)}</p>
  <div id="vlevel" class="${take ? 'rec' : ''}" title="How loud you are"><i></i></div>
  <p class="vnote ${problem || c?.notes.length ? 'warn' : c ? 'ok' : 'dim'}" role="status">${problem ? esc(problem) : take ? 'Recording. Press again when you are done.' : busy ? 'Checking …' : c?.notes.length ? esc(c.notes.join(' ')) : c ? `Good, ${c.seconds.toFixed(1)} seconds.` : 'Press Record, wait a moment, read the sentence.'}</p>${filtered ? '<p class="vnote warn">Your browser or system changes the sound of this microphone (noise filter or automatic loudness). Switch that off if you can, the voice sounds more like you then.</p>' : ''}
  <div class="row"><button type="button" data-v="list">Done for now</button><span class="grow"></span><button type="button" data-v="hear" ${c && !take ? '' : 'disabled'}>Listen</button><button type="button" data-v="skip" ${take ? 'disabled' : ''}>Skip</button><button type="button" class="main ${take ? 'rec' : ''}" data-v="rec" ${busy ? 'disabled' : ''}>${take ? 'Stop' : c ? 'Record again' : 'Record'} <kbd>Space</kbd></button></div></div>`
}
function list() {
  return `<div class="stack"><div class="row"><h2>My Voice</h2><span class="grow"></span>${V.voices.length > 1 ? `<select id="vpick" aria-label="Voice">${V.voices.map(v => `<option value="${v.id}" ${v.id === me.id ? 'selected' : ''}>${esc(v.name)}</option>`).join('')}</select>` : ''}<button type="button" data-v="new">New voice</button></div>
  ${V.tones.map(t => { const n = t.lines.filter((_, i) => good(key(t, i))).length; return `<div class="need"><div class="row"><b>${t.label}</b>${dots(t)}<span class="grow"></span><span class="${me.tones.includes(t.id) ? 'ok' : 'dim'}">${me.tones.includes(t.id) ? 'Ready' : n ? `${n} of ${t.lines.length}` : 'Not recorded'}</span></div></div>` }).join('')}
  ${V.engine === 'ready' ? me.ready ? `<label class="up">Try it<textarea id="vtext" rows="2" maxlength="300">In November 1980, an oil rig sank in a lake in Louisiana. That was odd.</textarea></label><div class="row"><select id="vtone" aria-label="Way of speaking">${V.tones.filter(t => me.tones.includes(t.id)).map(t => `<option value="${t.id}">${t.label}</option>`).join('')}</select><button type="button" data-v="try" ${busy ? 'disabled' : ''}>${busy ? 'Speaking …' : 'Speak'}</button></div>` : '' : `<p class="warn">${{ docker: 'Docker is not running. Start it, then open this window again.', denied: 'You have no right to use Docker. Your user must be in the group “docker”.', missing: 'The voice needs Docker, and it is not installed. You can already record.' }[V.engine] || `The voice model is not installed yet. You can already record. To install it, run <code>${esc(V.command)}</code> in the terminal.`}</p>`}
  ${me.ready ? '<p class="dim">To use it in a film: open the step Script and choose this voice there.</p>' : ''}${problem ? `<p class="bad" role="alert">${esc(problem)}</p>` : ''}
  <div class="row"><button type="button" data-v="delete">Delete this voice…</button><span class="grow"></span><button type="button" data-v="quit">Close</button><button type="button" class="main" data-v="go">${Object.keys(me.clips).length ? nextOpen(all().at(-1).k) ? 'Go on reading' : 'Read again' : 'Begin reading'}</button></div></div>`
}
let page = 'list'
function draw() { if (!live) return; const keep = D.querySelector('#vtext')?.value, name = D.querySelector('#vname')?.value, own = D.querySelector('#vown')?.checked; D.innerHTML = page === 'new' ? start() : page === 'sure' ? `<div class="stack"><h2>Delete “${esc(me.name)}”?</h2><p>All its recordings are deleted from this PC. That cannot be undone. Films that are already made stay as they are.</p><div class="row"><span class="grow"></span><button type="button" data-v="back">Cancel</button><button type="button" class="main" data-v="gone">Delete</button></div></div>` : page === 'read' ? read() : list(); if (keep && D.querySelector('#vtext')) D.querySelector('#vtext').value = keep; if (name != null && D.querySelector('#vname')) { D.querySelector('#vname').value = name; D.querySelector('#vown').checked = own } (D.querySelector('button.main') || D).focus() }
const doing = {
  quit: () => D.close(), rec: record, new: () => { page = 'new'; draw() }, back: () => { page = 'list'; draw() }, hear: () => play(at), skip: () => { problem = ''; const a = all(); at = a[(a.findIndex(x => x.k === at) + 1) % a.length].k; draw() },
  to: b => { if (take) return; problem = ''; at = b.dataset.k; page = 'read'; draw() }, list: () => { close(); page = 'list'; draw() }, go: () => { at = nextOpen(all().at(-1).k) || all()[0].k; page = 'read'; draw() }, delete: () => { page = 'sure'; draw() },
  create: async () => { me = await api('voice_new', { name: D.querySelector('#vname').value, own: D.querySelector('#vown').checked }); V.voices.push(me); at = all()[0].k; page = 'read'; draw() },
  gone: async () => { await api('voice_delete', { id: me.id }); me = null; await load(); page = me ? 'list' : 'new'; draw() },
  try: async () => { const text = D.querySelector('#vtext').value, tone = D.querySelector('#vtone').value; busy = true; draw(); try { await api('voice_try', { id: me.id, tone, text }); if (live) play('try') } finally { busy = false; if (live && page === 'list') { draw(); const t = D.querySelector('#vtone'); if (t) t.value = tone } } },
}
export async function openVoice(dialog) {
  problem = ''; busy = false; D = dialog('<p>One moment …</p>', 'voice'); live = true; await load(); if (!D.open) { live = false; return } page = me ? 'list' : 'new'; draw()
  const click = async e => { const b = e.target.closest('[data-v]'); if (!b || b.disabled) return; e.stopPropagation(); if (b.dataset.v !== 'rec') problem = ''; try { await doing[b.dataset.v](b) } catch (x) { problem = x.message; draw() } }
  const change = async e => { if (e.target.id === 'vpick') { me = V.voices.find(v => v.id === e.target.value); draw() } if (e.target.id === 'vmic') { chosen = localStorage.voiceMic = e.target.value; problem = ''; close(); const was = turn; await opening?.catch(() => 0); try { await open() } catch (x) { if (was !== turn) return; problem = x.message } draw() } }
  const press = e => { if (page === 'read' && e.code === 'Space' && !/SELECT|TEXTAREA|INPUT/.test(e.target.tagName)) { e.preventDefault(); e.stopPropagation(); if (!e.repeat) record() } }, lift = e => { if (page === 'read' && e.code === 'Space' && e.target.tagName === 'BUTTON') e.preventDefault() }
  D.addEventListener('click', click); D.addEventListener('change', change); D.addEventListener('keydown', press); D.addEventListener('keyup', lift)
  D.addEventListener('close', () => { live = false; close(); D.removeEventListener('click', click); D.removeEventListener('change', change); D.removeEventListener('keydown', press); D.removeEventListener('keyup', lift) }, { once: true })
}
