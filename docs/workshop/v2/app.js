// The Curse of Alduin workshop: one permanent page (Noah, Nov 26 night). Its data is docs/workshop/v2/data.json, written by
// data.py; what Noah marks here is kept in the page's own database:
//   marks/<build>_<feature>   {r: 'pass'|'fail'|'skip', note, media: [{id, url, type, name}]}   one feature tested in a build
//                             (media: Noah's pictures and clips of it, in the page's asset store - Nov 27: "I wasnt able to add
//                             images or clips to the test tabs in the doc")
//   groups/<build>_<system>   {pass: true, note}                     a whole category passed at once
//   decisions/<id>            {pick, note}
//   cwpick/<class>            {model, note}                          the class weapon's one model
//   tablet/<weapon>           {choice: 'keep'|'cut'|'rework', note}  (and tablet/_ideas {note})
//   uidir/pick                {pick, note}                           the in-game UI direction
//   uiscreens/<screen>        {choice: 'ok'|'change', note}
const D = JSON.parse(document.getElementById('wsdata').textContent);
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const BUILD = D.installed.sha;
// (Nov 28: "anything old or remade should go into the history tab") old or remade features only in History
D.oldFeatures = D.features.filter(f => f.old); D.features = D.features.filter(f => !f.old);
const ST_NAME = { idea: 'Your idea, to do', building: 'Being built', built: 'Built - not on your PC yet', ready: 'Ready to test', passed: 'Passed', failed: 'Failed', done: 'Done' };
const ST_ORDER = ['ready', 'failed', 'built', 'building', 'idea', 'passed', 'done'];
const SYS = Object.fromEntries(D.systems.map(s => [s.id, s]));
const pill = st => `<span class="pill st-${st}">${ST_NAME[st]}</span>`;

// ---------------------------------------------------------------- the database (the page's own: shared, kept)
const DB = (function () {
  let db = null; const data = {}, local = {}, subs = {};
  const ready = (async () => { try { db = window.claude && window.claude.use ? await window.claude.use('db') : null; } catch (e) { db = null; } return db; })();
  const merged = c => Object.assign({}, data[c] || {}, local[c] || {});
  return {
    ready,
    get: (c, id) => merged(c)[id],
    all: c => merged(c),
    watch(c, fn) {
      (subs[c] = subs[c] || []).push(fn);
      ready.then(d => {
        if (!d || subs[c].length > 1) return;
        try {
          d.collection(c).onSnapshot(snap => {
            data[c] = {}; snap.docs.forEach(x => { const v = x.data(); if (v) data[c][x.id] = v; });
            for (const id of Object.keys(local[c] || {})) if (data[c][id] && (data[c][id].savedAt || '') >= (local[c][id].savedAt || '')) delete local[c][id];
            subs[c].forEach(f => f());
          }, () => {});
        } catch (e) { /* (viewed outside Claude: what's marked here shows, nothing is kept) */ }
      });
    },
    async set(c, id, row) {
      row.savedAt = new Date().toISOString();
      (local[c] = local[c] || {})[id] = row;
      (subs[c] || []).forEach(f => f());
      const d = await ready; if (!d) throw { code: 'offline' };
      await d.collection(c).doc(id).set(row);
      return row;
    },
  };
})();
function savedMsg(el, e) {
  if (!el) return;
  el.textContent = !e ? 'Saved.' : e.code === 'not_granted' ? 'You can view this page but not save on it.' : e.code === 'offline' ? 'Saving works when this page is opened in Claude.' : 'That didn\'t save. Check your connection and try again.';
}

// ---------------------------------------------------------------- a feature's status now: its own, with this build's marks over it
function markOf(f) { return DB.get('marks', BUILD + '_' + f.id); }
function groupOf(sys) { return DB.get('groups', BUILD + '_' + sys); }
function statusOf(f) {
  if (f.st !== 'ready') return f.st;
  const m = markOf(f);
  if (m && m.r === 'pass') return 'passed';
  if (m && m.r === 'fail') return 'failed';
  if ((!m || m.r !== 'skip') && groupOf(f.sys) && groupOf(f.sys).pass) return 'passed';
  return 'ready';
}
const readyIn = sys => D.features.filter(f => f.sys === sys && f.st === 'ready');

function paintBadge() {
  paintWait();   // (the Now tab's count: what's left to test, whichever section is open)
  const left = D.features.filter(f => f.st === 'ready' && statusOf(f) === 'ready').length, n = $('#n-now');
  n.hidden = !left; n.textContent = left;
  // (Noah, Nov 28: "so it's easy for me to find what choices I need to make") on every page: how many choices wait for you, one
  // click to them
  const dec = D.decisions.filter(d => !(DB.get('decisions', d.id) || {}).pick).length, cb = $('#choicebar');
  if (cb) { cb.hidden = !dec; cb.textContent = `${dec} choice${dec === 1 ? '' : 's'} waiting for you - open them`; }
}
document.addEventListener('click', e => { if (e.target.closest('#choicebar')) setTimeout(() => { const d = $('#decs'); if (d) d.scrollIntoView({ behavior: 'smooth', block: 'start' }); }, 120); });
// ---------------------------------------------------------------- the header and the sections
{   // (the build on your PC: one line, what's in it folded away, and what's waiting for you)
  const I = D.installed, parts = I.label.split(/;\s*/).filter(Boolean), L = D.latest || {};
  $('#installed').innerHTML = `<div class="ih"><span class="tag">On your PC</span><code>${esc(BUILD)}</code><span class="idate">${esc(new Date(I.date + 'T12:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }))}</span></div>
<p class="ititle">${esc(L.build === BUILD && L.title ? L.title : parts[0] || '')}</p>
<details><summary>What's in it (${parts.length})</summary><ul>${parts.map(x => `<li>${esc(x.charAt(0).toUpperCase() + x.slice(1))}</li>`).join('')}</ul>${I.extra ? `<p class="muted" style="font-size:12px;margin:4px 0 0">${esc(I.extra)}</p>` : ''}</details>
<div class="iwait" id="iwait"></div>`;
}
function paintWait() {
  const el = $('#iwait'); if (!el) return;
  const left = D.features.filter(f => f.st === 'ready' && statusOf(f) === 'ready').length;
  const dec = D.decisions.filter(d => !(DB.get('decisions', d.id) || {}).pick).length + (D.waiting || []).length;
  el.innerHTML = `<a href="#now"><b>${left}</b> to test</a><a href="#now"><b>${dec}</b> ${dec === 1 ? 'choice' : 'choices'} waiting</a>`;
}
const SECTIONS = ['now', 'systems', 'weapons', 'ui', 'sounds', 'lore', 'release', 'history'];
const drawn = {};
function route() {
  let s = (location.hash || '').replace('#', '');
  if (!SECTIONS.includes(s)) s = 'now';
  $$('section[data-s]').forEach(el => el.classList.toggle('on', el.dataset.s === s));
  $$('#nav a').forEach(a => { if (a.dataset.s === s) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
  if (!drawn[s]) { drawn[s] = true; DRAW[s](); }
  window.scrollTo({ top: 0 });
}
window.addEventListener('hashchange', route);
// (a choice waiting on another tab: open that tab, and its sub-tab)
document.addEventListener('click', e => {
  const a = e.target.closest('a[data-go]'); if (!a) return;
  const sub = a.dataset.sub; if (!sub) return;
  setTimeout(() => { const c = $(`#${a.dataset.go === 'ui' ? 'utabs' : 'wtabs'} .chip[data-${a.dataset.go === 'ui' ? 'u' : 'w'}="${sub}"]`); if (c) c.click(); }, 0);
});

// ================================================================ NOW: what to test, what to decide, what's being built
function drawNow() {
  const el = $('section[data-s="now"]');
  const L = D.latest || {};
  el.innerHTML = `<h2 class="sec">To-Do</h2>
<p class="lead">Only three things here: what the latest update changed, the choices waiting for you, and what to test. Everything you've decided is in History; every feature and the mod stack are in Systems.</p>
<div class="latest"><span class="lbl">Latest update &middot; build ${esc(L.build || BUILD)} &middot; ${esc(L.when || '')}</span><h3>${esc(L.title || '')}</h3><ul>${(L.changes || []).map(c => `<li>${esc(c)}</li>`).join('')}</ul></div>
<div class="stats" id="nowstats"></div>
<h3 class="sub">Choices waiting for you</h3><p class="hint">Every choice open, wherever it is in the doc. Answer here or on its tab; at the next build it moves to History &gt; Decisions you've made.</p><div id="decs"></div><div id="waiting"></div>
<h3 class="sub">Test by category</h3><div id="cats"></div>
<h3 class="sub">Back to fix</h3><div id="fails"></div>`;
  // the categories with something to test
  const cats = D.systems.filter(s => readyIn(s.id).length);
  $('#cats').innerHTML = cats.map(s => `<details class="cat" data-sys="${s.id}"><summary><h4>${esc(s.name)}</h4><span class="prog"><span class="c"></span><i></i></span>
<span class="meta">${esc(s.about)}</span></summary><div class="body">${readyIn(s.id).map(itemHtml).join('')}
<div class="catfoot"><span class="saved gs"></span><button class="btn big pass" data-group="${s.id}" aria-pressed="false">Whole category passed</button></div></div></details>`).join('')
    || '<p class="empty">Nothing waiting to be tested.</p>';
  const first = $('#cats details'); if (first) first.open = true;
  // decisions
  $('#decs').innerHTML = D.decisions.map(d => `<div class="cat" data-dec="${d.id}" style="padding:14px 16px"><div class="item" style="padding:0">
<div class="ttl"><b>${esc(d.q)}</b><span class="pill st-idea">${esc(SYS[d.sys].name)}</span></div>
<div class="marks">${d.opts.map(o => `<button class="btn neutral" data-opt="${o.id}" aria-pressed="false" title="${esc(o.about)}">${esc(o.name)}</button>`).join('')}</div>
<div class="optabout muted" style="font-size:13px"></div>
<textarea rows="1" placeholder="A note (optional)" aria-label="Note on: ${esc(d.q)}"></textarea><span class="saved"></span></div></div>`).join('');
  // (picks waiting on other tabs: each a link there)
  $('#waiting').innerHTML = (D.waiting || []).length ? `<div class="flist">${D.waiting.map(w => `<a class="frow wlink" href="#${esc(w.tab)}" data-go="${esc(w.tab)}" data-sub="${esc(w.sub || '')}"><div class="ttl"><b>${esc(w.what)}</b><span class="lbl">${esc(w.where)}</span></div>${w.about ? `<p>${esc(w.about)}</p>` : ''}</a>`).join('')}</div>` : '';
  if (!D.decisions.length && !(D.waiting || []).length) $('#decs').innerHTML = '<p class="empty">Nothing waiting: every choice answered.</p>';
  el.addEventListener('click', async e => {
    const mb = e.target.closest('button[data-mark]');
    if (mb) {
      const it = mb.closest('.item'), id = it.dataset.f, prev = DB.get('marks', BUILD + '_' + id) || {};
      const r = prev.r === mb.dataset.mark ? '' : mb.dataset.mark;
      try { await DB.set('marks', BUILD + '_' + id, { r, note: $('textarea', it).value.slice(0, 2000), feature: id, build: BUILD, media: prev.media || [] }); savedMsg($('.saved', it)); } catch (er) { savedMsg($('.saved', it), er); }
      paintNow(); return;
    }
    const xb = e.target.closest('button[data-unmedia]');
    if (xb) {
      const it = xb.closest('.item'), id = it.dataset.f, prev = DB.get('marks', BUILD + '_' + id) || {};
      const media = (prev.media || []).slice(), gone = media.splice(+xb.dataset.unmedia, 1)[0];
      try {
        await DB.set('marks', BUILD + '_' + id, { r: prev.r || '', note: prev.note || '', feature: id, build: BUILD, media });
        const a = await assetsReady; if (a && gone && gone.id) { try { await a.delete(gone.id); } catch (er) { /* (kept in the store: harmless) */ } }
        savedMsg($('.saved', it));
      } catch (er) { savedMsg($('.saved', it), er); }
      paintNow(); return;
    }
    const gb = e.target.closest('button[data-group]');
    if (gb) {
      const sys = gb.dataset.group, prev = groupOf(sys) || {};
      try { await DB.set('groups', BUILD + '_' + sys, { pass: !prev.pass, system: sys, build: BUILD }); savedMsg($('.gs', gb.parentElement)); } catch (er) { savedMsg($('.gs', gb.parentElement), er); }
      paintNow(); return;
    }
    const ob = e.target.closest('button[data-opt]');
    if (ob) {
      const box = ob.closest('[data-dec]'), id = box.dataset.dec, prev = DB.get('decisions', id) || {};
      try { await DB.set('decisions', id, { pick: prev.pick === ob.dataset.opt ? '' : ob.dataset.opt, note: $('textarea', box).value.slice(0, 2000) }); savedMsg($('.saved', box)); } catch (er) { savedMsg($('.saved', box), er); }
      paintNow();
    }
  });
  el.addEventListener('change', async e => {
    if (e.target.type === 'file') {
      const it = e.target.closest('.item[data-f]'); if (!it) return;
      const id = it.dataset.f, up = $('.up', it), files = [...e.target.files]; e.target.value = '';
      const a = await assetsReady;
      if (!a) { up.textContent = 'Adding pictures works when this page is opened in Claude.'; return; }
      const added = [];
      for (const f of files) {
        if (f.size > 20 * 1024 * 1024) { up.textContent = `${f.name} is over 20 MB - trim the clip and try again.`; continue; }
        up.textContent = `Adding ${f.name}...`;
        try { const r = await a.upload(f); added.push({ id: r.id, url: r.url, type: r.contentType || f.type, name: f.name.slice(0, 120) }); }
        catch (er) { up.textContent = er && er.code === 'not_granted' ? 'You can view this page but not add to it.' : `${f.name} didn't upload. Try again.`; }
      }
      if (added.length) {
        const prev = DB.get('marks', BUILD + '_' + id) || {};
        try { await DB.set('marks', BUILD + '_' + id, { r: prev.r || '', note: $('textarea', it).value.slice(0, 2000), feature: id, build: BUILD, media: (prev.media || []).concat(added).slice(0, 24) }); up.textContent = `Added ${added.length}.`; }
        catch (er) { savedMsg(up, er); }
        paintNow();
      }
      return;
    }
    if (e.target.tagName !== 'TEXTAREA') return;
    const it = e.target.closest('.item[data-f]');
    if (it) { const id = it.dataset.f, prev = DB.get('marks', BUILD + '_' + id) || {};
      try { await DB.set('marks', BUILD + '_' + id, { r: prev.r || '', note: e.target.value.slice(0, 2000), feature: id, build: BUILD, media: prev.media || [] }); savedMsg($('.saved', it)); } catch (er) { savedMsg($('.saved', it), er); } return; }
    const box = e.target.closest('[data-dec]');
    if (box) { const prev = DB.get('decisions', box.dataset.dec) || {};
      try { await DB.set('decisions', box.dataset.dec, { pick: prev.pick || '', note: e.target.value.slice(0, 2000) }); savedMsg($('.saved', box)); } catch (er) { savedMsg($('.saved', box), er); } }
  });
  paintNow();
}
function itemHtml(f) {
  return `<div class="item" data-f="${f.id}"><div class="ttl"><b>${esc(f.t)}</b><span class="stp"></span></div>
<p class="muted">${esc(f.what)}</p>
<div class="howlook"><div><span class="lbl">How to test</span>${esc(f.how)}</div><div><span class="lbl">What you should see</span>${esc(f.look)}</div></div>
${f.note ? `<p class="note">Last time: ${esc(f.note.replace(/^Last time: /, ''))}</p>` : ''}
<div class="marks"><button class="btn pass" data-mark="pass" aria-pressed="false">Pass</button><button class="btn fail" data-mark="fail" aria-pressed="false">Fail</button><button class="btn skip" data-mark="skip" aria-pressed="false">Skip</button><span class="saved"></span></div>
<textarea rows="1" placeholder="What you saw (a fail needs a note)" aria-label="Note on ${esc(f.t)}"></textarea>
<div class="media"></div>
<div class="attach"><label class="btn neutral">Add a picture or clip<input type="file" accept="image/*,video/*" multiple hidden></label><span class="up muted"></span></div></div>`;
}
// ---------------------------------------------------------------- pictures and clips on a test (the page's asset store)
let ASSETS = null;
const assetsReady = (async () => { try { ASSETS = window.claude && window.claude.use ? await window.claude.use('assets') : null; } catch (e) { ASSETS = null; } return ASSETS; })();
function mediaHtml(list) {
  return (list || []).map((m, i) => {
    const src = typeof m.url === 'string' && (m.url.startsWith('https://') || m.url.startsWith('/_blob/')) ? m.url : '/_blob/' + encodeURIComponent(m.id || '');
    const body = (m.type || '').startsWith('video/') ? `<video src="${esc(src)}" controls muted playsinline preload="metadata"></video>` : `<a href="${esc(src)}" target="_blank" rel="noopener"><img src="${esc(src)}" alt="${esc(m.name || 'picture')}" loading="lazy"></a>`;
    return `<figure>${body}<figcaption>${esc(m.name || '')}<button class="x" data-unmedia="${i}" aria-label="Remove ${esc(m.name || 'this')}">\u00d7</button></figcaption></figure>`;
  }).join('');
}
// (Noah, Nov 28: "remove any unnecessary or extra mods that aren't being used directly from our mod" - his pick: "List in workshop, I
// tick") mods/<id> {pick: 'keep'|'out', note}
const MOD_GROUPS = [['used', 'Used by The Curse of Alduin', 'The mod needs these: keep them.'], ['notused', 'Not used by our mod', 'Nothing of ours needs these. Tick the ones to take out.'], ['looks', 'Looks (your pick: keep)', 'They only change how Skyrim looks.']];
function paintMods() {
  const host = $('#mods'); if (!host || !D.mods) return;
  const open = new Set($$('#mods details[open]').map(d => d.dataset.g));
  host.innerHTML = MOD_GROUPS.map(([g, name, about]) => {
    const rows = D.mods.filter(m => m.group === g);
    const outN = rows.filter(m => (DB.get('mods', m.id) || {}).pick === 'out').length;
    return `<details class="cat" data-g="${g}"${open.has(g) || (!open.size && g === 'notused') ? ' open' : ''}><summary><h4>${esc(name)}</h4><span class="meta">${esc(about)}${outN ? ` &middot; <b>${outN} to take out</b>` : ''}</span></summary><div class="body">
${rows.map(m => { const p = (DB.get('mods', m.id) || {}).pick || 'keep'; return `<div class="item" data-mod="${m.id}"><div class="ttl"><b>${esc(m.name)}</b></div><p class="muted" style="margin:2px 0 6px;font-size:13px">${esc(m.why)}</p><p class="lbl" style="font-size:12px;margin:0 0 8px">${esc(m.files)}</p>
<div class="marks"><button class="btn pass" data-modpick="keep" aria-pressed="${p === 'keep'}">Keep</button><button class="btn fail" data-modpick="out" aria-pressed="${p === 'out'}">Take out</button><span class="saved"></span></div></div>`; }).join('')}
${g === 'notused' ? `<div class="catfoot"><span class="saved gs"></span><button class="btn big fail" data-modall="out">Take out all of these</button><button class="btn big pass" data-modall="keep">Keep all</button></div>` : ''}</div></details>`;
  }).join('');
}
document.addEventListener('click', async e => {
  const b = e.target.closest('button[data-modpick]');
  if (b) {
    const it = b.closest('[data-mod]');
    try { await DB.set('mods', it.dataset.mod, { pick: b.dataset.modpick, note: '' }); } catch (er) { savedMsg($('.saved', it), er); }
    paintMods(); return;
  }
  const a = e.target.closest('button[data-modall]');
  if (a) {
    for (const m of D.mods.filter(x => x.group === 'notused')) { try { await DB.set('mods', m.id, { pick: a.dataset.modall, note: '' }); } catch (er) { savedMsg($('.gs', a.parentNode), er); break; } }
    paintMods();
  }
});
function paintNow() {
  if (!drawn.now) return;
  const ready = D.features.filter(f => f.st === 'ready');
  const sts = ready.map(statusOf);
  const left = sts.filter(s => s === 'ready').length, pass = sts.filter(s => s === 'passed').length, fail = sts.filter(s => s === 'failed').length;
  const decOpen = D.decisions.filter(d => !(DB.get('decisions', d.id) || {}).pick).length;
  $('#nowstats').innerHTML = `<div class="stat ember"><b>${left}</b><span>To test</span></div><div class="stat green"><b>${pass}</b><span>Passed</span></div><div class="stat red"><b>${fail}</b><span>Failed</span></div><div class="stat gold"><b>${decOpen}</b><span>Decisions waiting</span></div>`;
  $$('#cats details').forEach(c => {
    const its = readyIn(c.dataset.sys), done = its.filter(f => statusOf(f) !== 'ready').length;
    $('.prog .c', c).textContent = `${done} / ${its.length}`;
    $('.prog i', c).style.setProperty('--v', (100 * done / its.length) + '%');
    const g = groupOf(c.dataset.sys); $('button[data-group]', c).setAttribute('aria-pressed', String(!!(g && g.pass)));
  });
  $$('#cats .item').forEach(it => {
    const f = D.features.find(x => x.id === it.dataset.f), m = markOf(f) || {};
    $$('button[data-mark]', it).forEach(b => b.setAttribute('aria-pressed', String(m.r === b.dataset.mark)));
    $('.stp', it).innerHTML = pill(statusOf(f));
    const ta = $('textarea', it); if (document.activeElement !== ta) ta.value = m.note || '';
    const md = $('.media', it), mh = mediaHtml(m.media); if (md.dataset.h !== mh) { md.innerHTML = mh; md.dataset.h = mh; }
  });
  const fails = ready.filter(f => statusOf(f) === 'failed');
  $('#fails').innerHTML = fails.length ? `<div class="flist">${fails.map(f => `<div class="frow"><div class="ttl"><b>${esc(f.t)}</b><span>${pill('failed')}</span></div><p>${esc((markOf(f) || {}).note || 'No note yet: what went wrong?')}</p></div>`).join('')}</div>`
    : '<p class="empty">Nothing failed in this build so far.</p>';
  $$('#decs [data-dec]').forEach(box => {
    const d = D.decisions.find(x => x.id === box.dataset.dec), p = DB.get('decisions', d.id) || {};
    $$('button[data-opt]', box).forEach(b => b.setAttribute('aria-pressed', String(p.pick === b.dataset.opt)));
    const o = d.opts.find(x => x.id === p.pick); $('.optabout', box).textContent = o ? o.about : 'Hover or tap an option to choose it; tap it again to clear.';
    const ta = $('textarea', box); if (document.activeElement !== ta) ta.value = p.note || '';
  });
}

// (Noah, Nov 29: "make sure in the systems tab is all up to date after each build ... especially the being built as well as the ideas I
// want done") two lists: what is under way now, and every ask of his not started yet - both from Systems' own statuses, checked each build
function drawNext() {
  const row = f => `<div class="frow"><div class="ttl"><b>${esc(f.t)}</b><span>${pill(f.st)} <span class="lbl">&nbsp;${esc(SYS[f.sys].name)}</span></span></div><p>${esc(f.what)}</p>${f.note ? `<p class="note">${esc(f.note)}</p>` : ''}</div>`;
  const now = D.features.filter(f => f.st === 'building'), ideas = D.features.filter(f => f.st === 'idea'), built = D.features.filter(f => f.st === 'built');
  $('#next').innerHTML = `<p class="hint">Checked against the game at build ${esc(D.checked || '')}. Built and waiting for the install: ${built.length} (in Every feature, "Built - not on your PC yet").</p>
<h4 class="nexth">Being built now (${now.length})</h4><div class="flist">${now.map(row).join('') || '<p class="empty">Nothing under way.</p>'}</div>
<h4 class="nexth" id="ideashead">Your ideas still to do (${ideas.length})</h4><div class="flist">${ideas.map(row).join('') || '<p class="empty">None.</p>'}</div>`;
}
// ================================================================ SYSTEMS: every part of the mod and where it stands
let selSys = '', selSt = '';
function drawSystems() {
  const el = $('section[data-s="systems"]');
  el.innerHTML = `<h2 class="sec">Systems</h2>
<p class="lead">The mod as it is now: every part by category, every feature at its newest, the mods it runs with, and what's being built next. Anything old, remade or taken out is in History.</p>
<nav class="jumpnav"><a href="#systems" data-j="sgrid">Categories</a><a href="#systems" data-j="fhead">Every feature</a><a href="#systems" data-j="modshead">Mods: keep or take out</a><a href="#systems" data-j="nexthead">Being built now</a><a href="#systems" data-j="ideashead">Your ideas to do</a></nav>
<div class="legend">${ST_ORDER.map(s => pill(s)).join('')}</div>
<div class="sgrid" id="sgrid"></div>
<h3 class="sub" id="fhead">Every feature</h3><div class="chips" id="stchips"></div><div class="flist" id="flist"></div>
<h3 class="sub" id="modshead">Mods: keep or take out</h3><p class="hint">This is your mod stack now: every mod in your game, in three groups. Mark any to take out; at the next build they're switched off and moved to Data\\_to_delete (never deleted), and listed in History &gt; Mods taken out.</p><div id="mods"></div>
<h3 class="sub" id="nexthead">Being built now, and your ideas still to do</h3><div id="next"></div>`;
  el.querySelector('.jumpnav').addEventListener('click', e => { const a = e.target.closest('[data-j]'); if (!a) return; e.preventDefault(); $('#' + a.dataset.j).scrollIntoView({ behavior: 'smooth', block: 'start' }); });
  paintMods(); drawNext();
  $('#sgrid').addEventListener('click', e => { const b = e.target.closest('.scard'); if (!b) return; selSys = selSys === b.dataset.sys ? '' : b.dataset.sys; paintSystems(); $('#fhead').scrollIntoView({ behavior: 'smooth', block: 'start' }); });
  $('#stchips').addEventListener('click', e => { const b = e.target.closest('.chip'); if (!b) return; selSt = b.dataset.st; paintSystems(); });
  paintSystems();
}
function paintSystems() {
  if (!drawn.systems) return;
  $('#sgrid').innerHTML = D.systems.map(s => {
    const fs = D.features.filter(f => f.sys === s.id), c = {}; fs.forEach(f => { const st = statusOf(f); c[st] = (c[st] || 0) + 1; });
    return `<button class="scard" data-sys="${s.id}" aria-pressed="${selSys === s.id}"><h4>${esc(s.name)}</h4><p>${esc(s.about)}</p>
<div class="stbar">${ST_ORDER.map(st => c[st] ? `<i class="${st}" style="width:${100 * c[st] / fs.length}%"></i>` : '').join('')}</div>
<span class="lbl">${fs.length} features${c.ready ? ` &middot; ${c.ready} to test` : ''}${c.failed ? ` &middot; ${c.failed} failed` : ''}</span></button>`;
  }).join('');
  const fs = D.features.filter(f => !selSys || f.sys === selSys);
  $('#fhead').textContent = selSys ? SYS[selSys].name : 'Every feature';
  $('#stchips').innerHTML = [['', 'All']].concat(ST_ORDER.map(s => [s, ST_NAME[s]])).map(([s, n]) => {
    const k = s ? fs.filter(f => statusOf(f) === s).length : fs.length;
    return k || !s ? `<button class="chip" data-st="${s}" aria-pressed="${selSt === s}">${esc(n)} (${k})</button>` : '';
  }).join('');
  const show = fs.filter(f => !selSt || statusOf(f) === selSt).sort((a, b) => ST_ORDER.indexOf(statusOf(a)) - ST_ORDER.indexOf(statusOf(b)));
  $('#flist').innerHTML = show.map(f => { const st = statusOf(f), m = markOf(f);
    return `<div class="frow"><div class="ttl"><b>${esc(f.t)}</b><span>${pill(st)}${selSys ? '' : ` <span class="lbl">&nbsp;${esc(SYS[f.sys].name)}</span>`}</span></div><p>${esc(f.what)}</p>
${m && m.note ? `<p class="note">You, build ${esc(BUILD)}: ${esc(m.note)}</p>` : f.note ? `<p class="note">${esc(f.note)}</p>` : ''}${f.since ? `<span class="lbl">Since build ${esc(f.since)}</span>` : ''}</div>`; }).join('') || '<p class="empty">Nothing here.</p>';
}

// ================================================================ WEAPONS & EFFECTS
let wTab = 'classes', kitEl = 'fire';
let FINAL = true;   // (Noah, Nov 28: "for my finalized choices make those save those and remove the other unused choices") only his picks shown, the rest put away
function drawWeapons() {
  const el = $('section[data-s="weapons"]');
  el.innerHTML = `<h2 class="sec">Weapons &amp; effects</h2>
<p class="lead">The foundation for every weapon and effect. <b>Element kits</b> set how each element looks and sounds, once; each <b>class weapon</b> then gets its four tier looks on the model you picked; the <b>Tablet</b> gets its new lineup. Abilities are built per weapon from its element's kit next.</p>
<div class="chips" id="wtabs">${[['classes', 'Class weapons'], ['wonders', 'Wonders'], ['relics', 'Dragon Priest relics'], ['spells', 'Spell models'], ['armour', 'Armour looks'], ['flasks', 'Flasks'], ['kits', 'Element kits'], ['tablet', 'Tablet lineup'], ['movesets', 'Movesets'], ['light', 'Light source'], ['clips', 'Test Range clips']].map(([k, n]) => `<button class="chip" data-w="${k}" aria-pressed="${k === wTab}">${n}</button>`).join('')}</div>
<div class="finalbar"><span id="finaltxt"></span></div>
<div id="wbody"></div>`;
  $('#wtabs').addEventListener('click', e => { const b = e.target.closest('.chip'); if (!b) return; wTab = b.dataset.w; $$('#wtabs .chip').forEach(c => c.setAttribute('aria-pressed', String(c === b))); paintWeapons(true); });
  // (Noah, Dec 2: "for all of the unused, like looks, abilities, all of the unused options, can you remove them out of the workshop and
  // keep all of my selected stuff") only his picks, always: the options he didn't pick are gone from the page
  $('#wbody').classList.add('final'); $('#finaltxt').textContent = 'Your picks only - the options you didn\'t pick are taken out.';
  paintWeapons(true);
}
const VIEWS = [];
let COMPARE = false;   // (the old flat art shown instead of the 3D look, to compare)
function clearViews() { stopSound(); while (VIEWS.length) { const v = VIEWS.pop(); try { GL.remove(v); } catch (e) {} } }
function view3d(cv, key, o = {}) {
  if (!GL.ok || !key) return null;
  const v = weaponView(cv); VIEWS.push(v); v.upright = !!o.upright; v.elem = o.el || null; v.spin = !!o.spin; v.gain = o.gain == null ? 1 : o.gain; v.vol = o.vol !== false; v.compare = COMPARE; v.hide = o.hide || null;
  v.show(key, o.look || 'o1', 'own').then(() => { if (v.fx) v.fx.g.visible = !o.bare; if (o.layer) v.layer(o.layer, o.layerGain || 0.7); });
  cv.__v = v; return v;
}
async function saveTo(c, id, row, msgEl) { try { await DB.set(c, id, row); savedMsg(msgEl); } catch (er) { savedMsg(msgEl, er); } }

// ---- the tier ladder: one look, stronger each tier (I faint, II glowing edge, III full, Legendary all of it plus another look)
const TIERS = [['t1', 'Tier I', 0.45], ['t2', 'Tier II', 0.7], ['t3', 'Tier III', 1.0], ['t4', 'Legendary', 1.25]];
function tierOptions(c, picks) {
  const ids = c.looks.map(l => l.id);
  const out = {};
  out.t1 = ids.slice(0, 3).map(id => ({ look: id }));
  for (const [t, prev] of [['t2', 't1'], ['t3', 't2']]) {
    const p = picks[prev], seen = new Set(), list = [];
    if (p && p.look) { list.push({ look: p.look, same: true }); seen.add(p.look); }
    for (const id of ids.slice().reverse()) if (list.length < 3 && !seen.has(id)) { list.push({ look: id }); seen.add(id); }
    out[t] = list;
  }
  const p3 = (picks.t3 && picks.t3.look) || ids[0];
  out.t4 = ids.filter(id => id !== p3).slice(0, 2).map(id => ({ look: p3, layer: id })).concat([{ look: p3, blaze: true }]);
  return out;
}
function lookName(c, o) {
  const n = id => (c.looks.find(l => l.id === id) || {}).name || id;
  return o.layer ? `${n(o.look)} + ${n(o.layer)}` : o.blaze ? `${n(o.look)}, ablaze` : o.same ? `${n(o.look)}, stronger` : n(o.look);
}
function optKey(o) { return o.look + (o.layer ? '+' + o.layer : '') + (o.blaze ? '!' : ''); }

function paintWeapons(full) {
  const box = $('#wbody');
  if (full) clearViews();
  if (wTab === 'classes') {
    if (full) {
      box.innerHTML = `<p class="hint">Each class keeps one model through every tier; the tiers make its look stronger (I faint, II a glowing edge, III full, Legendary all of it plus a second look). The looks are now made on the model itself: the steel glows through its own surface, every particle leaves a real point of the blade or the heads, and the light round it is a 3D volume, so no angle shows a flat card or an outline. The models wear Skyrim's own textures and normal maps. Drag to turn, scroll to zoom.</p>
<label class="cmp"><input type="checkbox" id="cmpold"> Compare with the old flat art (what the game draws today)</label>
<div class="chips" id="clsch">${D.classes.map((c, i) => `<button class="chip" data-cls="${c.id}" aria-pressed="${i === 0}">${esc(c.name)}</button>`).join('')}</div><div id="clsbody"></div>`;
      $('#cmpold').onchange = e => { COMPARE = e.target.checked; VIEWS.forEach(v => v.setCompare && v.setCompare(COMPARE)); };
      $('#clsch').onclick = e => { const b = e.target.closest('.chip'); if (!b) return; $$('#clsch .chip').forEach(x => x.setAttribute('aria-pressed', String(x === b))); drawClass(b.dataset.cls); };
      drawClass(D.classes[0].id);
    } else paintClass();
  } else if (wTab === 'flasks') {
    if (full) drawFlasks(); else paintFlasks();
  } else if (wTab === 'armour') {
    if (full) drawArmour(); else paintArmour();
  } else if (wTab === 'wonders') {
    if (full) drawWonders(); else paintWonders();
  } else if (wTab === 'kits') {
    if (full) drawKits(); else paintKits();
  } else if (wTab === 'relics') {
    if (full) drawRelics(); else paintRelics();
  } else if (wTab === 'spells') {
    if (full) drawSpells();
  } else if (wTab === 'light') {
    drawLight();
  } else if (wTab === 'movesets') {
    if (full) drawMovesets(); else paintMovesets();
  } else if (wTab === 'tablet') {
    if (full) drawTablet(); else paintTablet();
  } else {
    box.innerHTML = `<p class="hint">The Test Range: a place in the game where each new effect plays on dummies, one labelled step at a time, so you can record it with NVIDIA. Your clips come from your Videos folder into this page, next to what they show. It comes once the element kits are picked.</p>
${(D.clips || []).length ? `<div class="wgrid">${D.clips.map(c => `<div class="clip"><video src="${esc(c.file)}" controls preload="metadata" playsinline></video><div class="wb"><b>${esc(c.title)}</b><p class="muted">${esc(c.when)}</p></div></div>`).join('')}</div>` : '<p class="empty">No clips yet.</p>'}`;
  }
}
// ---- (Noah, Nov 29: "I also want to change the Light orb can you give me like 5 previews to choose from for players light source? could
// be a hip lantern or something else") five lights you carry through the night, each on you from behind at night, lighting the ground
const LIGHTS = [
  // (Noah, Nov 29, his choice: "a player aura of light embers of fire not dense enough to blind vision titled "Dragonborn Cloak" as an
  // equipable and unequipable item") - in the game now (tools/dragoncloak.py), replacing the Light Orb
  { id: 'cloak', name: 'Dragonborn Cloak (your pick)', about: 'Your note, built: fire-embers drifting up all round you from your feet to your shoulders, sparse and kept out from your body so they never cloud your view. It lights everything within 15 m in ember-warm light. It\'s an item in your inventory: worn, it glows; taken off, it goes dark. It replaces the Light Orb.', light: '#ff9a4a', at: [50, 66], r: 40 },
  { id: 'lantern', name: 'Hip Lantern', about: 'An iron lantern hooked to your belt at the left hip: a warm candle flame behind smoked glass that sways with your steps and throws a pool of firelight round your feet. Most like Skyrim.', light: '#ffb45a', at: [43, 67], r: 34 },
  { id: 'wisp', name: 'Ember Wisp', about: 'A small spirit of embers that floats at your shoulder and slowly circles you, trailing sparks; its light moves with it, so the shadows turn as it goes round.', light: '#ff8a3c', at: [62, 40], r: 34 },
  { id: 'soul', name: 'Soul Cage', about: 'A little caged soul hung from your right shoulder plate: a cold blue-white light that breathes slowly, ghostly, like the Echo Altar\'s.', light: '#9fd0ff', at: [57, 45], r: 32 },
  { id: 'rune', name: 'Rune Brand', about: 'A rune burned into the back of your left glove, glowing gold and pulsing faintly with your heartbeat; it lights what\'s in front of your hand.', light: '#ffd36e', at: [36, 63], r: 28 },
  { id: 'censer', name: 'Shrine Censer', about: 'A small brass censer on a chain at your hip, swinging gently: embers glow through its holes and a thin incense smoke curls up from it.', light: '#ffa24a', at: [56, 66], r: 30 },
];
function lightSvg(id) {
  // (you from behind: hood, cloak over the shoulders, arms, the belt, legs apart)
  const fig = `<path class="fig" d="M50 27c-3.6 0-6 2.8-6 6.4 0 2.6 1.2 4.6 3 5.6l-6.6 2.6c-3 1.2-4.6 3.6-5.2 7l-2.6 13.4c-.3 1.6.6 2.6 1.8 2.6s1.8-.8 2.1-2.2l2.4-10.6.4 12.4-1.2 4h1.8l-.6 23.8h5.4l2.2-20.6h2l2.2 20.6h5.4l-.6-23.8h1.8l-1.2-4 .4-12.4 2.4 10.6c.3 1.4.9 2.2 2.1 2.2s2.1-1 1.8-2.6l-2.6-13.4c-.6-3.4-2.2-5.8-5.2-7l-6.6-2.6c1.8-1 3-3 3-5.6 0-3.6-2.4-6.4-6-6.4z"/><path d="M41.6 62.4h16.8" stroke="#3a2c20" stroke-width="1.2"/>`;
  const L = {
    cloak: `<g><circle cx="63.1" cy="67.3" r="0.74" fill="#ff8a3c" class="ember" style="animation-delay:-2.56s;animation-duration:2.27s"/><circle cx="34.8" cy="47.5" r="0.44" fill="#ff8a3c" class="ember" style="animation-delay:-2.55s;animation-duration:3.50s"/><circle cx="37.7" cy="73.7" r="0.54" fill="#ff8a3c" class="ember" style="animation-delay:-2.01s;animation-duration:3.37s"/><circle cx="66.1" cy="40.8" r="0.72" fill="#ffd27a" class="ember" style="animation-delay:-0.79s;animation-duration:3.07s"/><circle cx="44.2" cy="74.7" r="0.42" fill="#ffd27a" class="ember" style="animation-delay:-0.00s;animation-duration:2.41s"/><circle cx="37.2" cy="82.9" r="0.38" fill="#ff8a3c" class="ember" style="animation-delay:-1.23s;animation-duration:2.22s"/><circle cx="38.3" cy="45.8" r="0.63" fill="#ffd27a" class="ember" style="animation-delay:-0.01s;animation-duration:2.45s"/><circle cx="45.4" cy="83.3" r="0.51" fill="#ff8a3c" class="ember" style="animation-delay:-1.63s;animation-duration:2.24s"/><circle cx="42.3" cy="65.7" r="0.76" fill="#ff8a3c" class="ember" style="animation-delay:-0.41s;animation-duration:3.20s"/><circle cx="37.9" cy="40.9" r="0.36" fill="#ff8a3c" class="ember" style="animation-delay:-1.56s;animation-duration:3.37s"/><circle cx="56.1" cy="79.5" r="0.60" fill="#ffd27a" class="ember" style="animation-delay:-1.00s;animation-duration:2.65s"/><circle cx="38.8" cy="50.4" r="0.50" fill="#ff8a3c" class="ember" style="animation-delay:-0.92s;animation-duration:3.19s"/><circle cx="65.1" cy="45.9" r="0.60" fill="#ff8a3c" class="ember" style="animation-delay:-0.47s;animation-duration:3.50s"/><circle cx="64.7" cy="92.2" r="0.52" fill="#ffd27a" class="ember" style="animation-delay:-1.75s;animation-duration:2.23s"/><circle cx="60.6" cy="67.0" r="0.44" fill="#ffd27a" class="ember" style="animation-delay:-0.04s;animation-duration:2.26s"/><circle cx="42.7" cy="81.1" r="0.70" fill="#ffd27a" class="ember" style="animation-delay:-0.67s;animation-duration:2.82s"/><circle cx="37.4" cy="50.3" r="0.80" fill="#ffd27a" class="ember" style="animation-delay:-0.89s;animation-duration:2.56s"/><circle cx="61.6" cy="85.7" r="0.57" fill="#ffd27a" class="ember" style="animation-delay:-2.29s;animation-duration:3.08s"/><circle cx="36.1" cy="78.0" r="0.62" fill="#ff8a3c" class="ember" style="animation-delay:-0.49s;animation-duration:2.57s"/><circle cx="47.0" cy="72.9" r="0.46" fill="#ff8a3c" class="ember" style="animation-delay:-2.14s;animation-duration:2.42s"/><circle cx="66.3" cy="42.7" r="0.75" fill="#ff8a3c" class="ember" style="animation-delay:-0.76s;animation-duration:3.44s"/><circle cx="34.8" cy="61.7" r="0.42" fill="#ffd27a" class="ember" style="animation-delay:-1.24s;animation-duration:2.49s"/><circle cx="42.0" cy="83.3" r="0.61" fill="#ffd27a" class="ember" style="animation-delay:-0.83s;animation-duration:2.96s"/><circle cx="61.2" cy="73.7" r="0.55" fill="#ff8a3c" class="ember" style="animation-delay:-0.05s;animation-duration:2.26s"/></g>`,
    lantern: `<g class="sway" style="transform-origin:44px 62px" transform="translate(-1,1)"><line x1="44" y1="58" x2="44" y2="62" stroke="#3a2c20" stroke-width=".8"/><rect x="41.6" y="62" width="4.8" height="6.4" rx=".8" fill="#2a2018" stroke="#6a5030" stroke-width=".5"/><rect x="42.4" y="62.8" width="3.2" height="4.8" fill="#ffcf7a" class="flick"/><path d="M41.2 62 h5.6 l-1-1.4 h-3.6z" fill="#3a2c20"/></g>`,
    wisp: `<g class="orbit" style="transform-origin:50px 46px"><circle cx="62" cy="40" r="1.6" fill="#fff1c8" class="flick"/><circle cx="62" cy="40" r="3.6" fill="#ff8a3c" opacity=".55"/><circle cx="59" cy="42" r=".7" fill="#ffb060"/><circle cx="57" cy="43.4" r=".5" fill="#ff8a3c"/><circle cx="55.4" cy="44.2" r=".35" fill="#c8401c"/></g>`,
    soul: `<g><line x1="57" y1="41" x2="57" y2="43" stroke="#555" stroke-width=".5"/><path d="M54.8 43h4.4v5.4h-4.4z" fill="none" stroke="#8a8f99" stroke-width=".45"/><path d="M56.3 43v5.4M57.7 43v5.4" stroke="#8a8f99" stroke-width=".3"/><circle cx="57" cy="45.8" r="1.5" fill="#e6f4ff" class="breathe"/></g>`,
    rune: `<g class="pulse" transform="translate(-5,3)"><circle cx="41" cy="60" r="2.2" fill="none" stroke="#ffd36e" stroke-width=".5"/><path d="M41 58.4v3.2M39.8 59.6l2.4 1.2" stroke="#fff0c0" stroke-width=".45"/></g>`,
    censer: `<g class="sway2" style="transform-origin:56px 62px" transform="translate(0,1)"><line x1="56" y1="58" x2="56" y2="62.5" stroke="#6a5030" stroke-width=".4"/><circle cx="56" cy="64" r="2" fill="#8a6a30" stroke="#c9a04a" stroke-width=".3"/><circle cx="55.3" cy="63.6" r=".35" fill="#ffb24a" class="flick"/><circle cx="56.7" cy="64.3" r=".35" fill="#ffb24a" class="flick"/><path class="smoke" d="M56 61c-1-2 1-3 0-5s1-3 0-5" fill="none" stroke="rgba(220,210,200,.35)" stroke-width=".6"/></g>`,
  };
  return `<svg class="lsvg" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">${fig}${L[id]}</svg>`;
}
function drawLight() {
  clearViews();
  const box = $('#wbody');
  box.innerHTML = `<p class="hint">Your light through the night. Your pick, the Dragonborn Cloak, is in the game now in place of the Light Orb. Five to choose from, each shown on you from behind on a night in Riverwood, lighting the ground round you as it would in the game. Pick one and it replaces the orb in the next build (it keeps the orb's reach: about 15 m).</p>
<div class="lgrid">${LIGHTS.map(l => `<article class="wcard lcard" data-lsrc="${l.id}"><div class="lstage" style="--lc:${l.light};--lx:${l.at[0]}%;--ly:${l.at[1]}%;--lr:${l.r}%"><div class="bg" style="background-image:url('frames/night.jpg')"></div><div class="lpool"></div>${lightSvg(l.id)}</div><div class="wb"><h4>${esc(l.name)}</h4><p>${esc(l.about)}</p><div class="row"><button class="btn pass" data-lpick="${l.id}" aria-pressed="false">Pick this light</button></div></div></article>`).join('')}</div>
<textarea rows="2" id="lnote" placeholder="Anything about your light (optional)" aria-label="Note on your light" style="margin-top:12px"></textarea><span class="saved" id="lsaved"></span>`;
  box.onclick = async e => { const b = e.target.closest('button[data-lpick]'); if (!b) return; const prev = DB.get('lightsrc', 'pick') || {}; await saveTo('lightsrc', 'pick', { pick: prev.pick === b.dataset.lpick ? '' : b.dataset.lpick, note: $('#lnote').value.slice(0, 2000) }, $('#lsaved')); paintLight(); };
  box.onchange = async e => { if (e.target.id !== 'lnote') return; const prev = DB.get('lightsrc', 'pick') || {}; await saveTo('lightsrc', 'pick', { pick: prev.pick || '', note: e.target.value.slice(0, 2000) }, $('#lsaved')); };
  paintLight();
}
function paintLight() {
  const box = $('#wbody'); if (!box || wTab !== 'light') return;
  const p = DB.get('lightsrc', 'pick') || {};
  $$('[data-lsrc]', box).forEach(a => { const on = p.pick === a.dataset.lsrc; a.dataset.picked = String(on); const b = $('button', a); b.setAttribute('aria-pressed', String(on)); b.textContent = on ? 'Your pick' : 'Pick this light'; });
  const n = $('#lnote'); if (n && document.activeElement !== n) n.value = p.note || '';
}
// ---- the Movesets tab (Noah, Nov 29: "include the echo alter freeing animations with new options to choose. The tablet animations as it
// has currently. ... previews and options of what each weapon fighting style and attack animations they could have. for the class weapons,
// tablet, wonders and normal skyrim weapons"): each played on you, the dead in front of you; click a design to watch it, then Use it
const MVV = {};
function mvBlock(id, name, cls, key, opts, sub) {
  return `<div class="abcol mvst" data-mvs="${esc(id)}" data-cls="${esc(cls)}" data-key="${esc(key || '')}"><div class="classhead"><h4 style="font-size:17px">${esc(name)}</h4>${sub ? `<span>${esc(sub)}</span>` : ''}</div>
<div class="cvw"><canvas aria-label="${esc(name)}, playing"></canvas></div>
<div class="mvopts">${opts.map(o => `<button class="mvopt" data-sty="${esc(o.id)}"><b>${esc(o.name)}</b><span>${esc(o.what)}</span></button>`).join('')}</div>
<div class="row"><button class="btn pass" data-mvuse="${esc(id)}" aria-pressed="false">Use this</button><span class="saved"></span></div>
<textarea rows="1" placeholder="What to change (optional)" aria-label="Note on ${esc(name)}"></textarea></div>`;
}
function mvOpts(id) { if (id === 'altar') return D.altarfree; for (const g of D.movestyles) for (const it of g.items) if (it.id === id) return it.styles; return []; }
function mvStart(col) {
  if (!GL.ok || col.__v) return;
  const v = actionView($('canvas', col), { altar: col.dataset.mvs === 'altar' }); VIEWS.push(v); col.__v = v; MVV[col.dataset.mvs] = v;
  v.setPlayer(col.dataset.cls, col.dataset.key || null, 'o1');
  const p = DB.get('mvpick', col.dataset.mvs) || {}, opts = mvOpts(col.dataset.mvs), o = opts.find(x => x.id === p.pick) || opts[0];
  mvPlay(col, o.id);
}
function mvPlay(col, sid) {
  const o = mvOpts(col.dataset.mvs).find(x => x.id === sid); if (!o || !col.__v) return;
  if (o.clips) col.__v.clips(o.clips, o.heavyAt, 'fire'); else col.__v.script(o.acts, col.dataset.mvs === 'altar' ? 'holy' : 'fire');
  $$('.mvopt', col).forEach(b => b.classList.toggle('playing', b.dataset.sty === sid)); col.dataset.showing = sid;
}
function drawMovesets() {
  clearViews();
  const box = $('#wbody'), M = D.movesets, st = { todo: 'To make', doing: 'Being made', review: 'Yours to review', done: 'In the game' };
  box.innerHTML = `<p class="hint">How you move: freeing an altar, the Tablet's roll, and how every weapon fights - Skyrim's own three-swing chains (your pick: no MCO) and a heavy. Click a design to watch it played, then Use it; what you pick is keyed into our own animation files for the game.</p>
<h3 class="sub">1. Freeing an Echo Altar</h3><p class="hint">Your pick is in the game now. Once a city's Dragon Priest has fallen (its trials done before him), any of you lays a hand on its Echo Altar to free it, and the freeing plays as it does today: the charge, the burst, the runes growing, the stone lit blue and the stones rising. Shown on the real Echo Altar, its stones idling as they do in the game.</p>
<div class="abgrid one">${mvBlock('altar', 'Freeing an altar', 'summoner', 'cw_staff', D.altarfree, 'Played with the Summoner')}</div>
<h3 class="sub">2. The Tablet's roll</h3><p class="hint">As it is now: your pick, the Storm, rolls the lineup's own weapons. The four rolls are here to compare; the pick is in Tablet lineup too.</p>
<div class="chips" id="mvrollrar">${['rare', 'epic', 'legendary'].map(r => `<button class="chip" data-rr="${r}" aria-pressed="${r === rollRar}"><span class="dot" style="background:${RCOL[r]}"></span>${RNAME[r]} win</button>`).join('')}</div>
<div class="wgrid">${D.rolls.map(r => `<article class="wcard" data-roll="${r.id}"><canvas aria-label="${esc(r.name)}, playing"></canvas><div class="wb"><h4>${esc(r.name)}</h4><p>${esc(r.about)}</p><div class="row"><button class="btn pass" data-rpick="${r.id}" aria-pressed="false">Pick this roll</button></div></div></article>`).join('')}</div>
<h3 class="sub">3. How each weapon fights</h3><p class="hint">These are the game's own animations now, read from your install and played on you at their real speed and weight. Each light attack runs into the next where the game allows, then the power attack follows. Skyrim's own chains are first (your pick: no MCO). The MCO set your game plays now, while MCO is installed, is last for comparison. Bows still show the old sketch.</p>
${D.movestyles.map((g, gi) => `<details class="cat mvgrp" data-g="${gi}"${gi === 0 ? ' open' : ''}><summary><h4>${esc(g.group)}</h4><span class="meta">${g.items.length} weapons</span></summary><div class="body"><div class="abgrid">${g.items.map(it => mvBlock(it.id, it.name, it.cls, it.key, it.styles)).join('')}</div></div></details>`).join('')}
<details class="more"><summary>How our animations are made (the plan, every set's clips)</summary><p class="hint">${esc(M.about)}</p><ol class="steps">${M.steps.map(x => `<li>${esc(x)}</li>`).join('')}</ol>
<p class="hint">${esc(M.clipsAbout)}</p><div class="chips">${M.clips.map(c => `<span class="chip" aria-pressed="false" title="${esc(c[1])}">${esc(c[0])}</span>`).join('')}</div>
${M.groups.map(([g, rows]) => `<h4>${esc(g)}</h4><div class="mvtab">${rows.map(r => `<div class="mvrow"><b>${esc(r.name)}</b><span class="pill st-${r.st === 'done' ? 'done' : r.st === 'todo' ? 'idea' : 'ready'}">${esc(st[r.st] || r.st)}</span><span class="muted">${esc(r.note)}</span></div>`).join('')}</div>`).join('')}<p>${esc(M.now)}</p></details>`;
  mvStart($('[data-mvs="altar"]', box));
  $$('.mvgrp', box).forEach(d => { const go = () => $$('.mvst', d).forEach(mvStart); if (d.open) go(); d.addEventListener('toggle', () => { if (d.open) go(); }); });
  if (GL.ok) $$('.wcard[data-roll]', box).forEach(a => { const v = rollView($('canvas', a), a.dataset.roll, tabLineup().map(w => ({ key: 'tab_' + w.id, rar: rarOf(w.id) }))); v.setRarity(rollRar); VIEWS.push(v); a.__v = v; });
  box.onclick = async e => {
    const o = e.target.closest('button[data-sty]'); if (o) { const col = o.closest('[data-mvs]'); mvStart(col); mvPlay(col, o.dataset.sty); return; }
    const u = e.target.closest('button[data-mvuse]'); if (u) { const col = u.closest('[data-mvs]'), prev = DB.get('mvpick', col.dataset.mvs) || {}, sid = col.dataset.showing || mvOpts(col.dataset.mvs)[0].id;
      await saveTo('mvpick', col.dataset.mvs, { pick: prev.pick === sid ? '' : sid, note: $('textarea', col).value.slice(0, 2000) }, $('.saved', col)); paintMovesets(); return; }
    const rr = e.target.closest('#mvrollrar button[data-rr]'); if (rr) { rollRar = rr.dataset.rr; $$('#mvrollrar .chip').forEach(c => c.setAttribute('aria-pressed', String(c === rr))); $$('.wcard[data-roll]', box).forEach(a => a.__v && a.__v.setRarity(rollRar)); return; }
    const rp = e.target.closest('button[data-rpick]'); if (rp) { const prev = DB.get('tabroll', 'pick') || {}; await saveTo('tabroll', 'pick', Object.assign({}, prev, { pick: prev.pick === rp.dataset.rpick ? '' : rp.dataset.rpick }), null); paintMovesets(); }
  };
  box.onchange = async e => { if (e.target.tagName !== 'TEXTAREA') return; const col = e.target.closest('[data-mvs]'); if (!col) return; const prev = DB.get('mvpick', col.dataset.mvs) || {};
    await saveTo('mvpick', col.dataset.mvs, { pick: prev.pick || '', note: e.target.value.slice(0, 2000) }, $('.saved', col)); };
  paintMovesets();
}
function paintMovesets() {
  const box = $('#wbody'); if (!box || wTab !== 'movesets') return;
  $$('[data-mvs]', box).forEach(col => { const p = DB.get('mvpick', col.dataset.mvs) || {}; $$('.mvopt', col).forEach(b => b.setAttribute('aria-pressed', String(p.pick === b.dataset.sty)));
    const ub = $('button[data-mvuse]', col); ub.setAttribute('aria-pressed', String(!!p.pick)); ub.textContent = p.pick ? 'Your pick: ' + ((mvOpts(col.dataset.mvs).find(x => x.id === p.pick) || {}).name || '') : 'Use this';
    const ta = $('textarea', col); if (document.activeElement !== ta) ta.value = p.note || ''; });
  const rp = (DB.get('tabroll', 'pick') || {}).pick;
  $$('.wcard[data-roll]', box).forEach(a => { const on = rp === a.dataset.roll; a.dataset.picked = String(on); const b = $('button', a); b.setAttribute('aria-pressed', String(on)); b.textContent = on ? 'Your pick' : 'Pick this roll'; });
}
let curCls = null;
function drawClass(id) {
  clearViews(); curCls = id; tierSig = '';
  const c = D.classes.find(x => x.id === id), box = $('#clsbody');
  box.innerHTML = `<div class="classblock" data-cls="${c.id}"><div class="classhead"><h4>${esc(c.name)}: ${esc(c.weapon)}</h4><span>Today: ${esc(c.now)}</span></div>
<h3 class="sub">1. The model</h3>
<div class="wgrid">${c.cands.map(m => `<article class="wcard" data-key="${m.key}"${m.ours ? ` data-ours="${m.ours}"` : ''}><canvas aria-label="${esc(m.name)}, turnable 3D model"></canvas><div class="wb"><h4>${esc(m.name)}</h4><p>${esc(m.src)}</p>
<div class="row"><button class="btn pass" data-pick="${m.key}" aria-pressed="false">Pick this model</button></div></div></article>`).join('')}</div>
<textarea rows="1" placeholder="A note on the ${esc(c.name)}'s model (optional)" aria-label="Note on the ${esc(c.name)} model" style="margin-top:10px" data-note="model"></textarea><span class="saved" data-sv="model"></span>
<div id="tiers"></div></div>`;
  // (Noah, Nov 29: "remove the effect look on the models preview ... 1. The model") the bare model: its looks are in 2. below
  $$('.wcard[data-key]', box).forEach(a => view3d($('canvas', a), a.dataset.key, { look: 'o1', bare: true, vol: false }));
  box.onclick = async e => {
    const pb = e.target.closest('button[data-pick]');
    if (pb) { const prev = DB.get('cwpick', c.id) || {}; await saveTo('cwpick', c.id, { model: prev.model === pb.dataset.pick ? '' : pb.dataset.pick, note: $('[data-note="model"]', box).value.slice(0, 2000) }, $('[data-sv="model"]', box)); paintClass(true); return; }
    const tb = e.target.closest('button[data-tier]');
    if (tb) { const prev = DB.get('tierlook', c.id) || {}, t = tb.dataset.tier, ok = tb.dataset.opt, cur = prev[t] && optKey(prev[t]) === ok;
      const o = JSON.parse(tb.dataset.o); const row = Object.assign({}, prev, { [t]: cur ? null : o });
      await saveTo('tierlook', c.id, row, $('[data-sv="tiers"]', box)); paintClass(true); }
  };
  box.onchange = async e => {
    if (e.target.dataset.note === 'model') { const prev = DB.get('cwpick', c.id) || {}; await saveTo('cwpick', c.id, { model: prev.model || '', note: e.target.value.slice(0, 2000) }, $('[data-sv="model"]', box)); }
    if (e.target.dataset.note === 'tiers') { const prev = DB.get('tierlook', c.id) || {}; await saveTo('tierlook', c.id, Object.assign({}, prev, { note: e.target.value.slice(0, 2000) }), $('[data-sv="tiers"]', box)); }
  };
  paintClass(true);
}
// (Nov 29) the tier ladder: Base, I, II, III, Legendary - [id, name, what shows, the tier the game counts it as]
const LADDER = [['b', 'Base', 'The bare model', 0], ['t1', 'Tier I', 'Light in the faces', 1], ['t2', 'Tier II', '+ a line along the edges', 2], ['t3', 'Tier III', 'The whole look', 3], ['t4', 'Legendary', '+ a second look, brighter', 4]];
const LADDER_RAMP = [['b', 'Base', 'The bare model', 0], ['t1', 'Tier I', 'The whole look, faint', 1], ['t2', 'Tier II', 'Brighter', 2], ['t3', 'Tier III', 'Brighter still', 3], ['t4', 'Legendary', 'Its brightest', 4]];
// (the art each picked model wears: our own models' own art)
const ART_OF = { cw_staff: 'cls_staff_radiant', cw_wand: 'cls_wand_carian', cw_rapier: 'cls_rapier_ss_none' };
// what each class's Legendary lays over its look today (the game's _L arts); none: the look alone, brighter
const LEG_LAYER = { summoner: 'o3', spellsword: 'o2', alchemist: '', destruction: '' };
const CUR_LOOK = { summoner: 'o1', spellsword: 'o1', alchemist: 'o3', destruction: 'o1' };
const ASKED_LOOK = { destruction: 'o6' };   // (the Elemental Trinity, his ask of Nov 29)
const LEG_SELF = { alchemist: true };       // (Nov 29 afternoon: the Alchemist's Legendary is its own flame twice over, brighter - the game's alch_L)
// (Noah, Nov 29 afternoon: "the spellsword should have a different look depending on what element the spell on the other hand is")
// the rapier's look shown in each element, as the game switches it by the spell in your other hand
const SS_ELS = [['none', 'No spell'], ['fire', 'Fire'], ['frost', 'Frost'], ['shock', 'Shock'], ['sun', 'Sun'], ['blood', 'Arcane']];
let ssEl = 'fire';
// (what the game wears in each element today: tools/weaponfx.py BV_PICK - its look and its Legendary's)
const SS_BASE = { none: ['o1', 'o2'], fire: ['o2', 'o1'], frost: ['o1', 'o2'], shock: ['o1', 'o2'], sun: ['o1', 'o2'], blood: ['o1', 'o2'] };
// the Spellsword's picks are kept per element (ladder_fire, layer_fire ...); the rest as they were
const elPicks = (c, picks) => c.id !== 'spellsword' ? picks : { ladder: picks['ladder_' + ssEl] || (ssEl === 'none' ? picks.ladder : '') || '', layer: picks['layer_' + ssEl] != null ? picks['layer_' + ssEl] : (ssEl === 'none' ? picks.layer : SS_BASE[ssEl][1]), note: picks.note };
const looksOf = c => c.ellooks && c.ellooks[ssEl] ? c.ellooks[ssEl] : c.looks;
function ladders(c, picks) {
  const ids = looksOf(c).map(l => l.id), cur = picks.ladder || (c.id === 'spellsword' ? SS_BASE[ssEl][0] : CUR_LOOK[c.id]) || ids[0];
  const lay = look => { const l = picks.ladder === look && picks.layer != null ? picks.layer : c.id === 'spellsword' ? SS_BASE[ssEl][1] : LEG_LAYER[c.id]; return l === look ? ids.find(x => x !== look) : l; };
  // (Noah, Nov 29 afternoon: "I don't see the fire, frost, and lightning look on the [Carian] wand") a look made at his ask always
  // has its row, second after his own
  const asked = ASKED_LOOK[c.id] && ids.includes(ASKED_LOOK[c.id]) && ASKED_LOOK[c.id] !== cur ? [ASKED_LOOK[c.id]] : [];
  const order = [cur].concat(asked, ids.filter(x => x !== cur && !asked.includes(x))).slice(0, 3);
  return order.map((look, i) => ({ look, layer: LEG_SELF[c.id] && look === cur ? look : (lay(look) || ''), cur: i === 0 && !picks.ladder }));
}
const ladName = (c, L) => (looksOf(c).find(l => l.id === L.look) || {}).name || L.look;
function ladAbout(c, L) { const n = id => (looksOf(c).find(l => l.id === id) || {}).name || id; return L.layer === L.look ? 'Tier II to Legendary the same flame; Legendary burns it twice over, brighter.' : L.layer ? `Legendary lays ${n(L.layer)} over it.` : 'Legendary: the whole look, brighter.'; }
let tierSig = '';
function paintClass(rebuildTiers) {
  if (!curCls) return;
  const c = D.classes.find(x => x.id === curCls), box = $('#clsbody'); if (!box) return;
  const p = DB.get('cwpick', c.id) || {};
  $$('.wcard[data-key]', box).forEach(a => { const on = p.model === a.dataset.key; a.dataset.picked = String(on); if (a.dataset.ours) a.dataset.oursOn = String(p.model === a.dataset.ours); const b = $('button[data-pick]', a); b.setAttribute('aria-pressed', String(on)); b.textContent = on ? 'Your pick' : 'Pick this model'; });
  const ta = $('[data-note="model"]', box); if (document.activeElement !== ta) ta.value = p.note || '';
  const picks = DB.get('tierlook', c.id) || {}, key = p.model;
  const tiers = $('#tiers', box);
  if (!key) { tiers.innerHTML = `<h3 class="sub">2. Its look at each tier</h3><p class="empty">Pick the model first: its tier looks show here, on it.</p>`; tierSig = ''; return; }
  const art = key === 'cw_rapier' ? 'cls_rapier_ss_' + ssEl : (ART_OF[key] || key), ep = elPicks(c, picks), lads = ladders(c, ep), sig = art + '|' + JSON.stringify(lads);
  if (sig !== tierSig) {
    tierSig = sig;
    VIEWS.filter(v => v.cv.closest('#tiers')).forEach(v => { GL.remove(v); VIEWS.splice(VIEWS.indexOf(v), 1); });
    tiers.innerHTML = `<h3 class="sub">2. Its look at each tier</h3><p class="hint">(Your note, Nov 29: less busy, and a bigger difference from one tier to the next.) Each tier now shows more of one look's own parts, so you can tell them apart at a glance: <b>Base</b> the bare model; <b>Tier I</b> only a soft light in the steel's faces; <b>Tier II</b> and one clean line of light along the edges; <b>Tier III</b> the whole look; <b>Legendary</b> the whole look with a second laid over it, brighter. Pick the row you want - the game shows exactly these parts at each tier.</p>`
      + (key === 'cw_rapier' ? `<div class="chips" id="ssel" role="group" aria-label="The spell in your other hand">${SS_ELS.map(([e, n]) => `<button class="chip" data-el="${e}" aria-pressed="${e === ssEl}">${n}</button>`).join('')}</div><p class="hint">The spell in your other hand picks the rapier's look - pick one to see its ladder.</p>` : '')
      + lads.map((L, i) => `<div class="ladder" data-lad="${i}"><div class="classhead"><h4 style="font-size:18px">${esc(ladName(c, L))}</h4><span>${esc(ladAbout(c, L))}</span></div>
<div class="ladrow">${(c.id === 'destruction' ? LADDER_RAMP : LADDER).map(([t, tn, tsub]) => `<figure class="ladcell"><canvas aria-label="${esc(ladName(c, L))} at ${tn}, turning"></canvas><figcaption><b>${tn}</b><span>${tsub}</span></figcaption></figure>`).join('')}</div>
<div class="row"><button class="btn pass" data-ladder="${i}" aria-pressed="false">Use this look</button>${L.cur ? '<span class="lbl">&nbsp;Your look today, redesigned</span>' : ''}</div></div>`).join('')
      + `<textarea rows="2" data-note="tiers" placeholder="Anything about the tier looks (optional)" aria-label="Note on the tier looks" style="margin-top:12px"></textarea><span class="saved" data-sv="tiers"></span><div id="abil"></div>`;
    lads.forEach((L, i) => $$(`.ladder[data-lad="${i}"] canvas`, tiers).forEach((cv, k) => {
      // (Noah, Nov 29 evening: the Carian Wand "gets brighter through the tiers") the wand's whole look from Tier I, brighter each tier
      // - as the game does it (src/WeaponFx.cpp kRamp); the others show more of their look each tier
      const ramp = c.id === 'destruction', RAMP = [0, .45, .7, 1, 1.35];
      const t = LADDER[k][3], v = view3d(cv, art, { look: L.look, gain: ramp ? RAMP[t] : t === 4 ? 1.35 : 1, vol: false, spin: true });
      if (!v) return;
      const apply = () => { tierParts(v.fx, ramp && t >= 1 ? Math.max(t, 3) : t); if (t === 4 && L.layer) { v.layer(L.layer, 0.8); tierParts(v.fx2, 4); } };
      const wait = setInterval(() => { if (v.fx) { clearInterval(wait); apply(); } }, 120);
    }));
    tiers.onclick = async e => { const ch = e.target.closest('#ssel button[data-el]'); if (ch) { ssEl = ch.dataset.el; tierSig = ''; paintClass(true); return; }
      const b = e.target.closest('button[data-ladder]'); if (!b) return; const L = lads[+b.dataset.ladder], prev = DB.get('tierlook', c.id) || {}, pe = elPicks(c, prev);
      const on = pe.ladder === L.look && (pe.layer || '') === (L.layer || '');
      const row = Object.assign({}, prev, c.id === 'spellsword' && ssEl !== 'none' ? { ['ladder_' + ssEl]: on ? '' : L.look, ['layer_' + ssEl]: on ? '' : (L.layer || '') } : { ladder: on ? '' : L.look, layer: on ? '' : (L.layer || '') });
      delete row.savedAt; await saveTo('tierlook', c.id, row, $('[data-sv="tiers"]', tiers)); paintClass(); };
    drawAbil(c, key, picks.ladder || lads[0].look);
  }
  paintAbil(c);
  $$('.ladder', tiers).forEach(a => { const L = lads[+a.dataset.lad], on = ep.ladder === L.look && (ep.layer || '') === (L.layer || ''); a.dataset.picked = String(on); const b = $('button', a); b.setAttribute('aria-pressed', String(on)); b.textContent = on ? 'Your pick' : 'Use this look'; });
  const tn = $('[data-note="tiers"]', tiers); if (tn && document.activeElement !== tn) tn.value = picks.note || '';
}

// ---- each class's own moves (Nov 27: "Own moves, like the Tablet"): a Light, a Heavy and a Special only that class has, each with
// three designs to pick from, shown in action - you in the class's set, holding your model, against the night's dead
const ABVIEWS = {};
function abilEl(c) { const m = D.moves[c.id], p = DB.get('abil', c.id) || {}; return (m.els || [m.el]).includes(p.el) ? p.el : m.el; }
function drawAbil(c, key, look) {
  const M = D.moves[c.id], box = $('#abil'); if (!box || !M) return;
  const el = abilEl(c), kit = D.kits.find(k => k.id === el);
  box.innerHTML = `<h3 class="sub">3. Its own moves</h3><p class="hint">${esc(M.why)} Each move is the ${esc(c.name)}'s alone; your ${esc(kit.name)} kit decides how it looks, and each tier makes it stronger. Click a design to watch it, then Use it.</p>
${(M.els || []).length > 1 ? `<div class="chips" id="abel">${M.els.map(e => { const k = D.kits.find(x => x.id === e); return `<button class="chip" data-abel="${e}" aria-pressed="${e === el}"><span class="dot" style="background:${k.col}"></span>${esc(k.name)}</button>`; }).join('')}<span class="muted" style="align-self:center">See it in each element: the rapier follows the spell in your other hand.</span></div>` : ''}
<div class="abgrid">${M.moves.map(([w, wn, opts]) => `<div class="abcol" data-ab="${w}"><div class="classhead"><h4 style="font-size:18px">${esc(wn)}</h4></div>
<div class="cvw"><canvas aria-label="${esc(wn)}, playing"></canvas></div>
<div class="mvopts">${opts.map(([id, n, what]) => `<button class="mvopt" data-mv="${id}"><b>${esc(n)}</b><span>${esc(what)}</span></button>`).join('')}</div>
<div class="row"><button class="btn pass" data-abuse="${w}" aria-pressed="false">Use this</button><span class="saved" data-sv="ab_${w}"></span></div></div>`).join('')}</div>
<textarea rows="2" data-note="abil" placeholder="Anything about the ${esc(c.name)}'s moves (optional)" aria-label="Note on the ${esc(c.name)} moves" style="margin-top:12px"></textarea><span class="saved" data-sv="abil"></span>`;
  const p = DB.get('abil', c.id) || {};
  for (const [w, , opts] of M.moves) {
    const col = $(`.abcol[data-ab="${w}"]`, box), cv = $('canvas', col);
    if (GL.ok) { const v = actionView(cv); VIEWS.push(v); ABVIEWS[w] = v; v.setPlayer(c.id, key, look); }
    playAbil(c, w, p['mv_' + w] || opts[0][0]);
  }
  box.onclick = async e => {
    const eb = e.target.closest('button[data-abel]');
    if (eb) { const prev = DB.get('abil', c.id) || {}; await saveTo('abil', c.id, Object.assign({}, prev, { el: eb.dataset.abel }), $('[data-sv="abil"]', box)); VIEWS.filter(v => v.cv.closest('#abil')).forEach(v => { GL.remove(v); VIEWS.splice(VIEWS.indexOf(v), 1); }); drawAbil(c, key, look); return; }
    const ob = e.target.closest('button[data-mv]');
    if (ob) { playAbil(c, ob.closest('.abcol').dataset.ab, ob.dataset.mv); return; }
    const ub = e.target.closest('button[data-abuse]');
    if (ub) { const w = ub.dataset.abuse, cur = ub.closest('.abcol').dataset.playing, prev = DB.get('abil', c.id) || {};
      await saveTo('abil', c.id, Object.assign({}, prev, { ['mv_' + w]: prev['mv_' + w] === cur ? '' : cur }), $(`[data-sv="ab_${w}"]`, box)); paintAbil(c); }
  };
  box.onchange = async e => { if (e.target.dataset.note !== 'abil') return; const prev = DB.get('abil', c.id) || {}; await saveTo('abil', c.id, Object.assign({}, prev, { note: e.target.value.slice(0, 2000) }), $('[data-sv="abil"]', box)); };
  paintAbil(c);
}
function playAbil(c, w, id) {
  const M = D.moves[c.id], box = $('#abil'); if (!box) return;
  const col = $(`.abcol[data-ab="${w}"]`, box), opts = M.moves.find(m => m[0] === w)[2], o = opts.find(x => x[0] === id) || opts[0];
  col.dataset.playing = o[0];
  $$('button[data-mv]', col).forEach(b => b.dataset.on = String(b.dataset.mv === o[0]));
  const v = ABVIEWS[w]; if (v) v.script(o[3], abilEl(c));
  paintAbil(c);
}
function paintAbil(c) {
  const box = $('#abil'); if (!box || !D.moves[c.id]) return;
  const p = DB.get('abil', c.id) || {};
  for (const [w] of D.moves[c.id].moves) {
    const col = $(`.abcol[data-ab="${w}"]`, box); if (!col) continue;
    const saved = p['mv_' + w];
    $$('button[data-mv]', col).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.mv === saved)));
    const ub = $('button[data-abuse]', col), on = saved && saved === col.dataset.playing; ub.setAttribute('aria-pressed', String(!!on)); ub.textContent = on ? 'In use' : 'Use this';
  }
  const ta = $('[data-note="abil"]', box); if (ta && document.activeElement !== ta) ta.value = p.note || '';
}

// ---- the wonders (Nov 27: "the wonders aren't in the weapon & effects"): each on its own model in its look, and what its description
// says it does played out: you in the class's set holding it, against the dead
let curWd = 'soulcaller', wdSig = '';
const WD_STR = [['subtle', 'Subtle', .6, 'The look faint on it: there, but quiet.'], ['full', 'Full', 1, 'The look at its full strength.'], ['blaze', 'Blazing', 1.5, 'The look at its brightest.']];
const wdEl = w => { const p = DB.get('wonders', w.id) || {}; return (w.els || [w.el]).includes(p.el) ? p.el : w.el; };
const wdLookKey = w => w.els ? 'look_' + wdEl(w) : 'look';   // (the javelin: a look for each element in your other hand, as the Spellsword's)
const wdLook = w => (DB.get('wonders', w.id) || {})[wdLookKey(w)] || '';
const wdLookEl = w => w.els ? wdEl(w) : null;
function drawWonders() {
  const box = $('#wbody');
  box.innerHTML = `<p class="hint">Each class's wonder, and Alduin's Bane. Like the class weapons: pick its look on its own model, how strong the look is (or a second look over it), and a design for each of its moves, each played in action as its description says. The design marked (in the game) is what the game does now. (Summoned spirits are drawn here as a figure of light; in the game each is the creature it names.) Drag to turn, scroll to zoom.</p>
<div class="chips" id="wdch">${D.wonders.map(w => `<button class="chip" data-wdc="${w.id}" aria-pressed="${w.id === curWd}">${esc(w.name)}</button>`).join('')}</div><div id="wdbody"></div>`;
  $('#wdch').onclick = e => { const b = e.target.closest('.chip'); if (!b) return; curWd = b.dataset.wdc; $$('#wdch .chip').forEach(x => x.setAttribute('aria-pressed', String(x === b))); drawWonder(); };
  drawWonder();
}
function drawWonder() {
  clearViews(); wdSig = '';
  const w = D.wonders.find(x => x.id === curWd), box = $('#wdbody');
  box.innerHTML = `<div class="classblock"><div class="classhead"><h4>${esc(w.name)}</h4><span>${esc(w.who)}</span></div><p class="lead" style="margin:6px 0 0">${esc(w.text)}</p>
${(w.els || []).length > 1 ? `<div class="chips" style="margin-top:12px">${w.els.map(e => { const k = D.kits.find(x => x.id === e); return `<button class="chip" data-wdel="${e}" aria-pressed="${e === wdEl(w)}"><span class="dot" style="background:${k.col}"></span>${esc(k.name)} in your other hand</button>`; }).join('')}</div><p class="hint">Its look follows the spell in your other hand, like the Spellsword's rapier: pick a look for each element, and see its moves in each.</p>` : ''}
<h3 class="sub">1. Its look${w.els ? ' with ' + esc((D.kits.find(x => x.id === wdEl(w)) || {}).name || '') + ' in your other hand' : ''}</h3>
<div class="wgrid">${w.looks.map(l => `<article class="wcard" data-wl="${l.id}"><canvas aria-label="${esc(l.name)} on the ${esc(w.name)}, turning"></canvas><div class="wb"><h4>${esc(l.name)}</h4><p>${esc(l.desc)}</p><div class="row"><button class="btn pass" data-wlpick="${l.id}" aria-pressed="false">Pick this look</button></div></div></article>`).join('')}</div>
<div id="wdstr"></div><div id="wdmoves"></div>
<div class="row" style="margin-top:14px"><button class="btn pass" data-wc="ok" aria-pressed="false">Approve the ${esc(w.name)}</button><button class="btn skip" data-wc="change" aria-pressed="false">Change it</button><span class="saved" data-sv="wd"></span></div>
<textarea rows="2" data-note="wd" placeholder="Anything about the ${esc(w.name)} (optional)" aria-label="Note on the ${esc(w.name)}" style="margin-top:8px"></textarea></div>`;
  $$('.wcard[data-wl]', box).forEach(a => view3d($('canvas', a), w.key, { look: a.dataset.wl, spin: true, el: wdLookEl(w) }));
  drawWdMoves(w);
  const save = async (row, sv) => { const prev = DB.get('wonders', w.id) || {}; await saveTo('wonders', w.id, Object.assign({}, prev, row), $(`[data-sv="${sv || 'wd'}"]`, box)); paintWonders(); };
  box.onclick = async e => {
    const lp = e.target.closest('button[data-wlpick]'); if (lp) { const lk = wdLookKey(w), p = DB.get('wonders', w.id) || {}; await save({ [lk]: p[lk] === lp.dataset.wlpick ? '' : lp.dataset.wlpick, ...(w.els ? {} : { str: '' }) }); return; }
    const sp = e.target.closest('button[data-wstr]'); if (sp) { const p = DB.get('wonders', w.id) || {}; await save({ str: p.str === sp.dataset.wstr ? '' : sp.dataset.wstr }); return; }
    const eb = e.target.closest('button[data-wdel]'); if (eb) { await save({ el: eb.dataset.wdel }); drawWonder(); return; }
    const ob = e.target.closest('button[data-wmv]'); if (ob) { playWd(w, ob.closest('.abcol').dataset.ab, ob.dataset.wmv); return; }
    const ub = e.target.closest('button[data-wuse]'); if (ub) { const sl = ub.dataset.wuse, cur = ub.closest('.abcol').dataset.playing, p = DB.get('wonders', w.id) || {}; await save({ ['mv_' + sl]: p['mv_' + sl] === cur ? '' : cur }, 'wd_' + sl); return; }
    const cb = e.target.closest('button[data-wc]'); if (cb) { const p = DB.get('wonders', w.id) || {}; await save({ choice: p.choice === cb.dataset.wc ? '' : cb.dataset.wc }); }
  };
  box.onchange = async e => { if (e.target.dataset.note === 'wd') await save({ note: e.target.value.slice(0, 2000) }); };
  paintWonders();
}
// ---- (Noah, Nov 29: "I also don't see the dragon priest weapons on here") the ten Dragon Priests' relics as the game has them: each on
// its own model in the look it wears, who drops it, what its hits and heavy do; Looks right / Change it and a note, like the wonders
function drawRelics() {
  const box = $('#wbody');
  box.innerHTML = `<p class="hint">Each city's Dragon Priest drops his relic to every player the first time he falls; any class can wield it, it's kept for the run, stronger than the Echo Altar's weapons and below the wonders. All ten are in the game as shown: our own models, each in its own look (redone from your notes). Their moves are as they were; their hits and heavies play the element kits' own effects. Drag to turn, scroll to zoom.</p>
<div class="wgrid">${D.relics.map(r => `<article class="wcard" data-rl="${r.id}"><canvas aria-label="${esc(r.name)}, turning"></canvas><div class="wb">
<h4>${esc(r.name)}</h4><p class="lbl">${esc(r.priest)} &middot; ${esc(r.city)} &middot; ${esc(r.kind)}, ${r.dmg} damage</p>
<p><b>Every hit:</b> ${esc(r.hit)}</p><p><b>Heavy attack:</b> ${esc(r.heavy)}</p>
${r.fx && r.fx[0] ? `<p><b>Its effects:</b> each hit ${esc(r.fx[0])}; each heavy ${esc(r.fx[1])}.</p>` : ''}<p><b>Its look:</b> ${r.looks.map(l => `${esc(l.name)} - ${esc(l.desc)}`).join(' ')}</p>
<div class="row"><button class="btn pass" data-rc="ok" aria-pressed="false">Looks right</button><button class="btn skip" data-rc="change" aria-pressed="false">Change it</button><span class="saved" data-sv="rl_${r.id}"></span></div>
<textarea rows="2" data-rln="${r.id}" placeholder="Anything about the ${esc(r.name)} (optional)" aria-label="Note on the ${esc(r.name)}"></textarea></div></article>`).join('')}</div>`;
  $$('.wcard[data-rl]', box).forEach(a => { const r = D.relics.find(x => x.id === a.dataset.rl); view3d($('canvas', a), r.key, { look: r.look, spin: true }); });
  box.onclick = async e => {
    const b = e.target.closest('button[data-rc]'); if (!b) return;
    const id = b.closest('[data-rl]').dataset.rl, prev = DB.get('relics', id) || {};
    await saveTo('relics', id, Object.assign({}, prev, { choice: prev.choice === b.dataset.rc ? '' : b.dataset.rc }), $(`[data-sv="rl_${id}"]`, box)); paintRelics();
  };
  box.onchange = async e => {
    const t = e.target.closest('textarea[data-rln]'); if (!t) return;
    const id = t.dataset.rln, prev = DB.get('relics', id) || {};
    await saveTo('relics', id, Object.assign({}, prev, { note: t.value.slice(0, 2000) }), $(`[data-sv="rl_${id}"]`, box));
  };
  paintRelics();
}
function paintRelics() {
  const box = $('#wbody'); if (!box) return;
  $$('.wcard[data-rl]', box).forEach(a => {
    const p = DB.get('relics', a.dataset.rl) || {};
    $$('button[data-rc]', a).forEach(b => b.setAttribute('aria-pressed', String(p.choice === b.dataset.rc)));
    const ta = $('textarea', a); if (document.activeElement !== ta) ta.value = p.note || '';
  });
}

// ================================================================ (Noah, Nov 29) every spell's own animated model in the Magic menu
// (tools/spellmenu.py): the same layers the game draws - flipbook cards, motes drifting round, a wall of the element, a blade of
// it - put together here face-on (the game's turn in the menu, the doc's still), each rung bigger than the last
let SPSHEET = null; const SPTINT = {};
function spTinted(t, col) {
  const key = t + '|' + col.join(','), R = ((D.spellmodels || {})._atlas || {})[t];
  if (t === 'tentacles') {   // (alpha: its own png)
    if (!SPTINT.tentacles) { SPTINT.tentacles = new Image(); SPTINT.tentacles.src = 'live/spellmenu_tentacles.png'; }
    return SPTINT.tentacles.complete && SPTINT.tentacles.naturalWidth ? SPTINT.tentacles : null;
  }
  if (!R) return null;
  if (!SPSHEET) { SPSHEET = new Image(); SPSHEET.src = 'live/spellmenu.jpg'; }
  if (!SPSHEET.complete || !SPSHEET.naturalWidth) return null;
  if (SPTINT[key]) return SPTINT[key];
  const c = document.createElement('canvas'); c.width = R[2]; c.height = R[3];
  const g = c.getContext('2d'); g.drawImage(SPSHEET, R[0], R[1], R[2], R[3], 0, 0, R[2], R[3]);
  if (col.some(v => v !== 1)) { g.globalCompositeOperation = 'multiply'; g.fillStyle = `rgb(${col.map(v => Math.round(Math.min(1, v) * 255)).join(',')})`; g.fillRect(0, 0, c.width, c.height); }
  return (SPTINT[key] = c);
}
function spDraw(cv, spec, t, a_clear) {
  const g = cv.getContext('2d'), W = cv.width, H = cv.height;
  g.globalCompositeOperation = 'source-over';
  if (a_clear) g.clearRect(0, 0, W, H); else { g.fillStyle = '#05070c'; g.fillRect(0, 0, W, H); }
  g.globalCompositeOperation = 'lighter';
  const px = W / 80, cx = W / 2, cy = H / 2;   // (80 game units across the picture)
  const FL = (D.spellmodels || {})._flip || { cols: 8, rows: 4, fps: 16 }, NF = FL.cols * FL.rows;   // (Nov 30: 120 frames at 60 fps)
  const frame = (ph) => Math.floor(((t + ph) * FL.fps) % NF);
  const cell = (img, f) => { const cw = img.width / FL.cols, ch = img.height / FL.rows; return [(f % FL.cols) * cw, Math.floor(f / FL.cols) * ch, cw, ch]; };
  for (const L of spec.layers) {
    if (!L.tex) continue;   // (the book itself: drawn in 3D under it)
    const img = spTinted(L.tex, L.col); if (!img) continue;
    g.globalAlpha = Math.min(1, L.sc);
    g.globalCompositeOperation = L.alpha ? 'source-over' : 'lighter';
    if (L.k === 'card') {
      const s = L.hs * px * 2, x = cx + (L.at ? L.at[0] : 0) * px - s / 2, y = cy - (L.at ? L.at[2] : 0) * px - s / 2;
      if (L.flip) {
        const [fx, fy, cw, ch] = cell(img, frame(L.phase));
        if (L.mirror) { g.save(); g.translate(cx * 2, cy * 2); g.rotate(Math.PI); g.drawImage(img, fx, fy, cw, ch, cx * 2 - x - s, cy * 2 - y - s, s, s); g.restore(); }
        else g.drawImage(img, fx, fy, cw, ch, x, y, s, s);
      } else g.drawImage(img, x, y, s, s);
    } else if (L.k === 'sleeve') {
      const r = Math.max(L.r[0], L.r[1]) * px, z0 = L.z[0] * px, z1 = L.z[1] * px, h = z1 - z0;
      const off = ((t / Math.abs(L.vs || 1)) % 1) * img.height;
      g.save(); g.beginPath(); g.ellipse(cx, cy - (z0 + z1) / 2, r, h / 2, 0, 0, Math.PI * 2); g.clip();
      g.globalAlpha = Math.min(1, L.sc) * 0.7;
      for (let k = -1; k <= 1; k++) g.drawImage(img, cx - r, cy - z1 + k * h + (L.vs < 0 ? off : -off) * h / img.height, r * 2, h);
      g.restore();
    } else if (L.k === 'ring' || L.k === 'blade') {
      const [fx, fy, cw, ch] = cell(img, frame(L.phase || 0));
      const z0 = L.z[0] * px, z1 = L.z[1] * px;
      if (L.k === 'ring') {
        // (Noah, Nov 30: "make the edges fade from the center so it's not a hard cut box") drawn apart, then faded out from its middle
        const r = L.rad * px, hgt = z1 - z0;
        const o = spDraw.off || (spDraw.off = document.createElement('canvas')); o.width = W; o.height = H;
        const og = o.getContext('2d'); og.globalCompositeOperation = 'lighter';
        og.globalAlpha = Math.min(1, L.sc) * 0.55; og.drawImage(img, fx, fy, cw, ch, cx - r * 0.8, cy - z1 - 4, r * 1.6, hgt);
        og.globalAlpha = Math.min(1, L.sc); og.drawImage(img, fx, fy, cw, ch, cx - r, cy - z1, r * 2, hgt);
        og.globalAlpha = 1; og.globalCompositeOperation = 'destination-in';
        og.save(); og.translate(cx, cy - (z0 + z1) / 2); og.scale(1, hgt / (2 * r));
        const rg = og.createRadialGradient(0, 0, r * 0.35, 0, 0, r * 1.02); rg.addColorStop(0, 'rgba(0,0,0,1)'); rg.addColorStop(1, 'rgba(0,0,0,0)');
        og.fillStyle = rg; og.fillRect(-r * 1.2, -r * 1.2, r * 2.4, r * 2.4); og.restore();
        g.globalAlpha = 1; g.drawImage(o, 0, 0);
      } else {
        // (Noah, Nov 30: "round the bottom of the flame along the element orb so it's not a hard cut line") its foot rounded and fading
        const w = L.w * px, foot = (z1 - z0) * 0.18;
        g.save(); g.beginPath(); g.moveTo(cx - w, cy - z0 - foot); g.lineTo(cx - w, cy - (z0 + (z1 - z0) * 0.7)); g.lineTo(cx, cy - z1); g.lineTo(cx + w, cy - (z0 + (z1 - z0) * 0.7)); g.lineTo(cx + w, cy - z0 - foot);
        g.ellipse(cx, cy - z0 - foot, w, foot, 0, 0, Math.PI); g.closePath(); g.clip();
        g.drawImage(img, fx, fy, cw, ch, cx - w, cy - z1, w * 2, z1 - z0);
        g.globalCompositeOperation = 'destination-out';   // (fading into the hilt's orb)
        const fade = g.createLinearGradient(0, cy - z0, 0, cy - z0 - (z1 - z0) * 0.22); fade.addColorStop(0, 'rgba(0,0,0,0.85)'); fade.addColorStop(1, 'rgba(0,0,0,0)');
        g.fillStyle = fade; g.fillRect(cx - w - 2, cy - z0 - (z1 - z0) * 0.22, w * 2 + 4, (z1 - z0) * 0.22 + 2);
        g.restore();
      }
    }
  }
  g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
}
let SPRAF = 0;
function drawSpells() {
  const box = $('#wbody'), M = D.spellmodels || {};
  const order = ['destruction', 'spellsword', 'summoner'], cname = { destruction: 'Destruction', spellsword: 'Spellsword', summoner: 'Summoner' };
  const lad = {};
  for (const [k, m] of Object.entries(M)) if (order.includes(m.cls)) (lad[m.cls + '|' + m.ladder] = lad[m.cls + '|' + m.ladder] || []).push([k, m]);
  box.innerHTML = `<p class="hint">In the game: every spell the Echo Altar gives, the other mods' and Skyrim's included, shows its own animated model in the Magic menu, as Skyrim's Fire Bolt does - one model per ladder (your pick), each rung bigger and fiercer than the last; the conjurations a soul orb in their family's colour. Each is real 3D now - spheres of the element's own matter, its 4K surface sliding round them, with a corona, bands and flames - turning here as it can in the game (drag one to turn it yourself).</p>
${order.map(c => `<h3 class="sub">${cname[c]}</h3>` + Object.keys(lad).filter(k => k.startsWith(c + '|')).map(k => `<div class="spl"><h4>${esc(k.split('|')[1])}</h4><div class="sprow">${lad[k].sort((a, b) => a[1].rung - b[1].rung).map(([id, m]) => `<figure class="spfig"><canvas width="200" height="200" data-sp="${id}" aria-label="${esc(m.spell)}, its Magic menu model, playing"></canvas><figcaption>${esc(m.spell)}<span>Rung ${m.rung}${m.rung === m.rungs ? ' - Legendary' : ''}</span></figcaption></figure>`).join('')}</div></div>`).join('')).join('')}
<h3 class="sub">The Tablet and the Tester's Kit</h3><div class="sprow">
<figure class="spfig"><canvas width="200" height="200" data-apo="1" aria-label="The Grasp of Apocrypha's book, Hermaeus Mora's tentacles rising out of it"></canvas><figcaption>Grasp of Apocrypha<span>(your pick) Hermaeus Mora's own tentacles from Dragonborn as short green octopus arms curling out of the centre of the open pages toward you, in 3D - in the game squirming like Li'l Arnie's, a green glow flowing along them; the Green Mist curls round your casting hand while it's readied</span></figcaption></figure>
<figure class="spfig"><canvas width="200" height="200" data-sp="testerkit" aria-label="The Tester's Kit model, playing"></canvas><figcaption>Tester's Kit<span>A gold arcane orb</span></figcaption></figure></div>
<p class="hint">Notes on any of them go in the box below.</p><textarea rows="3" id="spnote" placeholder="Anything about the spell models (optional)" aria-label="Note on the spell models"></textarea><span class="saved" id="spsv"></span>`;
  const apo = $('canvas[data-apo]', box); if (apo) view3d(apo, 'spell_apocrypha', { bare: true, vol: false, spin: true, upright: true });   // (Nov 30, his pick: the book with Hermaeus Mora's own tentacles - the model his PC has)
  // (Nov 30, his pick: real 3D shapes) each model in 3D, turning (drag one to turn it yourself); the Apocrypha's tentacles still a sheet
  if (GL.ok) $$('canvas[data-sp]:not([data-over])', box).forEach(c => { const m = M[c.dataset.sp]; if (m) VIEWS.push(spellView(c, m)); });
  const cvs = $$('canvas[data-sp][data-over]', box), seen = new Set();
  const io = new IntersectionObserver(es => es.forEach(e => e.isIntersecting ? seen.add(e.target) : seen.delete(e.target)));
  cvs.forEach(c => io.observe(c));
  cancelAnimationFrame(SPRAF);
  const t0 = performance.now();
  const loop = () => { if (wTab !== 'spells' || !document.body.contains(box)) return; const t = (performance.now() - t0) / 1000; seen.forEach(c => { const m = M[c.dataset.sp]; if (m) spDraw(c, m, t, !!c.dataset.over); }); SPRAF = requestAnimationFrame(loop); };
  loop();
  { const n0 = DB.get('spellnote', 'all') || {}; $('#spnote').value = n0.note || ''; }
  DB.watch('spellnote', () => { const n = DB.get('spellnote', 'all') || {}; const ta = $('#spnote'); if (ta && document.activeElement !== ta) ta.value = n.note || ''; });
  $('#spnote').onchange = async e => saveTo('spellnote', 'all', Object.assign({}, DB.get('spellnote', 'all') || {}, { note: e.target.value.slice(0, 2000) }), $('#spsv'));
}
const WDVIEWS = {};
function drawWdMoves(w) {
  const box = $('#wdmoves'); if (!box) return;
  VIEWS.filter(v => v.cv.closest('#wdmoves')).forEach(v => { GL.remove(v); VIEWS.splice(VIEWS.indexOf(v), 1); });
  const el = wdEl(w), p = DB.get('wonders', w.id) || {};
  box.innerHTML = `<h3 class="sub">3. Its moves</h3><p class="hint">Click a design to watch it, then Use it. The one marked (in the game) is what the game does now.</p>
<div class="abgrid">${w.slots.map(([sl, sn, opts]) => `<div class="abcol" data-ab="${sl}"><div class="classhead"><h4 style="font-size:18px">${esc(sn)}</h4></div>
<div class="cvw"><canvas aria-label="${esc(sn)}, playing"></canvas></div>
<div class="mvopts">${opts.map(([id, n, what]) => `<button class="mvopt" data-wmv="${id}"><b>${esc(n)}</b><span>${esc(what)}</span></button>`).join('')}</div>
<div class="row"><button class="btn pass" data-wuse="${sl}" aria-pressed="false">Use this</button><span class="saved" data-sv="wd_${sl}"></span></div></div>`).join('')}</div>`;
  for (const [sl, , opts] of w.slots) {
    const cv = $(`.abcol[data-ab="${sl}"] canvas`, box);
    if (GL.ok) { const v = actionView(cv); VIEWS.push(v); WDVIEWS[sl] = v; v.setPlayer(w.cls, w.key, wdLook(w) || w.look, wdLookEl(w)); }
    playWd(w, sl, p['mv_' + sl] || opts[0][0]);
  }
}
function playWd(w, sl, id) {
  const col = $(`#wdmoves .abcol[data-ab="${sl}"]`); if (!col) return;
  const opts = w.slots.find(x => x[0] === sl)[2], o = opts.find(x => x[0] === id) || opts[0];
  col.dataset.playing = o[0]; $$('button[data-wmv]', col).forEach(b => b.dataset.on = String(b.dataset.wmv === o[0]));
  const v = WDVIEWS[sl]; if (v) v.script(o[3], wdEl(w));
  paintWonders();
}
function paintWonders() {
  const box = $('#wdbody'); if (!box || wTab !== 'wonders') return;
  const w = D.wonders.find(x => x.id === curWd), p = DB.get('wonders', w.id) || {}, look = wdLook(w);
  $$('.wcard[data-wl]', box).forEach(a => { const on = look === a.dataset.wl; a.dataset.picked = String(on); const b = $('button', a); b.setAttribute('aria-pressed', String(on)); b.textContent = on ? 'Your pick' : 'Pick this look'; });
  const st = $('#wdstr', box), sig = w.id + '|' + look + '|' + (wdLookEl(w) || '');
  if (sig !== wdSig) {
    wdSig = sig;
    VIEWS.filter(v => v.cv.closest('#wdstr')).forEach(v => { GL.remove(v); VIEWS.splice(VIEWS.indexOf(v), 1); });
    if (!look) st.innerHTML = `<h3 class="sub">2. How strong, or a second look</h3><p class="empty">Pick its look first: it shows here at each strength, and with each other look over it.</p>`;
    else {
      const L = w.looks.find(x => x.id === look), opts = [...WD_STR.map(([id, n, g, d]) => ({ id, n: L.name + ': ' + n, d, g })), ...w.looks.filter(x => x.id !== look).map(x => ({ id: 'layer:' + x.id, n: L.name + ' + ' + x.name, d: 'Your look with ' + x.name + ' laid over it.', g: 1, layer: x.id }))];
      st.innerHTML = `<h3 class="sub">2. How strong, or a second look</h3><div class="wgrid">${opts.map(o => `<article class="wcard" data-ws="${o.id}"><canvas aria-label="${esc(o.n)}, turning"></canvas><div class="wb"><h4>${esc(o.n)}</h4><p>${esc(o.d)}</p><div class="row"><button class="btn pass" data-wstr="${o.id}" aria-pressed="false">Pick this</button></div></div></article>`).join('')}</div>`;
      opts.forEach(o => view3d($(`[data-ws="${o.id}"] canvas`, st), w.key, { look, gain: o.g, layer: o.layer || null, layerGain: .75, spin: true, el: wdLookEl(w) }));
      Object.values(WDVIEWS).forEach(v => v.setPlayer && v.setPlayer(w.cls, w.key, look, wdLookEl(w)));
    }
  }
  $$('[data-ws]', st).forEach(a => { const on = p.str === a.dataset.ws; a.dataset.picked = String(on); $('button', a).setAttribute('aria-pressed', String(on)); });
  for (const [sl] of w.slots) {
    const col = $(`.abcol[data-ab="${sl}"]`, box); if (!col) continue;
    const saved = p['mv_' + sl];
    $$('button[data-wmv]', col).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.wmv === saved)));
    const ub = $('button[data-wuse]', col), on = saved && saved === col.dataset.playing; ub.setAttribute('aria-pressed', String(!!on)); ub.textContent = on ? 'In use' : 'Use this';
  }
  $$('button[data-wc]', box).forEach(b => b.setAttribute('aria-pressed', String(p.choice === b.dataset.wc)));
  const ta = $('[data-note="wd"]', box); if (ta && document.activeElement !== ta) ta.value = p.note || '';
}

// ---- the flasks (Nov 27: "I dont see the flasks ... edit their look like swirling glowing potion liquid and the element on the cork as
// well as their impact effects ... the explosion size for the flasks needs to be much less")
let curFlask = 'fire', FV = null, FA = null;
const flaskPick = id => Object.assign({ liquid: 'swirl', cork: 'wisp', impact: 'shatter', size: .45 }, DB.get('flasks', id) || {});
function drawFlasks() {
  clearViews();
  const box = $('#wbody');
  box.innerHTML = `<p class="hint">The Alchemist's flasks, on their own models from the mod: the liquid drawn as a glowing potion moving in the glass, the cork carrying its element if you like, and the impact when it lands, at the size you set (today's blast is the 100% mark; you said it's too big). Pick for each flask, or set one and use it for all.</p>
<div class="chips" id="flch">${FLASKS.map(f => { const k = D.kits.find(x => x.id === f.el) || {}; return `<button class="chip" data-fl="${f.id}" aria-pressed="${f.id === curFlask}"><span class="dot" style="background:${k.col || '#c9a24a'}"></span>${esc(f.name)}</button>`; }).join('')}</div>
<div id="flbody"></div>`;
  $('#flch').onclick = e => { const b = e.target.closest('.chip'); if (!b) return; curFlask = b.dataset.fl; $$('#flch .chip').forEach(x => x.setAttribute('aria-pressed', String(x === b))); drawFlask(); };
  drawFlask();
}
function drawFlask() {
  clearViews();
  const f = FLASKS.find(x => x.id === curFlask), box = $('#flbody'), p = flaskPick(f.id);
  const opts = (list, key) => `<div class="chips" data-fo="${key}">${list.map(o => `<button class="chip" data-v="${o.id}" title="${esc(o.about)}">${esc(o.name)}</button>`).join('')}</div><p class="muted fabout" data-fa="${key}"></p>`;
  box.innerHTML = `<div class="classhead"><h4>${esc(f.name)}</h4><span>${esc(f.what)}</span></div>
<div class="flgrid"><div class="flcol"><canvas class="flcv" aria-label="${esc(f.name)}, turning"></canvas>
<h4>The liquid</h4>${opts(FLASK_LIQUID, 'liquid')}<h4>The cork</h4>${opts(FLASK_CORK, 'cork')}</div>
<div class="flcol"><div class="cvw"><canvas class="flact" aria-label="${esc(f.name)} thrown, its impact"></canvas></div>
<h4>The impact</h4>${opts(FLASK_IMPACT, 'impact')}
<label class="flsize">Size <input type="range" min="15" max="100" step="5" data-fsize> <output data-fso></output><span class="muted">(today's: 100%)</span></label></div></div>
<div class="row"><button class="btn" data-fall>Use these picks for every flask</button><span class="saved" data-sv="flask"></span></div>
<textarea rows="2" data-note="flask" placeholder="Anything about the ${esc(f.name)} (optional)" aria-label="Note on the ${esc(f.name)}" style="margin-top:10px"></textarea>`;
  if (GL.ok) { FV = flaskView($('.flcv', box), f); VIEWS.push(FV); FA = actionView($('.flact', box)); VIEWS.push(FA); FA.setPlayer('alchemist', '', ''); }
  const save = async row => { const prev = DB.get('flasks', f.id) || {}; await saveTo('flasks', f.id, Object.assign({}, prev, row), $('[data-sv="flask"]', box)); paintFlasks(true); };
  box.onclick = async e => {
    const c = e.target.closest('[data-fo] .chip'); if (c) { await save({ [c.parentElement.dataset.fo]: c.dataset.v }); return; }
    if (e.target.closest('[data-fall]')) { const p = flaskPick(f.id), row = { liquid: p.liquid, cork: p.cork, impact: p.impact, size: p.size };
      try { for (const x of FLASKS) await DB.set('flasks', x.id, Object.assign({}, DB.get('flasks', x.id) || {}, row)); savedMsg($('[data-sv="flask"]', box)); } catch (er) { savedMsg($('[data-sv="flask"]', box), er); } }
  };
  box.oninput = e => { if (e.target.dataset.fsize != null) $('[data-fso]', box).textContent = e.target.value + '%'; };
  box.onchange = async e => {
    if (e.target.dataset.fsize != null) { await save({ size: +e.target.value / 100 }); return; }
    if (e.target.dataset.note === 'flask') await save({ note: e.target.value.slice(0, 2000) });
  };
  paintFlasks(true);
}
let flSig = '';
function paintFlasks(replay) {
  const box = $('#flbody'); if (!box || wTab !== 'flasks') return;
  const f = FLASKS.find(x => x.id === curFlask), p = flaskPick(f.id);
  for (const [key, list] of [['liquid', FLASK_LIQUID], ['cork', FLASK_CORK], ['impact', FLASK_IMPACT]]) {
    $$(`[data-fo="${key}"] .chip`, box).forEach(c => c.setAttribute('aria-pressed', String(c.dataset.v === p[key])));
    const o = list.find(x => x.id === p[key]); $(`[data-fa="${key}"]`, box).textContent = o ? o.about : '';
  }
  const r = $('[data-fsize]', box); if (document.activeElement !== r) r.value = Math.round(p.size * 100); $('[data-fso]', box).textContent = Math.round(p.size * 100) + '%';
  const ta = $('[data-note="flask"]', box); if (document.activeElement !== ta) ta.value = p.note || '';
  const sig = f.id + JSON.stringify([p.liquid, p.cork, p.impact, p.size]);
  if (sig !== flSig || replay === true) { flSig = sig; if (FV) FV.set(p.liquid, p.cork); if (FA) FA.script(flaskScript(f, p.impact, p.size), f.el); }
}

// ---- the armour sets' looks (Nov 27: "the armor effects should also be in the doc for me to choose from like the weapon looks")
let curArm = 'alchemist', armSig = '';
const armEl = id => { const m = D.moves[id] || {}, p = DB.get('abil', id) || {}; return (m.els || [m.el]).includes(p.el) ? p.el : (m.el || 'arcane'); };
function drawArmour() {
  const box = $('#wbody');
  box.innerHTML = `<p class="hint">Your class's armour set wraps you in an aura as it climbs the tiers. Today it is one faint glow in the class's colour, the same for every class. Pick the look for each class's set here, like the weapon looks: it is made on the set itself (the cloth and steel glowing through a skin of light, every particle leaving a real point of it, the light round you a 3D volume), in the class's element colour, and each tier makes it stronger. Drag to turn, scroll to zoom.</p>
<div class="chips" id="armch">${D.classes.map(c => `<button class="chip" data-arm="${c.id}" aria-pressed="${c.id === curArm}">${esc(c.name)}</button>`).join('')}</div><div id="armbody"></div>`;
  $('#armch').onclick = e => { const b = e.target.closest('.chip'); if (!b) return; curArm = b.dataset.arm; $$('#armch .chip').forEach(x => x.setAttribute('aria-pressed', String(x === b))); drawArmourCls(); };
  drawArmourCls();
}
function drawArmourCls() {
  clearViews(); armSig = '';
  const c = D.classes.find(x => x.id === curArm), el = armEl(c.id), k = D.kits.find(x => x.id === el) || {}, box = $('#armbody');
  box.innerHTML = `<div class="classhead"><h4>${esc(c.name)} set</h4><span><span class="dot" style="background:${k.col}"></span> ${esc(k.name || el)}, the ${esc(c.name)}'s element${c.id === 'spellsword' ? ' (your pick for its moves)' : ''}</span></div>
<h3 class="sub">1. Its look</h3><p class="hint">Each shown at Tier III, its full strength.</p>
<div class="wgrid">${ARMOUR_LOOKS.map(l => `<article class="wcard" data-al="${l.id}"><canvas aria-label="${esc(l.name)} on the ${esc(c.name)} set, turning"></canvas><div class="wb"><h4>${esc(l.name)}</h4><p>${esc(l.desc)}</p><div class="row"><button class="btn pass" data-alpick="${l.id}" aria-pressed="false">Pick this look</button></div></div></article>`).join('')}</div>
<div id="armtiers"></div>
<textarea rows="2" data-note="armour" placeholder="Anything about the ${esc(c.name)} set's look (optional)" aria-label="Note on the ${esc(c.name)} set's look" style="margin-top:12px"></textarea><span class="saved" data-sv="armour"></span>`;
  $$('.wcard[data-al]', box).forEach(a => { if (!GL.ok) return; const v = armourView($('canvas', a), c.id, el); VIEWS.push(v); v.show(a.dataset.al, 1); });
  box.onclick = async e => {
    const b = e.target.closest('button[data-alpick]'), t = e.target.closest('button[data-alt4]');
    const prev = DB.get('armourlook', c.id) || {};
    if (b) { await saveTo('armourlook', c.id, Object.assign({}, prev, { look: prev.look === b.dataset.alpick ? '' : b.dataset.alpick, t4: '' }), $('[data-sv="armour"]', box)); paintArmour(); }
    if (t) { await saveTo('armourlook', c.id, Object.assign({}, prev, { t4: prev.t4 === t.dataset.alt4 ? '' : t.dataset.alt4 }), $('[data-sv="armour"]', box)); paintArmour(); }
  };
  box.onchange = async e => { if (e.target.dataset.note !== 'armour') return; const prev = DB.get('armourlook', c.id) || {}; await saveTo('armourlook', c.id, Object.assign({}, prev, { note: e.target.value.slice(0, 2000) }), $('[data-sv="armour"]', box)); };
  paintArmour();
}
function paintArmour() {
  const box = $('#armbody'); if (!box || wTab !== 'armour') return;
  const c = D.classes.find(x => x.id === curArm), el = armEl(c.id), p = DB.get('armourlook', c.id) || {};
  $$('.wcard[data-al]', box).forEach(a => { const on = p.look === a.dataset.al; a.dataset.picked = String(on); const b = $('button', a); b.setAttribute('aria-pressed', String(on)); b.textContent = on ? 'Your pick' : 'Pick this look'; });
  const ta = $('[data-note="armour"]', box); if (ta && document.activeElement !== ta) ta.value = p.note || '';
  const tiers = $('#armtiers', box), sig = c.id + '|' + (p.look || '');
  if (sig !== armSig) {
    armSig = sig;
    VIEWS.filter(v => v.cv.closest('#armtiers')).forEach(v => { GL.remove(v); VIEWS.splice(VIEWS.indexOf(v), 1); });
    if (!p.look) { tiers.innerHTML = `<h3 class="sub">2. At each tier</h3><p class="empty">Pick a look first: it shows here at each tier.</p>`; }
    else {
      const L = ARMOUR_LOOKS.find(x => x.id === p.look), t4 = [['blaze', L.name + ' at its brightest'], ...ARMOUR_LOOKS.filter(x => x.id !== p.look).map(x => ['layer:' + x.id, L.name + ' + ' + x.name])];
      tiers.innerHTML = `<h3 class="sub">2. At each tier</h3><p class="hint">${esc(L.name)}, faint at Tier I and stronger each tier. Pick what Legendary adds.</p>
<div class="wgrid">${ARMOUR_TIERS.slice(0, 3).map(([t, tn]) => `<article class="wcard" data-at="${t}"><canvas aria-label="${esc(L.name)} at ${tn}"></canvas><div class="wb"><h4>${tn}</h4></div></article>`).join('')}</div>
<h4 style="margin:14px 0 8px">Legendary</h4><div class="wgrid">${t4.map(([id, n]) => `<article class="wcard" data-at4="${id}"><canvas aria-label="${esc(n)}, Legendary"></canvas><div class="wb"><h4>${esc(n)}</h4><div class="row"><button class="btn pass" data-alt4="${id}" aria-pressed="false">Pick for Legendary</button></div></div></article>`).join('')}</div>`;
      if (GL.ok) {
        ARMOUR_TIERS.slice(0, 3).forEach(([t, , g]) => { const v = armourView($(`[data-at="${t}"] canvas`, tiers), c.id, el); VIEWS.push(v); v.show(p.look, g); });
        $$('[data-at4]', tiers).forEach(a => { const v = armourView($('canvas', a), c.id, el), id = a.dataset.at4; VIEWS.push(v); v.show(p.look, id === 'blaze' ? 1.6 : 1.35, id === 'blaze' ? null : id.slice(6)); });
      }
    }
  }
  $$('[data-at4]', tiers).forEach(a => { const on = p.t4 === a.dataset.at4; a.dataset.picked = String(on); $('button', a).setAttribute('aria-pressed', String(on)); });
}

// ---- element kits: Skyrim's own effects played live, Skyrim's own sounds played on a click
let AUD = null;
function stopSound() { if (AUD) { AUD.pause(); AUD = null; } }
function playSound(mp3) { stopSound(); AUD = new Audio('snd/' + mp3); AUD.volume = 0.8; AUD.play().catch(() => {}); }
const prettySnd = n => n.replace(/^coa:/, 'Curse: ').replace(/^WB_/, '').replace(/_Sound_|_Sound$|Sound_/g, ' ').replace(/SFX$|SD$|LPM?S?D?$|2D/g, '').replace(/_/g, ' ').replace(/([a-z])([A-Z])/g, '$1 $2').replace(/\s+/g, ' ').trim();
function drawKits() {
  const box = $('#wbody');
  box.innerHTML = `<p class="hint">Each element has one kit, and everything of that element (weapon abilities, tier looks, spells, flasks) is built from it. These are the Curse's own effects, made fully in 3D: fire, smoke, mist and light are real volumes you can see into from any side, sparks and embers are thousands of particles, lightning is a branching bolt struck again every few frames, ice and stone are real 3D crystals and rocks. In the game now: the class moves' impacts, pillars, novas and mists and the flasks' bursts are baked from these, in 4K; the relics' effects are next. The 2K option in the MCM for weaker PCs (your pick) isn't built yet - it's in Systems, your ideas to do. Drag to turn round each one, scroll to zoom. Pick one design for each part, and the sounds.</p>
<div class="chips" id="kitch">${D.kits.map(k => `<button class="chip" data-k="${k.id}" aria-pressed="${k.id === kitEl}" style="--kc:${k.col}"><span class="dot" style="background:${k.col}"></span>${esc(k.name)}<span class="kn" data-kn="${k.id}"></span></button>`).join('')}</div><div id="kitbody"></div>`;
  $('#kitch').onclick = e => { const b = e.target.closest('.chip'); if (!b) return; kitEl = b.dataset.k; $$('#kitch .chip').forEach(x => x.setAttribute('aria-pressed', String(x === b))); drawKit(); };
  drawKit();
}
function drawKit() {
  clearViews();
  const k = D.kits.find(x => x.id === kitEl), box = $('#kitbody');
  box.innerHTML = `<div class="kithead" style="--c:${k.col}"><h4>${esc(k.name)}</h4><p>${esc(k.about)}</p></div>
${k.parts.map(p => `<h3 class="sub">${esc(p.name)} <span class="muted" style="text-transform:none;letter-spacing:0;font:400 13px Inter,sans-serif">${esc(p.about)}</span></h3>
<div class="wgrid">${p.opts.map(o => `<article class="wcard" data-part="${p.id}" data-o="${o.id}"><canvas aria-label="${esc(o.label)}, playing"></canvas><div class="wb"><h4>${esc(o.label)}</h4><p>${esc(o.about)}</p>
<div class="row"><button class="btn pass" data-kpick="${p.id}" data-o="${o.id}" aria-pressed="false">Pick</button></div></div></article>`).join('')}</div>`).join('')}
<h3 class="sub">Sounds</h3>
<div class="sndgrid">${k.sounds.map(s => `<div class="sndcol"><b>${esc(s.name)}</b>${s.opts.map(o => `<div class="snd" data-sp="${s.id}" data-o="${o.id}"><button class="play" data-mp3="${esc(o.mp3)}" aria-label="Play ${esc(prettySnd(o.id))}">&#9654;</button><span>${esc(prettySnd(o.id))}<small>${esc(o.src)}</small></span><button class="btn pass" data-spick="${s.id}" data-o="${o.id}" aria-pressed="false">Pick</button></div>`).join('')}</div>`).join('')}</div>
<textarea rows="2" data-note="kit" placeholder="Anything about the ${esc(k.name)} kit (optional)" aria-label="Note on the ${esc(k.name)} kit" style="margin-top:14px"></textarea><span class="saved" data-sv="kit"></span>`;
  $$('.wcard[data-part]', box).forEach(a => kitView3d($('canvas', a), k.id, a.dataset.part, a.dataset.o));
  box.onclick = async e => {
    const pl = e.target.closest('button.play'); if (pl) { playSound(pl.dataset.mp3); return; }
    const b = e.target.closest('button[data-kpick],button[data-spick]'); if (!b) return;
    const prev = DB.get('kits', k.id) || {}, f = b.dataset.kpick ? 'p_' + b.dataset.kpick : 's_' + b.dataset.spick;
    await saveTo('kits', k.id, Object.assign({}, prev, { [f]: prev[f] === b.dataset.o ? '' : b.dataset.o }), $('[data-sv="kit"]', box)); paintKits();
  };
  box.onchange = async e => { if (e.target.dataset.note !== 'kit') return; const prev = DB.get('kits', k.id) || {}; await saveTo('kits', k.id, Object.assign({}, prev, { note: e.target.value.slice(0, 2000) }), $('[data-sv="kit"]', box)); };
  paintKits();
}
function paintKits() {
  const box = $('#kitbody'); if (!box) return;
  const k = D.kits.find(x => x.id === kitEl), p = DB.get('kits', k.id) || {};
  $$('button[data-kpick]', box).forEach(b => { const on = p['p_' + b.dataset.kpick] === b.dataset.o; b.setAttribute('aria-pressed', String(on)); b.textContent = on ? 'Your pick' : 'Pick'; b.closest('.wcard').dataset.picked = String(on); });
  $$('button[data-spick]', box).forEach(b => { const on = p['s_' + b.dataset.spick] === b.dataset.o; b.setAttribute('aria-pressed', String(on)); b.textContent = on ? 'Your pick' : 'Pick'; });
  const ta = $('[data-note="kit"]', box); if (ta && document.activeElement !== ta) ta.value = p.note || '';
  D.kits.forEach(x => { const q = DB.get('kits', x.id) || {}, n = x.parts.filter(pp => q['p_' + pp.id]).length + x.sounds.filter(s => q['s_' + s.id]).length, tot = x.parts.length + x.sounds.length, el = $(`[data-kn="${x.id}"]`); if (el) el.textContent = n ? ` ${n}/${tot}` : ''; });
}
// (one kit part, played on the night ground among three of the dead for scale, turning slowly)
function kitView3d(cv, el, role, opt) {
  if (!GL.ok) return;
  const v = fxStage(cv, { az: .6 + Math.random() * .5, el: role === 'above' ? .28 : .34, r: role === 'impact' ? 430 : role === 'above' ? 900 : 700, ty: role === 'above' ? 150 : role === 'impact' ? 50 : 40 });
  for (const [x, z] of [[-170, -110], [150, -140], [60, 190]]) {
    const i = VIEWS.length + x;
    zomData(ZOM_KEYS[Math.abs(i) % ZOM_KEYS.length]).then(([sk, body]) => { const zz = makeZombie(sk, body, Math.random()); v.scene.add(zz.holder); const info = { home: new THREE.Vector3(x, 0, z), from: new THREE.Vector3(0, 0, 0), face: Math.atan2(x, z) }; zPose(zz, [], 0, info); v.zs = (v.zs || []).concat([[zz, info]]); }).catch(() => {});
  }
  v.play(makeEffect(el, role, opt, { at: [0, 0, 0], seed: 3 + role.length }));
  const base = v.tick; v.tick = t => { base(t); for (const [zz, info] of (v.zs || [])) zPose(zz, [], t, info); };
  VIEWS.push(v);
}

// ---- the Tablet: its lineup by rarity, its roll, new weapons to choose from, today's marks
const RCOL = { rare: '#3d8bff', epic: '#a34bff', legendary: '#ffb52e' }, RNAME = { rare: 'Rare', epic: 'Epic', legendary: 'Legendary' };
let rollRar = 'epic';
function tabLineup() {
  const kept = D.tablet.filter(w => !w.cut && (DB.get('tablet', w.id) || {}).choice === 'keep').map(w => ({ id: w.id, name: w.name, kind: w.kind, does: w.does, src: 'kept' }));
  const added = D.tabnew.concat(D.tabnew2).filter(w => (DB.get('tabnew', w.id) || {}).choice === 'add').map(w => ({ id: w.id, name: w.name, kind: w.kind, does: [w.light, w.heavy !== '-' ? 'Heavy: ' + w.heavy : '', w.special].filter(Boolean).join(' '), src: 'added', el: w.el }));
  return kept.concat(added);
}
const rarOf = id => ((DB.get('tabrar', 'all') || {})[id]) || D.rarity[id] || 'rare';
function drawTablet() {
  clearViews();
  const box = $('#wbody');
  // (Noah, Nov 29 night: "only the legendary weapons to have an animated look the other rarity weapons should just be the model")
  const tl = id => rarOf(id) === 'legendary' ? (D.tablooks || {})[id] : null;
  const newCard = w => { const k = D.kits.find(x => x.id === w.el), r = D.rarity[w.id] || 'rare'; return `<article class="wcard tnew" data-tn="${w.id}" style="--c:${k ? k.col : '#888'}">${(D.tablooks || {})[w.id] ? `<canvas aria-label="${esc(w.name)}, our own model, turning"></canvas>` : ''}<div class="tnhead"><span class="dot" style="background:${k ? k.col : '#888'}"></span><span class="lbl">${esc(k ? k.name : w.el)} &middot; ${esc(w.kind)}</span><span class="rar" style="--r:${RCOL[r]}">${RNAME[r]}</span></div><div class="wb"><h4>${esc(w.name)}</h4>
<p><b>Light:</b> ${esc(w.light)}</p>${w.heavy && w.heavy !== '-' ? `<p><b>Heavy:</b> ${esc(w.heavy)}</p>` : ''}<p><b>Special:</b> ${esc(w.special)}</p>
<p class="muted" style="font-size:12.5px">Made from: ${esc(w.base)}. BO3: ${esc(w.bo3)}.</p>
${!tl(w.id) && (D.tablooks || {})[w.id] ? `<p class="muted" style="font-size:12.5px">${RNAME[rarOf(w.id)]}: just the model, no animated look (only the Legendary wear one).</p>` : ''}${tl(w.id) ? `<div class="chips tlk" aria-label="Its look">${tl(w.id).map(l => `<button class="chip" data-tlk="${l.id}" title="${esc(l.desc)}" aria-pressed="false">${esc(l.name)}</button>`).join('')}</div><p class="muted tlkd" style="font-size:12.5px"></p>${w.id === 'apocrypha' ? '<p class="muted" style="font-size:12.5px">The book is a spell in the game: its look shows here but isn\'t worn in your hand yet (in your ideas).</p>' : ''}` : ''}
<div class="row"><button class="btn pass" data-tnc="add" aria-pressed="false">Add it</button><button class="btn skip" data-tnc="maybe" aria-pressed="false">Maybe</button><button class="btn fail" data-tnc="no" aria-pressed="false">No</button></div>
<textarea rows="1" placeholder="What to change (optional)" aria-label="Note on ${esc(w.name)}"></textarea><span class="saved"></span></div></article>`; };
  const allNew = [...D.tabnew, ...D.tabnew2.filter(w => !D.tabnew.some(x => x.id === w.id))], chNew = w => (DB.get('tabnew', w.id) || {}).choice;
  const openNew = allNew.filter(w => !chNew(w) || chNew(w) === 'maybe'), addedNew = allNew.filter(w => chNew(w) === 'add'), keptOld = D.tablet.filter(w => !w.cut && (DB.get('tablet', w.id) || {}).choice !== 'cut');
  box.innerHTML = `<p class="hint">The Tablet is the Curse's Mystery Box. Its weapons now come in three rarities by how strong their abilities are: <b style="color:${RCOL.rare}">Rare</b>, <b style="color:${RCOL.epic}">Epic</b> and <b style="color:${RCOL.legendary}">Legendary</b>, and rarer ones roll less often (your pick). Their uses get rebalanced once you finalize the lineup.</p>
<h3 class="sub">1. The lineup, by rarity</h3>
<p class="hint">Your kept weapons and the ones you added. I sorted them by strength; move any with its R / E / L buttons.</p>
<div class="rargrid" id="rargrid"></div>
<div class="odds" id="odds"><b>How often each rolls</b>${['rare', 'epic', 'legendary'].map(r => `<label style="--r:${RCOL[r]}">${RNAME[r]} <input type="range" min="0" max="100" step="1" data-odds="${r}"><output data-oo="${r}"></output></label>`).join('')}<span class="muted" id="oddsum"></span><span class="saved" data-sv="odds"></span></div>
<h3 class="sub">2. The roll</h3>
<p class="hint">Four ways for the Tablet to roll, on the Tablet itself with its weapons. See each in every rarity's colour, then pick one.</p>
<div class="chips" id="rollrar">${['rare', 'epic', 'legendary'].map(r => `<button class="chip" data-rr="${r}" aria-pressed="${r === rollRar}"><span class="dot" style="background:${RCOL[r]}"></span>${RNAME[r]} win</button>`).join('')}</div>
<div class="wgrid">${D.rolls.map(r => `<article class="wcard" data-roll="${r.id}"><canvas aria-label="${esc(r.name)}, playing"></canvas><div class="wb"><h4>${esc(r.name)}</h4><p>${esc(r.about)}</p><div class="row"><button class="btn pass" data-rpick="${r.id}" aria-pressed="false">Pick this roll</button></div></div></article>`).join('')}</div>
<textarea rows="1" data-note="roll" placeholder="Anything about the roll (optional)" aria-label="Note on the roll" style="margin-top:10px"></textarea><span class="saved" data-sv="roll"></span>
${openNew.length ? `<h3 class="sub">3. New weapons still to decide</h3><div class="wgrid">${openNew.map(newCard).join('')}</div>` : ''}
<div class="status-line" id="tnsum"></div>
<h3 class="sub">${openNew.length ? 4 : 3}. The new weapons you added (${addedNew.length})</h3>
<p class="hint">Each in the game now, on our own model. Only the Legendary ones wear an animated look - pick it under them (the first is worn until you pick); the Rare and Epic are just the model. Drag to turn. The ones you said no to are gone from the doc.</p>
<div class="wgrid">${addedNew.map(newCard).join('')}</div>
<h3 class="sub">${openNew.length ? 5 : 4}. Today's weapons you kept (${keptOld.length})</h3>
<p class="hint">The ${D.tablet.length - keptOld.length} you cut are gone from the doc and leave the Tablet in the next build.</p>
<div class="wgrid">${keptOld.map(w => `<article class="wcard" data-tb="${w.id}">${w.key ? '<canvas aria-label="' + esc(w.name) + ', turnable 3D model"></canvas>' : '<div class="noview">No preview</div>'}<div class="wb"><h4>${esc(w.name)}</h4><span class="lbl">${esc(w.kind)}</span><p>${esc(w.does)}</p>
<div class="row"><button class="btn pass" data-tc="keep" aria-pressed="false">Keep</button><button class="btn skip" data-tc="rework" aria-pressed="false">Rework</button><button class="btn fail" data-tc="cut" aria-pressed="false">Cut</button></div>
<textarea rows="1" placeholder="Why, or what to change (optional)" aria-label="Note on ${esc(w.name)}"></textarea><span class="saved"></span></div></article>`).join('')}</div>
<div id="tabmv"></div>
<h3 class="sub">Your own ideas</h3><div data-tb="_ideas"><textarea rows="3" placeholder="Any weapon you'd like in the Tablet: what it is and what it does" aria-label="Ideas for new Tablet weapons"></textarea><span class="saved"></span></div>`;
  $$('.wcard[data-tb]', box).forEach(a => { const w = D.tablet.find(x => x.id === a.dataset.tb); if (w.key) view3d($('canvas', a), w.key, rarOf(w.id) === 'legendary' ? { gain: 0.8 } : { bare: true, vol: false }); });
  $$('.wcard[data-tn]', box).forEach(a => { const c = $('canvas', a); if (c) a.__v = view3d(c, 'tab_' + a.dataset.tn, rarOf(a.dataset.tn) === 'legendary' ? { look: (DB.get('tabnew', a.dataset.tn) || {}).look || 'o1', spin: true } : { bare: true, vol: false, spin: true }); });
  drawTabMoves();
  if (GL.ok) $$('.wcard[data-roll]', box).forEach(a => { const v = rollView($('canvas', a), a.dataset.roll, tabLineup().map(w => ({ key: 'tab_' + w.id, rar: rarOf(w.id) }))); v.setRarity(rollRar); VIEWS.push(v); a.__v = v; });
  box.onclick = async e => {
    const b = e.target.closest('button[data-tc]');
    if (b) { const card = b.closest('[data-tb]'), prev = DB.get('tablet', card.dataset.tb) || {}; await saveTo('tablet', card.dataset.tb, { choice: prev.choice === b.dataset.tc ? '' : b.dataset.tc, note: $('textarea', card).value.slice(0, 2000) }, $('.saved', card)); paintTablet(); return; }
    const n = e.target.closest('button[data-tnc]');
    if (n) { const card = n.closest('[data-tn]'), prev = DB.get('tabnew', card.dataset.tn) || {}; await saveTo('tabnew', card.dataset.tn, Object.assign({}, prev, { choice: prev.choice === n.dataset.tnc ? '' : n.dataset.tnc, note: $('textarea', card).value.slice(0, 2000) }), $('.saved', card)); paintTablet(); return; }
    const lk = e.target.closest('button[data-tlk]');
    if (lk) { const card = lk.closest('[data-tn]'), prev = DB.get('tabnew', card.dataset.tn) || {}; if (card.__v) card.__v.show('tab_' + card.dataset.tn, lk.dataset.tlk, 'own'); await saveTo('tabnew', card.dataset.tn, Object.assign({}, prev, { look: lk.dataset.tlk }), $('.saved', card)); paintTablet(); return; }
    const rr = e.target.closest('button[data-rr]');
    if (rr) { rollRar = rr.dataset.rr; $$('#rollrar .chip').forEach(c => c.setAttribute('aria-pressed', String(c === rr))); $$('.wcard[data-roll]', box).forEach(a => a.__v && a.__v.setRarity(rollRar)); return; }
    const rp = e.target.closest('button[data-rpick]');
    if (rp) { const prev = DB.get('tabroll', 'pick') || {}; await saveTo('tabroll', 'pick', Object.assign({}, prev, { pick: prev.pick === rp.dataset.rpick ? '' : rp.dataset.rpick }), $('[data-sv="roll"]', box)); paintTablet(); return; }
    const mv = e.target.closest('button[data-mv]');
    if (mv) { const prev = DB.get('tabrar', 'all') || {}; await saveTo('tabrar', 'all', Object.assign({}, prev, { [mv.dataset.id]: mv.dataset.mv }), $('[data-sv="odds"]', box)); paintTablet(); }
  };
  box.oninput = e => { const r = e.target.dataset.odds; if (!r) return; $(`[data-oo="${r}"]`, box).textContent = e.target.value + '%'; };
  box.onchange = async e => {
    const r = e.target.dataset.odds;
    if (r) { const prev = DB.get('tabrar', 'odds') || Object.assign({}, D.odds); await saveTo('tabrar', 'odds', Object.assign({}, prev, { [r]: +e.target.value }), $('[data-sv="odds"]', box)); paintTablet(); return; }
    if (e.target.dataset.note === 'roll') { const prev = DB.get('tabroll', 'pick') || {}; await saveTo('tabroll', 'pick', Object.assign({}, prev, { note: e.target.value.slice(0, 2000) }), $('[data-sv="roll"]', box)); return; }
    if (e.target.tagName !== 'TEXTAREA') return;
    const tb = e.target.closest('[data-tb]'), tn = e.target.closest('[data-tn]');
    if (tb) { const prev = DB.get('tablet', tb.dataset.tb) || {}; await saveTo('tablet', tb.dataset.tb, { choice: prev.choice || '', note: e.target.value.slice(0, 2000) }, $('.saved', tb)); }
    if (tn) { const prev = DB.get('tabnew', tn.dataset.tn) || {}; await saveTo('tabnew', tn.dataset.tn, Object.assign({}, prev, { choice: prev.choice || '', note: e.target.value.slice(0, 2000) }), $('.saved', tn)); }
  };
  paintTablet();
}
// (Nov 29: "for the tablet weapons they should have 3 abilities to choose from for light and heavy attack or however the unique weapon
// works") each weapon in the lineup: its two moves, three designs each, played with the weapon in hand; the first is what it does today
let curTm = '', TMVIEWS = {};
function drawTabMoves() {
  const host = $('#tabmv'); if (!host) return;
  const line = tabLineup().map(w => w.id), list = D.tabmoves.filter(t => line.includes(t.id));
  if (!list.length) { host.innerHTML = ''; return; }
  if (!list.some(t => t.id === curTm)) curTm = list[0].id;
  const nm = id => { const w = D.tablet.concat(D.tabnew, D.tabnew2).find(x => x.id === id); return w ? w.name : id; };
  host.innerHTML = `<h3 class="sub">Each weapon's moves</h3><p class="hint">Three designs for each of its two moves (light and heavy, or however the weapon works), all its own. The one marked (in the game) is what the game does now. Click a design to watch it, then Use it.</p>
<div class="chips" id="tmch">${list.map(t => { const k = D.kits.find(x => x.id === t.el), p = DB.get('tabmove', t.id) || {}, done = t.slots.every(([sl]) => p['mv_' + sl]); return `<button class="chip" data-tmc="${t.id}" aria-pressed="${t.id === curTm}"><span class="dot" style="background:${k ? k.col : '#888'}"></span>${esc(nm(t.id))}${done ? ' &#10003;' : ''}</button>`; }).join('')}</div><div id="tmbody"></div>`;
  $('#tmch').onclick = e => { const b = e.target.closest('.chip'); if (!b) return; curTm = b.dataset.tmc; $$('#tmch .chip').forEach(x => x.setAttribute('aria-pressed', String(x === b))); drawTabMove(); };
  drawTabMove();
}
function drawTabMove() {
  const box = $('#tmbody'); if (!box) return;
  VIEWS.filter(v => v.cv.closest('#tmbody')).forEach(v => { GL.remove(v); VIEWS.splice(VIEWS.indexOf(v), 1); }); TMVIEWS = {};
  const t = D.tabmoves.find(x => x.id === curTm), old = D.tablet.find(x => x.id === t.id), key = old && old.key ? old.key : null, p = DB.get('tabmove', t.id) || {};
  box.innerHTML = `<div class="abgrid">${t.slots.map(([sl, sn, opts]) => `<div class="abcol" data-ab="${sl}"><div class="classhead"><h4 style="font-size:18px">${esc(sn)}</h4></div>
<div class="cvw"><canvas aria-label="${esc(sn)}, playing"></canvas></div>
<div class="mvopts">${opts.map(([id, n, what]) => `<button class="mvopt" data-tmv="${id}"><b>${esc(n)}</b><span>${esc(what)}</span></button>`).join('')}</div>
<div class="row"><button class="btn pass" data-tmuse="${sl}" aria-pressed="false">Use this</button><span class="saved" data-sv="tm_${sl}"></span></div></div>`).join('')}</div>
<textarea rows="1" data-note="tm" placeholder="Anything about these moves (optional)" aria-label="Note on these moves" style="margin-top:10px"></textarea><span class="saved" data-sv="tm"></span>`;
  for (const [sl, , opts] of t.slots) {
    const cv = $(`.abcol[data-ab="${sl}"] canvas`, box);
    if (GL.ok) { const v = actionView(cv); VIEWS.push(v); TMVIEWS[sl] = v; v.setPlayer(t.cls, key, 'o1'); }
    playTm(t, sl, p['mv_' + sl] || opts[0][0]);
  }
  const save = async (row, sv) => { const prev = DB.get('tabmove', t.id) || {}; await saveTo('tabmove', t.id, Object.assign({}, prev, row), $(`[data-sv="${sv}"]`, box)); paintTabMoves(); };
  box.onclick = async e => {
    const ob = e.target.closest('button[data-tmv]'); if (ob) { playTm(t, ob.closest('.abcol').dataset.ab, ob.dataset.tmv); return; }
    const ub = e.target.closest('button[data-tmuse]'); if (ub) { const sl = ub.dataset.tmuse, cur = ub.closest('.abcol').dataset.playing, q = DB.get('tabmove', t.id) || {}; await save({ ['mv_' + sl]: q['mv_' + sl] === cur ? '' : cur }, 'tm_' + sl); }
  };
  box.onchange = async e => { if (e.target.dataset.note === 'tm') await save({ note: e.target.value.slice(0, 2000) }, 'tm'); };
  paintTabMoves();
}
function playTm(t, sl, id) {
  const col = $(`#tmbody .abcol[data-ab="${sl}"]`); if (!col) return;
  const opts = t.slots.find(x => x[0] === sl)[2], o = opts.find(x => x[0] === id) || opts[0];
  col.dataset.playing = o[0]; $$('button[data-tmv]', col).forEach(b => b.dataset.on = String(b.dataset.tmv === o[0]));
  const v = TMVIEWS[sl]; if (v) v.script(o[3], t.el);
  paintTabMoves();
}
function paintTabMoves() {
  const box = $('#tmbody'); if (!box) return;
  const t = D.tabmoves.find(x => x.id === curTm); if (!t) return;
  const p = DB.get('tabmove', t.id) || {};
  for (const [sl] of t.slots) {
    const col = $(`.abcol[data-ab="${sl}"]`, box); if (!col) continue;
    const saved = p['mv_' + sl];
    $$('button[data-tmv]', col).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.tmv === saved)));
    const ub = $('button[data-tmuse]', col), on = saved && saved === col.dataset.playing; ub.setAttribute('aria-pressed', String(!!on)); ub.textContent = on ? 'In use' : 'Use this';
  }
  const ta = $('[data-note="tm"]', box); if (ta && document.activeElement !== ta) ta.value = p.note || '';
  $$('#tmch .chip').forEach(c => { const q = DB.get('tabmove', c.dataset.tmc) || {}, tt = D.tabmoves.find(x => x.id === c.dataset.tmc); c.dataset.done = String(tt.slots.every(([sl]) => q['mv_' + sl])); });
}
function paintTablet() {
  const box = $('#wbody'); if (!box || wTab !== 'tablet') return;
  $$('[data-tb]', box).forEach(card => { const p = DB.get('tablet', card.dataset.tb) || {}; card.dataset.choice = p.choice || ''; $$('button[data-tc]', card).forEach(b => b.setAttribute('aria-pressed', String(p.choice === b.dataset.tc))); const ta = $('textarea', card); if (document.activeElement !== ta) ta.value = p.note || ''; });
  let add = 0, maybe = 0;
  $$('[data-tn]', box).forEach(card => { const p = DB.get('tabnew', card.dataset.tn) || {}; $$('button[data-tnc]', card).forEach(b => b.setAttribute('aria-pressed', String(p.choice === b.dataset.tnc)));
    const ls = (D.tablooks || {})[card.dataset.tn]; if (ls) { const cur = p.look || 'o1'; $$('button[data-tlk]', card).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.tlk === cur))); const d = ls.find(l => l.id === cur); const dd = $('.tlkd', card); if (dd && d) dd.textContent = d.desc + (p.look ? ' (your pick)' : ' (wears this until you pick)'); } card.dataset.picked = String(p.choice === 'add'); const ta = $('textarea', card); if (document.activeElement !== ta) ta.value = p.note || ''; });
  const line = tabLineup();
  const s = $('#tnsum'); if (s) s.textContent = `The Tablet holds ${line.length} weapons now.`;
  const rg = $('#rargrid');
  if (rg) rg.innerHTML = ['rare', 'epic', 'legendary'].map(r => `<div class="rarcol" style="--r:${RCOL[r]}"><h4>${RNAME[r]} <span>${line.filter(w => rarOf(w.id) === r).length}</span></h4>${line.filter(w => rarOf(w.id) === r).map(w => `<div class="rarw"><b>${esc(w.name)}</b><span class="muted">${esc(w.kind)}${w.src === 'added' ? ' &middot; added' : ''}</span>
<div class="rarmv">${['rare', 'epic', 'legendary'].map(x => `<button class="rb" data-mv="${x}" data-id="${w.id}" aria-pressed="${x === r}" style="--r:${RCOL[x]}" title="Make it ${RNAME[x]}">${RNAME[x][0]}</button>`).join('')}</div></div>`).join('') || '<p class="empty">None</p>'}</div>`).join('');
  const odds = DB.get('tabrar', 'odds') || D.odds;
  $$('[data-odds]', box).forEach(i => { if (document.activeElement !== i) i.value = odds[i.dataset.odds]; $(`[data-oo="${i.dataset.odds}"]`, box).textContent = odds[i.dataset.odds] + '%'; });
  const tot = odds.rare + odds.epic + odds.legendary, os = $('#oddsum'); if (os) os.textContent = tot === 100 ? '' : `(they add up to ${tot}%; I'll scale them to 100%)`;
  const rp = (DB.get('tabroll', 'pick') || {}); $$('button[data-rpick]', box).forEach(b => { const on = rp.pick === b.dataset.rpick; b.setAttribute('aria-pressed', String(on)); b.textContent = on ? 'Your pick' : 'Pick this roll'; b.closest('.wcard').dataset.picked = String(on); });
  const rn = $('[data-note="roll"]', box); if (rn && document.activeElement !== rn) rn.value = rp.note || '';
}

// ================================================================ IN-GAME UI
let uTab = 'direction', uFilter = 'all';
const DIRS = [
  { id: 'tally', L: 'A', name: 'Ember Tally', tag: 'BO3\'s layout and punch, in Skyrim\'s fire',
    pts: ['The night as glowing ember tally marks (BO3\'s chalk round counter, scratched like runes).', 'Cursed Essence big and gold bottom right, with +10s that pop up like BO3\'s points.', 'Your brews as a row of round glowing icons bottom left, like perk-a-colas.', 'Skyrim\'s thin compass and its own bars; everything else hidden until it matters.'] },
  { id: 'bone', L: 'D', name: 'Dragonbone', tag: 'The dragon cult\'s carved bone and the blood moon\'s crimson; BO3\'s ornament',
    pts: ['Every readout on a small plaque of carved bone, its corners cut like a Dragon Priest\'s mask, a fine inner line.', 'The night\'s tally scratched in blood-red light; numbers and titles in Cinzel, the old Nordic inscription type.', 'Brews as bone-rimmed diamonds glowing their colour; Felldir\'s words in a calligraphic serif.', 'The most Skyrim of the three, and the most ornate: Shadows of Evil\'s art-deco ornament made Nordic.'] },
  { id: 'glass', L: 'E', name: 'Echo Glass', tag: 'The Echo Altar\'s soul crystal: frosted dark glass with light running in its edges',
    pts: ['Every panel is dark frosted glass that blurs the world behind it, a thin line of soul-light round its edge.', 'The night\'s tally drawn in cold blue-white light; clean modern type (Jost, the mod\'s own font).', 'Pale blue and violet - the colours of the altar crystal and BO3\'s Apothicon - with soft glows, nothing heavy.', 'The most modern and the cleanest; the most like a new game\'s HUD.'] },
];
const dirNow = () => DIRS.find(d => d.id === ((DB.get('uidir', 'pick') || {}).pick || 'tally')) || DIRS[0];
const UI_STATE_T = { in: 'In the game now (old look)', next: 'To be built in your direction', own: 'Skyrim\'s own: stays', removed: 'Removed', keep: 'Kept as it is in your game (your note)', menu: 'Pick one of the two for this menu', pick3: 'Pick one of the three (your note)', edge: 'Edge UI draws it now: ours to replace it (approve or note)' };
const RES = [['2560x1600', '16 / 10', '2560 x 1600 (16:10)'], ['1920x1080', '16 / 9', '1920 x 1080 (16:9)'], ['2560x1440', '16 / 9', '2560 x 1440 (16:9)'], ['3440x1440', '43 / 18', '3440 x 1440 (21:9)']];
let uRes = '2560x1600', uPlay = true;
function drawUI() {
  const el = $('section[data-s="ui"]');
  el.innerHTML = `<h2 class="sec">In-game UI</h2>
<p class="lead">Every screen of the mod, aiming for the perfect blend of Skyrim and Black Ops 3 Zombies, drawn over real stills from your own game. The direction you pick restyles every screen at once. Boxes fade in with a soft gradient (playing here on a loop; in the game they fade in now, fading out is next). Pick a resolution to see how each screen sits on it (fitting every screen shape in the game is still to do).</p>
<div class="uctl"><div class="chips" id="ures">${RES.map(([k, , n]) => `<button class="chip" data-res="${k}" aria-pressed="${k === uRes}">${n}</button>`).join('')}</div><label class="cmp"><input type="checkbox" id="uplay" checked> Play the fades</label></div>
<div class="chips" id="utabs">${[['direction', 'The direction'], ['screens', 'Every screen'], ['cursor', 'Cursor']].map(([k, n]) => `<button class="chip" data-u="${k}" aria-pressed="${k === uTab}">${n}</button>`).join('')}</div>
<div id="ubody"></div><div class="zoom" id="uzoom" hidden><div class="zin"></div><button class="btn" id="uzclose">Close</button></div>`;
  const applyRes = () => { const r = RES.find(x => x[0] === uRes); el.style.setProperty('--ar', r[1]); };
  applyRes();
  $('#ures').addEventListener('click', e => { const b = e.target.closest('.chip'); if (!b) return; uRes = b.dataset.res; $$('#ures .chip').forEach(c => c.setAttribute('aria-pressed', String(c === b))); applyRes(); });
  $('#uplay').addEventListener('change', e => { uPlay = e.target.checked; $$('.stage', el).forEach(st => st.classList.toggle('play', uPlay)); });
  $('#utabs').addEventListener('click', e => { const b = e.target.closest('.chip'); if (!b) return; uTab = b.dataset.u; $$('#utabs .chip').forEach(c => c.setAttribute('aria-pressed', String(c === b))); paintUI(true); });
  el.addEventListener('click', e => {   // (a still at full width, to read it as you would on your screen)
    const s = e.target.closest('.stage'); if (s && !e.target.closest('#uzoom')) { $('#uzoom .zin').innerHTML = s.outerHTML; $('#uzoom').hidden = false; return; }
    if (e.target.id === 'uzclose' || e.target.id === 'uzoom') $('#uzoom').hidden = true;
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && $('#uzoom')) $('#uzoom').hidden = true; });
  paintUI(true);
}
function paintUI(full) {
  const box = $('#ubody');
  if (uTab === 'cursor') { if (full) drawCursor(); paintCursor(); return; }
  if (uTab === 'direction') {
    if (full) {
      box.innerHTML = `<p class="hint">The same moment of a night (night 12, a trial running, 12,480 essence) in each direction, on a real still of your game. Click a still to see it full width. Your pick restyles every screen in Every screen.</p>
<div class="dgrid">${DIRS.map(d => `<article class="dcard" data-dir="${d.id}">${uiStage('night', d.L, NIGHT_HUD())}<div class="wb"><h4>${esc(d.name)}</h4><span class="lbl">${esc(d.tag)}</span><ul>${d.pts.map(p => `<li>${esc(p)}</li>`).join('')}</ul>
<div class="row"><button class="btn pass big" data-dpick="${d.id}" aria-pressed="false">Pick this direction</button></div></div></article>`).join('')}</div>
<div style="margin-top:14px;max-width:980px"><textarea rows="2" id="dnote" placeholder="What to take from the others, or anything to change (optional)" aria-label="Note on the UI direction"></textarea><span class="saved" id="dsaved"></span></div>`;
      box.onclick = async e => { const b = e.target.closest('button[data-dpick]'); if (!b) return; const prev = DB.get('uidir', 'pick') || {};
        await saveTo('uidir', 'pick', { pick: prev.pick === b.dataset.dpick ? '' : b.dataset.dpick, note: $('#dnote').value.slice(0, 2000) }, $('#dsaved')); paintUI(false); };
      box.onchange = async e => { if (e.target.id !== 'dnote') return; const prev = DB.get('uidir', 'pick') || {}; await saveTo('uidir', 'pick', { pick: prev.pick || '', note: e.target.value.slice(0, 2000) }, $('#dsaved')); };
    }
    const p = DB.get('uidir', 'pick') || {};
    $$('.dcard', box).forEach(c => { const on = p.pick === c.dataset.dir; c.dataset.picked = String(on); const b = $('button', c); b.setAttribute('aria-pressed', String(on)); b.textContent = on ? 'Your pick' : 'Pick this direction'; });
    const ta = $('#dnote'); if (ta && document.activeElement !== ta) ta.value = p.note || '';
  } else {
    const all = UI_SCREENS.flatMap(([g, gl, l]) => l.map(x => ({ g, gl, id: x[0], name: x[1], d: x[2], frame: x[3], draw: x[4], extra: x[5] })));
    const d = dirNow();
    if (full || box.dataset.dir !== d.id) {
      box.dataset.dir = d.id;
      box.innerHTML = `<p class="hint">Every screen in <b>${esc(d.name)}</b> (change it in The direction), on real stills of your game. Click a still to see it full width; Approve what's right, Change with a note what isn't.</p>
<div class="chips" id="ufil">${[['all', `Everything (${all.length})`]].concat(UI_SCREENS.map(([g, gl, l]) => [g, `${gl} (${l.length})`])).map(([g, n]) => `<button class="chip" data-g="${g}" aria-pressed="${g === uFilter}">${esc(n)}</button>`).join('')}</div>
<div class="ugrid">${all.map(x => `<article class="ucard" data-id="${x.id}" data-g="${x.g}">${uiStage(x.frame, d.L, x.draw(), x.extra)}<div class="wb"><h4>${esc(x.name)}</h4>${UI_STATE[x.id] ? `<span class="lbl">${UI_STATE_T[UI_STATE[x.id]]}</span>` : ''}<p>${esc(x.d)}</p>
${UI_STATE[x.id] === 'own' ? '' : ['menu', 'pick3'].includes(UI_STATE[x.id]) ? `<div class="row"><button class="btn pass" data-c="pick" aria-pressed="false">Use this one</button><button class="btn skip" data-c="change" aria-pressed="false">Change</button><span class="saved"></span></div>
<textarea rows="1" placeholder="What to change (optional)" aria-label="Note on ${esc(x.name)}"></textarea>` : `<div class="row"><button class="btn pass" data-c="ok" aria-pressed="false">Approve</button><button class="btn skip" data-c="change" aria-pressed="false">Change</button><span class="saved"></span></div>
<textarea rows="1" placeholder="What to change (optional)" aria-label="Note on ${esc(x.name)}"></textarea>`}</div></article>`).join('')}</div><div class="status-line" id="usum"></div>`;
      box.onclick = async e => {
        const f = e.target.closest('#ufil .chip'); if (f) { uFilter = f.dataset.g; $$('#ufil .chip').forEach(c => c.setAttribute('aria-pressed', String(c === f))); paintUI(false); return; }
        const b = e.target.closest('button[data-c]'); if (!b) return; const card = b.closest('.ucard'), prev = DB.get('uiscreens', card.dataset.id) || {};
        if (b.dataset.c === 'pick' && prev.choice !== 'pick') for (const other of Object.keys(MENU_PAIRS).filter(k => k !== card.dataset.id && MENU_PAIRS[k] === MENU_PAIRS[card.dataset.id])) { const po = DB.get('uiscreens', other) || {}; if (po.choice === 'pick') await saveTo('uiscreens', other, Object.assign({}, po, { choice: '' }), null); }
        await saveTo('uiscreens', card.dataset.id, { choice: prev.choice === b.dataset.c ? '' : b.dataset.c, note: $('textarea', card).value.slice(0, 2000), dir: d.id }, $('.saved', card)); paintUI(false); };
      box.onchange = async e => { if (e.target.tagName !== 'TEXTAREA') return; const card = e.target.closest('.ucard'), prev = DB.get('uiscreens', card.dataset.id) || {};
        await saveTo('uiscreens', card.dataset.id, { choice: prev.choice || '', note: e.target.value.slice(0, 2000), dir: d.id }, $('.saved', card)); };
    }
    let ok = 0, ch = 0;
    $$('.ucard', box).forEach(card => { const p = DB.get('uiscreens', card.dataset.id) || {};
      // (Dec 2: his picks only) of a menu's two or three versions, only the one he picked
      const grp = MENU_PAIRS[card.dataset.id], lost = grp && p.choice !== 'pick' && Object.keys(MENU_PAIRS).some(k => k !== card.dataset.id && MENU_PAIRS[k] === grp && (DB.get('uiscreens', k) || {}).choice === 'pick');
      card.hidden = lost || (uFilter !== 'all' && card.dataset.g !== uFilter);
      $$('button[data-c]', card).forEach(b => b.setAttribute('aria-pressed', String(p.choice === b.dataset.c)));
      if (p.choice === 'ok' || p.choice === 'pick') ok++; if (p.choice === 'change') ch++; card.dataset.picked = String(p.choice === 'pick');
      const ta = $('textarea', card); if (ta && document.activeElement !== ta) ta.value = p.note || ''; });
    $('#usum').textContent = `${all.length} screens in ${d.name}: ${ok} approved, ${ch} to change.`;
  }
  $$('.stage', $('section[data-s="ui"]')).forEach(st => st.classList.toggle('play', uPlay));
}

// ================================================================ RELEASE: the road to Nexus, the mod stack, the design bible
function drawRelease() {
  const el = $('section[data-s="release"]'), B = D.bible;
  const stMap = { done: 'done', doing: 'building', testing: 'ready', todo: 'idea', next: 'idea' };
  el.innerHTML = `<h2 class="sec">Release</h2>
<p class="lead">Where the mod stands on the way to Nexus, and the design bible every decision is checked against. (The mod stack is in Systems.)</p>
<h3 class="sub">The design bible</h3>
<p class="motto">Skyrim look, <span>BO3 punch.</span></p>
<p class="lead" style="margin-bottom:14px">Black Ops 3 Zombies, played in Skyrim: each piece of Zombies and what it is in The Curse of Alduin.</p>
<div class="tablewrap"><table class="bible-map"><thead><tr><th>In BO3 Zombies</th><th>In the Curse</th><th>How</th></tr></thead><tbody>${B.map.map(([a, b, c]) => `<tr><td>${esc(a)}</td><td>${esc(b)}</td><td class="muted">${esc(c)}</td></tr>`).join('')}</tbody></table></div>
<h3 class="sub">The rules every feature is held to</h3><div class="rules">${B.rules.map(([a, b]) => `<div><b>${esc(a)}</b><p>${esc(b)}</p></div>`).join('')}</div>
<h3 class="sub">How a feature gets done</h3><div class="flow">${B.flow.map(([a, b]) => `<div><b>${esc(a)}</b><p>${esc(b)}</p></div>`).join('')}</div>
<h3 class="sub">Road to Nexus</h3><p class="muted" style="margin-top:-4px;font-size:13px">Updated ${esc(D.nexus.updated)}.</p>
<div class="rgrid">${D.nexus.groups.map(([g, rows]) => `<div class="rbox"><h4>${esc(g)}</h4>${rows.map(r => `<div class="rrow"><span>${esc(r[1])}</span>${pill(stMap[r[2]] || 'idea')}${r[3] ? `<small>${esc(r[3])}</small>` : ''}</div>`).join('')}</div>`).join('')}</div>
`;
}

// ---- the cursor (Nov 27: "add where i can change my cursor design for my map inventory and overall UI navigation like at the main
// menu"): Skyrim draws one cursor in every menu, so ours replaces it everywhere at once - the main menu, the inventory, the map, the altar
const CURSORS = [
  { id: 'skyrim', name: 'Skyrim\'s own (today)', about: 'The game\'s plain pale arrow, as you have it now.',
    svg: '<path d="M3 2 L3 24 L9 18 L13 28 L17 26 L13 16 L21 16 Z" fill="#e9e4d6" stroke="#1a1712" stroke-width="1.6" stroke-linejoin="round"/>' },
  { id: 'talon', name: 'Ember Talon', about: 'A dragon\'s claw for a pointer, its tip burning ember-gold; embers trail it as it moves and it flares when you click.',
    svg: '<defs><linearGradient id="ctg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff2c0"/><stop offset=".35" stop-color="#ffc54a"/><stop offset="1" stop-color="#8a3a08"/></linearGradient></defs><path d="M2 2 C8 6 15 12 20 21 C17 19.5 14.5 19.5 12.5 21 C13 24 12 27 9.5 29 C9 25 7.5 22 5 20 C4.5 14 3.5 8 2 2 Z" fill="url(#ctg)" stroke="#2a1404" stroke-width="1.3" stroke-linejoin="round"/><path d="M4 6 C7 10 9 14 10.5 19" stroke="#fff6d8" stroke-width=".9" fill="none" opacity=".8"/>' },
  { id: 'rune', name: 'Rune Arrow', about: 'A Nordic arrowhead in dark iron with a gold edge and one rune cut in it that glows when it\'s over something you can pick.',
    svg: '<path d="M2 2 L24 12 L14 14.5 L11.5 25 Z" fill="#2b2620" stroke="#e8b54a" stroke-width="1.6" stroke-linejoin="miter"/><path class="glyph" d="M9 8 L12.5 15 M10.8 11.4 L14 9.6" stroke="#ffd36e" stroke-width="1.5" stroke-linecap="round"/>' },
  { id: 'spark', name: 'Soul Spark', about: 'No arrow: a small soul-light with a soft ring, the point at its heart; the ring opens over anything you can pick and ripples when you click.',
    svg: '<circle cx="12" cy="12" r="9" fill="none" stroke="#ffc54a" stroke-width="1.2" opacity=".75" class="ring"/><circle cx="12" cy="12" r="3.4" fill="#fff4d6"/><circle cx="12" cy="12" r="6" fill="#ffb52e" opacity=".28"/>', hot: [12, 12] },
  { id: 'bone', name: 'Dragonbone Point', about: 'A carved dragonbone point with a thin blood-red inlay, the Dragonbone direction\'s pointer.',
    svg: '<path d="M2 2 L21 9.5 L13.5 12 L22 27 L18.5 29 L10.5 14.5 L5 20 Z" fill="#e7dcc4" stroke="#3a2a18" stroke-width="1.4" stroke-linejoin="round"/><path d="M5 6 L14 10.5" stroke="#b4232a" stroke-width="1.3"/>' },
  { id: 'crystal', name: 'Echo Shard', about: 'A sliver of the Echo Altar\'s soul crystal, cold blue-white, faceted, glowing softly at its edges.',
    svg: '<path d="M2 2 L20 12 L12.5 13.5 L9 22 Z" fill="#9fd0ff" fill-opacity=".55" stroke="#e6f4ff" stroke-width="1.3" stroke-linejoin="round"/><path d="M2 2 L12.5 13.5" stroke="#ffffff" stroke-width=".9" opacity=".9"/>' },
];
const CUR_STAGES = [['main', 'At the main menu', 'title', () => UIP.mainmenu()], ['inv', 'In the inventory', 'night2', () => UIP.inv('new', 'items'), 'blur'], ['map', 'On the map', 'night', () => '<div class="mapbg"></div><div class="mapmk">' + ['Whiterun', 'Riften', 'Solitude', 'Windhelm', 'Markarth'].map((n, i) => `<span style="left:${[48, 74, 30, 72, 14][i]}%;top:${[52, 78, 18, 30, 50][i]}%">${n}</span>`).join('') + '</div>']];
const curSvg = (c, sz) => `<svg viewBox="0 0 32 32" width="${sz}" height="${sz}" aria-hidden="true">${c.svg}</svg>`;
let curTimer = null;
function drawCursor() {
  const box = $('#ubody'), d = dirNow();
  box.innerHTML = `<p class="hint">Skyrim draws one cursor in all its menus, so the one you pick here replaces it everywhere at once: the main menu, the inventory, the magic menu, the map, the altar and the Codex. Each plays below on three of the screens, moving, glowing over what it can pick and clicking.</p>
<div class="curgrid">${CURSORS.map(c => `<article class="wcard curcard" data-cur="${c.id}"><div class="wb"><div class="curhead"><span class="curbig">${curSvg(c, 44)}</span><div><h4>${esc(c.name)}</h4><p>${esc(c.about)}</p></div></div>
<div class="curstages">${CUR_STAGES.map(([id, n, f, draw, ex]) => `<figure>${uiStage(f, d.L, draw() + `<div class="fakecur" data-hx="${(c.hot || [2, 2])[0]}">${curSvg(c, 30)}<i class="rip"></i></div>`, ex)}<figcaption>${n}</figcaption></figure>`).join('')}</div>
<div class="row"><button class="btn pass" data-cpick="${c.id}" aria-pressed="false">Pick this cursor</button></div></div></article>`).join('')}</div>
<textarea rows="2" id="curnote" placeholder="Anything about the cursor (optional)" aria-label="Note on the cursor" style="margin-top:12px"></textarea><span class="saved" id="cursaved"></span>`;
  $$('.stage', box).forEach(st => st.classList.toggle('play', uPlay));
  box.onclick = async e => { const b = e.target.closest('button[data-cpick]'); if (!b) return; const prev = DB.get('uicursor', 'pick') || {}; await saveTo('uicursor', 'pick', { pick: prev.pick === b.dataset.cpick ? '' : b.dataset.cpick, note: $('#curnote').value.slice(0, 2000) }, $('#cursaved')); paintCursor(); };
  box.onchange = async e => { if (e.target.id !== 'curnote') return; const prev = DB.get('uicursor', 'pick') || {}; await saveTo('uicursor', 'pick', { pick: prev.pick || '', note: e.target.value.slice(0, 2000) }, $('#cursaved')); };
  // each cursor wanders between spots on its screen, glows over them and clicks
  const PATH = { main: [[50, 60], [50, 66], [50, 72], [50, 66]], inv: [[22, 30], [22, 38], [22, 46], [70, 40]], map: [[50, 54], [76, 80], [32, 20], [73, 32]] };
  clearInterval(curTimer); let step = 0;
  const move = () => { step++; $$('.curstages figure', box).forEach((fg, i) => { const id = CUR_STAGES[i % 3][0], P = PATH[id], [x, y] = P[step % P.length], c = $('.fakecur', fg); if (!c) return;
    c.style.left = x + '%'; c.style.top = y + '%'; c.classList.remove('hov', 'clk'); setTimeout(() => c.classList.add('hov'), 650); if (step % 2 === 0) setTimeout(() => { c.classList.add('clk'); }, 900); }); };
  move(); curTimer = setInterval(() => { if (!document.body.contains(box) || uTab !== 'cursor') { clearInterval(curTimer); return; } move(); }, 1800);
}
function paintCursor() {
  const box = $('#ubody'); if (!box || uTab !== 'cursor') return;
  const p = DB.get('uicursor', 'pick') || {};
  $$('[data-cur]', box).forEach(a => { const on = p.pick === a.dataset.cur; a.dataset.picked = String(on); const b = $('button', a); b.setAttribute('aria-pressed', String(on)); b.textContent = on ? 'Your pick' : 'Pick this cursor'; });
  const n = $('#curnote'); if (n && document.activeElement !== n) n.value = p.note || '';
}

// ================================================================ HISTORY: every build, installed or not, and your marks on it
function drawHistory() {
  const el = $('section[data-s="history"]');
  // (Nov 28: "Reorganize the History Tab so everything is clean easy to access/navigate and doesnt miss any details") one record of the
  // whole mod, in six parts, each with its own jump link; everything old, decided or taken out lands here and nowhere else
  const parts = [['h-dec', 'Decisions you\'ve made', (D.decided || []).length], ['h-picks', 'Picks, round by round', (D.picklog || []).length],
    ['h-notes', 'Your notes and what was done', (D.notelog || []).reduce((n, r) => n + r.notes.length, 0)], ['h-old', 'Old and remade features', D.oldFeatures.length],
    ['h-mods', 'Mods taken out', D.mods.filter(m => m.group === 'out').length + D.modstack.groups.reduce((n, [, rows]) => n + rows.filter(r => r[4] === 'drop').length, 0)], ['h-builds', 'Builds', D.builds.length]];
  const sysName = id => SYS[id] ? SYS[id].name : id;
  const dropped = D.modstack.groups.flatMap(([g, rows]) => rows.filter(r => r[4] === 'drop').map(r => ({ g, r })));
  el.innerHTML = `<h2 class="sec">History</h2>
<p class="lead">The record of the whole mod: every decision, every pick and note and what was done with it, every feature that was remade or taken out, every mod taken out, and every build. Nothing here is current; To-Do and Systems are.</p>
<div class="stats" id="hstats"></div>
<nav class="jumpnav">${parts.map(([id, n, k]) => `<a href="#history" data-j="${id}">${esc(n)} <span class="lbl">${k}</span></a>`).join('')}</nav>
<h3 class="sub" id="h-dec">Decisions you've made</h3><p class="hint">Every answer you've given - in the doc or in chat - and what was done with it, newest first.</p>
<div class="flist">${(D.decided || []).map(d => `<div class="frow"><div class="ttl"><b>${esc(d.q)}</b><span>${pill('done')} <span class="lbl">&nbsp;${esc(sysName(d.sys))} &middot; ${esc(d.when)} &middot; ${esc(d.where)}</span></span></div><p><b>Your answer:</b> ${esc(d.pick)}</p><p class="muted">${esc(d.done)}</p></div>`).join('')}</div>
<h3 class="sub" id="h-picks">Picks, round by round</h3><p class="hint">What you picked, changed or decided in each round of the doc, so every build goes from what you chose last. The newest round also lists everything as it stands.</p>
${(D.picklog || []).map((r, i) => `<details class="more"${i === 0 ? ' open' : ''}><summary>${esc(r.round)} &middot; ${r.changed.length} changes</summary><div class="plog">${r.changed.map(c => `<div class="prow"><span class="lbl">${esc(c.where)}</span><span>${esc(c.pick)}</span></div>`).join('') || '<p class="empty">Nothing changed.</p>'}</div>
${r.now ? `<details class="more"><summary>Everything as it stands (${r.now.length})</summary><div class="plog">${r.now.map(c => `<div class="prow"><span class="lbl">${esc(c.where)}</span><span>${esc(c.pick)}</span></div>`).join('')}</div></details>` : ''}</details>`).join('')}
<h3 class="sub" id="h-notes">Your notes and what was done</h3><p class="hint">Each time I build from your notes they're cleared from their boxes and kept here, word for word, with what I did. Newest round open.</p>
${(D.notelog || []).map((r, i) => `<details class="more"${i === 0 ? ' open' : ''}><summary>${esc(r.build)} &middot; ${r.notes.length} notes</summary><div class="nlog">${r.notes.map(n => `<div class="nrow"><span class="lbl">${esc(n.where.replace('/', ' > '))}${n.when ? ' &middot; ' + esc(n.when) : ''}</span><p class="q">"${esc(n.note)}"</p>${(n.pics || []).length ? `<div class="media">${n.pics.map(p => `<figure><a href="${esc(p)}" target="_blank" rel="noopener"><img src="${esc(p)}" alt="Your screenshot" loading="lazy"></a></figure>`).join('')}</div>` : ''}<p class="a">${esc(n.done)}</p></div>`).join('')}</div></details>`).join('')}
<h3 class="sub" id="h-old">Old and remade features</h3><p class="hint">Features that were replaced by a newer version or taken out, with what replaced them, by category.</p>
${D.systems.filter(sy => D.oldFeatures.some(f => f.sys === sy.id)).map(sy => `<details class="more"><summary>${esc(sy.name)} &middot; ${D.oldFeatures.filter(f => f.sys === sy.id).length}</summary><div class="flist">${D.oldFeatures.filter(f => f.sys === sy.id).map(f => `<div class="frow"><div class="ttl"><b>${esc(f.t)}</b>${f.since ? `<span class="lbl">build ${esc(f.since)}</span>` : ''}</div><p>${esc(f.what)}</p><p class="note">${esc(f.old)}</p></div>`).join('')}</div></details>`).join('') || '<p class="empty">Nothing yet.</p>'}
<h3 class="sub" id="h-mods">Mods taken out</h3><p class="hint">Every mod taken out of your game, when, and where its files went (switched off in your load order and moved aside; nothing deleted).</p>
<div class="flist">${D.mods.filter(m => m.group === 'out').map(m => `<div class="frow"><div class="ttl"><b>${esc(m.name)}</b><span class="lbl">${esc(m.files || '')}</span></div><p>${esc(m.why)}</p><p class="note">${esc(m.out)}</p></div>`).join('')}
${dropped.map(({ g, r }) => `<div class="frow"><div class="ttl"><b>${esc(r[1])}</b><span class="lbl">${esc(g)}</span></div><p>${esc(r[2])}</p><p class="note">${esc(r[5] || '')}</p></div>`).join('')}</div>
<h3 class="sub" id="h-builds">Builds</h3><p class="hint">Every build since Nov 24, newest first; the ones installed on your PC are marked.</p>
<div class="hist">${D.builds.map(b => `<div class="hrow${D.installs[b.sha] ? ' inst' : ''}"><div><code>${esc(b.sha)}</code><div class="when">${esc(b.when)}</div>${D.installs[b.sha] ? '<span class="pill st-ready">Installed</span>' : ''}</div><p>${esc(b.what)}</p></div>`).join('')}</div>`;
  el.querySelector('.jumpnav').addEventListener('click', e => { const a = e.target.closest('[data-j]'); if (!a) return; e.preventDefault(); const t = $('#' + a.dataset.j); const d = t.nextElementSibling; t.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
  paintHistory();
}

// ================================================================ LORE: the story, the trials, the Easter eggs - read from the mod itself
function drawLore() {
  const el = $('section[data-s="lore"]');
  const qa = list => list && list.length ? `<div class="qa">${list.map(x => `<details><summary>${esc(x.q)}</summary>${x.a.map(t => `<p>${esc(t)}</p>`).join('')}</details>`).join('')}</div>` : '';
  el.innerHTML = `<h2 class="sec">Lore</h2>
<p class="lead">The story of The Curse of Alduin, its trials and its hidden quests, as the mod tells it now: read from the game's own text and Felldir's ${D.lore.reduce((n, c) => n + (c.qa || []).reduce((m, x) => m + x.a.length, 0), 0)} lines. Approve a chapter, or mark what to change with a note - fixes where it contradicts Skyrim are welcome.</p>
<nav class="lnav"><a href="#lore" data-lj="puzzles">The puzzle trials (new)</a>${D.lore.map(c => `<a href="#lore" data-lj="${c.id}">${esc(c.title)}</a>`).join('')}</nav>
<article class="lchap" id="lore-puzzles"><h3>The puzzle trials</h3><p class="llead">Your note (Nov 29): one more trial at every Echo Altar, a puzzle with nothing to kill, each altar's its own. Your answers: each is <b>optional</b> - not needed to free the city - and solving one pays <b>10,000 Cursed Essence</b>, once a game. They're in the game now: each wakes as you come near a found city's Echo Altar, its task in the tracker. Your pick for each is marked; pick another (or say what to change) and it's rebuilt.</p>
<div class="pzgrid">${(D.puzzles || []).map(z => `<div class="pzcity" data-pz="${esc(z.city)}"><h4>${esc(z.city)}</h4>${z.opts.map(o => `<button class="mvopt" data-pzo="${o.id}"><b>${esc(o.name)}</b><span>${esc(o.how)}</span></button>`).join('')}<textarea rows="1" placeholder="What to change (optional)" aria-label="Note on ${esc(z.city)}'s puzzle"></textarea><span class="saved"></span></div>`).join('')}</div></article>
${D.lore.map(c => `<article class="lchap" id="lore-${c.id}" data-lid="${c.id}"><h3>${esc(c.title)}</h3><p class="llead">${esc(c.lead)}</p>
${(c.items || []).length ? `<div class="litems">${c.items.map(i => `<div class="litem"><b>${esc(i.t)}</b>${i.s ? `<span class="lbl">${esc(i.s)}</span>` : ''}<p>${esc(i.d)}</p></div>`).join('')}</div>` : ''}
${(c.eggs || []).map(g => `<div class="legg"><h4>${esc(g.t)} <span class="lbl">${esc(g.cls)}</span></h4>${g.open ? `<p class="lopen">"${esc(g.open)}"</p>` : ''}<ol>${g.steps.map(st => `<li><b>${esc(st.t)}</b> - ${esc(st.d)}${st.hint ? `<small>Felldir: "${esc(st.hint)}"</small>` : ''}</li>`).join('')}</ol><p class="muted">Reward: ${esc(g.reward)}</p>${g.whispers.length ? `<details><summary>Felldir's whispers for it (${g.whispers.length})</summary>${g.whispers.map(w => `<p>${esc(w)}</p>`).join('')}</details>` : ''}</div>`).join('')}
${c.qa && c.qa.length ? `<h4 class="lq">Felldir, asked</h4>${qa(c.qa)}` : ''}
<div class="row"><button class="btn pass" data-lc="ok" aria-pressed="false">Approve</button><button class="btn skip" data-lc="change" aria-pressed="false">Change</button><span class="saved"></span></div>
<textarea rows="2" placeholder="What to change in this chapter (optional)" aria-label="Note on ${esc(c.title)}"></textarea></article>`).join('')}`;
  el.onclick = async e => {
    const j = e.target.closest('[data-lj]'); if (j) { e.preventDefault(); $('#lore-' + j.dataset.lj).scrollIntoView({ behavior: 'smooth', block: 'start' }); return; }
    const pz = e.target.closest('button[data-pzo]');
    if (pz) { const box = pz.closest('[data-pz]'), prev = DB.get('puzzle', box.dataset.pz) || {}; await saveTo('puzzle', box.dataset.pz, { pick: prev.pick === pz.dataset.pzo ? '' : pz.dataset.pzo, note: $('textarea', box).value.slice(0, 2000) }, $('.saved', box)); paintLore(); return; }
    const b = e.target.closest('button[data-lc]'); if (!b) return; const card = b.closest('[data-lid]'), prev = DB.get('lore', card.dataset.lid) || {};
    await saveTo('lore', card.dataset.lid, { choice: prev.choice === b.dataset.lc ? '' : b.dataset.lc, note: $('textarea', card).value.slice(0, 2000) }, $('.saved', card)); paintLore();
  };
  el.onchange = async e => { if (e.target.tagName !== 'TEXTAREA') return;
    const pzb = e.target.closest('[data-pz]'); if (pzb) { const prev = DB.get('puzzle', pzb.dataset.pz) || {}; await saveTo('puzzle', pzb.dataset.pz, { pick: prev.pick || '', note: e.target.value.slice(0, 2000) }, $('.saved', pzb)); return; }
    const card = e.target.closest('[data-lid]'), prev = DB.get('lore', card.dataset.lid) || {};
    await saveTo('lore', card.dataset.lid, { choice: prev.choice || '', note: e.target.value.slice(0, 2000) }, $('.saved', card)); };
  paintLore();
}
function paintLore() {
  if (!drawn.lore) return;
  $$('[data-pz]').forEach(box => { const p = DB.get('puzzle', box.dataset.pz) || {}; $$('button[data-pzo]', box).forEach(b => b.setAttribute('aria-pressed', String(p.pick === b.dataset.pzo))); const ta = $('textarea', box); if (document.activeElement !== ta) ta.value = p.note || ''; });
  $$('[data-lid]').forEach(card => { const p = DB.get('lore', card.dataset.lid) || {}; $$('button[data-lc]', card).forEach(b => b.setAttribute('aria-pressed', String(p.choice === b.dataset.lc))); const ta = $('textarea', card); if (document.activeElement !== ta) ta.value = p.note || ''; });
}
function paintHistory() {
  if (!drawn.history) return;
  const marks = Object.values(DB.all('marks')).filter(m => m.build === BUILD && m.r);
  $('#hstats').innerHTML = `<div class="stat"><b>${D.builds.length}</b><span>Builds</span></div><div class="stat"><b>${Object.keys(D.installs).length}</b><span>Installed</span></div><div class="stat green"><b>${marks.filter(m => m.r === 'pass').length}</b><span>Passed on ${esc(BUILD)}</span></div><div class="stat red"><b>${marks.filter(m => m.r === 'fail').length}</b><span>Failed on ${esc(BUILD)}</span></div>`;
}

// ================================================================ SOUNDS: (Noah, Dec 1: "write me a well engineered Eleven prompt for anything
// that would need a sound effect in my entire mod"; then "Give me previews to approve for each one before you put it in game") every
// sound (tools/elevenlabs_sfx.py), each take of it - his own and the ElevenLabs ones - trimmed, looped and levelled
// (tools/sfx_process.py), to play here and mark Use, Replace (the 'redo' mark: made again from his note) or Don't use ('cut': left
// out, nothing made). Nothing goes in the game until he has.
const SFX = { ctx: null, bufs: {}, marks: {}, cur: null, btn: null, st: {} };
const sfxSaved = (k, er) => { const x = document.createElement('span'); savedMsg(x, er); SFX.st[k] = x.textContent; };   // (what each take's last save did, shown under it)
async function sfxBuf(fid) {
  const P = D.sfxprev[fid];
  if (!SFX.bufs[fid]) SFX.bufs[fid] = (async () => {
    let r = null; try { r = await fetch(P.sprite); } catch (e) { r = null; }
    if (!r || !r.ok) r = await fetch(P.local);   // (opened from the files, not the artifact)
    const ab = await r.arrayBuffer();
    const b = await SFX.ctx.decodeAudioData(ab);
    // (the sprite starts with one click: every take is counted from it, so the mp3's own delay can't shift them)
    const d = b.getChannelData(0), n = Math.min(d.length, Math.round(b.sampleRate * 0.3)); let k = 0, m = 0;   // (Dec 1: was 0.6 s - where a folder's first take begins loud at 0.45 s it was taken for the click, and every take in it played late and cut off: Elements, Class Weapons, Flasks)
    for (let i = 0; i < n; i++) { const v = Math.abs(d[i]); if (v > m) { m = v; k = i; } }
    SFX.marks[fid] = k / b.sampleRate; return b;
  })();
  return SFX.bufs[fid];
}
function sfxStop() {
  if (SFX.cur) { try { SFX.cur.stop(); } catch (e) { } SFX.cur = null; }
  if (SFX.btn) { SFX.btn.classList.remove('on'); SFX.btn.innerHTML = '&#9654;'; SFX.btn.setAttribute('aria-label', SFX.btn.dataset.lbl); SFX.btn = null; }
}
// (Noah, Dec 1: "I can't hear the audio on my phone") phones: Web Audio is muted by an iPhone's silent switch unless the page asks for
// playback, it only unlocks from a sound started in the tap itself, and a long folder's preview can be too big to decode there - so the
// page asks for playback, starts a silent blip in the tap, and if decoding fails plays the take from an <audio> element instead
function sfxUnlock() {
  if (!SFX.asked) { SFX.asked = 1; try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch (e) { } }
  try {
    if (SFX.ctx && (SFX.ctx.state === 'closed' || SFX.ctx.state === 'interrupted')) { try { SFX.ctx.close(); } catch (e) { } SFX.ctx = null; SFX.bufs = {}; }
    SFX.ctx = SFX.ctx || new (window.AudioContext || window.webkitAudioContext)();
    if (SFX.ctx.state !== 'running') SFX.ctx.resume().catch(() => { });
    const s = SFX.ctx.createBufferSource(); s.buffer = SFX.ctx.createBuffer(1, 1, 22050); s.connect(SFX.ctx.destination); s.start(0);
  } catch (e) { SFX.ctx = null; }
}
function sfxDiag(path, why) {   // (Dec 1: which way his phone plays them, kept so I can see why without asking him)
  if (SFX.diag === path + why) return; SFX.diag = path + why;
  DB.set('sfxdiag', 'last', { path, why: String(why || '').slice(0, 300), ua: navigator.userAgent.slice(0, 300), ctx: SFX.ctx ? SFX.ctx.state : 'none' }).catch(() => { });
}
function sfxLog(fid, t) {   // (each Web Audio play: its state as it starts and whether its clock moved 0.4 s later)
  const c0 = SFX.ctx.currentTime, st = SFX.ctx.state;
  setTimeout(() => {
    SFX.log = (SFX.log || []).slice(-11); SFX.log.push({ at: new Date().toISOString().slice(11, 19), take: fid + '/' + t.file + '/' + t.n, st, now: SFX.ctx ? SFX.ctx.state : 'none', ran: SFX.ctx ? +(SFX.ctx.currentTime - c0).toFixed(2) : 0 });
    DB.set('sfxdiag', 'plays', { log: SFX.log, ua: navigator.userAgent.slice(0, 200) }).catch(() => { });
  }, 400);
}
function sfxElPlay(btn, fid, t, why) {   // (the fallback: the folder's preview in an <audio> element, from the take's start)
  sfxDiag('element', why);
  const P = D.sfxprev[fid], a = SFX.el = SFX.el || new Audio();
  a.preload = 'auto'; a.playsInline = true;
  const want = SFX.elSrc === fid ? null : P.sprite; if (want) { a.src = want; SFX.elSrc = fid; }
  const from = P.mark + t.t, to = from + t.len;
  const ctl = { el: true, stop() { a.pause(); a.muted = false; } };
  SFX.cur = ctl;
  // (Dec 1: "it starts playing a bunch of different ones" - a phone can ignore a jump made before it's ready and play the folder from
  // its start; so it plays muted, jumps, and is heard only once it's really at the take, and stops the moment it leaves it)
  let tries = 0, live = false;
  const tick = () => {
    if (SFX.cur !== ctl) return;
    const c = a.currentTime;
    if (live && (c < from - 0.25 || c >= to)) { if (t.loop && c >= to) { a.muted = true; live = false; seek(); return; } sfxStop(); return; }
    requestAnimationFrame(tick);
  };
  const seek = () => {
    if (SFX.cur !== ctl) return;
    a.addEventListener('seeked', () => {
      if (SFX.cur !== ctl) return;
      if (Math.abs(a.currentTime - from) > 0.25 && ++tries < 4) { seek(); return; }
      if (Math.abs(a.currentTime - from) > 0.25) { sfxStop(); btn.title = 'This device couldn\'t find the take.'; sfxDiag('element-noseek', a.currentTime + ' vs ' + from); return; }
      a.muted = false; live = true; btn.innerHTML = '&#9632;'; btn.setAttribute('aria-label', 'Stop');
    }, { once: true });
    try { a.currentTime = from; } catch (e) { setTimeout(seek, 100); }
  };
  a.muted = true;
  a.play().then(() => { seek(); tick(); }).catch(er => { if (SFX.btn === btn) { sfxStop(); btn.title = 'This device didn\'t play it.'; sfxDiag('element-failed', er && er.name); } });
}
async function sfxPlay(btn, fid, t) {
  const same = SFX.btn === btn; sfxStop(); if (same) return;
  sfxUnlock();   // (in the tap itself, before anything is awaited)


  btn.classList.add('on'); btn.innerHTML = '&#8230;'; SFX.btn = btn;
  SFX.noDecode = SFX.noDecode || {};
  if (!SFX.ctx || SFX.noDecode[fid]) { sfxElPlay(btn, fid, t, !SFX.ctx ? 'no audio context' : 'decode failed before'); return; }
  let b; try { b = await sfxBuf(fid); } catch (e) { delete SFX.bufs[fid]; SFX.noDecode[fid] = 1; if (SFX.btn === btn) sfxElPlay(btn, fid, t, 'decode: ' + (e && (e.name || e.message) || e)); return; }
  if (SFX.btn !== btn) return;
  if (SFX.ctx.state !== 'running') { try { await SFX.ctx.resume(); } catch (e) { } }
  if (SFX.ctx.state !== 'running') { if (SFX.btn === btn) sfxElPlay(btn, fid, t, 'context ' + SFX.ctx.state); return; }
  sfxLog(fid, t);
  const at = SFX.marks[fid] + t.t, src = SFX.ctx.createBufferSource(), g = SFX.ctx.createGain(); g.gain.value = 0.9;
  src.buffer = b; src.connect(g).connect(SFX.ctx.destination);
  btn.innerHTML = '&#9632;'; btn.setAttribute('aria-label', 'Stop');
  if (t.loop) { src.loop = true; src.loopStart = at; src.loopEnd = at + t.len; src.start(0, at); }
  else { src.start(0, at, t.len); src.onended = () => { if (SFX.cur === src) sfxStop(); }; }
  SFX.cur = src;
}
// (Noah, Dec 2: the brew drink - "Preview first") the BO3-style drink, made in code, shown here for his OK before it goes in the game:
// the altar menu gone, the brew's bottle (one shape of ours, glowing in its colour, its sign on it) up to your mouth, three gulps,
// flicked away over your shoulder, shattering where it lands, and the brew kicking in - with his Sounds tab's takes on their beats
const BREW_LIST = (D.perks || []);
// (Noah, Dec 2, on the preview: "The Perk bottle model needs to look hyper realistic like a bo3 zombies perk bottle with our own custom
// label with the perks logo on it") the bottle in 3D, real glass: a tall soda bottle (thick foot, straight body, round shoulders, long
// neck, a crimped crown cap), the brew glowing inside it, and our own label round it - aged paper, the brew's colour, its sign (the
// altar's own logo) and its name. The same profile the game's bottle is turned from (tools/perkbottles.py).
const BOTTLE_PROFILE = [[0, 0], [0.02, 2.9], [0.25, 3.25], [0.8, 3.4], [9.6, 3.4], [11.4, 3.25], [13.2, 2.55], [14.8, 1.55], [15.8, 1.2], [19.4, 1.1], [19.7, 1.32], [20.3, 1.32], [20.55, 1.18], [20.9, 1.16]];
function brewLabel(b, done) {   // the label: 1344 x 400 (the body's own proportions, once round), the brew's colour like a perk's
  const W = 1344, H = 400, c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d');
  const col = '#' + (b.color || 'c08030');
  // the brew's colour, deepening to the edges, on printed paper
  g.fillStyle = col; g.fillRect(0, 0, W, H);
  const dk = g.createLinearGradient(0, 0, 0, H); dk.addColorStop(0, 'rgba(0,0,0,0.45)'); dk.addColorStop(0.5, 'rgba(0,0,0,0.05)'); dk.addColorStop(1, 'rgba(0,0,0,0.5)'); g.fillStyle = dk; g.fillRect(0, 0, W, H);
  for (let i = 0; i < 5000; i++) { g.fillStyle = `rgba(${Math.random() < 0.5 ? '255,240,210' : '20,10,0'},${Math.random() * 0.07})`; g.fillRect(Math.random() * W, Math.random() * H, 1 + Math.random() * 2, 1 + Math.random() * 2); }
  // cream edges with a gold rule, as the old soda labels had
  g.fillStyle = '#efe2c2'; g.fillRect(0, 0, W, 34); g.fillRect(0, H - 34, W, 34);
  g.fillStyle = '#c9a14a'; g.fillRect(0, 34, W, 6); g.fillRect(0, H - 40, W, 6);
  g.fillStyle = '#3a2410'; g.font = 'bold 20px Georgia, serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
  for (const x of [W * 0.25, W * 0.75]) { g.fillText('THE CURSE OF ALDUIN', x, 18); g.fillText('ECHO ALTAR BREW', x, H - 17); }
  g.fillText('✦', W / 2, 18); g.fillText('✦', W / 2, H - 17);
  // its name, both sides of the sign, fitted to its panel
  const nm = (b.label || '').toUpperCase(), words = nm.split(' ');
  const lines = words.length > 1 ? [words.slice(0, Math.ceil(words.length / 2)).join(' '), words.slice(Math.ceil(words.length / 2)).join(' ')] : [nm];
  let fs = 64; g.font = `bold ${fs}px Georgia, serif`;
  while (fs > 22 && Math.max(...lines.map(l => g.measureText(l).width)) > 380) { fs -= 2; g.font = `bold ${fs}px Georgia, serif`; }
  for (const x of [W * 0.22, W * 0.78]) lines.forEach((l, i) => {
    const y = H / 2 + (i - (lines.length - 1) / 2) * fs * 1.08;
    g.lineWidth = 6; g.strokeStyle = 'rgba(20,8,2,0.85)'; g.strokeText(l, x, y); g.fillStyle = '#f6ead0'; g.fillText(l, x, y);
  });
  const medal = () => { g.save(); g.beginPath(); g.arc(W / 2, H / 2, 142, 0, 7); g.fillStyle = '#efe2c2'; g.fill(); g.beginPath(); g.arc(W / 2, H / 2, 132, 0, 7); g.fillStyle = '#c9a14a'; g.fill(); g.beginPath(); g.arc(W / 2, H / 2, 122, 0, 7); g.fillStyle = '#140d08'; g.fill(); g.restore(); };
  medal();
  const img = new Image(); img.onload = () => {   // the altar's own sign for it, in the medallion at the front
    g.save(); g.beginPath(); g.arc(W / 2, H / 2, 120, 0, 7); g.clip(); g.drawImage(img, W / 2 - 112, H / 2 - 112, 224, 224); g.restore(); done(c); };
  img.onerror = () => done(c);
  img.src = 'art/' + (b.id || 'trollshide') + '.png';
}
function brew3D(cv) {
  const T3 = window.THREE; if (!T3) return null;
  let r; try { r = new T3.WebGLRenderer({ canvas: cv, antialias: true }); } catch (e) { return null; }
  r.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  const size = () => { const w = cv.clientWidth || 640; r.setSize(w, w * 9 / 16, false); };
  size();
  r.outputEncoding = T3.sRGBEncoding; r.toneMapping = T3.ACESFilmicToneMapping; r.toneMappingExposure = 1.15;
  const scene = new T3.Scene(), cam = new T3.PerspectiveCamera(50, 16 / 9, 0.03, 120);
  const tex = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new T3.CanvasTexture(c); return t; };
  // what the glass reflects: a night street - warm lamps, a cold moon-lit sky, a dark ground (bright panels round a gradient)
  const envS = new T3.Scene();
  envS.add(new T3.Mesh(new T3.SphereGeometry(50, 32, 16), new T3.ShaderMaterial({ side: T3.BackSide,
    vertexShader: 'varying vec3 p; void main(){ p = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: 'varying vec3 p; void main(){ float h = normalize(p).y; vec3 c = mix(vec3(0.06,0.045,0.035), vec3(0.22,0.24,0.32), smoothstep(-0.05,0.7,h)); c += vec3(0.9,0.45,0.15) * smoothstep(0.1,0.0,abs(h-0.03)) * 0.6; gl_FragColor = vec4(c,1.); }' })));
  for (const [x, y, z, w, h, c] of [[14, 8, -6, 5, 14, 0xffd2a0], [-16, 10, 3, 3, 16, 0xa8c4ff], [3, 22, 12, 22, 3, 0xffffff], [-6, 4, -18, 8, 3, 0xffb070]]) {
    const m = new T3.Mesh(new T3.PlaneGeometry(w, h), new T3.MeshBasicMaterial({ color: c, side: T3.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); envS.add(m);
  }
  // (a cube render of it, 8-bit, used straight as the shiny materials' reflection - works on every GPU, no float targets)
  const cubeRT = new T3.WebGLCubeRenderTarget(256, { generateMipmaps: true, minFilter: T3.LinearMipmapLinearFilter });
  const cubeCam = new T3.CubeCamera(0.1, 100, cubeRT); envS.add(cubeCam); cubeCam.update(r, envS);
  const ENV = cubeRT.texture;
  scene.background = new T3.Color(0x0b0908); scene.fog = new T3.Fog(0x0b0908, 3, 16);
  scene.add(new T3.HemisphereLight(0x8a94b8, 0x2a1a10, 0.55));
  const key = new T3.DirectionalLight(0xffdcb0, 1.6); key.position.set(3, 5, 2); scene.add(key);
  const rim = new T3.DirectionalLight(0xa8c0ff, 1.1); rim.position.set(-4, 2, -3); scene.add(rim);
  // the ground: worn flagstones under the lamps
  const flag = tex(512, 512, (g, w, h) => { g.fillStyle = '#2a241e'; g.fillRect(0, 0, w, h); g.filter = 'blur(6px)';
    for (let i = 0; i < 500; i++) { const s = 30 + Math.random() * 22; g.fillStyle = `rgba(${s + 8},${s + 5},${s},0.6)`; g.fillRect(Math.random() * w, Math.random() * h, 10 + Math.random() * 40, 10 + Math.random() * 40); }
    g.filter = 'none'; g.strokeStyle = 'rgba(8,6,4,0.75)'; g.lineWidth = 3; for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) g.strokeRect(x * 128 + (y % 2) * 64, y * 128, 128, 128);
    g.fillStyle = 'rgba(0,0,0,0.25)'; for (let i = 0; i < 1600; i++) g.fillRect(Math.random() * w, Math.random() * h, 2, 2); });
  flag.wrapS = flag.wrapT = T3.RepeatWrapping; flag.repeat.set(26, 26); flag.encoding = T3.sRGBEncoding;
  const ground = new T3.Mesh(new T3.PlaneGeometry(40, 40), new T3.MeshStandardMaterial({ map: flag, roughness: 0.7 })); ground.rotation.x = -Math.PI / 2; scene.add(ground);
  // street lamps far off in the dark
  const lampTex = tex(64, 64, (g) => { const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32); gr.addColorStop(0, 'rgba(255,230,190,1)'); gr.addColorStop(0.2, 'rgba(255,170,90,0.5)'); gr.addColorStop(1, 'rgba(255,140,60,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64); });
  for (const [x, y, z, s] of [[-4, 3.2, -9, 1.6], [5, 3.0, -12, 1.4], [-1, 2.8, -15, 1.1]]) { const l = new T3.Sprite(new T3.SpriteMaterial({ map: lampTex, blending: T3.AdditiveBlending, depthWrite: false, fog: false })); l.position.set(x, y, z); l.scale.set(s, s, 1); scene.add(l); const pl = new T3.PointLight(0xffb070, 0.8, 9, 2); pl.position.set(x, y - 0.3, z); scene.add(pl); const post = new T3.Mesh(new T3.CylinderGeometry(0.05, 0.07, y, 8), new T3.MeshStandardMaterial({ color: 0x15110e, roughness: 0.6 })); post.position.set(x, y / 2 - 0.15, z); scene.add(post); }
  // the bottle, turned from the game bottle's own profile (cm; the group scaled to metres)
  const bottle = new T3.Group(), body = new T3.Group(); bottle.add(body);
  // fine condensation and mould seams on the glass: a normal map of droplets
  const drops = tex(256, 256, (g, w, h) => { g.fillStyle = 'rgb(128,128,255)'; g.fillRect(0, 0, w, h); for (let i = 0; i < 260; i++) { const x = Math.random() * w, y = Math.random() * h, rr = 1 + Math.random() * 3.5; const gr = g.createRadialGradient(x - rr * 0.4, y - rr * 0.4, 0, x, y, rr); gr.addColorStop(0, 'rgb(90,90,255)'); gr.addColorStop(0.7, 'rgb(160,160,240)'); gr.addColorStop(1, 'rgb(128,128,255)'); g.fillStyle = gr; g.beginPath(); g.arc(x, y, rr, 0, 7); g.fill(); } });
  drops.wrapS = drops.wrapT = T3.RepeatWrapping; drops.repeat.set(3, 2);
  const prof = BOTTLE_PROFILE.map(([y, rr]) => new T3.Vector2(rr, y));
  const glassMat = new T3.MeshPhysicalMaterial({ color: 0xeef8f2, metalness: 0, roughness: 0.03, transmission: 0.975, transparent: true, clearcoat: 1, clearcoatRoughness: 0.02, envMapIntensity: 1.7, normalMap: drops, normalScale: new T3.Vector2(0.35, 0.35), side: T3.FrontSide, depthWrite: false, envMap: ENV });
  const glass = new T3.Mesh(new T3.LatheGeometry(prof, 96), glassMat); glass.renderOrder = 3;
  // (the glass is thick: an inner wall, seen from inside, gives the edges their dark refracted rim)
  const inner = new T3.Mesh(new T3.LatheGeometry(BOTTLE_PROFILE.map(([y, rr]) => new T3.Vector2(Math.max(0.01, rr - 0.22), y + (y < 0.5 ? 0.6 : 0))), 96), new T3.MeshPhysicalMaterial({ color: 0x9fc4b4, roughness: 0.05, transmission: 0.97, transparent: true, envMapIntensity: 0.7, side: T3.BackSide, depthWrite: false, envMap: ENV }));
  inner.renderOrder = 1;
  // a raised ring at the shoulder and the heel's ribs, as moulded soda glass has
  const ring = new T3.Mesh(new T3.TorusGeometry(2.95, 0.12, 10, 96), glassMat); ring.rotation.x = Math.PI / 2; ring.position.y = 12.2; ring.renderOrder = 3;
  const heel = new T3.Group();
  for (let i = 0; i < 24; i++) { const rib = new T3.Mesh(new T3.CylinderGeometry(0.11, 0.11, 0.9, 6), glassMat); const a = i / 24 * Math.PI * 2; rib.position.set(Math.sin(a) * 3.38, 0.75, Math.cos(a) * 3.38); rib.renderOrder = 3; heel.add(rib); }
  // (Noah, Dec 2: "the liquid should hold the shape of the glass when its being drunk so it flows down the snout of the bottle") the brew
  // fills the bottle's whole inside - body, shoulder and neck - and its surface stays level with the world: what's left lies in the
  // lowest part of the glass wherever the bottle points, so tipped up to drink it runs down into the neck to your mouth
  const LIQ_TOP = 20.6, FULL = 17.6;   // (inside the neck, under the cap; filled to just up the neck, as a soda bottle is)
  const innerR = y => { for (let i = 1; i < BOTTLE_PROFILE.length; i++) { const [y0, r0] = BOTTLE_PROFILE[i - 1], [y1, r1] = BOTTLE_PROFILE[i]; if (y <= y1) return Math.max(0, r0 + (r1 - r0) * (y - y0) / Math.max(1e-6, y1 - y0) - 0.28); } return 0; };
  const liqProf = [new T3.Vector2(0.01, 0.65)];
  for (let y = 0.65; y < LIQ_TOP; y += 0.25) liqProf.push(new T3.Vector2(Math.max(0.01, innerR(y)), y));
  liqProf.push(new T3.Vector2(Math.max(0.01, innerR(LIQ_TOP)), LIQ_TOP), new T3.Vector2(0.01, LIQ_TOP));
  // points spread evenly through the inside, to find where the surface sits for what's left (the lowest that many, in the world)
  const VOL = []; { let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647; while (VOL.length < 1800) { const x = (rnd() * 2 - 1) * 3.2, z = (rnd() * 2 - 1) * 3.2, y = 0.65 + rnd() * (LIQ_TOP - 0.65); if (Math.hypot(x, z) < innerR(y)) VOL.push(new T3.Vector3(x, y, z)); } }
  const FULL_N = VOL.filter(v => v.y < FULL).length, ys = new Float32Array(VOL.length), wv = new T3.Vector3();
  // the brew: lit from within - a bright core, deepening to its colour's dark at the edges where you look through more of it
  // (the surface: everything above the level is cut away; the inside seen through the cut is drawn as the brew's top, so it reads solid)
  const liquidMat = new T3.ShaderMaterial({ transparent: true, depthWrite: false, side: T3.DoubleSide, uniforms: { c: { value: new T3.Color(1, 1, 1) }, lift: { value: 1 }, pn: { value: new T3.Vector3(0, 1, 0) }, pd: { value: 1e9 } },
    vertexShader: 'varying vec3 n; varying vec3 v; varying float h; varying vec3 wp; void main(){ vec4 mv = modelViewMatrix * vec4(position,1.); wp = (modelMatrix * vec4(position,1.)).xyz; n = normalize(normalMatrix * normal); v = normalize(-mv.xyz); h = position.y / 20.6; gl_Position = projectionMatrix * mv; }',
    fragmentShader: 'uniform vec3 c; uniform float lift; uniform vec3 pn; uniform float pd; varying vec3 n; varying vec3 v; varying float h; varying vec3 wp; void main(){ if (dot(wp, pn) > pd) discard; vec3 col; if (gl_FrontFacing) { float f = pow(clamp(abs(dot(normalize(n), normalize(v))), 0., 1.), 1.4); col = mix(c * 0.18, c * 1.35, f) * (1.05 - 0.3 * h); } else { col = c * 1.15; } gl_FragColor = vec4(col * lift, 0.94);\n#include <tonemapping_fragment>\n#include <encodings_fragment>\n}' });
  const liquid = new T3.Mesh(new T3.LatheGeometry(liqProf, 64), liquidMat); liquid.renderOrder = 2;
  const glow = new T3.PointLight(0xffffff, 1.2, 1.2, 2); glow.position.set(0, 6, 0);
  // the soft halo the brew gives off (the game's own bloom)
  const haloTex = tex(128, 128, (g) => { const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, 'rgba(255,255,255,0.9)'); gr.addColorStop(0.35, 'rgba(255,255,255,0.28)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); });
  const halo = new T3.Sprite(new T3.SpriteMaterial({ map: haloTex, blending: T3.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0.55 })); halo.scale.set(22, 26, 1); halo.position.y = 7.5; halo.renderOrder = 4;
  // the crown cap: crimped, steel, the brew's colour on top with its sign
  const capGeo = new T3.CylinderGeometry(1.36, 1.5, 0.8, 84, 2, false);
  { const pos = capGeo.attributes.position; for (let i = 0; i < pos.count; i++) { const x = pos.getX(i), z = pos.getZ(i), y = pos.getY(i); const a = Math.atan2(x, z); const k = 1 + 0.045 * Math.cos(a * 21) * (y < 0.2 ? 1 : 0.3); pos.setX(i, x * k); pos.setZ(i, z * k); } capGeo.computeVertexNormals(); }
  const capMat = new T3.MeshStandardMaterial({ color: 0xd6c08a, metalness: 1, roughness: 0.25, envMapIntensity: 1.6, envMap: ENV });
  const cap = new T3.Mesh(capGeo, capMat);
  const topMat = new T3.MeshStandardMaterial({ color: 0xffffff, metalness: 0.5, roughness: 0.35, envMap: ENV, envMapIntensity: 0.8 });
  const top = new T3.Mesh(new T3.CircleGeometry(1.34, 48), topMat); top.rotation.x = -Math.PI / 2; top.position.y = 0.41;
  // the label: once round the body, our own - the brew's sign in a medallion at the front
  const labelMat = new T3.MeshStandardMaterial({ roughness: 0.72, metalness: 0, color: 0xffffff, envMapIntensity: 0.35, envMap: ENV });
  const label = new T3.Mesh(new T3.CylinderGeometry(3.425, 3.425, 6.4, 128, 1, true), labelMat); label.position.y = 6.0; label.rotation.y = Math.PI;
  // the hand round it: four fingers wrapped round the far side, the thumb on the near side, a worn leather glove
  const glove = new T3.MeshStandardMaterial({ color: 0x5a3d2a, roughness: 0.55, metalness: 0, envMapIntensity: 0.12, envMap: ENV });
  const hand = new T3.Group();
  // (the palm round the right of the body, the fingers round its back, the thumb across the front edge, below the label's sign)
  const palm = new T3.Mesh(new T3.CylinderGeometry(4.25, 4.35, 7.5, 24, 1, true, Math.PI * 0.18, Math.PI * 0.62), glove); palm.position.y = 5.6; hand.add(palm);
  const palmIn = new T3.Mesh(new T3.CylinderGeometry(3.5, 3.5, 7.5, 24, 1, true, Math.PI * 0.18, Math.PI * 0.62), glove); palmIn.material = glove; palmIn.position.y = 5.6; hand.add(palmIn);
  for (let i = 0; i < 4; i++) {   // (each finger round the far side, its rounded tip just showing at the left edge)
    const tube = 0.78 - i * 0.07, R = 3.4 + tube;
    const f = new T3.Mesh(new T3.TorusGeometry(R, tube, 12, 28, Math.PI * 0.78), glove); f.rotation.x = Math.PI / 2; f.rotation.z = Math.PI * 0.95; f.position.y = 8.7 - i * 1.5; hand.add(f);
    const tip = new T3.Mesh(new T3.SphereGeometry(tube, 14, 10), glove); tip.position.set(-0.988 * R, 8.7 - i * 1.5, 0.156 * R); hand.add(tip);
  }
  // the thumb lying across the near face, below the sign: from the hand's side, round toward the front
  const thumb = new T3.Mesh(new T3.TubeGeometry(new T3.CatmullRomCurve3([new T3.Vector3(3.9, 3.0, -0.6), new T3.Vector3(3.6, 3.4, 1.6), new T3.Vector3(2.4, 3.9, 3.0), new T3.Vector3(0.9, 4.3, 3.55)]), 20, 0.78, 12), glove); hand.add(thumb);
  const thumbTip = new T3.Mesh(new T3.SphereGeometry(0.78, 14, 10), glove); thumbTip.position.set(0.9, 4.3, 3.55); hand.add(thumbTip);
  hand.rotation.y = 0.15;
  const capG = new T3.Group(); capG.add(cap, top);
  // fine bubbles rising through it while it stands
  const NB = 36, bubG = new T3.BufferGeometry(), bubP = new Float32Array(NB * 3), bubS = [];
  for (let i = 0; i < NB; i++) { const a = Math.random() * 6.283, rr = Math.random() * 2.6; bubS.push([Math.sin(a) * rr, Math.cos(a) * rr, Math.random() * 14, 2 + Math.random() * 4]); }
  bubG.setAttribute('position', new T3.BufferAttribute(bubP, 3));
  const bubbles = new T3.Points(bubG, new T3.PointsMaterial({ color: 0xffffff, size: 0.0025, transparent: true, opacity: 0.55, depthWrite: false, blending: T3.AdditiveBlending })); bubbles.renderOrder = 2;
  body.add(bubbles);
  body.add(inner, liquid, glass, ring, heel, label, capG, glow, halo, hand);
  body.scale.setScalar(0.01);
  scene.add(bottle);
  const sleeve = new T3.Mesh(new T3.CylinderGeometry(0.038, 0.05, 1, 18), new T3.MeshStandardMaterial({ color: 0x3a3029, roughness: 0.95 }));
  scene.add(sleeve);
  // when it breaks: the shards, the splash, a flash of its colour
  const shards = [], shardMat = new T3.MeshPhysicalMaterial({ color: 0xdcefe6, roughness: 0.05, transmission: 0.8, transparent: true, clearcoat: 1, envMapIntensity: 2.5, side: T3.DoubleSide, envMap: ENV });
  for (let i = 0; i < 46; i++) { const g = new T3.BufferGeometry(), s = 0.025 + Math.random() * 0.05; g.setAttribute('position', new T3.Float32BufferAttribute([0, 0, 0, s, Math.random() * s * 0.6, 0, Math.random() * s, s, s * 0.25], 3)); g.computeVertexNormals(); const m = new T3.Mesh(g, shardMat); m.visible = false; scene.add(m); shards.push({ m, v: new T3.Vector3(), w: new T3.Vector3() }); }
  const N = 120, dropG = new T3.BufferGeometry(); dropG.setAttribute('position', new T3.Float32BufferAttribute(new Float32Array(N * 3), 3));
  const dropMat = new T3.PointsMaterial({ size: 0.06, transparent: true, opacity: 0.9, color: 0xffffff, blending: T3.AdditiveBlending, depthWrite: false }); const splash = new T3.Points(dropG, dropMat); splash.visible = false; scene.add(splash);
  const dropV = Array.from({ length: N }, () => new T3.Vector3());
  const flash = new T3.PointLight(0xffffff, 0, 4, 2); scene.add(flash);
  const puddle = new T3.Mesh(new T3.CircleGeometry(0.3, 32), new T3.MeshStandardMaterial({ color: 0xffffff, emissive: 0xffffff, emissiveIntensity: 0.5, transparent: true, opacity: 0, roughness: 0.05, depthWrite: false })); puddle.rotation.x = -Math.PI / 2; puddle.visible = false; scene.add(puddle);
  // (every colour above was written as it looks on screen: into linear light, once, as the renderer works in)
  const lin = new Set();
  scene.traverse(o => { for (const m of [].concat(o.material || [])) { if (lin.has(m)) continue; lin.add(m); m.color && m.color.convertSRGBToLinear(); m.emissive && m.emissive.convertSRGBToLinear(); } if (o.isLight) { o.color.convertSRGBToLinear(); o.groundColor && o.groundColor.convertSRGBToLinear(); } });
  scene.background.convertSRGBToLinear(); scene.fog.color.convertSRGBToLinear();
  let broke = false, idle = null;
  function setBrew(b) {
    const c = new T3.Color('#' + (b.color || 'c08030')).convertSRGBToLinear();
    liquidMat.uniforms.c.value.copy(c); glow.color.copy(c); halo.material.color.copy(c); dropMat.color.copy(c); flash.color.copy(c);
    puddle.material.color.copy(c); puddle.material.emissive.copy(c);
    brewLabel(b, canvas => {
      const tx = new T3.CanvasTexture(canvas); tx.encoding = T3.sRGBEncoding; tx.anisotropy = 8; labelMat.map = tx; labelMat.needsUpdate = true;
      // (the cap's top: the brew's colour with its sign - the label's own medallion)
      const ct = tex(256, 256, (g) => { g.fillStyle = '#' + (b.color || 'c08030'); g.fillRect(0, 0, 256, 256); g.drawImage(canvas, 672 - 142, 200 - 142, 284, 284, 14, 14, 228, 228); });
      ct.encoding = T3.sRGBEncoding; topMat.map = ct; topMat.needsUpdate = true;
      if (idle != null) render(idle);   // (the still view, now with its label)
    });
  }
  const ease = x => x < 0 ? 0 : x > 1 ? 1 : x * x * (3 - 2 * x), mix = (a, b, k) => a + (b - a) * k;
  const LAND = new T3.Vector3(1.05, 0.02, -3.3);   // (where it lands: ahead and to the right, on the street)
  // the bottle in front of you through the drink: its base's place in camera space (m), its tilt, how much is left
  function pose(T) {
    const q = { p: new T3.Vector3(), rx: 0.1, rz: 0.12, ry: -0.35, show: true, left: 1, hand: true, world: false };
    const held = [0.1, -0.15, -0.37], mouth = [0.02, 0.06, -0.24];
    if (T < 0.3) q.show = false;
    else if (T < 0.9) { const k = ease((T - 0.3) / 0.6); q.p.set(mix(0.24, held[0], k), mix(-0.62, held[1], k), mix(-0.5, held[2], k)); q.rx = mix(-0.5, -0.12, k); }
    else if (T < 2.6) {
      const k = ease((T - 0.9) / 0.4), gulp = T > 1.25 && T < 2.45 ? Math.max(0, Math.sin((T - 1.25) * Math.PI / 0.4)) : 0;
      q.p.set(mix(held[0], mouth[0], k), mix(held[1], mouth[1], k) + 0.006 * gulp, mix(held[2], mouth[2], k));
      q.rx = mix(-0.12, 2.2, k) + 0.05 * gulp; q.rz = mix(0.12, 0.0, k); q.ry = mix(-0.35, -0.1, k);
      { const u = Math.min(1, Math.max(0, (T - 1.25) / 1.2)) * 3, i = Math.min(3, Math.floor(u)), f = u - i; q.left = 1 - (i + ease(Math.min(1, f * 1.6))) / 3; }   // (it goes in three gulps)
    } else if (T < 3.25) {   // flicked away over your right shoulder... no: out ahead and right, spinning, to smash on the street
      const k = (T - 2.6) / 0.65, at = LAND.clone().applyMatrix4(new T3.Matrix4().copy(cam.matrixWorld).invert());
      q.p.set(mix(mouth[0] + 0.1, at.x, k), mix(mouth[1], at.y, k) + 0.55 * Math.sin(Math.min(1, k * 1.1) * Math.PI), mix(mouth[2], at.z, k));
      q.rx = 2.2 + 9 * k; q.rz = -2.5 * k; q.left = 0; q.hand = k < 0.12;
    } else q.show = false;
    return q;
  }
  const tmp = new T3.Vector3();
  function render(T) {
    if (cv.width !== Math.round((cv.clientWidth || 640) * r.getPixelRatio())) size();
    // your head: a slight sway, tipped back as you drink
    const back = T > 0.9 && T < 2.7 ? ease((T - 0.9) / 0.4) * (1 - ease((T - 2.45) / 0.25)) : 0;
    cam.position.set(Math.sin(T * 1.3) * 0.01, 1.62 + Math.sin(T * 2.6) * 0.006, 0); cam.rotation.set(-0.1 + 0.22 * back, -0.05, 0); cam.updateMatrixWorld();
    const q = pose(T);
    bottle.visible = q.show;
    if (q.show) {
      bottle.position.copy(q.p).applyMatrix4(cam.matrixWorld);
      bottle.quaternion.copy(cam.quaternion); bottle.rotateX(q.rx); bottle.rotateZ(q.rz); bottle.rotateY(q.ry);
      // what's left lies level in the lowest part of the glass: tipped to your mouth, down the neck (a little slosh as it moves)
      bottle.updateMatrixWorld(true);
      const n = Math.round(FULL_N * q.left);
      liquid.visible = n > 2;
      if (liquid.visible) {
        const slosh = 0.07 * Math.sin(T * 8.5) * Math.exp(-Math.abs(T - (T < 1.3 ? 0.9 : 1.25 + 0.4 * Math.floor(Math.max(0, T - 1.25) / 0.4))) * 3);
        const pn = liquidMat.uniforms.pn.value.set(slosh, 1, slosh * 0.5).normalize();
        for (let i = 0; i < VOL.length; i++) ys[i] = wv.copy(VOL[i]).applyMatrix4(body.matrixWorld).dot(pn);
        const sorted = Array.from(ys).sort((a, b) => a - b);
        liquidMat.uniforms.pd.value = sorted[Math.min(sorted.length - 1, n - 1)];
      } glow.intensity = 0.25 + 1.1 * q.left; halo.material.opacity = 0.12 + 0.45 * q.left;
      hand.visible = q.hand;
      bubbles.visible = q.left > 0.9 && T < 1.0;
      if (bubbles.visible) { for (let i = 0; i < NB; i++) { const s = bubS[i]; bubP[i * 3] = s[0]; bubP[i * 3 + 1] = 0.8 + (s[2] + T * s[3]) % 14; bubP[i * 3 + 2] = s[1]; } bubG.attributes.position.needsUpdate = true; }
      // the cap thumbed off just before the drink: it spins away up and to the left
      const pop = T < 0.82 ? 0 : Math.min(1.2, T - 0.82);
      capG.visible = pop < 0.7; capG.position.set(-pop * 10, 21.15 + pop * 60 - pop * pop * 30, pop * 6); capG.rotation.set(pop * 9, 0, pop * 6);
    }
    sleeve.visible = q.show && q.hand;
    if (sleeve.visible) {   // the forearm, from the glove back out of view at the lower right
      const wrist = new T3.Vector3(0.04, 0.035, -0.012).applyMatrix4(bottle.matrixWorld.clone().compose(bottle.position, bottle.quaternion, new T3.Vector3(1, 1, 1)));
      const elbow = new T3.Vector3(0.32, -0.42, 0.02).applyMatrix4(cam.matrixWorld);
      sleeve.position.copy(wrist).lerp(elbow, 0.5); sleeve.scale.set(1, wrist.distanceTo(elbow), 1);
      sleeve.quaternion.setFromUnitVectors(new T3.Vector3(0, 1, 0), tmp.copy(wrist).sub(elbow).normalize());
    }
    if (T >= 3.25 && !broke) {   // it smashes where it lands
      broke = true;
      shards.forEach(s => { s.m.visible = true; s.m.position.copy(LAND); s.v.set((Math.random() - 0.5) * 2.2, 0.4 + Math.random() * 1.6, (Math.random() - 0.5) * 2.2); s.w.set(Math.random() * 12, Math.random() * 12, Math.random() * 12); });
      const pos = splash.geometry.attributes.position; for (let i = 0; i < N; i++) { pos.setXYZ(i, LAND.x, LAND.y + 0.03, LAND.z); dropV[i].set((Math.random() - 0.5) * 1.8, 0.3 + Math.random() * 1.7, (Math.random() - 0.5) * 1.8); } pos.needsUpdate = true;
      splash.visible = true; puddle.visible = true; puddle.position.set(LAND.x, 0.004, LAND.z); flash.position.set(LAND.x, 0.25, LAND.z);
    }
    if (broke) { const k = T - 3.25; flash.intensity = Math.max(0, 3 * (1 - k / 0.6)); dropMat.opacity = Math.max(0, 0.9 - k * 0.6); puddle.material.opacity = Math.min(0.7, k * 3) * Math.max(0.35, 1 - k * 0.4); puddle.scale.setScalar(Math.min(1, 0.2 + k * 2.5)); }
    r.render(scene, cam);
  }
  let last = 0;
  function physics(T, dt) {
    if (!broke) return;
    shards.forEach(s => { s.v.y -= 9.8 * dt; s.m.position.addScaledVector(s.v, dt); if (s.m.position.y < 0.004) { s.m.position.y = 0.004; s.v.multiplyScalar(0.3); s.v.y = Math.abs(s.v.y) * 0.25; s.w.multiplyScalar(0.5); } s.m.rotation.x += s.w.x * dt; s.m.rotation.y += s.w.y * dt; });
    const pos = splash.geometry.attributes.position; for (let i = 0; i < N; i++) { dropV[i].y -= 9.8 * dt; let y = pos.getY(i) + dropV[i].y * dt; if (y < 0.005) { y = 0.005; dropV[i].set(0, 0, 0); } pos.setXYZ(i, pos.getX(i) + dropV[i].x * dt, y, pos.getZ(i) + dropV[i].z * dt); } pos.needsUpdate = true;
  }
  function reset() { broke = false; last = 0; shards.forEach(s => s.m.visible = false); splash.visible = false; puddle.visible = false; flash.intensity = 0; }
  return { dbg: { glass, inner, liquid, liquidMat, label, labelMat, halo, hand, glow }, setBrew, frame(T) { idle = null; const dt = Math.min(0.05, Math.max(0, T - last)); last = T; physics(T, dt); render(T); }, reset,
    still(T) { reset(); idle = T; render(T); } };
}
function brewPreview(box) {
  const opts = BREW_LIST.map((b, i) => `<option value="${i}">${esc(b.label)}</option>`).join('');
  const m = DB.get('picks', 'brew_drink') || {};
  box.innerHTML = `<details class="cat" open><summary><h4>The brew drink - preview for your OK</h4></summary>
<p class="hint">Your picks: buy a brew and the altar menu closes; its bottle is in your hand, you thumb the cap off and drink it (walking slowly, no attacks or casting, about 2.5 s), flick the bottle away and it shatters. Your note (Dec 2) made: the bottle now a real glass soda bottle like a BO3 perk bottle - thick moulded glass, a crimped crown cap, the brew glowing inside it - with our own label round it in the brew's colour, its sign in the gold medallion at the front and its name either side (the cap's top carries the sign too). Your second note: the brew holds the shape of the glass and stays level - tipped up to drink, it runs down the neck to your mouth in three gulps. Pick a brew and play it with its sounds; the game's bottle is made from this same shape.</p>
<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:6px 0"><select id="bdBrew">${opts}</select><button class="btn" id="bdPlay">&#9654; Play</button></div>
<canvas id="bdCv" width="640" height="360" style="width:100%;max-width:640px;border-radius:10px;background:#0b0907;display:block"></canvas>
<div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px"><button class="btn sm" id="bdOk">Looks right - build it</button><button class="btn sm" id="bdNo">Change it</button><span class="muted" id="bdSt">${m.v === 'ok' ? 'Marked: build it' : m.v === 'change' ? 'Marked: change it' : ''}</span></div>
<textarea id="bdNote" placeholder="What to change (optional)" style="width:100%;margin-top:6px;min-height:52px">${esc(m.note || '')}</textarea></details>`;
  let cv = box.querySelector('#bdCv'), B3 = null;
  // the real 3D bottle (one for the page: the Sounds tab redraws, its canvas moves into the new box), the flat sketch only where there's no WebGL
  if (window.__brewGL) { cv.replaceWith(window.__brewGL.cv); cv = window.__brewGL.cv; B3 = window.__brewGL.B3; }
  else { B3 = brew3D(cv); if (B3) window.__brewGL = { cv, B3 }; }
  box.brew3D = B3;
  const g = B3 ? null : cv.getContext('2d');
  const save = v => { const note = box.querySelector('#bdNote').value; DB.set('picks', 'brew_drink', { v, note, savedAt: new Date().toISOString() }); box.querySelector('#bdSt').textContent = v === 'ok' ? 'Marked: build it' : 'Marked: change it'; };
  box.querySelector('#bdOk').onclick = () => save('ok');
  box.querySelector('#bdNo').onclick = () => save('change');
  const P = D.sfxprev || {}, F = '10_Brews';
  const take = file => ((P[F] || {}).takes || []).find(t => t.file === file);
  async function sound(file, at) {   // (its first Use take; the sprite already decoded for the Sounds tab)
    const t = take(file); if (!t || !SFX.ctx) return;
    try { const b = await sfxBuf(F); const s = SFX.ctx.createBufferSource(), v = SFX.ctx.createGain(); v.gain.value = 0.9; s.buffer = b; s.connect(v).connect(SFX.ctx.destination); s.start(SFX.ctx.currentTime + at, SFX.marks[F] + t.t, t.len); } catch (e) { }
  }
  let raf = 0;
  function frame(T, b) {   // T: seconds into it
    const W = cv.width, H = cv.height, col = '#' + (b.color || 'c08030');
    g.fillStyle = '#0b0907'; g.fillRect(0, 0, W, H);
    // the world: a dusky street and the ground
    const sky = g.createLinearGradient(0, 0, 0, H); sky.addColorStop(0, '#1a1622'); sky.addColorStop(0.62, '#2a2018'); sky.addColorStop(1, '#14100c'); g.fillStyle = sky; g.fillRect(0, 0, W, H);
    g.fillStyle = '#1c1611'; g.fillRect(0, H * 0.62, W, H * 0.38);
    // the altar menu closing (its first 0.3 s)
    if (T < 0.3) { g.fillStyle = `rgba(20,12,6,${0.85 * (1 - T / 0.3)})`; g.fillRect(W * 0.2, H * 0.12, W * 0.6, H * 0.7); }
    // the bottle's path: up from low right (0.3-0.9), at the mouth tilted (0.9-2.6), down and flicked away (2.6-3.2)
    const ease = x => x < 0 ? 0 : x > 1 ? 1 : x * x * (3 - 2 * x);
    let x = W * 0.78, y = H * 1.15, rot = 0.25, sc = 1, show = true;
    if (T >= 0.3 && T < 0.9) { const k = ease((T - 0.3) / 0.6); x = W * (0.78 - 0.24 * k); y = H * (1.15 - 0.6 * k); rot = 0.25 - 0.25 * k; }
    else if (T >= 0.9 && T < 2.6) { const k = ease((T - 0.9) / 0.35), gulp = Math.max(0, Math.sin((T - 1.1) * Math.PI / 0.5)) * (T > 1.1 && T < 2.6 ? 1 : 0); x = W * 0.52; y = H * (0.55 - 0.4 * k) - 6 * gulp; rot = -0.35 * k; sc = 1 + 0.45 * k; }   // (up to your mouth, its neck past the top of the view; three gulps)
    else if (T >= 2.6 && T < 3.2) { const k = (T - 2.6) / 0.6; x = W * (0.52 + 0.52 * k); y = H * (0.15 + 0.2 * k - 0.25 * Math.sin(k * Math.PI)); rot = -0.35 + 9 * k; sc = 1.45 - 0.95 * k; }
    else if (T >= 3.2) show = false;
    // the hand under it (first person: the forearm in from the right)
    if (show && T >= 0.3 && T < 2.8) { g.strokeStyle = '#6b4a34'; g.lineWidth = 34; g.lineCap = 'round'; g.beginPath(); g.moveTo(W * 1.02, H * 1.05); g.lineTo(x + 14, y + 26); g.stroke(); }
    if (show) {
      g.save(); g.translate(x, y); g.rotate(rot); g.scale(sc, sc);
      // the glow
      const gl = g.createRadialGradient(0, 0, 4, 0, 0, 70); gl.addColorStop(0, col + 'aa'); gl.addColorStop(1, col + '00'); g.fillStyle = gl; g.beginPath(); g.arc(0, 0, 70, 0, 7); g.fill();
      // the bottle: round belly, long neck, a cork
      g.fillStyle = '#20261f'; g.strokeStyle = '#d8c8a0'; g.lineWidth = 2;
      g.beginPath(); g.moveTo(-8, -58); g.lineTo(8, -58); g.lineTo(8, -30); g.bezierCurveTo(30, -22, 34, 30, 0, 36); g.bezierCurveTo(-34, 30, -30, -22, -8, -30); g.closePath(); g.fill(); g.stroke();
      // what's left in it (it drains as you drink)
      const left = T < 0.9 ? 1 : T < 2.6 ? 1 - (T - 0.9) / 1.7 : 0;
      if (left > 0) { g.save(); g.clip(); g.fillStyle = col; g.globalAlpha = 0.85; g.fillRect(-36, 36 - 64 * left, 72, 64 * left); g.restore(); }
      g.fillStyle = '#7a5a3a'; g.fillRect(-7, -66, 14, 9);
      // its sign
      g.fillStyle = '#fff6d8'; g.font = 'bold 18px serif'; g.textAlign = 'center'; g.fillText((b.label || '?')[0], 0, 12);
      g.restore();
    }
    // the gulps: the view dips with each (three)
    // the shatter where it lands (3.25 s): shards and a splash of the brew
    if (T >= 3.25 && T < 4.2) {
      const k = (T - 3.25) / 0.95, cx = W * 0.92, cy = H * 0.72;
      for (let i = 0; i < 16; i++) { const a = i * 0.39 + 0.2, r = 8 + 70 * k; g.fillStyle = i % 3 ? '#cfe6e0' : col; g.globalAlpha = 1 - k; g.fillRect(cx + Math.cos(a) * r, cy - Math.abs(Math.sin(a)) * r * 0.6 + 40 * k * k, 4, 4); }
      g.globalAlpha = 1;
    }
    // the brew kicking in (3.6 s): its colour round the edge of your view
    if (T >= 3.6 && T < 4.6) { const k = 1 - (T - 3.6); const v = g.createRadialGradient(W / 2, H / 2, H * 0.3, W / 2, H / 2, W * 0.6); v.addColorStop(0, col + '00'); v.addColorStop(1, col + Math.round(160 * k).toString(16).padStart(2, '0')); g.fillStyle = v; g.fillRect(0, 0, W, H); }
    // the walk while drinking: slowed (shown as the note)
    g.fillStyle = '#e8d8b8'; g.font = '13px sans-serif'; g.textAlign = 'left';
    g.fillText(T < 0.3 ? 'Bought - the altar menu closes' : T < 2.8 ? 'Drinking - walking slowly, no attacks or casting' : T < 3.6 ? 'The bottle flicked away - it shatters' : 'The brew kicks in', 12, 22);
  }
  function play() {
    cancelAnimationFrame(raf); sfxStop(); sfxUnlock();
    const b = BREW_LIST[+box.querySelector('#bdBrew').value] || {};
    if (SFX.ctx && SFX.ctx.state !== 'running') SFX.ctx.resume().catch(() => { });
    sound('brew_buy', 0); sound('brew_drink', 0.6); sound('brew_bottle_toss', 2.6); sound('brew_bottle_break', 3.25); sound('brew_' + (b.id === 'giltongue' ? 'gildedtongue' : b.id), 3.6);
    const t0 = performance.now();
    if (B3) { B3.setBrew(b); B3.reset(); }
    const step = () => { const T = (performance.now() - t0) / 1000; if (B3) { B3.frame(T); kick(T, b); } else frame(T, b); if (T < 4.8) raf = requestAnimationFrame(step); };
    step();
  }
  // (the 3D view: the brew kicking in shown as its colour round the edge, over the canvas)
  const wrap = document.createElement('div'); wrap.style.cssText = 'position:relative;max-width:640px'; cv.parentNode.insertBefore(wrap, cv); wrap.appendChild(cv);
  const veil = document.createElement('div'); veil.style.cssText = 'position:absolute;inset:0;border-radius:10px;pointer-events:none;opacity:0;transition:none'; wrap.appendChild(veil);
  const cap = document.createElement('div'); cap.style.cssText = 'position:absolute;left:12px;top:8px;color:#e8d8b8;font:13px sans-serif;text-shadow:0 1px 2px #000;pointer-events:none'; wrap.appendChild(cap);
  function kick(T, b) {
    const col = '#' + (b.color || 'c08030');
    veil.style.boxShadow = `inset 0 0 120px 40px ${col}`; veil.style.opacity = T >= 3.6 && T < 4.6 ? String(1 - (T - 3.6)) : '0';
    cap.textContent = T < 0.3 ? 'Bought - the altar menu closes' : T < 0.9 ? 'In your hand - the cap thumbed off' : T < 2.75 ? 'Drinking - walking slowly, no attacks or casting' : T < 3.6 ? 'The bottle flicked away - it shatters' : 'The brew kicks in';
  }
  box.querySelector('#bdPlay').onclick = play;
  box.querySelector('#bdBrew').onchange = () => { const b = BREW_LIST[+box.querySelector('#bdBrew').value] || {}; if (B3) { cancelAnimationFrame(raf); B3.setBrew(b); B3.still(0.8); kick(0.8, b); } else frame(0.95, b); };
  if (B3) { B3.setBrew(BREW_LIST[0] || {}); B3.still(0.8); kick(0.8, BREW_LIST[0] || {}); } else frame(0.95, BREW_LIST[0] || {});
}
setInterval(() => { const b = document.getElementById('brewPrev'); if (b && !b.firstChild) { try { brewPreview(b); } catch (e) { console.error(e); } } }, 400);   // (the brew drink's preview, kept at the top of Sounds through its redraws)
function drawSounds() {
  const el = $('section[data-s="sounds"]'), S = D.sfx || { folders: [] }, P = D.sfxprev || {};
  const sid = (f, i) => (f.id + '__' + i.file).replace(/\//g, '__');
  const tid = (f, i, t) => sid(f, i) + '~' + t.id;   // (Dec 1: was '#', which the database refuses in an id - nothing he marked saved)
  const mark = (f, i, t) => DB.get('sfxok', tid(f, i, t)) || {};
  const takesOf = (f, i) => ((P[f.id] || {}).takes || []).filter(t => t.file === i.file);
  let show = 'all';
  try { show = localStorage.getItem('sfxshow') || 'all'; } catch (e) { }
  const state = (f, i) => { const ts = takesOf(f, i), v = ts.map(t => mark(f, i, t).v); return i.own ? 'done' : !ts.length ? 'open' : v.includes('redo') ? 'redo' : v.every(x => x) ? 'done' : 'open'; };
  el.innerHTML = `<h2 class="sec">Sounds</h2><div id="brewPrev"></div>
<p class="lead">Every sound the mod needs, each take ready to hear: ${S.count} sounds, ${S.folders.reduce((a, f) => a + f.items.reduce((b, i) => b + takesOf(f, i).length, 0), 0)} takes - yours and the ElevenLabs ones made for the rest. Mark each take <b>Use</b>, <b>Replace</b> (I make a new one from your note) or <b>Don't use</b> (left out, nothing made). None of them goes in the game until you've marked it Use.</p>
<div class="latest"><span class="lbl">What's been done to each take</span><ul>
<li><b>Trimmed</b>: the silence before it cut and its tail ended where it fades out, with a short fade so nothing clicks.</li>
<li><b>Looped</b> (the ones marked Loop): its end crossfaded into its start so it plays round with no seam. Play keeps it going until you press stop.</li>
<li><b>Levelled</b>: menus and the HUD quieter, ambience and loops quieter still, everything else at one punchy level, so no take is louder than it should be.</li>
<li>Where you mark Use on several takes of one sound, the game takes turns with them - each time it plays, the next one - so it never sounds repeated.</li>
<li>Skyrim's own sounds that aren't part of the mod stay as they are.</li></ul></div>
<div class="latest"><span class="lbl">How they'll go in the game (your note)</span><ul>
<li><b>On time</b>: each sound starts on the moment its action happens - a swing on the swing, a hit on the hit, a cast on the release, a landing as the feet touch - not when the button is pressed.</li>
<li><b>No hard cuts</b>: every sound fades in and out; a loop fades up when it starts and down when it stops, and one loop crossfades into the next.</li>
<li><b>Takes in turn</b>: a sound with several takes marked Use plays them one after another, never the same one twice in a row.</li>
<li><b>No pile-ups</b>: many hits in the same moment play one sound, the same sound never stacks more than a few at once, and the quiet ones duck a little under the big ones.</li>
<li><b>The right volume</b>: each by what it's doing - the menus and HUD soft, the ambience under everything, the big moments loudest - fading with distance in the world, and under the mod's volume settings.</li></ul></div>
<div class="stats" id="sfxstats"></div>
<div class="chips" id="sfxshow" role="group" aria-label="Show">${[['all', 'All'], ['open', 'Not decided'], ['redo', 'Replace'], ['done', 'Decided']].map(([k, n]) => `<button class="chip" data-show="${k}" aria-pressed="${k === show}">${n}</button>`).join('')}</div>
<div id="sfxlist"></div>`;
  const takeRow = (f, i, t) => {
    const m = mark(f, i, t), lbl = `Play ${i.file} take ${t.n}`;
    return `<div class="sfxtake${m.v ? ' ' + m.v : ''}"><button class="play" data-play="${esc(f.id)}" data-tf="${esc(i.file)}" data-tid="${esc(t.id)}" data-lbl="${esc(lbl)}" aria-label="${esc(lbl)}">&#9654;</button>
<span class="tk">Take ${t.n}${t.who === 'his' ? ' <span class="pill st-ready">yours</span>' : ''}${t.loop ? ' <span class="pill">loop</span>' : ''}${t.quiet ? ' <span class="pill st-failed">nearly silent</span>' : ''}<small>${t.len.toFixed(2)} s</small></span>
<span class="marks"><button class="btn pass" data-ok="use" data-k="${esc(tid(f, i, t))}" aria-pressed="${m.v === 'use'}">Use</button><button class="btn fail" data-ok="redo" data-k="${esc(tid(f, i, t))}" aria-pressed="${m.v === 'redo'}">Replace</button><button class="btn skip" data-ok="cut" data-k="${esc(tid(f, i, t))}" aria-pressed="${m.v === 'cut'}">Don't use</button></span>
${m.v === 'redo' ? `<textarea rows="1" data-redo="${esc(tid(f, i, t))}" placeholder="What should be different? (optional)" aria-label="What to change in take ${t.n}">${esc(m.note || '')}</textarea>` : ''}<span class="saved">${esc(SFX.st[tid(f, i, t)] || '')}</span></div>`;
  };
  const paint = () => {
    let n = 0, use = 0, redo = 0, cut = 0, open = 0;
    const html = S.folders.map(f => {
      const its = f.items.filter(i => { const s = state(f, i); n++; if (s === 'open') open++; return show === 'all' || s === show; });
      let fu = 0, ft = 0, fr = 0, fc = 0;
      f.items.forEach(i => takesOf(f, i).forEach(t => { ft++; const v = mark(f, i, t).v; if (v === 'use') { fu++; use++; } if (v === 'redo') { fr++; redo++; } if (v === 'cut') { fc++; cut++; } }));
      if (!its.length) return '';
      return `<details class="cat" data-sf="${esc(f.id)}"><summary><h4>${esc(f.id)}</h4><span class="sfxcount" title="Takes in this folder"><span>Left <b>${ft - fu - fr - fc}/${ft}</b></span><span class="u">Use <b>${fu}/${ft}</b></span><span class="r">Replace <b>${fr}/${ft}</b></span><span class="c">Don't use <b>${fc}/${ft}</b></span></span><span class="meta">${esc(f.name)}. ${esc(f.about)}</span></summary><div class="body">${its.map(i => `<div class="item sfx ${state(f, i)}">
<div class="ttl"><code>${esc(i.file)}</code>${i.loop ? '<span class="pill st-ready">Loop</span>' : ''}${(() => { const g = (D.sfxgame || {})[f.id + '/' + i.file]; return g === undefined ? '' : g === 'skip' ? '<span class="pill" title="Left out (your pick, Dec 2): the dead walk with their own mod\'s footsteps">Not in the game - their own footsteps</span>' : g ? '<span class="pill st-done" title="Its Use takes play at its moment in the game">In the game</span>' : '<span class="pill st-building" title="Its Use takes are in the game files; its moment comes in a next build">In the files - moment next</span>'; })()}${takesOf(f, i).length > 1 ? `<button class="btn sm" data-allk="${esc(sid(f, i))}">Use all takes</button>` : ''}</div>
<p class="muted" style="margin:4px 0">${esc(i.what)}</p>
<div class="sfxtakes">${i.own ? `<p class="muted" style="margin:0">${esc(i.own)}</p>` : (() => { const ts = takesOf(f, i), use = ts.some(x => mark(f, i, x).v === 'use'); return ts.filter(x => { const v = mark(f, i, x).v; return v !== 'cut' && (!use || v === 'use' || v === 'redo'); }); })().map(t => takeRow(f, i, t)).join('') || '<p class="muted" style="margin:0">New takes being made - they\'ll be here to hear.</p>'}</div>
${i.own ? '' : `<details class="pr"><summary>Prompt${i.redone ? ' (remade from your note)' : ''}</summary><p class="sfxp">${esc(i.prompt)}</p></details>`}</div>`).join('')}</div></details>`;
    }).join('');
    $('#sfxlist').innerHTML = html || '<p class="muted">Nothing here.</p>';
    $('#sfxstats').innerHTML = `<div class="stat green"><b>${use}</b><span>Takes to use</span></div><div class="stat ember"><b>${redo}</b><span>Takes to replace</span></div><div class="stat"><b>${cut}</b><span>Takes not used</span></div><div class="stat gold"><b>${open}</b><span>Sounds not decided</span></div><div class="stat"><b>${n}</b><span>Sounds</span></div>`;
  };
  const find = id => { for (const f of S.folders) for (const i of f.items) if (sid(f, i) === id) return [f, i]; return []; };
  const opened = new Set();
  el.addEventListener('toggle', e => { const d = e.target.closest && e.target.closest('details[data-sf]'); if (d && e.target === d) d.open ? opened.add(d.dataset.sf) : opened.delete(d.dataset.sf); }, true);
  const repaint = () => {
    const a = document.activeElement, ta = a && a.dataset && a.dataset.redo; if (ta) return;   // (not while he's typing a note)
    const was = SFX.btn && [SFX.btn.dataset.play, SFX.btn.dataset.tf, SFX.btn.dataset.tid]; paint();
    opened.forEach(id => { const d = $(`details[data-sf="${id}"]`); if (d) d.open = true; });
    if (was) {   // (a take still playing keeps playing: its new button shows it)
      const b = $$('button[data-play]', el).find(x => x.dataset.play === was[0] && x.dataset.tf === was[1] && x.dataset.tid === was[2]);
      if (b && SFX.cur) { SFX.btn = b; b.classList.add('on'); b.innerHTML = '&#9632;'; b.setAttribute('aria-label', 'Stop'); } else sfxStop();
    }
  };
  el.addEventListener('click', async e => {
    const sh = e.target.closest('button[data-show]');
    if (sh) { show = sh.dataset.show; try { localStorage.setItem('sfxshow', show); } catch (er) { } $$('#sfxshow .chip').forEach(x => x.setAttribute('aria-pressed', String(x === sh))); repaint(); return; }
    const pl = e.target.closest('button[data-play]');
    if (pl) { const t = (P[pl.dataset.play].takes || []).find(x => x.file === pl.dataset.tf && x.id === pl.dataset.tid); if (t) sfxPlay(pl, pl.dataset.play, t); return; }
    const ok = e.target.closest('button[data-ok]');
    if (ok) {
      const k = ok.dataset.k, cur = DB.get('sfxok', k) || {}, v = cur.v === ok.dataset.ok ? null : ok.dataset.ok, msg = ok.closest('.sfxtake').querySelector('.saved');
      try { await DB.set('sfxok', k, { v, note: v === 'redo' ? (cur.note || '') : '' }); sfxSaved(k); } catch (er) { sfxSaved(k, er); }
      repaint(); return;
    }
    const all = e.target.closest('button[data-allk]');
    if (all) {
      const [f, i] = find(all.dataset.allk); if (!f) return;
      for (const t of takesOf(f, i)) { const k = tid(f, i, t); try { await DB.set('sfxok', k, { v: 'use', note: '' }); sfxSaved(k); } catch (er) { sfxSaved(k, er); break; } }
      repaint();
    }
  });
  el.addEventListener('change', async e => {
    const ta = e.target.closest('textarea[data-redo]'); if (!ta) return;
    const msg = ta.parentElement.querySelector('.saved'), k = ta.dataset.redo;
    try { await DB.set('sfxok', k, { v: 'redo', note: ta.value.trim() }); sfxSaved(k); } catch (er) { sfxSaved(k, er); }
    msg.textContent = SFX.st[k];
  });
  DB.watch('sfxok', repaint);
  paint();
}
const DRAW = { now: drawNow, systems: drawSystems, weapons: drawWeapons, ui: drawUI, sounds: drawSounds, lore: drawLore, release: drawRelease, history: drawHistory };
// (everything marked anywhere repaints what shows it)
DB.watch('marks', () => { paintBadge(); paintNow(); paintSystems(); paintHistory(); });
DB.watch('groups', () => { paintBadge(); paintNow(); paintSystems(); });
DB.watch('decisions', () => { paintBadge(); paintNow(); });
DB.watch('mods', () => paintMods());
DB.watch('cwpick', () => { if (drawn.weapons && wTab === 'classes') paintClass(); });
DB.watch('tierlook', () => { if (drawn.weapons && wTab === 'classes') paintClass(); });
DB.watch('kits', () => { if (drawn.weapons && wTab === 'kits') paintKits(); });
DB.watch('tabnew', () => { if (drawn.weapons && wTab === 'tablet') paintTablet(); });
DB.watch('tabmove', () => { if (drawn.weapons && wTab === 'tablet') paintTabMoves(); });
DB.watch('tablet', () => { if (drawn.weapons && wTab === 'tablet') paintTablet(); });
DB.watch('tabrar', () => { if (drawn.weapons && wTab === 'tablet') paintTablet(); });
DB.watch('tabroll', () => { if (drawn.weapons && wTab === 'tablet') paintTablet(); if (drawn.weapons && wTab === 'movesets') paintMovesets(); });
DB.watch('lore', () => paintLore());
DB.watch('puzzle', () => paintLore());
DB.watch('mvpick', () => { if (drawn.weapons && wTab === 'movesets') paintMovesets(); });
DB.watch('lightsrc', () => { if (drawn.weapons && wTab === 'light') paintLight(); });
DB.watch('flasks', () => { if (drawn.weapons && wTab === 'flasks') paintFlasks(); });
DB.watch('armourlook', () => { if (drawn.weapons && wTab === 'armour') paintArmour(); });
DB.watch('wonders', () => { if (drawn.weapons && wTab === 'wonders') paintWonders(); });
DB.watch('relics', () => { if (drawn.weapons && wTab === 'relics') paintRelics(); });
DB.watch('abil', () => { if (drawn.weapons && wTab === 'classes' && curCls) paintAbil(D.classes.find(c => c.id === curCls)); });
DB.watch('uicursor', () => { if (drawn.ui && uTab === 'cursor') paintCursor(); });
DB.watch('uidir', () => { if (drawn.ui) paintUI(false); });
DB.watch('uiscreens', () => { if (drawn.ui && uTab === 'screens') paintUI(false); });
paintBadge();
route();
