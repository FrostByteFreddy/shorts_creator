// Shorts Studio page. The server sends the whole state whenever something changes; each part of the page is only redrawn when its own HTML changed.
import { openVoice } from './voice.js'
import { storyForm, readStory, shotRow, shotList, beatPick, readLine, refresh, lengths } from './story.js'
const READ = ['story', 'script']                                            // written, not made
const $ = s => document.querySelector(s), esc = v => String(v ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`)
const shown = new Map(), ui = { project: null, step: null, tab: 'details', result: null, compare: null, dirty: false, tool: 'select', zoom: 0, hide: {}, open: [], log: { job: null, at: 0, text: '' } }
let S = {}, setup = null, source = null, peaks = { key: null }, storage = null, clockGap = 0, gone = 0, denied = false, pending = 0
const put = (sel, html, fresh) => { if (shown.get(sel) === html) return false; shown.set(sel, html); const e = $(sel); if (fresh) e.innerHTML = html; else { const t = document.createElement('template'); t.innerHTML = html; morph(e, t.content) } return true }
function morph(a, b) {                                                     // change only what is different, so nothing flashes, loses focus or scrolls away
  const old = [...a.childNodes], now = [...b.childNodes]
  now.forEach((n, i) => {
    const o = old[i]; if (!o) return a.append(n)
    if (o.nodeName !== n.nodeName || o.nodeType !== n.nodeType || (n.id || '') !== (o.id || '')) return o.replaceWith(n)
    if (o.nodeType !== 1) { if (o.data !== n.data) o.data = n.data; return }
    if (o.classList.contains('since')) return
    for (const { name } of [...o.attributes]) if (!n.hasAttribute(name)) o.removeAttribute(name)
    for (const { name, value } of [...n.attributes]) if (o.getAttribute(name) !== value) { if (name === 'src' && o.tagName === 'IMG') swap(o, value); else o.setAttribute(name, value) }
    if (o.tagName === 'SELECT' && o !== document.activeElement) { o.innerHTML = n.innerHTML; return }
    if (o.tagName !== 'TEXTAREA') morph(o, n)
  })
  old.slice(now.length).forEach(o => o.remove())
}
function swap(img, src) { img.dataset.want = src; const n = new Image(); n.onload = () => { if (img.dataset.want === src) img.src = src }; n.src = src }      // show the new picture only when it is loaded

// ---- words and numbers
const span = s => { s = Math.max(0, Math.round(s)); return s < 90 ? `${s} s` : s < 5400 ? `${Math.floor(s / 60)} min ${String(s % 60).padStart(2, '0')} s` : `${Math.floor(s / 3600)} h ${Math.floor(s % 3600 / 60)} min` }
const size = b => b > 1e9 ? `${(b / 1e9).toFixed(1)} GB` : b > 1e6 ? `${Math.round(b / 1e6)} MB` : `${Math.max(0, Math.round(b / 1e3))} KB`
const when = t => { const d = new Date(t * 1000), today = d.toDateString() === new Date().toDateString(); return d.toLocaleString([], today ? { hour: '2-digit', minute: '2-digit' } : { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) }
const time = () => Date.now() / 1000 + clockGap
const STATE = { todo: 'Not made yet', ready: 'Ready to look at', approved: 'Approved ✓', outdated: 'Needs redo', running: 'Working', waiting: 'Waiting', failed: 'Failed' }
const NOTE = { draft: 'Not sent yet', open: 'Sent to Claude', working: 'Claude is on it', answered: 'Claude answered', closed: 'Done' }
const P = () => S.project?.id === ui.project ? S.project : null
const step = (id = ui.step) => P()?.steps.find(s => s.id === id)
const viewed = () => { const s = step(); return s && (ui.result && [s.result, ...s.older].find(r => r?.key === ui.result) || s.result || s.older[0]) }
const media = (r, f, extra = '') => `/media/${P().id}/results/${r.key}/${f}?v=${r.made}${extra}`
const known = id => { for (const v of [...(S.projects || []), ...(S.cast || [])]) { if (v.id === id) return v; const s = v.scenes?.find(s => s.id === id); if (s) return s } }
const jobOf = id => P()?.jobs.find(j => j.step === id && ['starting', 'waiting', 'running', 'stopping'].includes(j.status))
const sound = r => r?.files.find(f => f.endsWith('.wav'))
const video = r => r?.files.find(f => f.endsWith('.mp4'))

function toast(text, bad) { if (bad) document.querySelectorAll('.toast.err:not([data-hold])').forEach(t => { if (t.textContent === text) t.remove() }); const t = document.createElement('div'); t.className = 'toast' + (bad ? ' err' : ''); t.textContent = text; $('#toasts').append(t); raise(); setTimeout(() => t.remove(), bad ? 12000 : 4500) }
function hold(id, text) {                                                  // a message that stays as long as it is true, over the page, so nothing moves
  let t = document.querySelector(`[data-hold=${id}]`); if (!text) return t?.remove(); if (t?.textContent === text) return
  if (!t) { t = document.createElement('div'); t.className = 'toast' + (id === 'old' ? '' : ' err'); t.dataset.hold = id; $('#toasts').prepend(t) } t.textContent = text; raise()
}
function raise() { const t = $('#toasts'); if (!t.showPopover || !t.childElementCount) return; if (t.matches(':popover-open')) t.hidePopover(); t.showPopover() }      // above an open window too
const say = (text, more) => Object.assign(Error(text), { plain: true, ...more })
/** what went wrong without anyone catching it. Nothing may fail without a word */
function oops(e) { if (e?.name === 'AbortError') return; console.error(e); toast(e?.plain ? e.message : 'That did not work. If it happens again, reload the page.', true) }
addEventListener('error', e => { if (e.error) oops(e.error) }); addEventListener('unhandledrejection', e => oops(e.reason))
/** while the studio starts again: wait for it before asking, so nothing is sent into the void */
async function back() { for (let i = 0; gone; i++) { if (i > 100 || denied) throw say(denied ? DENIED : 'The studio does not answer. Nothing was changed, try again in a moment.'); await new Promise(r => setTimeout(r, 100)) } }
const DENIED = 'This page may not use the studio any more. Open the link from the terminal again.'
async function call(url, options, quiet) {
  if (options) pending++
  let slow; try {
    await back(); if (!quiet) slow = setTimeout(() => toast('The studio takes long to answer. This page keeps waiting.'), 10000)
    let r; try { r = await fetch(url, options) } catch { throw say(options ? 'The studio did not answer. Look whether it worked before you try again.' : 'The studio does not answer. Try again in a moment.') }
    const d = await r.json().catch(() => null); if (r.status === 403) throw say(DENIED, { code: 403 })
    if (!r.ok || !d) throw say(d?.error || (r.ok ? 'The answer of the studio was cut off. Look whether it worked before you try again.' : 'That did not work.'), { code: r.status }); return d
  } finally { clearTimeout(slow); if (options) pending-- }
}
const api = (name, body) => call('/api/' + name, { method: 'POST', ...(body instanceof Blob ? { headers: { 'Content-Type': 'audio/wav' }, body } : { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }) })
const get = (url, quiet) => call(url, null, quiet)
const act = async (name, body = {}) => { try { return await api(name, { project: ui.project, ...body }) } catch (e) { toast(e.message, true); return null } }

// ---- live connection
let retry, turn = 0
function connect() { if (gone) return reconnect(); listen() }
function listen() {
  clearTimeout(retry); turn++; source?.close(); const live = source = new EventSource('/api/events' + (ui.project ? `?project=${encodeURIComponent(ui.project)}` : ''))
  live.onmessage = e => { if (source !== live) return; const old = S, d = JSON.parse(e.data); gone = 0; hold('gone'); ui.broken = d.projects ? null : d.error; if (ui.broken) return alerts(); if (!Object.keys(d.system).length && S.system) d.system = S.system; S = d;      // a studio that just started has not measured yet
    clockGap = d.now - Date.now() / 1000; try { news(old, S) } finally { draw() } }
  live.onerror = () => { if (source === live) { live.close(); lost() } }
}
function lost(why) { gone ||= Date.now(); clearTimeout(retry); retry = setTimeout(reconnect, 1000); if (denied || why || Date.now() - gone > 6000) hold('gone', denied ? DENIED : why || 'No connection. Is ./studio still running in the terminal? Renders continue without it.') }      // a restart after a change takes about 3 seconds and needs no message
/** after a break the studio may be a newer one: its lists of types, cuts, sounds and steps come first, then the live state */
async function reconnect() {
  clearTimeout(retry); const mine = ++turn
  try { const r = await fetch('/api/setup'); if (mine !== turn) return; denied = r.status === 403; const s = denied ? {} : await r.json(); if (mine !== turn) return; if (!r.ok) return lost(s.error); setup = s } catch { if (mine === turn) lost(); return }
  listen()
}
// ---- a page that is older than the studio loads itself again, but never while something would get lost
const CODE = document.documentElement.dataset.code
let newer = null, typed = 0
function upToDate() {
  if (gone || !S.code || !CODE || S.code === CODE) { newer = null; return hold('old') }
  if (newer?.code !== S.code) newer = { code: S.code, at: Date.now() }
  if (Date.now() - newer.at < 3000) return                                 // files may still be changing
  const note = $('#note'), a = $('#v1'); let again = false; try { again = sessionStorage.reloaded === S.code } catch { again = true }
  if (again) return hold('old', 'This page is older than the studio. Please reload it.')
  if (ui.dirty) return hold('old', 'The studio was updated. Save your text, then this page reloads itself.')
  if ($('#dialog').open || ui.menu || pending || a && !a.paused || note?.value && (Date.now() - typed < 10000 || draftOf() !== note.value)) return hold('old', 'The studio was updated. This page reloads itself when you are done here.')
  const keep = Object.fromEntries(['project', 'step', 'tab', 'g3', 'result', 'compare', 'pic', 'pin', 'pinFrame', 'atFrame', 'whole', 'hide', 'tool', 'zoom', 'muted', 'ahead'].map(k => [k, ui[k]]))
  try { sessionStorage.reloaded = S.code; sessionStorage.back = JSON.stringify({ ui: keep, time: a?.currentTime, scroll: $('#viewer').scrollTop, note: note && note === document.activeElement ? note.selectionStart : null }) } catch { return hold('old', 'This page is older than the studio. Please reload it.') }
  location.reload()
}
function comeBack() {                                                      // after such a reload: the same step, moment and cursor as before
  const k = ui.back, a = $('#v1'); ui.back = null; $('#viewer').scrollTop = k.scroll
  if (a && k.time > .01) { const go = () => { a.currentTime = k.time }; a.readyState ? go() : a.addEventListener('loadedmetadata', go, { once: true }) }
  const n = $('#note'); if (n && k.note != null) { n.focus(); n.setSelectionRange(k.note, k.note) }
}
const sent = on => on ? 'Sent, Claude starts now.' : 'Sent, but Claude is not listening right now. See Comments.'
function news(old, now) {                                                  // tell when something finished, also while the tab is in the background
  for (const j of old.jobs || []) if (!now.jobs.some(k => k.id === j.id)) {
    const k = now.project?.jobs.find(x => x.id === j.id), text = `${j.title}: ${j.label} ${k ? { done: 'is ready', failed: 'failed', stopped: 'was stopped' }[k.status] || 'ended' : 'ended'}`
    toast(text, k?.status === 'failed'); if (document.hidden && window.Notification?.permission === 'granted') new Notification('Shorts Studio', { body: text, icon: '/static/icon.svg' })
    if (j.project === ui.project) storage = null
  }
  if (old.project?.id === now.project?.id) for (const n of now.project?.notes || []) { const o = old.project.notes.find(x => x.id === n.id); if (o && o.status !== n.status && ['working', 'answered'].includes(n.status)) toast(n.status === 'working' ? 'Claude is working on your comment' : 'Claude answered your comment') }
}
function open(id, stepId) {
  if (ui.dirty && !confirmLeave()) return
  Object.assign(ui, { project: id, step: stepId || null, result: null, compare: null, pic: null, pin: null, atFrame: null, whole: false, dirty: false, hashAt: null }); storage = null; peaks = { key: null }; if (location.hash.slice(1) !== id) history.pushState(null, '', id ? '#' + id : '/'); if (id && !ui.open.includes(id)) ui.open.push(id); connect(); draw(); $('#viewer').scrollTop = 0
}
let leaveAsked = 0
const draftKey = () => `draft:${ui.project}/${ui.step}`, draftOf = () => { try { return localStorage[draftKey()] || '' } catch { return '' } }, keepDraft = text => { try { if (text) localStorage[draftKey()] = text; else delete localStorage[draftKey()] } catch { } }   // comments not added yet, one per step, a reload does not lose them
function confirmLeave() { if (Date.now() - leaveAsked < 5000) return true; leaveAsked = Date.now(); toast('You have unsaved text. Click again to leave without saving.', true); return false }

// ---- drawing
const MARK = { todo: '○', ready: '●', approved: '✓', outdated: '↻', running: '▸', waiting: '…', failed: '!' }
const code = (f, r) => { const first = r?.shots?.[0]?.first || 1, fps = r?.fps || P()?.settings.fps || 30, n = Math.max(0, f - first), pad = v => String(v).padStart(2, '0'); return `${pad(Math.floor(n / fps / 60))}:${pad(Math.floor(n / fps % 60))}:${pad(Math.floor(n % fps))}` }
const shotName = n => String(n ?? '').replace(/^\d+_/, '').replace(/([a-z])([A-Z])/g, '$1 $2')
const onStage = j => j.project === ui.project && j.step === ui.step      // its big progress is on the page already, a second bar for the same job only distracts
const line_ = (pc, busy) => `<div class="line ${busy ? 'slide' : ''}"><i style="width:${pc ?? 0}%"></i></div>`
const I = Object.fromEntries(Object.entries({
  select: '<path d="M5 3l13 8-6 1.500-3 6z"/>', note: '<path d="M4 4h16v12h-9l-5 4v-4H4z"/><path d="M8 8.500h8M8 12h5"/>', hand: '<path d="M8 12V6a1.500 1.500 0 013 0V4.500a1.500 1.500 0 013 0V6a1.500 1.500 0 013 0v7c0 5-2 7-5.500 7S6 18 4 13.500c-.6-1.500 1-2.300 2-1.200z"/>', zoom: '<circle cx="10.500" cy="10.500" r="6"/><path d="M15 15l5.500 5.500"/>',
  play: '<path class="f" d="M7 4l13 8-13 8z"/>', pause: '<path class="f" d="M6 4h4v16H6zM14 4h4v16h-4z"/>', back: '<path class="f" d="M17 5v14L8 12z"/><path d="M6 5v14"/>', next: '<path class="f" d="M7 5v14l9-7z"/><path d="M18 5v14"/>', first: '<path class="f" d="M20 5v14l-8-7zM12 5v14l-8-7z"/>', sound: '<path class="f" d="M4 9h4l5-4v14l-5-4H4z"/><path d="M16 9c1.500 2 1.500 4 0 6M18.500 6.500c3 3.500 3 7.500 0 11"/>', mute: '<path class="f" d="M4 9h4l5-4v14l-5-4H4z"/><path d="M16 9l5 6M21 9l-5 6"/>',
  render: '<path d="M4 6h16v12H4zM8 6v12M16 6v12M4 10h4M4 14h4M16 10h4M16 14h4"/>', check: '<path d="M4 12.500l5 5L20 6.500"/>', save: '<path d="M12 5v14M5 12h14"/>', undo: '<path d="M8 5L4 9l4 4M4 9h9a6 6 0 010 11H9"/>', stop: '<path class="f" d="M6 6h12v12H6z"/>', pen: '<path d="M5 19l1-4L16 5l3 3L9 18z"/>',
}).map(([k, v]) => [k, `<svg viewBox="0 0 24 24" aria-hidden="true">${v}</svg>`]))
const icon = (i, act, title, more = '') => `<button class="icon" data-do="${act}" title="${esc(title)}" aria-label="${esc(title)}" ${more}>${I[i]}</button>`
function draw() {
  if (!setup) return                                                       // names of steps, types and sounds come first
  const p = P()
  if (p && !step()) ui.step = (p.steps.find(s => ['running', 'waiting'].includes(s.state)) || p.steps.find(s => s.state !== 'approved') || p.steps.at(-1)).id
  $('#home').hidden = !!ui.project; $('#work').hidden = !p; $('#options').hidden = !p
  let broken = 0; const part = f => { try { f() } catch (e) { broken++; console.error(e) } }      // one part that fails must not take the others with it
  for (const f of [menu, alerts, ...(ui.project ? p ? [tools, docs, steps, () => scenesPanel(p), viewer, panel, history_] : [] : [home]), status]) part(f)
  hold('draw', broken ? 'A part of this page cannot be shown. Reloading the page may help.' : ''); if (ui.back && p) part(comeBack)
  $('#g1').hidden = !!ui.hide.g1; $('#g2').hidden = !!ui.hide.g2; $('#g3').hidden = !!ui.hide.g3; $('#timeline').hidden = !!ui.hide.timeline || !$('#transport').innerHTML
  document.title = (overall(S.jobs?.[0]) != null ? `${overall(S.jobs[0])}% ` : '') + (p ? p.title : 'Shorts Studio')
}
// ---- menu bar
const ahead = () => { const p = P(), v = p && (ui.ahead ||= Object.create(null))[p.id]; return v && v.from === p.head && !p.unsaved ? v.to.at(-1) : null }   // where Step Forward leads, forgotten once something new was made
const mac = navigator.platform.startsWith('Mac'), K = k => mac ? k.replace('Ctrl+', '⌘').replace('Alt+', '⌥').replace('Shift+', '⇧') : k
function menuItems() {
  const p = P(), s = step(), r = p && viewed(), v = video(r), prev = p?.versions.find(v => v.n === p.head)?.parent
  return {
    File: [['New Video…', 'new'], ['Home', 'home', '', !ui.project], 0, ...(S.projects || []).slice(0, 12).map(x => [x.title, 'open', '', false, x.id, x.id === ui.project]), 0, ['Close', 'closedoc', '', !p, ui.project], ['Duplicate…', 'duplicate', '', !p || !!p.film], ['Turn into a Film…', 'tofilm', '', p?.kind !== 'explainer' || !!p.film], ['Save Version…', 'saveversion', 'Ctrl+S', !p], ['Download Video', 'download', '', !v], ['Open Folder', 'folder', '', !p], ['Needed Files…', 'needs', '', !p?.needs.length], 0, ['Delete Video…', 'deletevideo', '', !p || !!p.film]],
    Edit: [['Step Backward', 'restore', 'Ctrl+Z', !prev, prev], ['Step Forward', 'forward', 'Ctrl+Shift+Z', !ahead(), ahead()], 0, ['My Voice…', 'myvoice'], ['Preferences…', 'defaults', 'Ctrl+K']],
    Image: [['Image Size and Quality…', 'settings', 'Ctrl+Alt+I', !p], ['Song and Steps…', 'edit', '', !p], ...(p && !p.story && !p.film && p.kind !== 'cast' ? [['Begin with a Story…', 'storyon']] : [])],
    Render: p ? [...p.steps.filter(x => !READ.includes(x.id)).map(x => [x.label, 'runstep', '', !!x.gate || !!jobOf(x.id), x.id]), 0, ['Approve', 'approve', '', !(s?.result && !s.result.approved || READ.includes(s?.id) && !s.result?.approved && (s.id !== 'story' || p.story.ready))], ['Stop', 'stop', '', !jobOf(ui.step), jobOf(ui.step)?.id]] : [['Open a video first', '', '', true]],
    View: [['Zoom In', 'zoomin', 'Ctrl++', !p], ['Zoom Out', 'zoomout', 'Ctrl+-', !p], ['Fit on Screen', 'fit', 'Ctrl+0', !p], ['100%', 'full', 'Ctrl+1', !p], 0, ['All Shots', 'sheet', 'Esc', !ui.pic]],
    Window: [['Properties, Comments, Log', 'win', '', !p, 'g1', !ui.hide.g1], ['History', 'win', '', !p, 'g2', !ui.hide.g2], ['Steps', 'win', '', !p, 'g3', !ui.hide.g3], ['Timeline', 'win', '', !p, 'timeline', !ui.hide.timeline]],
    Help: [['Keyboard Shortcuts', 'keys'], ['How It Works', 'help']],
  }
}
function menu() {
  put('#menu', `<img src="/static/icon.svg" alt="">${Object.entries(menuItems()).map(([m, items]) => `<div><button class="top" role="menuitem" aria-haspopup="true" aria-expanded="${ui.menu === m}" data-menu="${m}">${m}</button>${ui.menu === m ? `<div class="drop" role="menu">${items.map(x => x ? `<button role="menuitem" class="${x[5] ? 'tick' : ''}" data-do="${x[1]}" ${x[4] ? `data-id="${esc(x[4])}"` : ''} ${x[1] === 'approve' ? 'data-on="1"' : ''} ${x[3] ? 'disabled' : ''}><span>${esc(x[0])}</span>${x[2] ? `<kbd>${K(x[2])}</kbd>` : ''}</button>` : '<hr>').join('')}</div>` : ''}</div>`).join('')}`)
}
function home() {
  put('#home', `<nav><button class="main" data-do="new">New video</button><button data-do="defaults">Preferences</button></nav><div><h2>Recent</h2><div class="posters">${(S.projects || []).map(v => { const n = v.dots.filter(d => d === 'approved').length, j = S.jobs.find(j => j.project === v.id); return `<button class="poster" data-do="open" data-id="${esc(v.id)}"><span class="pic">${v.poster ? `<img src="/media/${esc(v.id)}/results/${esc(v.poster)}" alt="">` : 'No picture yet'}</span><b>${esc(v.title)}</b><span class="dim">${v.error ? `<span class="bad">${esc(v.error)}</span>` : j ? `${esc(j.label)} ${j.status === 'waiting' ? 'is waiting' : overall(j) != null ? overall(j) + '%' : 'is running'}` : v.missing ? `${v.missing} files missing` : v.notes ? `${v.notes} ${v.notes === 1 ? 'comment' : 'comments'} answered` : n === v.dots.length ? 'Finished' : `${n} of ${v.dots.length} steps approved`}</span></button>` }).join('')}</div></div>`)
}
const TOOLS = { select: ['Select: play the video, open a picture', 'V'], note: ['Note: click where something should change', 'N'], hand: ['Hand: move the picture', 'H'], zoom: ['Zoom: click to enlarge, Alt+click to shrink', 'Z'] }
function tools() { put('#tools', Object.entries(TOOLS).map(([k, [t, key]]) => `<button class="tool ${ui.tool === k ? 'on' : ''}" data-do="tool" data-id="${k}" aria-pressed="${ui.tool === k}" title="${t} (${key})" aria-label="${t}">${I[k]}</button>`).join('')); $('#viewer').className = 't-' + ui.tool }
function docs() {
  ui.open = ui.open.filter(known); if (!ui.open.includes(ui.project)) ui.open.push(ui.project)
  try { localStorage.open = JSON.stringify(ui.open) } catch { }             // the same tabs after a reload
  put('#docs', ui.open.map(id => { const v = known(id), on = id === ui.project; return `<span class="doc ${on ? 'on' : ''}"><button role="tab" aria-selected="${on}" data-do="open" data-id="${esc(id)}">${esc(v?.title || id)}${on ? ` @ ${Math.round(zoomNow() * 100)}% (${esc(step().label)})` : ''}</button><button class="x" data-do="closedoc" data-id="${esc(id)}" aria-label="Close ${esc(v?.title || id)}">×</button></span>` }).join(''))
}
function alerts() {
  const p = P(), out = [], lost = p?.needs.filter(n => !n.ok) || []
  if (ui.broken) out.push(`<div class="err">${esc(ui.broken)}</div>`)
  if (S.error) out.push(`<div class="err">${esc(S.error)}</div>`)
  if (lost.length) out.push(`<div>${lost.length === 1 ? 'One file is' : `${lost.length} files are`} missing before anything can be made. <button class="text" data-do="needs">Add ${lost.length === 1 ? 'it' : 'them'}…</button></div>`)
  if (S.system?.disk?.free < 15e9) out.push(`<div class="err">Only ${size(S.system.disk.free)} left on the disk.</div>`)
  put('#alerts', out.join(''))
}
const ENGINE = { blender: 'Blender', unreal: 'Unreal', three: 'three.js', mixed: 'Several' }
const percent = j => j?.frames?.total ? Math.floor(100 * j.frames.done / j.frames.total) : null
/** share of the whole job. Films have pictures per scene, there the time counts: done / (done + left) */
const overall = j => { if (!j || (j.phases || []).filter(x => x.id.startsWith('frames')).length < 2) return percent(j); if (j.eta == null || !j.started) return null; const d = Math.max(0, time() - j.started); return Math.min(99, Math.floor(100 * d / (d + j.eta))) }
const thumb = r => { const f = r && (video(r) ? 'poster.jpg' : r.files.find(f => /\.(jpg|png|svg)$/.test(f))); return f && media(r, f) }
function steps() {
  const p = P(), cur = step(), j = jobOf(cur.id), r = cur.result
  put('#steps', p.steps.map(s => {
    const j = jobOf(s.id), pc = overall(j), st = s.failed && !j ? 'failed' : s.state, pic = thumb(s.result || s.older[0]), said = j ? j.status !== 'running' ? 'Waiting' : j.phase?.startsWith('frames') && pc != null ? `${pc}%${j.eta != null ? `, ${span(j.eta)}` : ''}` : j.phases?.find(x => x.id === j.phase)?.label || 'Starting' : st === 'ready' ? READ.includes(s.id) ? s.id === 'story' && !p.story.ready ? 'To write' : 'To read' : 'To review' : st === 'approved' ? 'Approved' : begun(s) && st !== 'failed' ? `${plural(begun(s))} done` : STATE[st]
    return `<button class="step ${st} ${s.id === ui.step ? 'on' : ''}" data-do="step" data-id="${s.id}" title="${esc(s.about)}" ${s.id === ui.step ? 'aria-current="step"' : ''}><span class="mark" aria-hidden="true">${MARK[st]}</span><span class="pic">${pic ? `<img src="${pic}" alt="">` : { story: '✎', script: 'T', voice: '♪', mix: '♫' }[s.id] || ''}</span><span>${s.label}</span><small class="num">${esc(said)}</small>${j && pc != null && !onStage(j) ? line_(pc) : ''}</button>`
  }).join(''))
  put('#foot', (READ.includes(cur.id) ? '' : j ? icon('stop', 'stop', 'Stop, finished frames are kept', `data-id="${j.id}"`) : icon('render', 'run', cur.gate || `Render: ${cur.label}`, cur.gate ? 'disabled' : '')) + icon('check', 'approve', r?.approved ? 'Take the approval back' : 'Approve', `${r || cur.id === 'script' || cur.id === 'story' && p.story.ready ? '' : 'disabled'} data-on="${r?.approved ? '' : 1}"`) + icon('note', 'comment', 'Write a comment') + icon('save', 'saveversion', 'Save a version'))
}
const notes = text => {                                                   // facts.md: headings, tables, lists and links, everything else stays as it is
  const line = x => esc(x).replace(/https?:\/\/[^\s&)]+[^\s&).,:]/g, u => `<a href="${u}" target="_blank" rel="noreferrer noopener">${u.replace(/^https?:\/\/(www\.)?/, '').slice(0, 42)}</a>`), out = []; let rows = []
  const end = () => { if (rows.length) out.push(`<table class="facts">${rows.map((c, i) => `<tr>${c.map(x => `<t${i ? 'd' : 'h'}>${line(x)}</t${i ? 'd' : 'h'}>`).join('')}</tr>`).join('')}</table>`); rows = [] }
  for (const l of text.split('\n')) { if (/^\s*\|/.test(l)) { if (!/^[\s|:-]+$/.test(l)) rows.push(l.trim().replace(/^\||\|$/g, '').split('|').map(x => x.trim())); continue } end(); const h = l.match(/^#+\s*(.*)/); if (h) { if (h[1] !== 'Sources') out.push(`<h3>${esc(h[1])}</h3>`) } else if (l.trim()) out.push(`<p class="${/^\s*[-*] /.test(l) ? 'dot' : ''}">${line(l.replace(/^\s*[-*] /, ''))}</p>`) }
  end(); return `<div class="stack notes">${out.join('')}</div>`
}
const table = rows => `<dl class="table">${rows.filter(r => r[1] != null && r[1] !== '').map(([k, v, raw]) => `<dt>${esc(k)}</dt><dd>${raw ? v : esc(v)}</dd>`).join('')}</dl>`
let seen = {}
function live(j) {
  const f = j.frames, ph = j.phases?.find(x => x.id === j.phase), pc = percent(j), wait = j.status !== 'running', frames = ph?.id.startsWith('frames') && f?.total
  const ext = ['final', 'test'].includes(j.step) && P().settings.engine !== 'unreal' ? P().settings.final_format : 'jpg'
  if (f?.last) seen = { job: j.id, src: `/media/${esc(f.project || j.project)}/frames/${esc(f.dir)}/${String(f.last).padStart(4, '0')}.${ext}` }     // between two scenes the last picture stays
  const kept = (j.phases || []).filter(x => x.status === 'kept')
  const pic = !['board', 'voice', 'mix', 'script', 'story'].includes(j.step), none = pic ? '–' : null, { width, height } = P().settings      // the place for the picture and every row are there from the start, so nothing jumps
  return `<div class="live ${pic ? '' : 'bare'}" style="--a:${width / height}">${pic ? `<div class="place">${seen.job === j.id ? `<img alt="Newest frame" src="${seen.src}">` : '<span>The first picture shows up here</span>'}</div>` : ''}<div class="told"><h2>${wait ? 'Waiting' : esc(ph?.label || 'Starting')}${frames ? ` <span class="num">${pc}%</span>` : ''}</h2>${line_(wait ? 0 : pc, !wait && !frames)}
  ${table([['Frames', f ? `${f.done} of ${f.total}` : none], [f && !f.measured && f.rate ? 'Per frame, last time' : 'Per frame', f?.rate ? `${f.rate < 10 ? f.rate.toFixed(2) : f.rate.toFixed(1)} s` : none], [wait ? 'Waiting for' : 'Running for', j.running_since ? `<span class="since" data-t="${j.running_since}"></span>` : '–', 1], ['Time left', j.eta != null ? `about ${span(j.eta)}` : wait ? '–' : 'not known yet'], ['Ready around', j.eta != null ? when(Math.round((time() + j.eta) / 60) * 60) : '–'], ['Reused from before', f?.before || null], ['Current frame', f?.sample ? `sample ${f.sample[0]} of ${f.sample[1]}` : null]])}
  ${wait && j.waiting ? `<p style="margin-top:14px">${esc(j.waiting)}</p>` : ''}${wait && j.foreign ? `<p class="dim" style="overflow-wrap:anywhere">${esc(j.foreign)}</p><br><button data-do="go" data-id="${j.id}">Start anyway, both get slower</button><br><br>` : ''}
  <ol class="phases">${kept.length > 2 ? `<li class="kept" title="${esc(kept.map(x => x.label).join('\n'))}"><span>✓</span><span>${kept.length} parts from before</span><span>unchanged</span></li>` : ''}${(j.phases || []).filter(x => kept.length < 3 || x.status !== 'kept').map(x => `<li class="${x.status}"><span>${{ done: '✓', kept: '✓', running: '▸', failed: '!' }[x.status] || '○'}</span><span>${esc(x.label)}</span><span>${x.status === 'kept' ? 'unchanged' : x.status === 'done' ? span(x.ended - x.started) : x.status === 'todo' && x.expect && x.id !== 'frames' ? `about ${span(x.expect)}` : ''}</span></li>`).join('')}</ol></div></div>`
}
// The line that is being read. It stays lit through the pause after it, so nothing blinks.
function reading() {
  const a = $('#v1'), list = document.querySelectorAll('.said button'); if (!a || !list.length) return
  let on = null; if (a.currentTime > 0 && !a.ended) list.forEach(b => { if (a.currentTime >= +b.dataset.id - .05) on = b })
  list.forEach(b => { b.classList.toggle('now', b === on); b === on ? b.setAttribute('aria-current', 'true') : b.removeAttribute('aria-current') })
  if (on) on.style.setProperty('--read', Math.min(1, Math.max(0, (a.currentTime - on.dataset.id) / (on.dataset.end - on.dataset.id))))
  if (!a.paused && !a.ended) requestAnimationFrame(reading)
}
for (const e of ['play', 'pause', 'seeked', 'ended']) document.addEventListener(e, x => { if (x.target.id === 'v1') reading() }, true)
function tick() { document.querySelectorAll('.since').forEach(e => { e.textContent = span(time() - e.dataset.t) }) }

const plural = n => `${n} frame${n === 1 ? "" : "s"}`
const begun = s => s.id === 'final' && s.frames_there <= P().settings.test_frames ? 0 : s.id === 'test' || P().info && s.id !== 'stills' && s.frames_there > P().info.last - P().info.first ? 0 : s.frames_there   // the final shares its folder with the test frames, those alone are no start
const goLabel = s => begun(s) ? `Continue, ${plural(begun(s))} done` : s.result ? 'Make again' : s.state === 'outdated' ? 'Update' : { board: 'Make storyboard', voice: 'Record voice', mix: 'Mix sound', stills: 'Render stills', preview: 'Render preview', draft: 'Render draft', test: 'Render test frames', final: 'Render final' }[s.id]
/** the step after this one, as long as it still has to be made or approved */
const nextStep = s => { const L = P().steps, n = L[L.findIndex(x => x.id === s.id) + 1]; return n && n.state !== 'approved' ? n : null }
const approved = s => { const n = nextStep(s); return `<button data-do="approve" data-on="">Take approval back</button>${n ? `<button class="main" data-do="step" data-id="${n.id}">Next: ${n.label}</button>` : ''}` }
/** why something is old, in a few words: changes in several scenes are counted, not listed */
function because(why) {
  const at = w => w.match(/^(\d+)\. .*?: /)?.[1], n = new Set(why.map(at).filter(Boolean)).size, own = why.filter(w => !at(w))
  const out = n > 1 || n && why.length > 3 ? [...own.slice(0, 2), ...own.length > 2 ? [`${own.length - 2} more in the film`] : [], `${n} scene${n === 1 ? '' : 's'} changed`] : [...why.slice(0, 3), ...why.length > 3 ? [`${why.length - 3} more`] : []]
  return out.join(', ')
}
const moments = h => h.replace(/\bat (\d+(?:\.\d+)?) s\b/g, (_, x) => `at <button class="text" data-do="hear" data-id="${Math.max(0, x - 1)}" title="Play from here">${x} s</button>`)
function buttons(s, r) {
  const current = r && r.key === s.key, j = jobOf(s.id), out = [], ap = () => '<button class="main" data-do="approve" data-on="1">Approve</button>'
  if (s.id === 'story' && !r?.approved && !P().story.ready) return '<span class="dim">Needs an idea and what happens before it can be approved</span>'
  if (READ.includes(s.id)) return r?.approved && current ? approved(s) : ap()
  if (j) return `<button data-do="stop" data-id="${j.id}">Stop</button>`
  if (s.gate) out.push(`<span class="dim">${esc(s.gate)}</span><button disabled>Render</button>`)
  else out.push(`<button class="${current ? '' : 'main'}" data-do="run">${goLabel(s)}</button>`)
  if (r && current) out.push(r.approved ? approved(s) : ap())
  return out.join('')
}
function viewer() {
  const p = P(), s = step(), r = viewed(), j = jobOf(s.id), old = r && r.key !== s.key, all = [s.result, ...s.older].filter(Boolean), v = video(r), c = ui.compare && all.find(x => x.key === ui.compare), pics = r && ['stills', 'test'].includes(s.id)
  const opt = (x, sel) => `<option value="${x.key}" ${sel ? 'selected' : ''}>${x.key === s.key ? 'Newest' : `Version ${x.version}`}, ${when(x.made)}${x.approved ? ', approved' : ''}</option>`
  if (pics && ui.pic && !r.files.includes(ui.pic)) ui.pic = null
  const watch = j && !ui.result                                             // a running job takes the screen, unless an older result was picked
  put('#options', `${p.film ? `<button class="text" data-do="open" data-id="${esc(p.film.id)}" title="Back to the film">${esc(p.film.title)}</button><span class="dim">›</span>` : ''}<h2>${s.label}</h2><span class="sep"></span>${all.length > 1 || old || j && r ? `<select id="pick" aria-label="Result">${j ? `<option value="" ${ui.result ? '' : 'selected'}>In progress</option>` : ''}${all.map(x => opt(x, !watch && x.key === r.key)).join('')}</select>` : `<span class="dim">${esc(s.about)}</span>`}${v && !watch && all.filter(video).length > 1 ? `<select id="compare" aria-label="Compare with"><option value="">Compare with…</option>${all.filter(x => x.key !== r.key && video(x)).map(x => opt(x, x.key === ui.compare)).join('')}</select>` : ''}${pics && ui.pic && !watch ? '<button data-do="sheet">All shots</button>' : ''}${ui.tool === 'zoom' ? '<span class="sep"></span><button data-do="full">100%</button><button data-do="fit">Fit screen</button>' : ''}<span class="grow"></span>${buttons(s, r)}`)
  const moves = s.id === 'board' && r && !watch && p.steps.find(x => x.id === 'draft')
  put('#say', `${moves ? `<div class="info"><b>Still pictures on purpose, one per shot.</b> ${moves.result ? 'The moving video is the draft. <button class="text" data-do="step" data-id="draft">Open the draft</button>' : 'Everything starts to move in the draft.'}</div>` : ''}${s.failed && !j ? `<div class="err"><b>The last try failed.</b> ${esc(s.failed.error || '')} <button class="text" data-do="log" data-id="${s.failed.id}">Open log</button></div>` : ''}${(old || s.state === 'outdated') && !READ.includes(s.id) && !watch ? `<div>${old && s.result ? '<b>This is an older result.</b>' : `<b>Made before the last changes.</b> ${esc(because(s.why))}`}</div>` : ''}${r?.warnings?.length && !old && !watch ? `<div>${r.beat && !r.beat.ok ? '<b>Not every cut is on the beat.</b> ' : ''}${(v || s.id === 'board' ? moments : x => x)(esc(r.warnings.filter(w => !w.startsWith('Beat check')).join(' ')))} <button class="text" data-do="tab" data-id="details">Details</button></div>` : ''}${s.id === 'final' && s.estimate && !s.result && !j ? `<div class="info">Measured on your test frames: the whole final takes about <b>${span(s.estimate)}</b>.</div>` : ''}`)
  let h, t = ''; const bar = () => put('#docbar', `<label title="Zoom, 0 = fit"><input id="zoom" value="${Math.round(zoomNow() * 100)}%" aria-label="Zoom"></label><span>${p.settings.width} × ${p.settings.height} px, ${p.settings.fps} fps</span><span class="dim">${r?.size && !watch ? `shown: ${r.size[0]} × ${r.size[1]}` : ''}${p.kind === 'film' ? '' : `${r?.size && !watch ? ', ' : ''}${ENGINE[p.settings.engine]}`}${p.info ? `, ${((p.info.last - p.info.first + 1) / p.info.fps).toFixed(1)} s` : ''}${p.music ? `${p.kind === 'film' && !(r?.size && !watch) && !p.info ? '' : ', '}${esc(p.music.file.split('/').pop())}${p.music.bpm ? ` at ${p.music.bpm} BPM` : ''}` : ''}</span>`)
  const pins = (f, of = r) => p.notes.filter(i => i.result === of.key && i.frame === f && i.pin && i.status !== 'closed').map(i => `<i class="pin" title="${esc(i.text)}" style="left:${i.pin[0] * 100}%;top:${i.pin[1] * 100}%"></i>`).join('') + (ui.pin && of === r ? `<i class="pin new" style="left:${ui.pin[0] * 100}%;top:${ui.pin[1] * 100}%"></i>` : '')
  if (watch) h = live(j)
  else if (s.id === 'script') { if (ui.dirty) return bar(); h = script(p) }
  else if (s.id === 'story') { if (ui.dirty) return bar(); h = storyForm(p.story.data, setup, p.kind === 'car') }
  else if (!r) h = `<div class="none"><p>${esc(s.about)}.</p>${s.gate ? '' : `<button class="main" data-do="run">${goLabel(s)}</button>`}</div>`
  else if (v) {
    const fig = (x, id) => `<figure class="art" data-w="${x.size[0]}" data-h="${x.size[1]}"><video id="${id}" src="${media(x, video(x))}" ${id === 'v2' ? 'muted' : ''} loop playsinline preload="auto"></video>${c ? `<figcaption>${x.key === s.key ? 'Newest' : `Version ${x.version}`}</figcaption>` : ''}<span class="pins"></span></figure>`
    h = `<div class="canvas">${fig(r, 'v1')}${c ? fig(c, 'v2') : ''}</div>`
    t = `<div class="row">${icon('first', 'start', 'Go to the first frame')}${icon('back', 'frame', 'One frame back (←)', 'data-id="-1"')}<button class="icon" data-do="play" id="play" title="Play (Space)" aria-label="Play">${I.play}</button>${icon('next', 'frame', 'One frame forward (→)', 'data-id="1"')}<button class="icon" data-do="sound" id="mute" title="Sound" aria-label="Sound">${I.sound}</button><span class="code num" id="at">00:00:00</span><span class="dim num" id="atshot"></span><span class="grow"></span><button class="text" data-do="mark">Comment on this frame</button></div><canvas class="time" id="time" aria-label="Timeline with shots and song, click to jump"></canvas>`
  } else if (pics && ui.pic) {
    const n = parseInt(ui.pic), at = r.files.indexOf(ui.pic), sh = r.shots?.find(x => x.first <= n && n <= x.last)
    h = `<div class="canvas"><figure class="art" data-w="${r.size[0]}" data-h="${r.size[1]}"><img src="${media(r, ui.pic)}" alt="Frame ${n}">${pins(n)}</figure></div>`
    t = `<div class="row">${icon('back', 'turn', 'Previous shot (←)', `data-id="-1" ${at ? '' : 'disabled'}`)}${icon('next', 'turn', 'Next shot (→)', `data-id="1" ${at < r.files.length - 1 ? '' : 'disabled'}`)}<span class="code num">${code(n, r)}</span><span class="dim num">${esc(shotName(sh?.name))}, frame ${n}</span></div><div class="film">${r.files.map(f => `<button data-do="pic" data-id="${f}" class="${f === ui.pic ? 'on' : ''}" aria-label="Frame ${parseInt(f)}"><img src="${media(r, f)}" alt=""></button>`).join('')}</div>`
  } else if (s.id === 'board') {
    h = `<audio id="v1" src="${media(r, sound(r))}" preload="auto"></audio><div class="canvas"><figure class="art" data-w="${r.size[0]}" data-h="${r.size[1]}"><div class="cardbox"><img id="card" alt=""></div><p id="onscreen"></p><p id="spoken"></p><span class="pins"></span></figure></div>`
  } else if (pics) h = `<div class="sheet" data-n="${r.files.length}" data-a="${r.size[0] / r.size[1]}">${r.files.map(f => { const n = parseInt(f), sh = r.shots?.find(x => x.first <= n && n <= x.last), k = p.notes.filter(i => i.result === r.key && i.frame === n && i.status !== 'closed').length; return `<button data-do="pic" data-id="${f}"><img loading="lazy" src="${media(r, f)}" alt="Frame ${n}"><span><span class="${k ? 'has' : ''}">${esc(shotName(sh?.name))}${k ? ` (${k})` : ''}</span><span class="num">${code(n, r)}</span></span></button>` }).join('')}</div>`
  else h = `<audio id="v1" src="${media(r, sound(r))}" preload="auto"></audio>${r.timing ? `<div class="page">` : `<div class="none"><p>${esc(s.about)}. Press Space to listen.</p>`}${r.timing ? `<ol class="said">${r.timing.lines.map(l => `<li><button data-do="hear" data-id="${l.start}" data-end="${l.end}"><span class="dim num">${l.start.toFixed(1)}</span><span>${esc(l.text)}</span></button></li>`).join('')}</ol>` : ''}</div>`
  if (h.startsWith('<audio')) t = `<div class="row">${icon('first', 'start', 'Go to the beginning')}${icon('back', 'line', r.shots ? 'Picture before (←)' : r.timing ? 'Line before (←)' : '5 seconds back (←)', 'data-id="-1"')}<button class="icon" data-do="play" id="play" title="Play (Space)" aria-label="Play">${I.play}</button>${icon('next', 'line', r.shots ? 'Next picture (→)' : r.timing ? 'Next line (→)' : '5 seconds forward (→)', 'data-id="1"')}<button class="icon" data-do="sound" id="mute" title="Sound" aria-label="Sound">${I.sound}</button><span class="code num" id="at">00:00:00</span><span class="dim num" id="atshot"></span><span class="grow"></span><button class="text" data-do="mark">Comment at this moment</button></div><canvas class="time" id="time" aria-label="Timeline with the sound, click to jump"></canvas>`
  const kind = watch ? 'live' : s.id === 'script' ? `script/${p.script.hash}` : s.id === 'story' ? `story/${p.story.hash}` : `${s.id}/${r?.key}/${ui.compare}/${!!ui.pic}`, fresh = kind !== ui.kind; ui.kind = kind
  const redo = put('#viewer', h, fresh); put('#transport', t, fresh); $('#timeline').hidden = !t || !!ui.hide.timeline; zoom(); sheet(); if (redo && fresh && !watch && (v || h.startsWith('<audio'))) player(v || s.id === 'board' ? r : track(r)); if (s.id === 'board' && r && !watch) { const at = f => r.shots.findIndex(x => x.first <= f && f <= x.last); ui.pins = [f => p.notes.filter(i => i.result === r.key && i.pin && i.status !== 'closed' && at(i.frame) === at(f)).map(i => pins(i.frame).replace(/<i class="pin new".*/, '')).filter((x, i, a) => a.indexOf(x) === i).join('') + (ui.pin ? `<i class="pin new" style="left:${ui.pin[0] * 100}%;top:${ui.pin[1] * 100}%"></i>` : '')], drawPins() } if (v && !watch) ui.pins = [f => pins(f), f => c ? pins(f, c) : ''], drawPins(); tick()
  bar()
}
function drawPins() { document.querySelectorAll('#viewer .pins').forEach((e, i) => { const h = ui.pins?.[i]?.(frameNow()) || ''; if (e.dataset.h !== h) { e.dataset.h = h; e.innerHTML = h } }) }
// ---- zoom, measured in real pixels of the result like in Photoshop. 0 = fit
function fit() { const v = $('#viewer'), a = [...document.querySelectorAll('#viewer .art')]; if (!a.length) return 1; const W = a.reduce((n, e) => n + +e.dataset.w, 0), H = Math.max(...a.map(e => +e.dataset.h)); return Math.max(.05, Math.min((v.clientWidth - 30 - 18 * (a.length - 1)) / W, (v.clientHeight - (a.length > 1 ? 46 : 30)) / H)) }
function sheet() {                                                         // pictures as big as they fit, at least 150 px wide
  const e = $('#viewer .sheet'); if (!e) return; const n = +e.dataset.n, a = +e.dataset.a, W = e.parentElement.clientWidth - 28, H = e.parentElement.clientHeight - 28; let best = 150
  for (let c = 1; c <= n; c++) { const w = Math.min((W - 8 * (c - 1)) / c, (H / Math.ceil(n / c) - 34) * a); best = Math.max(best, w) }
  e.style.setProperty('--w', Math.floor(best) + 'px')
}
const zoomNow = () => ui.zoom || fit()
function zoom(to, x, y) {
  const v = $('#viewer'), before = ui.shownZoom || zoomNow(); if (to !== undefined) ui.zoom = to ? Math.min(16, Math.max(.05, to)) : 0
  const z = zoomNow(), q = v.getBoundingClientRect(), cx = x === undefined ? v.clientWidth / 2 : x - q.left, cy = y === undefined ? v.clientHeight / 2 : y - q.top, k = z / before, sx = v.scrollLeft, sy = v.scrollTop
  document.querySelectorAll('#viewer .art').forEach(a => { a.style.width = a.dataset.w * z + 'px'; a.style.height = a.dataset.h * z + 'px' }); ui.shownZoom = z
  if (to !== undefined && k !== 1) { v.scrollLeft = (sx + cx) * k - cx; v.scrollTop = (sy + cy) * k - cy; docs(); const i = $('#zoom'); if (i) i.value = Math.round(z * 100) + '%' }
}
const STOPS = [.05, .1, .25, .33, .5, .67, 1, 1.5, 2, 3, 4, 6, 8, 12, 16], zin = (x, y) => zoom(STOPS.find(s => s > zoomNow() * 1.01) || 16, x, y), zout = (x, y) => zoom(STOPS.findLast(s => s < zoomNow() * .99) || .05, x, y)
// ---- video and timeline
// A sound has no shots, its spoken lines take their place in the timeline
function track(r) {
  const fps = P().settings.fps, L = r.timing?.lines || [], at = t => Math.round(t * fps) + 1
  return { ...r, fps, total: r.timing ? Math.round(r.timing.total * fps) : 0, lines: L.length, shots: L.map((l, i) => ({ name: l.text, first: i ? at(l.start) : 1, last: i + 1 < L.length ? at(L[i + 1].start) - 1 : at(r.timing.total) })) }
}
const about = (s, f) => s?.file && (s.cut || s.size) ? [setup.shots.size[s.size], setup.shots.cut[s.cut || 'cut'] + (s.why ? ` (${s.why})` : ''), s.move ? setup.shots.move[s.move].toLowerCase() : '', s.sound].filter(Boolean).join(', ') : `${shotName(s?.name)}, frame ${f}`
async function player(r) {
  const a = $('#v1'), b = $('#v2'), c = $('#time'), first = r.shots?.[0]?.first || 1, fps = r.fps || 30, key = r.key + r.made
  if (b) { a.onplay = () => { b.currentTime = a.currentTime; b.play().catch(() => { }) }; a.onpause = () => { b.pause(); b.currentTime = a.currentTime }; a.onseeked = () => { b.currentTime = a.currentTime } }
  const paint = () => {
    if (!c.isConnected) return
    if (!r.total && a.duration) r.total = Math.round(a.duration * fps)
    const cards = !!r.shots?.[0]?.file
    if (cards) { const f = frameNow(), s = r.shots.find(x => x.first <= f && f <= x.last) || r.shots.at(-1), i = $('#card'), l = r.timing.lines.find(l => a.currentTime >= l.start - .05 && a.currentTime <= l.end + .15), t = $('#spoken'); if (i && i.dataset.f !== s.file) { i.dataset.f = s.file; i.src = media(r, s.file); i.alt = s.what }
      if (i) { const k = Math.min(1, Math.max(0, (a.currentTime * fps + 1 - s.first) / (s.last - s.first + 1))), z = { push: 1 + .13 * k, pull: 1.13 - .13 * k, drift: 1.03 + .03 * k }[s.move] || (['pan', 'follow', 'rise', 'fall'].includes(s.move) ? 1.12 : 1), d = (k - .5) * 9; i.style.transform = z === 1 ? '' : `scale(${z}) translate(${['pan', 'follow'].includes(s.move) ? -d : 0}%,${s.move === 'rise' ? d : s.move === 'fall' ? -d : 0}%)`; i.style.opacity = s.cut === 'fade' || s.cut === 'black' ? Math.min(1, (a.currentTime * fps + 1 - s.first) / fps * 2.5) : ''; const w = $('#onscreen'); if (w && w.textContent !== (s.text || '')) w.textContent = s.text || '' }
       if (t && t.textContent !== (l?.text || '')) t.textContent = l?.text || '' }
    const W = c.width = c.clientWidth * devicePixelRatio, H = c.height = c.clientHeight * devicePixelRatio, x = c.getContext('2d'), T = a.duration || r.total / fps, k = devicePixelRatio; x.font = `${11 * k}px ${getComputedStyle(document.body).fontFamily}`
    x.fillStyle = '#282828'; x.fillRect(0, 0, W, H); const px = f => (f - first) / fps / T * W, shots = r.shots || [], blocks = r.scenes ? r.scenes.map(s => ({ ...s, name: s.title })) : shots
    if (peaks.key === key && peaks.peaks?.length) { x.fillStyle = '#6f6f6f'; const n = peaks.peaks.length, mid = H * .7, h = H * .27; peaks.peaks.forEach((v, i) => { const t = i / n * peaks.seconds; if (t <= T) x.fillRect(t / T * W, mid - v * h, Math.max(1, peaks.seconds / n / T * W - k * .5), v * h * 2 + 1) }) }
    x.fillStyle = '#2f2f2f'; x.fillRect(0, 0, W, 18 * k); const every = [.1, .25, .5, 1, 2, 5, 10, 15, 30, 60, 120, 300].find(s => s / T * W > 62 * k) || 600
    for (let t = 0, i = 0; t < T; t = ++i * every / 5) { const l = t / T * W, big = i % 5 === 0; x.fillStyle = big ? '#8a8a8a' : '#5a5a5a'; x.fillRect(l, (big ? 8 : 14) * k, k, (big ? 10 : 4) * k); if (big) { x.fillStyle = '#a8a8a8'; x.fillText(every < 1 ? t.toFixed(2).replace(/0$/, '') : `${Math.floor(t / 60)}:${String(Math.round(t % 60)).padStart(2, '0')}`, l + 4 * k, 12 * k) } }
    blocks.forEach((s, i) => { const l = px(s.first), w = px(s.last + 1) - l; x.fillStyle = i % 2 ? '#3a4a5f' : '#43566e'; x.fillRect(l, 20 * k, w - k, 19 * k); if (w > 26 * k) { x.save(); x.beginPath(); x.rect(l, 20 * k, w - 4 * k, 19 * k); x.clip(); x.fillStyle = '#e2e2e2'; x.fillText(shotName(s.name), l + 6 * k, 33.5 * k); x.restore() } })
    if (cards && r.scenes) shots.forEach(s => { x.fillStyle = '#9db4d0'; x.fillRect(px(s.first), 35 * k, k, 6 * k) })
    P()?.notes.filter(i => i.step === ui.step && i.frame != null && i.status !== 'closed').forEach(i => { x.fillStyle = '#7fb0e8'; x.beginPath(); const q = px(i.frame); x.moveTo(q - 5 * k, H); x.lineTo(q + 5 * k, H); x.lineTo(q, H - 9 * k); x.fill() })
    const at = a.currentTime / T * W; x.fillStyle = '#4b9cf5'; x.fillRect(at - k * .75, 0, 1.5 * k, H); x.beginPath(); x.moveTo(at - 6 * k, 0); x.lineTo(at + 6 * k, 0); x.lineTo(at + 6 * k, 8 * k); x.lineTo(at, 15 * k); x.lineTo(at - 6 * k, 8 * k); x.fill(); const f = Math.min(r.total, Math.floor(a.currentTime * fps + .01) + 1) - 1 + first; $('#at').textContent = code(f, r); $('#atshot').textContent = 'lines' in r ? (r.lines ? `Line ${shots.findIndex(s => s.first <= f && f <= s.last) + 1} of ${r.lines}` : '') : about(shots.find(s => s.first <= f && f <= s.last), f); const set = (e, i) => { if (e.dataset.i !== i) { e.dataset.i = i; e.innerHTML = I[i] } }; set($('#play'), a.paused ? 'play' : 'pause'); set($('#mute'), a.muted ? 'mute' : 'sound'); if (ui.pin && f !== ui.pinFrame) ui.pin = null; drawPins(); noteAt()
  }
  a.addEventListener('loadeddata', () => { if (a.paused && !a.currentTime) a.currentTime = .001 })          // some graphics drivers show nothing until the first jump
  a.muted = !!ui.muted; a.addEventListener('play', paint); a.addEventListener('pause', paint); a.addEventListener('volumechange', paint)
  a.ontimeupdate = a.onloadedmetadata = paint; const loop = () => { if (a.isConnected) { if (!a.paused) paint(); requestAnimationFrame(loop) } }; loop(); new ResizeObserver(paint).observe(c); c.repaint = paint
  const seek = e => { const q = c.getBoundingClientRect(); a.currentTime = Math.min(1, Math.max(0, (e.clientX - q.left) / q.width)) * a.duration }
  c.onpointerdown = e => { c.setPointerCapture(e.pointerId); seek(e); c.onpointermove = seek }; c.onpointerup = () => { c.onpointermove = null }
  if (peaks.key !== key) { peaks = { key }; try { Object.assign(peaks, await get(`/api/peaks?project=${ui.project}&result=${r.key}`, true)) } catch { } paint() }
}
// The moment a new comment will carry: the open picture, or where the playhead stands. Says so next to the button
function noteFrame() {
  const r = jobOf(ui.step) && !ui.result ? null : viewed(), a = $('#v1'); if (!r) return null
  return ui.pic && ['stills', 'test'].includes(ui.step) ? parseInt(ui.pic) : a && !ui.whole && (a.currentTime > .01 || ui.pin || ui.atFrame) ? frameNow() : null
}
function noteAt() { const e = $('#noteat'); if (!e) return; const f = noteFrame(), t = f == null ? `on the whole step` : `at ${code(f, viewed())}${ui.pin ? ', with your mark' : ''}`; if (e.textContent !== t) e.textContent = t }
const frameNow = () => { const r = viewed(), a = $('#v1'); return a && r ? Math.min(r.total || 1e9, Math.floor(a.currentTime * (r.fps || P().settings.fps) + .01) + 1) - 1 + (r.shots?.[0]?.first || 1) : null }

// ---- script editor
function script(p) {
  const d = p.script.data, film = d.parts, all = film ? film.flatMap(q => q.lines) : d.lines || [], words = said(all.map(l => l[0]))
  return `<form id="script" class="page"><datalist id="sounds">${Object.entries(setup?.sounds || {}).map(([k, t]) => `<option value="${k}">${esc(t)}</option>`).join('')}</datalist><table class="lines"><thead><tr><th style="padding-left:8px">${p.voice ? 'Spoken text' : 'Text, sets the timing of the shots'}</th><th>Pause, s</th><th></th></tr></thead><tbody>${film ? film.map((q, i) => heading(q, i) + q.lines.map(l => line(l, 1)).join('')).join('') : all.map(l => line(l)).join('')}</tbody></table><div class="row savebar"><button type="button" data-do="addline">Add line</button>${p.story ? '<button type="button" data-do="addsilence">Add silence</button><button type="button" data-do="fill">Let Claude write it</button>' : ''}<span class="dim num" id="words">${words}</span><span class="grow"></span><span class="warn" id="saveinfo"></span><button class="main" id="savescript" disabled>Save</button></div>
  ${p.voice ? `<div class="row" style="gap:20px"><label class="up">Voice<select name="voice">${[...new Set([...(setup?.voices || []), d.voice])].filter(Boolean).map(v => `<option value="${esc(v)}" ${v === d.voice ? 'selected' : ''}>${esc(setup?.own?.[v] || v)}</option>`).join('')}</select></label><label class="up">Speed<input type="number" name="speed" min="0.5" max="2" step="0.05" value="${esc(d.speed ?? 1)}" style="width:80px"></label><label class="up grow">Highlighted in the captions<input name="key_words" value="${esc((d.key_words || []).join(', '))}"></label></div>` : ''}${p.script.facts ? `<div class="stack"><h3>Sources</h3>${notes(p.script.facts)}</div>` : ''}</form>`
}
const heading = (q, i) => `<tr class="part" data-id="${esc(q.id || '')}"><td><input value="${esc(q.title)}" maxlength="80" required aria-label="Title of the scene"></td><td class="dim num">Scene</td><td>${i ? '<button type="button" class="icon" data-do="delpart" title="Join with the scene above" aria-label="Join with the scene above">×</button>' : ''}</td></tr>`
const line = (l, film) => { const st = P().story?.data; return `<tr ${l.length > 2 ? `data-more="${esc(JSON.stringify(l[2]))}"` : ''}><td>${film ? '<button type="button" class="text cut" data-do="addpart">New scene from here</button>' : ''}<textarea rows="1" aria-label="Line" ${l[0].trim() ? '' : 'placeholder="Silence, nobody speaks"'}>${esc(l[0])}</textarea>${st ? shotList(l, setup) : ''}</td><td><input type="number" min="0" max="60" step="0.1" value="${esc(l[1])}" aria-label="Pause after this line">${st ? beatPick(l, st, setup) : ''}</td><td><button type="button" class="icon" data-do="delline" aria-label="Remove this line">×</button></td></tr>` }

// ---- right side
function panel() {
  const p = P(), n = p.notes.filter(i => i.status !== 'closed').length
  put('#tabs', [['details', 'Properties'], ['notes', 'Comments' + (n ? ` (${n})` : '')], ['log', 'Log']].map(([k, t]) => `<button role="tab" aria-selected="${ui.tab === k}" class="${ui.tab === k ? 'on' : ''}" data-do="tab" data-id="${k}">${t}</button>`).join(''))
  if (ui.shownTab !== ui.tab) { shown.delete('#tab'); $('#tab').innerHTML = ''; ui.shownTab = ui.tab }
  ;({ notes: notesTab, details, log })[ui.tab](p)
}
function notesTab(p) {
  const old = $('#note'), text = draftOf()
  const draft = p.notes.filter(i => i.status === 'draft').length, list = [...p.notes].sort((a, b) => (a.status === 'closed') - (b.status === 'closed') || b.made - a.made)
  const h = `<div id="write"><textarea id="note" rows="3" aria-label="New note" placeholder="What should change?"></textarea><div class="row" style="margin-top:7px"><button data-do="note">Add comment</button><button class="text num" id="noteat" data-do="whole" title="Click to switch between this moment and the whole step"></button><span class="grow"></span>${draft ? `<button class="main" data-do="send">Send ${draft} to Claude</button>` : ''}</div></div>
  ${p.notes.some(i => i.status === 'open') && !p.listening && !p.notes.some(i => i.status === 'working') ? `<div class="warn">Claude is not listening right now, your comment waits. To start, type in the terminal:<br><button class="text" data-do="copy" data-id="Work on my feedback for ${esc(p.id)}" title="Copy">Work on my feedback for ${esc(p.id)}</button></div>` : p.listening ? '<div class="dim">Claude is listening and starts as soon as you send something.</div>' : ''}
  ${list.map(i => `<div class="note ${i.status}"><div class="who">${i.frame != null ? `<button class="text num" data-do="jump" data-id="${i.id}">${code(i.frame, [...p.steps.flatMap(s => [s.result, ...s.older])].find(r => r?.key === i.result))}</button>` : ''}<span>${esc(setup?.steps[i.step] || i.step)}${i.shot ? `, ${esc(shotName(i.shot))}` : ''}</span><span class="grow"></span><span class="${{ draft: 'warn', answered: 'ok' }[i.status] || ''}">${NOTE[i.status]}</span></div><p>${esc(i.text)}</p>${i.replies.map(r => `<div class="reply"><span class="dim">${r.who === 'you' ? 'You' : 'Claude'}${r.version ? `, version ${r.version}` : ''}</span><br>${esc(r.text)}</div>`).join('')}${i.status === 'closed' ? `<button class="text" data-do="nstatus" data-id="${i.id}" data-to="draft">Open again</button>` : i.status === 'answered' ? `<div class="row" style="margin-top:8px"><button data-do="nstatus" data-id="${i.id}" data-to="closed">Good</button><button data-do="nreply" data-id="${i.id}">Not yet</button></div>` : ''}${i.status !== 'answered' ? ` <button class="text" data-do="ndelete" data-id="${i.id}">Delete</button>` : ''}</div>`).join('')}`
  put('#tab', h); if (!old || ui.noteFor !== draftKey()) { ui.noteFor = draftKey(); $('#note').value = text } noteAt()
}
function details(p) {
  if (p.story && READ.includes(ui.step)) { const t = setup.types[p.story.data.type], h = ui.step === 'story' ? p.story.hints : p.script_hints || []; return void put('#tab', `<div class="stack"><h3>${h.length ? 'Worth a look' : 'Nothing stands out'}</h3>${h.length ? `<ul class="plain hints">${h.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : `<p class="dim">That says nothing about whether it is good. Read it aloud.</p>`}</div><div class="stack"><h3>Ask yourself</h3><ul class="plain">${t.ask.map(x => `<li>${esc(x)}</li>`).join('')}</ul></div>`) }
  const r = viewed(), list = (t, a) => a?.length ? `<div class="stack"><h3>${t}</h3><ul class="plain">${a.map(x => `<li>${esc(x)}</li>`).join('')}</ul></div>` : ''
  put('#tab', r ? `<div><h3 style="margin-bottom:6px">${esc(step().label)}</h3>${table([['Made', when(r.made)], ['From version', r.version], ['Took', span(r.seconds)], ['Picture', r.size ? `${r.size[0]} × ${r.size[1]}` : null], ['Engine', ENGINE[r.engine]], ['Per frame', r.rate ? `${r.rate.toFixed(2)} s` : null], ['Final would take', r.estimate ? `about ${span(r.estimate)}` : null], ['File', r.bytes ? size(r.bytes) : null], ['Cuts on the beat', r.beat ? (r.beat.ok ? 'yes' : 'no') : null]])}</div>${list('Warnings', r.warnings)}${r.beat ? `<div class="stack"><h3>Beat, measured in the video</h3><pre>${esc(r.beat.lines.join('\n'))}</pre></div>` : ''}${list('Checks', r.checks)}${r.shots?.length ? `<div class="stack"><h3>Shots</h3>${table(r.shots.map(s => [shotName(s.name), `${code(s.first, r)}<span class="len">${((s.last - s.first + 1) / r.fps).toFixed(1)} s</span>`, 1]))}</div>` : ''}` : `<p class="dim">${esc(step().about)}. Nothing made yet.</p>`)
}
const changes = files => { const n = [...new Set(files.map(f => { const x = f.split('/').pop(); return { 'reel.json': 'Settings', 'script.json': 'Text', 'facts.md': 'Sources', 'board.py': 'Storyboard' }[x] || (f.startsWith('scenes/') ? 'Scenes' : x) }))]; return n.slice(0, 3).join(', ') + (n.length > 3 ? ` +${n.length - 3}` : '') }
function history_() {
  const p = P()
  put('#history', [...p.versions].reverse().map(v => `<div class="hist ${v.n === p.head ? 'on' : ''}"><span class="dim num">${v.n}</span><span class="name" title="${esc(v.changed.join('\n'))}">${esc(v.note || (v.changed.length ? changes(v.changed) : 'First version'))}${v.n === p.head && p.unsaved ? ' (changed since)' : ''}</span><span class="dim num">${when(v.made)}</span><span class="row" style="gap:0;flex-wrap:nowrap">${icon('pen', 'rename', 'Name this version', `data-id="${v.n}"`)}${v.n !== p.head || p.unsaved ? icon('undo', 'restore', 'Go back to this version', `data-id="${v.n}"`) : ''}</span>${v.results.length ? `<span class="what">${v.results.map(r => `<button class="text" data-do="show" data-id="${r.key}" data-step="${r.step}">${esc(setup?.steps[r.step])}</button>${r.approved ? ' ✓' : ''}`).join(', ')}</span>` : ''}</div>`).join('') || '<p class="dim" style="padding:9px 12px">Every result saves a version here.</p>')
  const at = `${p.id}/${p.head}/${p.versions.length}`; if (ui.histAt !== at) { ui.histAt = at; const e = $('#history'), on = $('#history .on'); if (on) e.scrollTop = on.offsetTop - e.offsetTop - e.clientHeight + on.offsetHeight + 30 }   // like in Photoshop the newest is at the bottom
}
const value = (s, v) => s.type === 'bool' ? `<input type="checkbox" id="set-${s.key}" name="${s.key}" ${v ? 'checked' : ''}>` : s.type === 'choice' ? `<select id="set-${s.key}" name="${s.key}">${s.choices.map(c => `<option ${c === v ? 'selected' : ''}>${esc(c)}</option>`).join('')}</select>` : s.type === 'int' ? `<input id="set-${s.key}" type="number" name="${s.key}" min="${s.min}" max="${s.max}" step="${s.even ? 2 : 1}" value="${esc(v)}">` : `<input id="set-${s.key}" name="${s.key}" value="${esc(v)}" maxlength="500">`
function form(values, scope, own = {}) {
  const car = s => { const v = setup.kinds.car[s.key]; return scope === 'global' && v !== undefined && !(s.key in (S.defaults_own || {})) ? ` Car reels: ${v}, unless you change it here.` : '' }
  const groups = {}; for (const s of setup.schema) if (scope === 'global' || s.scope !== 'global') (groups[s.group] ||= []).push(s)
  return `<div class="sets">${Object.entries(groups).map(([g, items]) => `<section><h3>${g}</h3>${g === 'Picture' ? `<div class="field"><label for="preset">Format</label><select class="preset" id="preset"><option value="">Own size</option>${setup.presets.map(q => `<option value="${q.width}x${q.height}" ${q.width === values.width && q.height === values.height ? 'selected' : ''}>${esc(q.name)}</option>`).join('')}</select></div>` : ''}${items.map(s => `<div class="field"><label for="set-${s.key}" class="${s.key in own ? 'own' : ''}">${esc(s.label)}${s.unit ? `, ${s.unit}` : ''}</label>${value(s, values[s.key])}${s.help || s.key in own || car(s) ? `<small>${esc((s.help || '') + car(s))}${s.key in own ? ` <button type="button" class="text" data-do="unset" data-id="${s.key}">Use the default</button>` : ''}</small>` : ''}</div>`).join('')}</section>`).join('')}</div>`
}
function space() {
  const st = storage, sum = st?.frames.filter(f => !f.current && !f.busy) || [], b = sum.reduce((a, f) => a + f.bytes, 0)
  return st ? `<p class="num dim">This video uses ${size(st.total)}: ${size(st.frames.reduce((a, f) => a + f.bytes, 0))} single frames, ${size(st.cache)} scene files, ${size(st.results)} results. ${sum.length ? '' : 'There are no outdated frames to delete.'}</p>${sum.length ? `<div><button type="button" data-do="clean">Delete ${size(b)} of outdated frames</button></div>` : ''}` : '<p class="dim">Measuring the space on the disk…</p>'
}
async function settings() {
  setup = await get('/api/setup'); const p = P(), id = p.id, d = dialog(`<form id="settings"><div class="row"><h2>Image Size and Quality</h2><span class="grow"></span><button type="button" data-do="defaults">Preferences for all videos…</button></div><p class="dim">Saved as you change them. A dot marks what differs from your defaults.</p>${form(p.settings, 'video', p.own_settings)}<div id="space" class="stack">${space()}</div><div class="row"><span class="grow"></span><button type="button" class="main" data-x>Done</button></div></form>`, 'wide')
  d.querySelector('[data-x]').onclick = close; try { storage = await get(`/api/storage?project=${id}`); if ($('#space')) $('#space').innerHTML = space() } catch (e) { toast(e.message, true) }
}
function scenesPanel(p) {
  const on = p.kind === 'film' && ui.g3 === 'scenes'; put('#tabs3', (p.kind === 'film' ? [['steps', 'Steps'], ['scenes', `Scenes (${p.scenes.length})`]] : [['steps', 'Steps']]).map(([k, t]) => p.kind === 'film' ? `<button role="tab" aria-selected="${on === (k === 'scenes')}" class="${on === (k === 'scenes') ? 'on' : ''}" data-do="g3" data-id="${k}">${t}</button>` : `<span class="on">${t}</span>`).join(''))
  $('#steps').hidden = $('#foot').hidden = on; $('#scenes').hidden = !on; if (!on) return
  const r = p.steps.find(s => s.id === 'board')?.result
  put('#scenes', p.scenes.map((v, i) => { const t = r?.scenes.find(s => v.id.endsWith('--' + s.id)), card = t && r.shots.find(c => c.scene === t.id), j = S.jobs.find(j => j.project === v.id); return `<button class="step" data-do="open" data-id="${esc(v.id)}"><span class="mark num">${i + 1}</span><span class="pic">${v.poster ? `<img src="/media/${esc(v.id)}/results/${esc(v.poster)}" alt="">` : card ? `<img src="${media(r, card.file)}" alt="">` : ''}</span><span>${esc(v.title)}</span><small class="num">${j ? 'Rendering' : v.notes ? `${v.notes} answered` : v.poster ? 'Has pictures' : 'Not built yet'}${t ? `, ${span((t.last - t.first + 1) / r.fps)}` : ''}</small></button>` }).join(''))
}
async function log(p) {
  const j = p.jobs.find(j => j.id === ui.log.job) || jobOf(ui.step) || p.jobs.find(j => j.step === ui.step) || p.jobs[0]
  if (!j) return put('#tab', '<p class="dim">No jobs yet.</p>')
  if (put('#tab', `<select id="pickjob" aria-label="Job">${p.jobs.map(x => `<option value="${x.id}" ${x.id === j.id ? 'selected' : ''}>${esc(x.label)} · ${when(x.created)} · ${x.status}</option>`).join('')}</select><pre id="log" tabindex="0"></pre>`)) $('#log').textContent = ui.log.text
  if (ui.log.shown !== j.id) Object.assign(ui.log, { shown: j.id, at: 0, text: '' })
  if (ui.log.busy) return; ui.log.busy = true
  try { const d = await get(`/api/log?job=${j.id}&from=${ui.log.at}`, true); if (ui.log.shown === j.id) { ui.log.at = d.at; ui.log.text = (ui.log.text + d.text).slice(-300000); const e = $('#log'), b = $('#tab'); if (e && (d.text || !e.textContent)) { const end = b.scrollHeight - b.scrollTop - b.clientHeight < 60; e.textContent = ui.log.text || 'This job printed nothing.'; if (end) b.scrollTop = b.scrollHeight } } } catch { } finally { ui.log.busy = false }
}
function status() {
  const y = S.system || {}, g = y.gpu, gb = b => (b / 2 ** 30).toFixed(0), jobs = S.jobs || []
  put('#status', jobs.map(j => { const pc = overall(j), fr = j.phase?.startsWith('frames') && j.frames; return `<span class="job"><button class="text" style="text-decoration:none" data-do="open" data-id="${esc(j.project)}" data-step="${j.step}">${esc(j.title)}, ${esc(j.label.toLowerCase())}</button>${onStage(j) || j.status !== 'running' ? '' : line_(pc, j.status === 'running' && !fr)}<span class="dim">${j.status !== 'running' ? esc(j.waiting || 'Starting') : fr ? `${fr.done} of ${fr.total}${j.eta != null ? `, about ${span(j.eta)} left` : ''}` : esc(j.phases?.find(x => x.id === j.phase)?.label || '')}</span></span>` }).join('') + `<span class="pc">${!jobs.length && y.foreign?.length ? '<span class="warn">Another render is running on this PC</span>' : ''}${g ? `<span title="${esc(g.name)}">GPU ${g.use ?? '?'}%${g.temp ? `, ${Math.round(g.temp)} °C` : ''}</span><span>Video memory ${(g.mem / 1024).toFixed(1)} of ${Math.round(g.mem_total / 1024)} GB</span>` : ''}${y.cpu != null ? `<span>CPU ${y.cpu}%</span>` : ''}${y.ram ? `<span>Memory ${gb(y.ram.used)} of ${gb(y.ram.total)} GB</span>` : ''}${y.disk ? `<span>${size(y.disk.free)} free</span>` : ''}</span>`)
}

// ---- dialogs
function dialog(html, cls = '') { const d = $('#dialog'); d.className = cls; d.innerHTML = html; if (!d.open) { d.showModal(); raise() } return d }
const close = () => $('#dialog').close()
const ask = (title, text, yes, no = 'Cancel', field = null) => new Promise(done => { const d = dialog(`<form method="dialog" class="stack"><h2>${esc(title)}</h2>${text ? `<p>${esc(text)}</p>` : ''}${field != null ? `<input name="v" value="${esc(field)}" maxlength="200" aria-label="${esc(title)}">` : ''}<div class="row"><span class="grow"></span><button value="">${esc(no)}</button><button class="main" value="yes">${esc(yes)}</button></div></form>`); d.returnValue = ''; if (field != null) { d.querySelector('input').focus(); d.querySelector('input').onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); d.close('yes') } } } d.onclose = () => { d.onclose = null; done(d.returnValue === 'yes' ? field != null ? d.querySelector('input').value : true : null) } })
function newVideo(from) {
  const types = Object.entries(setup.types).map(([k, t]) => `<option value="${k}">${esc(t.label)}: ${esc(t.for)}</option>`).join('').replace(/<option value="reel">.*?<\/option>/, '')
  const d = dialog(`<form class="stack"><h2>${from ? "Duplicate" : "New video"}</h2><label class="up">Title<input name="title" required maxlength="200" style="width:100%"></label><label class="up">Folder name<input name="id" required pattern="[A-Za-z0-9][A-Za-z0-9_\\-]*" maxlength="64" style="width:100%"></label><label class="up">What should it be?<select name="from" style="width:100%"><optgroup label="With a script">${types}</optgroup><optgroup label="Cut to music"><option value="car:">Car reel: a black RS6 in the snow</option><option value="reel:">Music reel: three cubes, small and quick to start from</option></optgroup>${S.projects.some(p => p.kind !== 'broken') ? `<optgroup label="Copy of">${S.projects.filter(p => p.kind !== 'broken').map(p => `<option value="copy:${esc(p.id)}">${esc(p.title)}</option>`).join('')}</optgroup>` : ''}</select></label><div class="row" id="written" style="gap:20px"><label class="up">Length<select name="seconds"></select></label><label class="up">Shape<select name="shape"><option value="wide">Wide, 16:9</option><option value="tall">Upright, 9:16</option></select></label><label class="row" style="align-self:end;min-height:24px"><input type="checkbox" name="voice" checked> With a voice</label></div><label class="up" id="drawn">Drawn with<select name="engine" style="width:100%"><option value="three">three.js: simple, drawn look, quick</option><option value="blender">Blender: real light and materials, slow</option><option value="unreal">Unreal: real materials, quicker, loses fog and some lights</option></select></label><p class="dim" id="whatnext"></p><div class="row"><span class="grow"></span><button type="button" data-x>Cancel</button><button class="main">Create</button></div></form>`), f = d.querySelector('form').elements
  let own = false; f.id.oninput = () => { own = true }; f.title.oninput = () => { if (!own) f.id.value = `${String(Math.max(0, ...S.projects.map(p => parseInt(p.id) || 0)) + 1).padStart(2, '0')}_${f.title.value.toLowerCase().normalize('NFKD').replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '')}`.slice(0, 64) }
  const pick = () => { const t = setup.types[f.from.value]; $('#written').hidden = $('#drawn').hidden = !t; if (t) { const now = +f.seconds.value || 120; f.seconds.innerHTML = lengths(Math.min(t.seconds[1], Math.max(t.seconds[0], now)), t.seconds) } $('#whatnext').textContent = t ? 'First you decide what happens in it, then the text, then the pictures.' : f.from.value.startsWith('copy') ? '' : 'Claude then changes the scene to what you want.' }
  f.engine.value = S.defaults.engine; f.from.onchange = pick; f.seconds.onchange = () => { f.shape.value = +f.seconds.value > 60 ? 'wide' : 'tall' }; d.querySelector('[data-x]').onclick = close; if (from) { f.from.value = 'copy:' + from; f.title.value = `${S.projects.find(p => p.id === from)?.title || from} copy`; f.title.oninput() } pick(); f.title.focus(); f.title.select()
  d.querySelector('form').onsubmit = async e => {
    e.preventDefault(); const [a, src] = f.from.value.split(':'), t = setup.types[a], secs = +f.seconds.value, kind = t ? secs > 60 ? 'film' : 'explainer' : a, tall = f.shape.value === 'tall'
    const r = await act('create', { id: f.id.value, title: f.title.value, kind, source: a === 'copy' ? src : null, voice: !t || f.voice.checked, ...(t ? { type: a, seconds: secs } : a === 'copy' ? {} : { type: 'reel', seconds: 20 }) }); if (!r) return
    const own_ = { ...(t && tall !== (kind === 'explainer') ? tall ? { width: 1080, height: 1920 } : { width: 1920, height: 1080 } : {}), ...(t && f.engine.value !== S.defaults.engine ? { engine: f.engine.value } : {}) }
    if (Object.keys(own_).length) await act('settings', { project: r.id, values: own_ })
    close(); open(r.id)
  }
}
async function edit() {
  setup = await get('/api/setup'); const p = P(), m = p.music || {}, off = ['stills', 'preview', 'test'].filter(s => p.steps.some(x => x.id === s) || p.skipped.includes(s))
  const d = dialog(`<form class="stack"><h2>Song and steps</h2><label class="up">Title<input name="title" value="${esc(p.title)}" required maxlength="200" style="width:100%"></label><label class="up">Song<select name="song" style="width:100%">${[...new Set([m.file, ...setup.songs])].filter(Boolean).map(s => `<option ${s === m.file ? 'selected' : ''}>${esc(s)}</option>`).join('')}</select></label><label class="up">Add a song from this PC<input type="file" accept=".wav,.mp3,.flac,.m4a,.ogg,.aac"></label><progress hidden max="1" style="width:100%"></progress>${p.kind === 'car' ? `<label class="up">Tempo, BPM<input type="number" name="bpm" min="40" max="300" step="0.01" value="${esc(m.bpm ?? '')}"></label><p class="dim">The cuts in the script were placed for one song. After a new song, let Claude measure it and move them.</p>` : `<label class="row"><input type="checkbox" name="voice" ${p.voice ? 'checked' : ''}> Voice and captions</label>`}${p.plate ? `<div class="row"><label>Plate <input name="p0" value="${esc(p.plate[0])}" size="2" maxlength="2" pattern="[A-Z]{2}"></label><input name="p1" aria-label="Plate number" value="${esc(p.plate[1])}" size="6" maxlength="6" pattern="\\d{1,6}"></div>` : ''}<div class="stack" style="gap:6px"><h3>Optional steps</h3>${off.map(s => `<label class="row"><input type="checkbox" data-step="${s}" ${p.skipped.includes(s) ? '' : 'checked'}> ${setup.steps[s]}</label>`).join('')}</div><div class="row"><span class="grow"></span><button type="button" data-x>Cancel</button><button class="main">Save</button></div></form>`), f = d.querySelector('form').elements
  d.querySelector('[data-x]').onclick = close; const file = d.querySelector('[type=file]'); file.onchange = async () => { const r = await upload(file.files[0], null, d.querySelector('progress')); if (r) { f.song.add(new Option(r.path, r.path, true, true)); toast('Song added') } }
  d.querySelector('form').onsubmit = async e => { e.preventDefault(); const b = { title: f.title.value, skip: off.filter(s => !d.querySelector(`[data-step=${s}]`).checked) }; if (f.song.value && f.song.value !== m.file) b.song = f.song.value; if (f.bpm && +f.bpm.value !== (m.bpm || 0)) b.bpm = f.bpm.value ? +f.bpm.value : null; if (f.voice) b.voice = f.voice.checked; if (f.p0) b.plate = [f.p0.value, f.p1.value]; if (await act('video', b)) close() }
}
async function upload(file, path, bar) {
  if (file) await back()
  return new Promise(done => { if (!file) return done(null); const x = new XMLHttpRequest(), q = new URLSearchParams({ project: ui.project, name: file.name, ...(path ? { path } : {}) }); x.open('POST', '/api/upload?' + q); if (bar) { bar.hidden = false; x.upload.onprogress = e => { bar.value = e.loaded / e.total } } x.onload = () => { if (bar) bar.hidden = true; let d = {}; try { d = JSON.parse(x.responseText) } catch { } if (x.status === 200) done(d); else { toast(d.error || 'The upload failed.', true); done(null) } }; x.onerror = () => { toast('The upload failed. Is a file with this name already there?', true); done(null) }; x.send(file) })
}
function needs() {
  const p = P(), fetchable = p.needs.filter(n => !n.ok && n.fetch), d = dialog(`<div class="stack"><h2>Files this video needs</h2>${p.needs.map((n, i) => `<div class="need"><div class="row"><b>${n.ok ? '✓' : '✕'} ${esc(n.what || n.path)}</b><span class="grow"></span>${!n.ok && !n.fetch ? `<input type="file" data-i="${i}" aria-label="Choose the file for ${esc(n.what)}">` : ''}</div><p class="dim">${esc(n.path)}</p>${n.ok ? '' : `<p>${esc(n.how || '')}${n.url ? ` <a target="_blank" rel="noreferrer noopener" href="${esc(n.url)}">Open the page</a>` : ''}</p>`}</div>`).join('')}${fetchable.length ? `<p>${fetchable.length} of them are free files from Poly Haven (CC0). To download them, type in a terminal in the project folder:</p><pre>python3 scripts/ph_get.py ${esc(fetchable.map(n => n.fetch).join(' '))}</pre>` : ''}<progress hidden max="1" style="width:100%"></progress><div class="row"><span class="grow"></span><button data-x>Close</button></div></div>`)
  d.querySelector('[data-x]').onclick = close; d.querySelectorAll('[type=file]').forEach(f => { f.onchange = async () => { if (await upload(f.files[0], p.needs[f.dataset.i].path, d.querySelector('progress'))) { toast('Added'); close() } } })
}
function keys() { dialog(`<div class="stack"><h2>Keyboard Shortcuts</h2>${table([['Select, note, hand, zoom', 'V, N, H, Z'], ['Play or pause', 'Space'], ['One frame or shot back, forward', '← →'], ['First frame', 'Home'], ['All shots', 'Esc'], ['Zoom', `${K('Ctrl++')}, ${K('Ctrl+-')}, or ${K('Ctrl+')} and mouse wheel`], ['Fit on screen, 100%', `${K('Ctrl+0')}, ${K('Ctrl+1')}`], ['Save version', K('Ctrl+S')], ['Step backward, forward', `${K('Ctrl+Z')}, ${K('Ctrl+Shift+Z')}`], ['Image size and quality', K('Ctrl+Alt+I')], ['Preferences', K('Ctrl+K')]])}<div class="row"><span class="grow"></span><button class="main" data-x>OK</button></div></div>`).querySelector('[data-x]').onclick = close }
function help() { dialog(`<div class="stack"><h2>How It Works</h2><p>Go through the steps on the lower right, from top to bottom. Render one, look at it, then approve it or write what should change.</p><p>Take the Note tool (N) and click into the picture to point at something. “Send to Claude” hands your comments to Claude in the terminal.</p><p>History keeps every state. Going back never deletes anything, and what is there now is saved first.</p><p>Renders keep running when you close this page.</p><div class="row"><span class="grow"></span><button class="main" data-x>OK</button></div></div>`).querySelector('[data-x]').onclick = close }
async function defaults() {
  setup = await get('/api/setup'); const v = S.defaults, d = dialog(`<form id="defaults"><h2>Preferences</h2><p class="dim">A video can have its own values. ${setup.tools.blender ? `Blender ${setup.tools.blender}.` : 'Blender is missing, run ./setup.sh.'}</p>${form(v, 'global').replaceAll('id="set-', 'id="all-').replaceAll('for="set-', 'for="all-')}<div class="row"><span class="grow"></span><button type="button" data-x>Cancel</button><button class="main">Save</button></div></form>`, 'wide'), f = d.querySelector('form')
  d.querySelector('[data-x]').onclick = close; f.onsubmit = async e => { e.preventDefault(); const out = {}; for (const s of setup.schema) { const x = read(f.elements[s.key], s); if (x !== v[s.key]) out[s.key] = x } if (!Object.keys(out).length || await act('defaults', { values: out })) close() }
}
const read = (e, s) => s.type === 'bool' ? e.checked : s.type === 'int' ? e.value === '' ? null : +e.value : s.type === 'choice' && typeof s.choices[0] === 'number' ? +e.value : e.value

// ---- what buttons do
const DO = {
  open: b => { if (b.dataset.id === ui.project) { if (b.dataset.step) DO.step({ dataset: { id: b.dataset.step } }) } else open(b.dataset.id, b.dataset.step) },
  step: b => { if (ui.dirty && !confirmLeave()) return; Object.assign(ui, { step: b.dataset.id, result: null, compare: null, pic: null, pin: null, atFrame: null, whole: false, dirty: false, hashAt: null, zoom: 0 }); ui.log.job = null; draw(); $('#viewer').scrollTop = 0 },
  tab: b => { ui.tab = b.dataset.id; draw() }, g3: b => { ui.g3 = b.dataset.id; draw() },
  home: () => open(''), new: () => newVideo(), duplicate: () => newVideo(ui.project), forward: b => DO.restore(b, null, true), edit, needs, defaults, settings, keys, help, myvoice: () => openVoice(dialog, api, get),
  closedoc: b => { const id = b.dataset.id, i = ui.open.indexOf(id); if (id === ui.project) { if (ui.dirty && !confirmLeave()) return; ui.dirty = false } ui.open = ui.open.filter(x => x !== id); id === ui.project ? open(ui.open[Math.max(0, i - 1)] || '') : draw() },
  tool: b => { ui.tool = b.dataset.id; draw() }, win: b => { ui.hide[b.dataset.id] = !ui.hide[b.dataset.id]; draw() }, zoomin: () => zin(), zoomout: () => zout(), fit: () => zoom(0), full: () => zoom(1),
  play: () => { const a = $('#v1'); a.paused ? a.play().catch(() => toast('Click into the page once, then the browser allows playing.')) : a.pause() }, start: () => { $('#v1').currentTime = 0 }, sound: () => { const a = $('#v1'); ui.muted = a.muted = !a.muted },
  sheet: () => { ui.pic = ui.pin = null; draw() }, pic: b => { ui.pic = b.dataset.id; ui.pin = null; draw(); $('.film .on')?.scrollIntoView({ block: 'nearest', inline: 'nearest' }) }, turn: b => { const f = viewed().files, n = f[f.indexOf(ui.pic) + +b.dataset.id]; if (n) DO.pic({ dataset: { id: n } }) },
  comment: () => { ui.hide.g1 = false; ui.tab = 'notes'; draw(); $('#note').focus() }, runstep: b => { DO.step(b); if (ui.step === b.dataset.id) DO.run() },
  download: () => { const r = viewed(), a = document.createElement('a'); a.href = media(r, video(r), '&download=1'); a.click() },
  run: async () => { const s = step(); if (s.result && !await ask('Make it again?', `Nothing changed since the last time, so the result will look the same.`, 'Make it again')) return; if (window.Notification?.permission === 'default') Notification.requestPermission(); if (s.id === 'final' && !s.result && !await ask('Render the final?', s.estimate ? `From your test frames this takes about ${span(s.estimate)}. You can stop and continue at any time.` : `${P().steps.some(x => x.id === 'test') ? 'There is no measured time yet. Test frames would tell you how long it takes.' : 'There is no measured time yet. The time left shows up after the first pictures.'} You can stop and continue at any time.`, 'Start')) return; if (await act('run', { step: s.id, fresh: !!s.result })) ui.result = null },
  stop: async b => { if (await act('stop', { job: b.dataset.id })) toast('Stopping. Finished frames are kept.') },
  go: b => act('go', { job: b.dataset.id }),
  approve: async b => { const s = step(); if (ui.dirty) return toast('Save your text first.', true); await act('approve', { step: s.id, key: s.key, on: !!b.dataset.on }) },
  hear: b => { const a = $('#v1'); a.currentTime = +b.dataset.id; a.play() },
  line: b => {                                                             // back first goes to the start of this line, like in a music player
    const a = $('#v1'), d = +b.dataset.id, q = ui.step === 'board' && viewed(), S = q ? q.shots.map(s => (s.first - 1) / q.fps + .01) : [...document.querySelectorAll('.said button')].map(x => +x.dataset.id), t = a.currentTime
    a.currentTime = !S.length ? Math.max(0, Math.min(a.duration || 0, t + 5 * d)) : d > 0 ? S.find(x => x > t + .05) ?? t : S.findLast(x => x < t - .7) ?? 0
  },
  frame: b => { const a = $('#v1'), r = viewed(); a.pause(); ui.pin = null; a.currentTime = Math.max(0, (Math.floor(a.currentTime * r.fps + .01) + +b.dataset.id + .5) / r.fps) },
  whole: () => { ui.whole = !ui.whole; if (ui.whole) ui.pin = null; draw(); noteAt() },
  mark: () => { ui.whole = false; $('#v1').pause(); DO.comment(); toast(`Your comment goes to ${code(frameNow(), viewed())}`); ui.atFrame = frameNow() },
  note: async () => { const t = $('#note').value, r = jobOf(ui.step) && !ui.result ? null : viewed(), f = noteFrame(); if (await act('note', { step: ui.step, text: t, result: r?.key || null, ...(f != null ? { frame: f, x: ui.pin?.[0], y: ui.pin?.[1] } : {}) })) { keepDraft(''); ui.pin = ui.atFrame = null; ui.whole = false; $('#note').value = ''; draw() } },
  send: async () => { const on = P().listening; if (await act('notes_send')) toast(sent(on)) },
  copy: async b => { await navigator.clipboard.writeText(b.dataset.id); toast('Copied') },
  nstatus: b => act('note_status', { id: b.dataset.id, status: b.dataset.to }), ndelete: async b => { const n = P().notes.find(i => i.id === b.dataset.id); if (n?.status === 'draft' || await ask('Delete this comment?', n.status === 'closed' ? 'Its answers are deleted too.' : 'Claude may already be working on it.', 'Delete')) act('note_delete', { id: b.dataset.id }) },
  deletevideo: async () => { const p = P(); if (await ask(`Delete “${p.title}”?`, 'The whole video with its scripts, versions and results moves to .studio/trash in the project folder. It stays there until you empty that folder yourself.', 'Delete')) { const r = await act('delete'); if (r) { ui.dirty = false; ui.open = ui.open.filter(x => x !== p.id); open(ui.open[0] || ''); toast(`Moved to ${r.where}`) } } },
  nreply: async b => { const t = await ask('What is still not right?', '', 'Send', 'Cancel', ''); if (!t) return; const on = P().listening; if (await act('note_reply', { id: b.dataset.id, text: t })) toast(sent(on)) },
  jump: b => { if (ui.dirty && !confirmLeave()) return; ui.dirty = false; const n = P().notes.find(i => i.id === b.dataset.id); Object.assign(ui, { step: n.step, result: n.result, compare: null }); draw(); const r = viewed(); if (!r || r.key !== n.result) return toast('This result was deleted.'); const a = $('#v1'); if (a) { const go = () => { a.currentTime = (n.frame - (r.shots?.[0]?.first || 1) + .5) / (r.fps || P().settings.fps) }; a.readyState ? go() : a.addEventListener('loadedmetadata', go, { once: true }) } else { ui.pic = r.files.find(f => parseInt(f) === n.frame) || null; draw() } },
  show: b => { if (ui.dirty && !confirmLeave()) return; ui.dirty = false; Object.assign(ui, { step: b.dataset.step, result: b.dataset.id, compare: null }); draw() },
  saveversion: async () => { if (ui.dirty && !await save()) return; const t = await ask('Save as version', 'A name helps you find it again.', 'Save', 'Cancel', ''); if (t != null) { const r = await act('save_version', { note: t }); if (r) toast(`This is version ${r.n}`) } },
  rename: async b => { const v = P().versions.find(v => v.n == b.dataset.id), t = await ask(`Name of version ${v.n}`, '', 'Save', 'Cancel', v.note || ''); if (t != null) act('name_version', { n: v.n, note: t }) },
  restore: async (b, _, redo) => { if (ui.dirty && !confirmLeave()) return; if (await ask(`Go back to version ${b.dataset.id}?`, 'Scripts, text and settings of this video become what they were then. What you have now is saved as a version first, so you can return to it.', 'Go back')) { const r = await act('restore', { n: +b.dataset.id }); if (r) { Object.assign(ui, { result: null, compare: null, dirty: false }); const id = ui.project, was = (ui.ahead ||= Object.create(null))[id], n = +b.dataset.id; ui.ahead[id] = { from: n, to: redo ? was.to.slice(0, -1) : [...(was?.from === r.saved ? was.to : []), r.saved] }; toast(`Version ${n} is back. Before that you were at version ${r.saved}.`) } } },
  clean: async () => { const names = storage.frames.filter(f => !f.current && !f.busy).map(f => f.name), b = storage.frames.filter(f => names.includes(f.name)).reduce((a, f) => a + f.bytes, 0); if (await ask(`Delete ${size(b)} of outdated frames?`, 'Finished videos and pictures stay.', 'Delete')) { const r = await act('clean', { names }); if (r) toast(`${size(r.freed)} freed`) } },
  unset: async b => { if (await act('settings', { values: { [b.dataset.id]: null } })) setTimeout(settings, 1200) }, folder: () => act('open_folder'),
  log: b => { ui.log.job = b.dataset.id; ui.tab = 'log'; draw() },
  addpart: b => { const r = b.closest('tr'); if (r.previousElementSibling?.classList.contains('part')) return toast('A scene starts here already.'); r.insertAdjacentHTML('beforebegin', heading({ title: '' }, 1)); changed(); r.previousElementSibling.querySelector('input').focus() }, delpart: b => { b.closest('tr').remove(); changed() },
  tofilm: async () => { const p = P(); if (ui.dirty) return toast('Save your text first.', true); if (await ask('Turn this video into a film?', 'The text stays in one place, but it is divided into scenes. Every scene gets its own pictures, comments and versions. What you have now is saved in History first.', 'Turn into a film') && await act('to_film')) { ui.step = 'script'; shown.delete('#viewer'); draw() } },
  addshot: b => { b.insertAdjacentHTML('beforebegin', shotRow({}, setup, !b.previousElementSibling)); b.textContent = 'Add shot'; b.previousElementSibling.querySelector('textarea').focus(); changed() }, delshot: b => { b.closest('.shot').remove(); changed() },
  fine: b => { b.closest('.shot').classList.toggle('open') },
  addsilence: () => { const last = document.activeElement?.closest?.('#script .lines tbody tr:not(.part)') || ui.lastRow, h = line(['', 1.5, {}], P().kind === 'film'); last?.isConnected ? last.insertAdjacentHTML('afterend', h) : $('#script tbody').insertAdjacentHTML('beforeend', h); changed() },
  idea: b => { $('#story [name=idea]').value = P().story.data.ideas[b.dataset.id]; changed() },
  fill: async () => { if (ui.dirty && !await save()) return; const p = P(), story = ui.step === 'story', on = p.listening; if (!await ask(story ? 'Let Claude fill it in?' : 'Let Claude write the script?', story ? 'Claude suggests three ideas and fills in what is empty. What you wrote stays.' : 'Claude writes the text with pictures, cuts and sounds from your story. The text that is there now is saved in History first.', 'Send to Claude')) return; if (await act('note', { step: ui.step, text: story ? 'Please fill in the story: suggest three different ideas, answer what is still open and write the beats. Keep what I wrote.' : 'Please write the script from the story, with pictures, cuts, sounds and silences.', result: null }) && await act('notes_send')) toast(sent(on)) },
  storyon: async () => { const p = P(), d = p.kind === 'car' ? { type: 'reel', seconds: 20 } : { type: 'story', seconds: 120 }; if (await act('story', { data: { ...d, brief: {}, ideas: [], idea: '', beats: [] }, hash: '-' })) { ui.step = 'story'; toast('This video now begins with a story') } },
  addline: () => { $('#script tbody').insertAdjacentHTML('beforeend', line(['', .4], P().kind === 'film')); changed(); $('#script tbody tr:last-child textarea').focus() }, delline: b => { b.closest('tr').remove(); changed() },
}
function said(lines) { const n = lines.join(' ').split(/\s+/).filter(Boolean).length; return `${n} words, about ${span(n / 2.6)}` }
function changed() { if (!ui.dirty) ui.hashAt = P()[ui.step].hash; if ($('#words')) $('#words').textContent = said([...document.querySelectorAll('#script textarea[aria-label=Line]')].map(e => e.value)); ui.dirty = true; $('#savescript').disabled = false; $('#saveinfo').textContent = 'Not saved yet' }
document.addEventListener('click', e => {
  const m = e.target.closest('[data-menu]'); if (m) { ui.menu = ui.menu === m.dataset.menu ? null : m.dataset.menu; return menu() }
  const b = e.target.closest('[data-do]'); if (ui.menu && !(b && b.disabled)) { ui.menu = null; menu() }
  if (b && e.detail > 1 && ['run', 'approve', 'go'].includes(b.dataset.do)) return      // the second half of a double click must not hit the button that just appeared there
  if (b && !b.disabled) { if (e.detail && b.closest('#work')) b.blur(); DO[b.dataset.do](b, e) }      // after a mouse click Space plays again, it does not press the same button twice
})
document.addEventListener('mouseover', e => { const m = e.target.closest?.('[data-menu]'); if (m && ui.menu && ui.menu !== m.dataset.menu) { ui.menu = m.dataset.menu; menu() } })
// ---- width of the panels on the right
const wide = w => $('#work').style.setProperty('--dock', Math.min(innerWidth * .6, Math.max(220, w)) + 'px'), split = $('#split'); if (+localStorage.dock) wide(+localStorage.dock)
split.onpointerdown = e => { split.setPointerCapture(e.pointerId); split.onpointermove = m => { wide(innerWidth - m.clientX); localStorage.dock = $('#dock').offsetWidth } }; split.onpointerup = () => { split.onpointermove = null }; split.ondblclick = () => { $('#work').style.removeProperty('--dock'); delete localStorage.dock }
// ---- tools in the picture
const view = $('#viewer'); let drag = null, moved = false
view.addEventListener('pointerdown', e => { moved = false; if (e.button === 1 || e.button === 0 && ui.tool === 'hand') { e.preventDefault(); drag = [e.clientX, e.clientY, view.scrollLeft, view.scrollTop]; view.setPointerCapture(e.pointerId) } })
view.addEventListener('pointermove', e => { if (drag) { moved = true; view.scrollLeft = drag[2] - e.clientX + drag[0]; view.scrollTop = drag[3] - e.clientY + drag[1] } })
view.addEventListener('pointerup', () => { drag = null })
view.addEventListener('click', e => {
  if (moved) return; const art = e.target.closest('.art'); if (ui.tool === 'zoom' && $('.art')) return e.altKey ? zout(e.clientX, e.clientY) : zin(e.clientX, e.clientY)
  if (!art || art.querySelector('#v2')) return; if (ui.tool === 'note') { const q = art.getBoundingClientRect(); $('#v1')?.pause(); ui.whole = false; ui.pinFrame = $('#v1') ? frameNow() : null; ui.pin = [(e.clientX - q.left) / q.width, (e.clientY - q.top) / q.height]; DO.comment() } else if (ui.tool === 'select' && $('#v1')) DO.play()
})
view.addEventListener('wheel', e => { if (!(e.ctrlKey || e.metaKey || e.altKey) || !$('.art')) return; e.preventDefault(); zoom(zoomNow() * Math.exp(-e.deltaY * .002), e.clientX, e.clientY) }, { passive: false })
new ResizeObserver(() => { sheet(); if (P() && !ui.zoom) { zoom(); docs() } }).observe(view)
document.addEventListener('input', e => { if (e.target.id === 'note') { typed = Date.now(); keepDraft(e.target.value); $('#v1')?.pause(); noteAt() } if (e.target.closest('#script,#story')) { const shot = e.target.closest('.shot'); if (shot) refresh(shot, setup); changed() } })
document.addEventListener('focusin', e => { const r = e.target.closest?.('#script .lines tbody tr:not(.part)'); if (r) ui.lastRow = r })
document.addEventListener('change', async e => {
  const t = e.target
  if (t.closest('#story') && ['type', 'seconds'].includes(t.name)) { const p = P(), at = $('#viewer').scrollTop; put('#viewer', storyForm(readStory($('#story')), setup, p.kind === 'car'), true); $('#viewer').scrollTop = at; changed(); $(`#story [name=${t.name}]${t.name === 'type' ? ':checked' : ''}`).focus(); return }
  if (t.id === 'zoom') { const v = parseFloat(t.value); zoom(v > 0 ? v / 100 : 0); t.value = Math.round(zoomNow() * 100) + '%'; return t.blur() }
  if (t.id === 'pick') { ui.result = t.value || null; ui.compare = ui.pic = null; draw() } else if (t.id === 'compare') { ui.compare = t.value || null; draw() } else if (t.id === 'pickjob') { ui.log.job = t.value; draw() }
  else if (t.classList.contains('preset') && t.value) { const [w, h] = t.value.split('x').map(Number), f = t.form; f.elements.width.value = w; f.elements.height.value = h; if (f.id === 'settings') { await act('settings', { values: { width: w, height: h } }) } }
  else if (t.form?.id === 'settings' && t.name) { const s = setup.schema.find(s => s.key === t.name); if (!t.checkValidity()) return t.reportValidity(); if (await act('settings', { values: { [t.name]: read(t, s) } })) $(`label[for=set-${t.name}]`)?.classList.add('own') }
})
document.addEventListener('submit', e => { if (e.target.id === 'script' || e.target.id === 'story') { e.preventDefault(); save() } })
const save = () => ui.step === 'story' ? store('story', readStory($('#story'))) : saveScript()
async function saveScript() {
  const f = $('#script'), p = P()
  const film = p.kind === 'film', rowsOf = rows => rows.map(readLine).filter(l => l[0] || l.length > 2)
  const rows = [...f.querySelectorAll('.lines tbody tr')], lines = film ? null : rowsOf(rows), parts = []; if (film) for (const r of rows) r.classList.contains('part') ? parts.push({ id: r.dataset.id || null, title: r.querySelector('input').value.trim(), rows: [] }) : parts.at(-1).rows.push(r)
  if (film) { for (const q of parts) { q.lines = rowsOf(q.rows); delete q.rows } const bad = parts.find(q => !q.title || !q.lines.length); if (bad) return void toast(bad.title ? `“${bad.title}” is empty. Write a line or remove the heading.` : 'Every scene needs a title.', true) }
  const data = film ? { parts } : { lines }; if (f.elements.voice) Object.assign(data, { key_words: f.elements.key_words.value.split(',').map(w => w.trim().toLowerCase()).filter(Boolean), voice: f.elements.voice.value, speed: +f.elements.speed.value })
  return store(film ? 'film_text' : 'script', data)
}
async function store(name, data) {
  const id = ui.project, part = ui.step, go = async hash => { try { return await api(name, { project: id, data, hash }) } catch (e) { if (e.code !== 409) return void toast(e.message, true)
    if (!await ask('Keep your text?', `${e.message} If you keep yours, the other one is saved in History first.`, 'Keep my text', 'Back')) return
    return await act('save_version', { note: 'Text before yours replaced it' }) && go((await get(`/api/state?project=${id}`)).project[part].hash) } }
  if (await go(ui.hashAt || P()[part].hash)) { ui.dirty = false; ui.hashAt = null; shown.delete('#viewer'); toast('Saved'); return true }
}
document.addEventListener('keydown', e => {
  if ($('#dialog').open) return
  if (ui.menu) { const items = [...document.querySelectorAll('.drop button:not(:disabled)')], at = items.indexOf(document.activeElement), names = Object.keys(menuItems()), go = d => { ui.menu = names[(names.indexOf(ui.menu) + d + names.length) % names.length]; menu(); document.querySelector('.drop button:not(:disabled)')?.focus() }; if (e.key === 'Escape') { const m = ui.menu; ui.menu = null; menu(); document.querySelector(`[data-menu=${m}]`).focus() } else if (e.key === 'ArrowDown') items[(at + 1) % items.length]?.focus(); else if (e.key === 'ArrowUp') items.at(at < 1 ? -1 : at - 1)?.focus(); else if (e.key === 'ArrowRight') go(1); else if (e.key === 'ArrowLeft') go(-1); else return; return e.preventDefault() }
  const c = e.ctrlKey || e.metaKey, k = e.key.toLowerCase(), p = P(), typing = e.target.closest('input:not([type=checkbox]),textarea,select'), go = (n, b = {}) => { e.preventDefault(); DO[n]?.({ dataset: b }, e) }
  if (c && k === 'k') return go('defaults'); if (!p) return
  if (c && e.altKey && (k === 'i' || e.code === 'KeyI')) return go('settings')
  if (c && k === 's') return ui.dirty ? (e.preventDefault(), ($('#script') || $('#story')).requestSubmit()) : go('saveversion')
  if (c && (k === '+' || k === '=')) return go('zoomin'); if (c && k === '-') return go('zoomout'); if (c && k === '0') return go('fit'); if (c && k === '1') return go('full')
  if (typing) return; const back = p.versions.find(v => v.n === p.head)?.parent; if (c && k === 'z' && e.shiftKey) { if (ahead()) go('forward', { id: ahead() }); return } if (c && k === 'z' && back) return go('restore', { id: back })
  if (c || e.altKey) return; const t = { v: 'select', n: 'note', h: 'hand', z: 'zoom' }[k]; if (t) return go('tool', { id: t })
  const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (ui.pic) { if (d) go('turn', { id: d }); else if (e.key === 'Escape') go('sheet') } else if ($('#v1')) { if (d) go($('#v1').tagName === 'AUDIO' ? 'line' : 'frame', { id: d }); else if (e.key === ' ' && !e.target.closest('button')) go('play'); else if (e.key === 'Home') go('start') }
})
document.addEventListener('keyup', e => { if (e.key === 'Alt') view.classList.remove('out') }); document.addEventListener('keydown', e => { if (e.key === 'Alt' && ui.tool === 'zoom') view.classList.add('out') })
addEventListener('beforeunload', e => { if (ui.dirty) e.preventDefault() })
setInterval(() => { upToDate(); tick(); const p = P(); if (p && ui.tab === 'log' && jobOf(ui.step)) log(p) }, 1000)
addEventListener('popstate', () => { const id = decodeURIComponent(location.hash.slice(1)); if (id !== (ui.project || '')) open(id) })
ui.project = decodeURIComponent(location.hash.slice(1)) || null; try { ui.open = JSON.parse(localStorage.open || '[]').filter(x => typeof x === 'string') } catch { }
try { const k = JSON.parse(sessionStorage.back || 'null'); delete sessionStorage.back; if (k && k.ui.project === ui.project) { Object.assign(ui, k.ui); ui.back = k } } catch { }
reconnect()
