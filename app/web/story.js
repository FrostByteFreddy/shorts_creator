// The two pages where a video is written: the story (type, answers, idea, beats) and the pictures and cuts inside the script. Only builds and reads forms, saving is in app.js
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`)
const options = (list, on, none) => `${none != null ? `<option value="">${none}</option>` : ''}${Object.entries(list).map(([k, t]) => `<option value="${esc(k)}" ${k === (on ?? '') ? 'selected' : ''}>${esc(t)}</option>`).join('')}`
const LENGTHS = { 15: '15 seconds', 30: '30 seconds', 45: '45 seconds', 60: '1 minute', 90: '1½ minutes', 120: '2 minutes', 180: '3 minutes', 300: '5 minutes', 480: '8 minutes', 600: '10 minutes', 900: '15 minutes' }
export const lengths = (now, range) => { const l = { ...LENGTHS, ...(LENGTHS[now] ? {} : { [now]: `${now} seconds` }) }; return options(Object.fromEntries(Object.entries(l).map(([k, t]) => [k, range && (+k < range[0] || +k > range[1]) ? `${t} (unusual)` : t])), String(now)) }
export const beatsOf = (types, s) => types[s.type].short && s.seconds < 60 ? types[s.type].short : types[s.type].beats
const secs = s => s < 90 ? `${Math.round(s)} s` : `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, '0')} min`

export function storyForm(s, setup, reel) {
  const t = setup.types[s.type], B = Object.fromEntries(s.beats.map(b => [b.id, b])), beats = beatsOf(setup.types, s), types = Object.entries(setup.types).filter(([k]) => reel === (k === 'reel') || k === s.type)
  return `<form id="story" class="page" data-was="${esc(JSON.stringify(s))}">
  <section class="stack"><h2>What kind of video?</h2><div class="types">${types.map(([k, x]) => `<label class="${k === s.type ? 'on' : ''}"><input type="radio" name="type" value="${k}" ${k === s.type ? 'checked' : ''}><b>${esc(x.label)}</b><span>${esc(x.for)}</span></label>`).join('')}</div>
    <div class="row"><label for="seconds">Length</label><select name="seconds" id="seconds">${lengths(s.seconds, t.seconds)}</select><span class="dim">What people should feel: ${esc(t.feel)}</span></div></section>
  <section class="stack"><h2>Four questions</h2>${t.brief.map(([k, q]) => `<label class="up">${esc(q)}<textarea rows="1" name="brief-${k}">${esc(s.brief[k])}</textarea></label>`).join('')}</section>
  <section class="stack"><h2>The idea in one sentence</h2><textarea rows="2" name="idea" aria-label="The idea in one sentence">${esc(s.idea)}</textarea>${s.ideas.length ? `<ol class="ideas">${s.ideas.map((x, i) => `<li><span>${esc(x)}</span>${x === s.idea ? '<span class="ok">Chosen</span>' : `<button type="button" data-do="idea" data-id="${i}">Use this</button>`}</li>`).join('')}</ol>` : ''}</section>
  <section class="stack"><h2>What happens</h2><table class="lines beats"><thead><tr><th></th><th>What happens</th><th>Why it happens</th><th>What is different afterwards</th></tr></thead><tbody>${beats.map(([id, name, share, ask], i) => { const b = B[id] || {}; return `<tr data-id="${id}"><td>${i ? `<select name="link" class="link ${b.link === 'and then' ? 'warn' : ''}" aria-label="How it follows from the one before">${options(Object.fromEntries(Object.entries(setup.links).filter(([k]) => k)), b.link, 'Link…')}</select>` : ''}<b>${esc(name)}</b><span class="dim num">about ${secs(s.seconds * share / 100)}</span></td><td><textarea rows="2" name="what" placeholder="${esc(ask)}" aria-label="${esc(name)}: what happens">${esc(b.what)}</textarea></td><td><textarea rows="2" name="why" aria-label="${esc(name)}: why it happens">${esc(b.why)}</textarea></td><td><textarea rows="2" name="change" aria-label="${esc(name)}: what is different afterwards">${esc(b.change)}</textarea></td></tr>` }).join('')}</tbody></table></section>
  <section class="stack advice"><h2>What works for this type</h2><dl><dt>Opening</dt><dd>${esc(t.opening)}</dd><dt>Sound</dt><dd>${esc(t.sound)}</dd><dt>Cuts</dt><dd>${esc(t.cuts)}</dd><dt>Ruins it</dt><dd>${t.kills.map(esc).join('. ')}.</dd></dl></section>
  <div class="row savebar"><button type="button" data-do="fill">Let Claude fill in what is missing</button><span class="grow"></span><span class="warn" id="saveinfo"></span><button class="main" id="savescript" disabled>Save</button></div></form>`
}
export function readStory(f) {                                              // starts from everything written so far, so answers for another type are not lost when switching back
  const old = JSON.parse(f.dataset.was), e = f.elements, brief = { ...old.brief }, keep = Object.fromEntries(old.beats.map(b => [b.id, b]))
  for (const x of f.querySelectorAll('[name^=brief-]')) brief[x.name.slice(6)] = x.value.trim()
  for (const r of f.querySelectorAll('.beats tbody tr')) { const v = n => r.querySelector(`[name=${n}]`)?.value.trim() || ''; keep[r.dataset.id] = { id: r.dataset.id, link: v('link'), what: v('what'), why: v('why'), change: v('change') } }
  return { ...old, type: e.type.value, seconds: +e.seconds.value, brief, idea: e.idea.value.trim(), beats: Object.values(keep).filter(b => b.what || b.why || b.change || b.link) }
}

// ---- pictures and cuts under a line of the script
const more = l => typeof l[2] === 'object' && l[2] ? l[2] : l.length > 2 ? { seconds: l[2] } : {}
const summary = (s, c, first) => [first && (s.cut || 'cut') === 'cut' ? '' : c.cut[s.cut || 'cut'], s.at != null && s.at !== '' ? s.at === 'end' ? 'after the words' : typeof s.at === 'number' ? `after ${s.at} s` : `at “${s.at}”` : '', s.move && s.move !== 'still' ? c.move[s.move].toLowerCase() : '', s.sound, s.music ? `music ${c.music[s.music]}` : '', s.text ? `“${s.text}” on screen` : ''].filter(Boolean).join(', ') || 'Cut, movement, sound'
export function shotRow(s, setup, first) {
  const c = setup.shots, f = (label, x, w = '') => `<label class="${w}"><span>${label}</span>${x}</label>`
  return `<div class="shot" data-was="${esc(JSON.stringify(s))}"><select name="size" aria-label="Size of the picture">${options(c.size, s.size, 'Size')}</select><textarea rows="1" name="see" placeholder="What is seen, what moves" aria-label="What is seen">${esc(s.see)}</textarea><button type="button" class="icon" data-do="delshot" aria-label="Remove this shot" title="Remove this shot">×</button>
  <button type="button" class="text sum" data-do="fine" title="Cut, movement, sound">${esc(summary(s, c, first))}</button>
  <div class="fine">${f('Begins with', `<select name="cut">${options(c.cut, s.cut || 'cut')}</select>`)}${f('Camera', `<select name="move">${options(c.move, s.move || 'still')}</select>`)}${f('Starts at', `<input name="at" value="${esc(s.at)}" placeholder="words, end or 1.5" title="Words of the line, “end” for after the words, or seconds. Empty = evenly divided">`)}${f('Music', `<select name="music">${options(c.music, s.music, 'goes on')}</select>`)}${f('Sounds', `<input name="sound" list="sounds" value="${esc(s.sound)}" placeholder="rip 0.4, wind 0-3 soft">`, 'two')}${f('Echo of the place', `<select name="space">${options(c.space, s.space, 'small room')}</select>`)}${f('Words on screen', `<input name="text" value="${esc(s.text)}">`)}${f('Name', `<input name="name" value="${esc(s.name)}" pattern="[a-z0-9][a-z0-9_\\-]*" title="Small letters and numbers. The scene finds the shot by it">`)}${f('Why here, what carries across the cut', `<input name="why" value="${esc(s.why)}">`, 'all')}</div></div>`
}
export const shotList = (l, setup) => `<div class="shots">${(more(l).shots || []).map((s, i) => shotRow(s, setup, !i)).join('')}<button type="button" class="text addshot" data-do="addshot">${more(l).shots?.length ? 'Add shot' : 'Add picture and cut'}</button></div>`
export const beatPick = (l, story, setup) => `<select name="beat" class="beat" aria-label="Beat that begins here" title="Beat that begins here">${options(Object.fromEntries(beatsOf(setup.types, story).map(b => [b[0], b[1]])), more(l).beat, 'Beat')}</select>`
export function readShot(e) {
  const s = JSON.parse(e.dataset.was || '{}'), v = n => e.querySelector(`[name=${n}]`).value.trim(), put = (k, x, usual = '') => { if (x === usual && !(k in s && s[k] === usual)) delete s[k]; else s[k] = x }
  for (const k of ['see', 'size', 'music', 'sound', 'space', 'text', 'name', 'why']) put(k, v(k)); put('cut', v('cut'), 'cut'); put('move', v('move'), 'still')
  const at = v('at'); if (at === '') delete s.at; else s.at = /^\d*\.?\d+$/.test(at) ? +at : at
  for (const k of ['see', 'size', 'music', 'sound', 'space', 'text', 'name', 'why']) if (s[k] === '') delete s[k]
  return s
}
export function readLine(tr) {
  const text = tr.querySelector('td textarea').value.trim(), pause = +tr.querySelector('input[aria-label^=Pause]').value, was = tr.dataset.more ? JSON.parse(tr.dataset.more) : undefined, shots = [...tr.querySelectorAll('.shot')].map(readShot), beat = tr.querySelector('[name=beat]')?.value || ''
  if (!tr.querySelector('.shots')) return was === undefined ? [text, pause] : [text, pause, was]
  const x = { ...(typeof was === 'object' && was ? was : was != null ? { seconds: was } : {}) }; delete x.shots; delete x.beat; if (beat) x.beat = beat; if (shots.length) x.shots = shots
  return Object.keys(x).length || !text ? typeof was === 'number' && Object.keys(x).length === 1 ? [text, pause, was] : [text, pause, x] : [text, pause]
}
export const refresh = (e, setup) => { e.querySelector('.sum').textContent = summary(readShot(e), setup.shots, !e.previousElementSibling) }
