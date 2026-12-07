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
const ST_NAME = { idea: 'Your idea, to do', building: 'Being built', built: 'Built - not on your PC yet', ready: 'Ready to test', passed: 'Passed', failed: 'Failed', done: 'Done', replaced: 'Replaced by a later build' };
const ST_ORDER = ['ready', 'failed', 'built', 'building', 'idea', 'passed', 'done', 'replaced'];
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
// (Noah, Dec 5: "Are the 150 tests remaining new tests?" - no: a mark was kept only for the build it was made on, so every new build
// put every passed test back on the list) a test passed or failed on an earlier build keeps that mark while the feature hasn't
// changed since (its `since` no newer than the build it was marked on); changed, it is to test again
const SHA_T = D.shaOrder || {};
function markOf(f) {
  const own = DB.get('marks', BUILD + '_' + f.id);
  if (own && own.r) return own;
  const since = SHA_T[f.since] || 0, now = SHA_T[BUILD] || Infinity;
  let best = null, bt = -1;
  for (const m of Object.values(DB.all('marks'))) {
    if (!m || m.feature !== f.id || !m.r || !m.build || m.build === BUILD) continue;
    const t = SHA_T[m.build];
    if (t === undefined || t < since || t > now || t <= bt) continue;
    best = m, bt = t;
  }
  return best ? Object.assign({}, best, { carried: best.build }) : own;
}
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
const SECTIONS = ['now', 'systems', 'nights', 'weapons', 'spells', 'ui', 'sounds', 'lore', 'release', 'history', 'rules'];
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
${(D.steps || []).length ? `<h3 class="sub">When you get home - your steps</h3><p class="hint">In order. Tick each as you do it (saved here).</p><div class="flist" id="steps">${D.steps.map((st, i) => `<label class="frow step" data-step="${esc(st.id)}" style="display:flex;gap:12px;align-items:flex-start;cursor:pointer"><input type="checkbox" style="margin-top:4px;width:18px;height:18px"><div><div class="ttl"><b>${i + 1}. ${esc(st.what)}</b></div>${st.how ? `<p>${esc(st.how)}</p>` : ''}</div></label>`).join('')}</div>` : ''}
<h3 class="sub">Choices waiting for you</h3><p class="hint">Every choice open, wherever it is in the doc. Answer here or on its tab; at the next build it moves to History &gt; Decisions you've made.</p><div id="decs"></div><div id="waiting"></div>
<h3 class="sub">Test by category</h3><div id="cats"></div>
<h3 class="sub">Back to fix</h3><div id="fails"></div>
${(D.gallery || []).length ? `<h3 class="sub">Gallery - every hit as it is in the game</h3><p class="hint">Photographed in the game (Dec 6, night 13). Keep or Redo each; a note says what to change.</p><div id="gallery">${[...new Set(D.gallery.map(g => g.group))].map(gr => `<h4 style="margin:18px 0 8px">${esc(gr)}</h4><div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px">${D.gallery.filter(g => g.group === gr).map(g => `<div class="cat gal" data-gal="${esc(g.id)}" style="padding:8px"><img src="${esc(g.img)}" alt="${esc(g.title)}" loading="lazy" style="width:100%;border-radius:6px;display:block"><div style="margin:6px 0 4px"><b>${esc(g.title)}</b>${g.note ? `<div class="muted" style="font-size:12px">${esc(g.note)}</div>` : ''}</div><div class="marks"><button class="btn neutral" data-gk="keep" aria-pressed="false">Keep</button><button class="btn neutral" data-gk="redo" aria-pressed="false">Redo</button></div><textarea rows="1" placeholder="What to change (optional)" aria-label="Note on ${esc(g.title)}"></textarea><span class="saved"></span></div>`).join('')}</div>`).join('')}</div>` : ''}`;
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
  // (Dec 6: the gallery - keep or redo, with a note)
  $$('#gallery .gal').forEach(box => {
    const id = box.dataset.gal;
    const paint = v => $$('button[data-gk]', box).forEach(b => b.setAttribute('aria-pressed', String((v && v.pick) === b.dataset.gk)));
    let cur = {};
    try { cur = DB.get('gallery', id) || {}; } catch (er) {}
    paint(cur); $('textarea', box).value = cur.note || '';
    const save = async () => { try { await DB.set('gallery', id, cur); savedMsg($('.saved', box)); } catch (er) { savedMsg($('.saved', box), er); } };
    box.addEventListener('click', e => { const b = e.target.closest('button[data-gk]'); if (!b) return; e.stopPropagation(); cur = { ...(DB.get('gallery', id) || cur), pick: cur.pick === b.dataset.gk ? '' : b.dataset.gk }; paint(cur); save(); });
    $('textarea', box).addEventListener('change', () => { cur = { ...cur, note: $('textarea', box).value.slice(0, 2000) }; save(); });
  });
  // (Dec 6: his steps for when he gets home - each tick saved)
  $$('#steps .step').forEach(async row => {
    const cb = $('input', row), id = row.dataset.step;
    try { const v = DB.get('steps', id); if (v && v.done) cb.checked = true; } catch (er) {}
    cb.addEventListener('change', async () => { try { await DB.set('steps', id, { done: cb.checked }); } catch (er) {} });
  });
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
let wTab = 'refs', kitEl = 'fire';
let FINAL = true;   // (Noah, Nov 28: "for my finalized choices make those save those and remove the other unused choices") only his picks shown, the rest put away
function drawWeapons() {
  const el = $('section[data-s="weapons"]');
  el.innerHTML = `<h2 class="sec">Weapons &amp; effects</h2>
<p class="lead">The foundation for every weapon and effect. <b>Element kits</b> set how each element looks and sounds, once; each <b>class weapon</b> then gets its four tier looks on the model you picked; the <b>Tablet</b> gets its new lineup. Abilities are built per weapon from its element's kit next.</p>
<div class="chips" id="wtabs">${[['refs', 'Effect references'], ['classes', 'Class weapons'], ['wonders', 'Wonders'], ['relics', 'Dragon Priest relics'], ['spells', 'Spell models'], ['armour', 'Armour looks'], ['flasks', 'Flasks'], ['kits', 'Element kits'], ['tablet', 'Tablet lineup'], ['movesets', 'Movesets'], ['light', 'Light source'], ['wand', 'Carian Wand spells'], ['trials', 'Trials remade'], ['clips', 'Test Range clips']].map(([k, n]) => `<button class="chip" data-w="${k}" aria-pressed="${k === wTab}">${n}</button>`).join('')}</div>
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
  } else if (wTab === 'refs') {
    drawRefs();
  } else if (wTab === 'spells') {
    if (full) drawSpells();
  } else if (wTab === 'light') {
    drawLight();
  } else if (wTab === 'wand') {
    drawWand();
  } else if (wTab === 'trials') {
    drawTrials();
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
<textarea rows="2" id="lnote" placeholder="Anything about your light (optional)" aria-label="Note on your light" style="margin-top:12px"></textarea><span class="saved" id="lsaved"></span>${lights3dBlock()}`;
  lights3dWire(box);
  box.onclick = async e => { const b = e.target.closest('button[data-lpick]'); if (!b) return; const prev = DB.get('lightsrc', 'pick') || {}; await saveTo('lightsrc', 'pick', { pick: prev.pick === b.dataset.lpick ? '' : b.dataset.lpick, note: $('#lnote').value.slice(0, 2000) }, $('#lsaved')); paintLight(); };
  box.onchange = async e => { if (e.target.id !== 'lnote') return; const prev = DB.get('lightsrc', 'pick') || {}; await saveTo('lightsrc', 'pick', { pick: prev.pick || '', note: e.target.value.slice(0, 2000) }, $('#lsaved')); };
  paintLight();
}
function paintLight() {
  const box = $('#wbody'); if (!box || wTab !== 'light') return;
  const p = DB.get('lightsrc', 'pick') || {};
  $$('[data-l3]', box).forEach(a => { const on = p.pick === a.dataset.l3, b = $('button', a); a.dataset.picked = String(on); if (b) { b.setAttribute('aria-pressed', String(on)); b.textContent = on ? 'Your pick' : 'Pick this light'; } });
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
${c.id === 'spellsword' ? ssSetsBlock() : ''}<h3 class="sub">1. Its look</h3><p class="hint">Each shown at Tier III, its full strength.</p>
<div class="wgrid">${ARMOUR_LOOKS.map(l => `<article class="wcard" data-al="${l.id}"><canvas aria-label="${esc(l.name)} on the ${esc(c.name)} set, turning"></canvas><div class="wb"><h4>${esc(l.name)}</h4><p>${esc(l.desc)}</p><div class="row"><button class="btn pass" data-alpick="${l.id}" aria-pressed="false">Pick this look</button></div></div></article>`).join('')}</div>
<div id="armtiers"></div>
<textarea rows="2" data-note="armour" placeholder="Anything about the ${esc(c.name)} set's look (optional)" aria-label="Note on the ${esc(c.name)} set's look" style="margin-top:12px"></textarea><span class="saved" data-sv="armour"></span>`;
  $$('.wcard[data-al]', box).forEach(a => { if (!GL.ok) return; const v = armourView($('canvas', a), c.id, el); VIEWS.push(v); v.show(a.dataset.al, 1); });
  if (c.id === 'spellsword') ssSetsWire(box);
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
const UI_STATE_T = { in: 'In the game now (old look)', next: 'To be built in your direction', own: 'Skyrim\'s own: stays', removed: 'Removed', keep: 'Kept as it is in your game (your note)', menu: 'Pick one of the two for this menu', pick3: 'Pick one of the three (your note)', pickx: 'Pick one of the crosshairs (your ask, Dec 3)', edge: 'Edge UI draws it now: ours to replace it (approve or note)' };
const RES = [['2560x1600', '16 / 10', '2560 x 1600 (16:10)'], ['1920x1080', '16 / 9', '1920 x 1080 (16:9)'], ['2560x1440', '16 / 9', '2560 x 1440 (16:9)'], ['3440x1440', '43 / 18', '3440 x 1440 (21:9)']];
let uRes = '2560x1600', uPlay = true;
function drawUI() {
  const el = $('section[data-s="ui"]');
  el.innerHTML = `<h2 class="sec">In-game UI</h2>
<p class="lead">Every screen of the mod, aiming for the perfect blend of Skyrim and Black Ops 3 Zombies, drawn over real stills from your own game. The direction you pick restyles every screen at once. Boxes fade in with a soft gradient (playing here on a loop; in the game they fade in now, fading out is next). Pick a resolution to see how each screen sits on it (fitting every screen shape in the game is still to do).</p>
<div class="uctl"><div class="chips" id="ures">${RES.map(([k, , n]) => `<button class="chip" data-res="${k}" aria-pressed="${k === uRes}">${n}</button>`).join('')}</div><label class="cmp"><input type="checkbox" id="uplay" checked> Play the fades</label></div>
<div class="chips" id="utabs">${[['direction', 'The direction'], ['screens', 'Every screen'], ['cursor', 'Cursor'], ['diary', 'Dear Diary']].map(([k, n]) => `<button class="chip" data-u="${k}" aria-pressed="${k === uTab}">${n}</button>`).join('')}</div>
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
  if (uTab === 'diary') { if (full || !$('.ddgrid', box)) drawDiary(); paintDiary(); return; }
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
${UI_STATE[x.id] === 'own' ? '' : ['menu', 'pick3', 'pickx'].includes(UI_STATE[x.id]) ? `<div class="row"><button class="btn pass" data-c="pick" aria-pressed="false">Use this one</button><button class="btn skip" data-c="change" aria-pressed="false">Change</button><span class="saved"></span></div>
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

// ---- Dear Diary Dark Mode, screen by screen (Dec 3: "skip Untarnished UI and just use Dear Diary Dark Mode but I want to choose which
// screens so add this to the workshop for me to choose which screens and UI are available for me to switch out my mods"; the look: "the
// dear diary dark for selected UI and screens"). Each of the mod's own install choices (its fomod, read from the .7z he downloaded, 1.1.1
// warm text), with its own pictures of the Dear Diary screen and of the standard one it replaces. His picks: the 'dddm' collection.
const DD_IMG = { bookmenu: '26841d72e3a663f175c9f5bbfffb1906', compass_beige: '588892fb122b858d131ed6e8c8a50581', compass_white: '022fa3f29f491bc105c379dd18d09546', compassmarkerart: '730a511bcf8a805c79501261b9763110', configpanel: '352429af4922acb8f15a7da4e938400d', console_mic: '703eb515a9502dafe4c5ab6c35a4c4f6', console_vanilla: 'ea9c1394d7d72197bc3bf8ca88b4453e', cursor: 'ef3c4edffea1b0bb08f3cb9d440552a2', dialoguemenu: 'f33a83102b527f3663adbf279eb6d5a9', favorites_extended: 'ead9822044f92b73c3ef68f6d83e6e31', favorites_normal: '1659f230b466ced6a1c8df5c5055667a', font_eng: '597c5cf6135947086ddf610104f37ef3', hudmenu: 'c7b1cc383200aeb3b9ca87d775c13137', inventory: '0974fb303c9c09705db38fca37c94b74', levelupmenu: '164bf3daf47b6deb0f15c9c71c855394', loadingmenu: '955cd228f7235dfe94fc6552c7ee66f4', loadingspinner: '7fd2dbe88ba6ff58aa2dc2148eb5ba02', lockpickingmenu: '0b85a6541899b647b5b458c8e37c1ddb', lootmenu_ee: '381df076e34f8aed1dda452cd56116a3', lootmenu_re: 'ec62edb70856ba8044db037986b5ee29', mapcompassmarkerart: 'c3db530e458fe11e06b2612781414e6d', mapmarkerart: 'a2b16404b1fb3f28a4aebfb47c62a258', mapmenu: '85058742284936191368688c0fed7970', messagebox: 'd581ef2cb48233f1ff61159add3b0d74', questjournal: '44304377336d9c995f60469cf81de8d3', showstats: 'ab30e2b4a07148a877a22f4bd6f7ef05', sleepwaitmenu: '8231ed67a48354677203b8c9f9ecc251', startmenu_cut: 'edc33e6795ad7966c56789af2658b775', startmenu_full: '475c7c2a2e67a58673ff6b2f98647b63', statsmenu: '1bb73b1b4115440076e669f3492adec7', statsmenu_extui: 'd5ee50ca79a7317a4b9af5b321a65bfa', trainingmenu: '8a6f7ee1a10a75ec0e5fc1b10328d608', tutorialmenu: '762d6047979fe01460ef9d43ef0bcfe5', tweenmenu: '34e68e81692cf3ceb87ce5dfcb68c127', wallpaper: '619f41d845653d35232a2a897feadcb3', wheelmenu: 'df08124c33c6d3b17911bc5c37268b8d',
  no_bookmenu: '5c0c5301d182ce6c32bd9806364cd020', no_compass: 'a89cfc12968a1058178268d409f380b5', no_compassmarkerart: 'c2bb2cab41a4cd989ae47cdacdb659e3', no_configpanel: '2de909356dfc20320fb29a27710c30f1', no_cursor: '29a914c65e4ade4102e409958aa9d056', no_dialoguemenu: '697de32ed72eb0f636cb14301b88a779', no_favorites_normal: 'a99d29cfe70a8782f25c965513ff7bff', no_font_eng: '4222296b74d4cc37d683e84d26bb4892', no_hudmenu: '6b3075ec9ef0fbce355a7dad775c5460', no_inventory: '0188a69b0089ab5d734bf7b97c4db519', no_levelupmenu: '445e3f74ad5675cff8ce15016d9c1006', no_loadingmenu: 'fb9afc61a2df296090b76b3d509323a1', no_loadingspinner: '701abd8ca00a0ac55ce51f48c79e0e36', no_lockpickingmenu: '7d6160bba83b7d4a84dbf452ff14a366', no_lootmenu: '84879c25f63540afec9482c3155c3e06', no_mapmenu: 'e2c03ececa0983def64cb0d73070667c', no_messagebox: '8d0a15b7a6009f9d2e66486a456ad823', no_questjournal: '30b0676984eb019ebbff6cc663cfcfb2', no_showstats: '261e65d4aa4eef97c4e81f70300f8701', no_sleepwaitmenu: '4779017b887bbf911ba782592c247b74', no_startmenu: 'e912f51ef22f619fb5310ab90b5f11d3', no_statsmenu: '01da5f37f30d429cb717569169170918', no_trainingmenu: '312d51ae5926f14bfe4df0ebebe58780', no_tutorialmenu: '162801ea37019eef37bcd1b6f3dd2b2b', no_tweenmenu: '4bc76c8d708bb1a9417ebc2af1192338', no_wallpaper: 'e416d194235dc4c1be4a949a9506caab', no_wheelmenu: '36e3462ad134a7c1c5c717ddd56cf863' };
const ddUrl = k => DD_IMG[k] ? '/_blob/' + DD_IMG[k] : '';
// [id, group, name, what it does (Dear Diary's own words, shortened), [[option key, label, picture]], picture of the standard one,
//  what in our mod meets it ('' none), what it needs that isn't Dear Diary ('' nothing)]
const DD_SCREENS = [
  ['journal', 'menus', 'Journal, stats and system pages', 'Skyrim\'s journal (quests, stats, the system page) in Dear Diary\'s dark paper. Fixes the flashing save list; the quicksave button is removed.', [['yes', 'Use Dear Diary', 'questjournal']], 'no_questjournal',
    'Our mod draws in the journal too: the party window and the mod\'s settings open over it, and our quests list first. Dear Diary would be the page they sit on.', ''],
  ['inventory', 'menus', 'Inventory, magic, crafting, trading and gifts', 'One look for all of Skyrim\'s item lists: inventory, magic, the forge and tables, shops, gifts. Works with Survival Mode (it\'s in your game). Dear Diary offers it for 16:9, 21:9 and 32:9; your laptop screen is 16:10, so the 16:9 one.', [['yes', 'Use Dear Diary (16:9)', 'inventory']], 'no_inventory',
    'pick:inv', ''],
  ['favorites', 'menus', 'Favourites', 'The favourites list, faster to scroll. Two sizes: the normal one, or full height.', [['normal', 'Dear Diary: normal size', 'favorites_normal'], ['extended', 'Dear Diary: full height', 'favorites_extended']], 'no_favorites_normal', '', ''],
  ['map', 'menus', 'World map', 'The map\'s frame and buttons in dark paper; marker size and the player marker can be changed in its settings file.', [['yes', 'Use Dear Diary', 'mapmenu']], 'no_mapmenu',
    'Our mod cleans up the map and draws its own panel on it (built Dec 3). Dear Diary would restyle the frame round them.', ''],
  ['stats', 'menus', 'Skills', 'The skills screen (the constellations stay). The second version is for the Extended UI mod.', [['normal', 'Use Dear Diary', 'statsmenu'], ['extui', 'Dear Diary for Extended UI', 'statsmenu_extui']], 'no_statsmenu',
    'Our mod draws its own frame round the skills screen. Dear Diary\'s would be under ours, so the two would need fitting together.', 'The Extended UI version needs the Extended UI mod, which I didn\'t find in your game.'],
  ['levelup', 'menus', 'Level up', 'The level-up window (health, magicka, stamina), made to match Dear Diary\'s skills screen.', [['yes', 'Use Dear Diary', 'levelupmenu']], 'no_levelupmenu', '', ''],
  ['tween', 'menus', 'Tab menu', 'The four-way menu you open with Tab.', [['yes', 'Use Dear Diary', 'tweenmenu']], 'no_tweenmenu', 'pick:tab', ''],
  ['sleepwait', 'menus', 'Sleep and wait', 'The sleep/wait window; the longest you can sleep or wait can be changed.', [['yes', 'Use Dear Diary', 'sleepwaitmenu']], 'no_sleepwaitmenu',
    'Our mod closes Skyrim\'s sleep/wait window at times for its own rest between nights, so Dear Diary\'s would show only when ours doesn\'t.', ''],
  ['messagebox', 'menus', 'Message boxes', 'Every yes/no box, with better controller and keyboard control.', [['yes', 'Use Dear Diary', 'messagebox']], 'no_messagebox', 'pick:msg', ''],
  ['dialogue', 'menus', 'Talking to people', 'The dialogue list, numbered topics (from Convenient Dialogue; that mod isn\'t needed).', [['yes', 'Use Dear Diary', 'dialoguemenu']], 'no_dialoguemenu', '', ''],
  ['training', 'menus', 'Training', 'The trainer\'s window.', [['yes', 'Use Dear Diary', 'trainingmenu']], 'no_trainingmenu', '', ''],
  ['book', 'menus', 'Books', 'The book frame; it can also hide the book\'s buttons entirely.', [['yes', 'Use Dear Diary', 'bookmenu']], 'no_bookmenu', 'The Codex is our own and closes Skyrim\'s book window, so it isn\'t affected.', ''],
  ['lockpick', 'menus', 'Lockpicking', 'The lockpicking screen\'s text and buttons; can hide them entirely.', [['yes', 'Use Dear Diary', 'lockpickingmenu']], 'no_lockpickingmenu', '', ''],
  ['tutorial', 'menus', 'Tutorial pop-ups', 'Skyrim\'s help windows.', [['yes', 'Use Dear Diary', 'tutorialmenu']], 'no_tutorialmenu', '', ''],
  ['mcm', 'menus', 'Mod settings (MCM)', 'SkyUI\'s mod settings menu, wider, with more mods in its list.', [['yes', 'Use Dear Diary', 'configpanel']], 'no_configpanel', '', ''],
  ['hud', 'hud', 'HUD (bars, compass, crosshair)', 'Skyrim\'s own HUD pieces restyled: the health/magicka/stamina bars, the compass and the rest of SkyHUD.', [['yes', 'Use Dear Diary', 'hudmenu']], 'no_hudmenu',
    'Our night HUD draws on top of the game, and TrueHUD draws enemy bars; Dear Diary restyles Skyrim\'s own pieces under them. Your stat-bar pick in Every screen is also about these bars.', 'Needs SkyHUD. Your game has SkyHUD\'s settings file, but I couldn\'t find its menu file loose; I\'ll check before installing.'],
  ['compassov', 'hud', 'Compass Navigation Overhaul\'s compass', 'Dear Diary\'s look for that mod\'s compass, with beige or white markers.', [['beige', 'Beige markers', 'compass_beige'], ['white', 'White markers', 'compass_white']], 'no_compass', '', 'Needs Compass Navigation Overhaul, which I didn\'t find in your game.'],
  ['markers', 'hud', 'Map and compass markers', 'Beige markers for the map and the compass (and COMAP support).', [['both', 'Map and compass', 'mapcompassmarkerart'], ['map', 'Map only', 'mapmarkerart'], ['compass', 'Compass only', 'compassmarkerart']], 'no_compassmarkerart', '', ''],
  ['loot', 'hud', 'Quick loot', 'The look-to-loot window.', [['ee', 'For QuickLoot EE', 'lootmenu_ee'], ['re', 'For QuickLoot RE', 'lootmenu_re']], 'no_lootmenu', '', 'Needs QuickLoot EE or RE. Your game has a loot window file but I didn\'t find either QuickLoot plugin.'],
  ['sheet', 'hud', 'Character sheet', 'The Skyrim Character Sheet mod\'s window.', [['yes', 'Use Dear Diary', 'showstats']], 'no_showstats', '', 'Needs Skyrim Character Sheet. Its window file is in your game.'],
  ['wheel', 'hud', 'Wheel menu', 'The wheel menu some mods use (UIExtensions).', [['yes', 'Use Dear Diary', 'wheelmenu']], 'no_wheelmenu', '', 'Needs UIExtensions, which I didn\'t find in your game.'],
  ['start', 'start', 'Main menu frame', 'Skyrim\'s main menu with the logo, smoke and spare buttons removed; or a version that keeps Creation Club (your game is the Anniversary Edition, so the AE one).', [['clean', 'Clean', 'startmenu_cut'], ['cc', 'With Creation Club (AE)', 'startmenu_full']], 'no_startmenu',
    'Our mod draws its own main menu over Skyrim\'s, so Dear Diary\'s would only show where Skyrim\'s comes through.', ''],
  ['wallpaper', 'start', 'Main menu background', 'An old-map background for the main menu (from Immersive Old Map). Made for 16:9 screens; yours is 16:10.', [['yes', 'Use the old map', 'wallpaper']], 'no_wallpaper', 'Our own main menu draws over this too.', ''],
  ['loading', 'start', 'Loading screens', 'The loading screen\'s frame; can show the time and hide the 3D model.', [['yes', 'Use Dear Diary', 'loadingmenu']], 'no_loadingmenu', 'Our mod draws its own loading screens over Skyrim\'s.', ''],
  ['spinner', 'start', 'Remove the loading spinner', 'Removes the little spinner that sometimes stays in the bottom-right corner after the game starts.', [['yes', 'Remove it', 'loadingspinner']], 'no_loadingspinner', '', ''],
  ['cursor', 'extra', 'Cursor', 'Dear Diary\'s own cursor, glowing (animated) or still.', [['animated', 'Animated glow', 'cursor'], ['static', 'Still', 'cursor']], 'no_cursor', 'pick:cursor', ''],
  ['font', 'extra', 'Font', 'Friz Quadrata for the menus and Consolas for the console (English).', [['eng', 'Use the fonts', 'font_eng']], 'no_font_eng', 'Our own screens keep their own type.', ''],
  ['sounds', 'extra', 'Menu sounds', 'New menu sounds, “dark fantasy style” (no picture in the mod).', [['yes', 'Use the sounds', '']], '', '', ''],
  ['console', 'extra', 'Console', 'A cleaner console that runs at 60 FPS; the second is for More Informative Console.', [['vanilla', '60 FPS console', 'console_vanilla'], ['mic', 'For More Informative Console', 'console_mic']], '', '', 'The second needs More Informative Console, which I didn\'t find in your game.'],
];
const DD_GROUPS = [['all', 'Everything'], ['menus', 'Menus'], ['hud', 'HUD and markers'], ['start', 'Main menu and loading'], ['extra', 'Cursor, font, sounds, console']];
let ddFilter = 'all';
function ddClash(c) {   // what in our mod meets it; 'pick:' ones read his own picks
  if (!c.startsWith('pick:')) return c;
  const k = c.slice(5), pk = id => (DB.get('uiscreens', id) || {}).choice === 'pick';
  if (k === 'inv') { const mine = pk('inv_new') ? 'our remade inventory' : pk('inv_re') ? 'our recoloured inventory' : '';
    return `In Every screen you ${mine ? `picked ${mine}` : 'are choosing between our recoloured and remade inventory'}${pk('mag_new') ? ' and our remade magic menu' : pk('mag_re') ? ' and our recoloured magic menu' : ''}. Pick Dear Diary here and that's used instead.`; }
  if (k === 'tab') { const mine = pk('tab_new') ? 'our remade Tab menu (the medallions)' : pk('tab_re') ? 'our recoloured Tab menu' : '';
    return `In Every screen you ${mine ? `picked ${mine}` : 'are choosing between our recoloured and remade Tab menu'}. Pick Dear Diary here and it's used instead.`; }
  if (k === 'msg') return 'Message boxes are on the list to be built in your direction (Every screen). Dear Diary\'s would be used in their place.';
  if (k === 'cursor') { const p = (DB.get('uicursor', 'pick') || {}).pick, c2 = CURSORS.find(x => x.id === p);
    return `Skyrim has one cursor: ${c2 ? `you picked ${c2.name} in the Cursor tab` : 'the Cursor tab has our own'}. Pick Dear Diary's and it's used instead.`; }
  return '';
}
function drawDiary() {
  const box = $('#ubody');
  box.innerHTML = `<p class="hint">Dear Diary Dark Mode (1.1.1, warm text), the file you downloaded, screen by screen. Each card shows Dear Diary's own pictures: its version, then the standard Skyrim/SkyUI one it replaces. Pick a version or Keep as it is; anything you leave unpicked stays as it is. Click a picture to see it full width.</p>
<p class="hint"><b>Installed Dec 3, 23:00:</b> your picks as they stand here (quick loot and the main menu frame kept ours - your answers). Change a pick and the next build puts it in.</p>
<div class="chips" id="ddfil">${DD_GROUPS.map(([g, n]) => `<button class="chip" data-g="${g}" aria-pressed="${g === ddFilter}">${esc(n)} (${g === 'all' ? DD_SCREENS.length : DD_SCREENS.filter(s => s[1] === g).length})</button>`).join('')}</div>
<div class="ddgrid">${DD_SCREENS.map(([id, g, name, what, opts, std, clash, needs]) => `<article class="ucard ddcard" data-id="${id}" data-g="${g}">
<div class="ddpair">${opts[0][2] ? `<figure><img class="ddimg" data-dimg alt="Dear Diary: ${esc(name)}" loading="lazy" src="${ddUrl(opts[0][2])}"><figcaption>Dear Diary</figcaption></figure>` : '<figure class="noimg"><span>No picture in the mod</span><figcaption>Dear Diary</figcaption></figure>'}${std ? `<figure><img class="ddimg" alt="Standard: ${esc(name)}" loading="lazy" src="${ddUrl(std)}"><figcaption>Standard</figcaption></figure>` : ''}</div>
<div class="wb"><h4>${esc(name)}</h4><p>${esc(what)}</p>${clash ? `<p class="ddnote" data-clash="${esc(clash)}"><b>Our mod:</b> <span></span></p>` : ''}${needs ? `<p class="ddnote need"><b>Needs:</b> ${esc(needs)}</p>` : ''}
<div class="row ddopts">${opts.map(([k, l, img]) => `<button class="btn pass" data-pick="${k}" data-img="${img}" aria-pressed="false">${esc(l)}</button>`).join('')}<button class="btn skip" data-pick="keep" aria-pressed="false">Keep as it is</button><span class="saved"></span></div>
<textarea rows="1" placeholder="Anything about this one (optional)" aria-label="Note on ${esc(name)}"></textarea></div></article>`).join('')}</div>
<div class="status-line" id="ddsum"></div>
<textarea rows="2" id="ddnote" placeholder="Anything about Dear Diary as a whole (optional)" aria-label="Note on Dear Diary Dark Mode" style="margin-top:12px"></textarea><span class="saved" id="ddsaved"></span>`;
  box.onclick = async e => {
    const f = e.target.closest('#ddfil .chip'); if (f) { ddFilter = f.dataset.g; $$('#ddfil .chip').forEach(c => c.setAttribute('aria-pressed', String(c === f))); paintDiary(); return; }
    const im = e.target.closest('img.ddimg'); if (im) { const z = $('#uzoom .zin'); z.innerHTML = ''; const big = document.createElement('img'); big.src = im.src; big.alt = im.alt; big.className = 'ddbig'; z.appendChild(big); $('#uzoom').hidden = false; return; }
    const b = e.target.closest('button[data-pick]'); if (!b) return; const card = b.closest('.ddcard'), prev = DB.get('dddm', card.dataset.id) || {};
    await saveTo('dddm', card.dataset.id, { pick: prev.pick === b.dataset.pick ? '' : b.dataset.pick, note: $('textarea', card).value.slice(0, 2000) }, $('.saved', card)); paintDiary();
  };
  box.onchange = async e => {
    if (e.target.id === 'ddnote') { await saveTo('dddm', '_all', { pick: '', note: e.target.value.slice(0, 2000) }, $('#ddsaved')); return; }
    if (e.target.tagName !== 'TEXTAREA') return; const card = e.target.closest('.ddcard'), prev = DB.get('dddm', card.dataset.id) || {};
    await saveTo('dddm', card.dataset.id, { pick: prev.pick || '', note: e.target.value.slice(0, 2000) }, $('.saved', card));
  };
}
function paintDiary() {
  const box = $('#ubody'); if (!box || uTab !== 'diary') return;
  let dd = 0, keep = 0;
  $$('.ddcard', box).forEach(card => {
    const p = DB.get('dddm', card.dataset.id) || {};
    card.hidden = ddFilter !== 'all' && card.dataset.g !== ddFilter;
    $$('button[data-pick]', card).forEach(b => b.setAttribute('aria-pressed', String(p.pick === b.dataset.pick)));
    const on = $(`button[data-pick="${p.pick}"]`, card), img = on && on.dataset.img, first = $('img[data-dimg]', card);
    if (first && img && ddUrl(img) && first.getAttribute('src') !== ddUrl(img)) first.src = ddUrl(img);   // (the picked version's own picture)
    if (p.pick === 'keep') keep++; else if (p.pick) dd++;
    card.dataset.picked = String(!!p.pick && p.pick !== 'keep');
    const cl = $('[data-clash]', card); if (cl) $('span', cl).textContent = ddClash(cl.dataset.clash);
    const ta = $('textarea', card); if (ta && document.activeElement !== ta) ta.value = p.note || '';
  });
  $('#ddsum').textContent = `${DD_SCREENS.length} choices: ${dd} Dear Diary, ${keep} kept as they are, ${DD_SCREENS.length - dd - keep} not picked yet (stay as they are).`;
  const n = $('#ddnote'); if (n && document.activeElement !== n) n.value = (DB.get('dddm', '_all') || {}).note || '';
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
// (Dec 2: the brew drink's 3D bottle preview taken out - his pick: the altar's blessing instead of a bottle)
function drawSounds() {
  const el = $('section[data-s="sounds"]'), S = D.sfx || { folders: [] }, P = D.sfxprev || {};
  const sid = (f, i) => (f.id + '__' + i.file).replace(/\//g, '__');
  const tid = (f, i, t) => sid(f, i) + '~' + t.id;   // (Dec 1: was '#', which the database refuses in an id - nothing he marked saved)
  const mark = (f, i, t) => DB.get('sfxok', tid(f, i, t)) || {};
  const takesOf = (f, i) => ((P[f.id] || {}).takes || []).filter(t => t.file === i.file);
  let show = 'all';
  try { show = localStorage.getItem('sfxshow') || 'all'; } catch (e) { }
  const state = (f, i) => { const ts = takesOf(f, i), v = ts.map(t => mark(f, i, t).v); return i.own ? 'done' : !ts.length ? 'open' : v.includes('redo') ? 'redo' : v.every(x => x) ? 'done' : 'open'; };
  el.innerHTML = `<h2 class="sec">Sounds</h2>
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
<div class="ttl"><code>${esc(i.file)}</code>${i.loop ? '<span class="pill st-ready">Loop</span>' : ''}${(() => { const g = (D.sfxgame || {})[f.id + '/' + i.file]; return g === undefined ? '' : g === 'skip' ? '<span class="pill" title="Left out of the game - your pick (Dec 2): the dead\'s footsteps are their own mods\', and the bottle drink is gone for the altar\'s blessing">Not in the game (your pick)</span>' : g ? '<span class="pill st-done" title="Its Use takes play at its moment in the game">In the game</span>' : '<span class="pill st-building" title="Its Use takes are in the game files; its moment comes in a next build">In the files - moment next</span>'; })()}${takesOf(f, i).length > 1 ? `<button class="btn sm" data-allk="${esc(sid(f, i))}">Use all takes</button>` : ''}</div>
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

// ================================================================ NIGHTS: (Noah, Dec 5: "List every night and the enemies that come with
// them include special nights too all of it so I can see the lineup"; "make sure it includes a model preview of the enemy and list what
// it does and what its attacks do, their full stats essentially") - lineup.py: the game's own rules, each enemy read in the game
function drawNights() {
  const el = $('section[data-s="nights"]'), L = D.lineup; if (!L) { el.innerHTML = '<h2 class="sec">Nights &amp; enemies</h2><p class="lead">Not built yet.</p>'; return; }
  const F = Object.fromEntries(L.foes.map(f => [f.id, f])), nm = id => F[id] ? F[id].name : id;
  const chip = (id, cls = '', extra = '') => `<a class="fchip ${cls}" href="#nights" data-foe="${esc(id)}">${esc(nm(id))}${extra}</a>`;
  const pct = x => `${Math.round(x * 100)}%`;
  const bossCell = n => !n.boss ? '' : n.boss.kind === 'kept' ? `<div class="fchips">${n.boss.rows.map(r => chip(r, 'boss')).join('')}</div><div class="nalso">one of these four, in turn by save</div>` : `<div class="fchips">${n.boss.rows.map(r => chip(r, 'boss')).join('')}</div>`;
  const rows = L.nights.map(n => `<tr class="${n.hound ? 'hound' : ''} ${n.boss ? 'bossn' : ''}"><td><span class="nn">${n.n}</span>${n.hound ? '<span class="nk">Hound night</span>' : ''}${n.boss ? '<span class="nk" style="color:var(--ember)">Boss night</span>' : ''}</td>
<td class="nums"><b>${n.waves}</b> waves<br>${n.sizes.join(' &middot; ')}<br><b>${n.total}</b> in all</td>
<td class="nums"><b>${n.hp}</b> health<br>speed <b>${n.speed}</b><br>blows ${n.early}%</td>
<td><div class="fchips">${n.pool.map(p => chip(p.id, n.new.includes(p.id) ? 'new' : '', `<small>${p.share}%</small>`)).join('')}</div></td>
<td>${bossCell(n)}${!n.hound && !n.boss ? `<div class="nalso">Mini-boss: 1 in 5</div>` : ''}${n.event ? `<div class="nalso">Event night: 1 in 8</div>` : ''}${n.themed ? `<div class="nalso">Themed waves: 1 in 6 from wave 3</div>` : ''}</td></tr>`).join('');
  const statsOf = f => {
    const c = f.cap, out = [];
    out.push([`x${f.hp.toFixed(2).replace(/\.?0+$/, '')}`, 'a zombie\'s health']);
    const hpAt = n => Math.round(L.nights[n - 1].hp * f.hp);
    if (!f.groups.includes('boss') && !f.groups.includes('priest') && !f.groups.includes('egg')) out.push([`${hpAt(10)} / ${hpAt(20)} / ${hpAt(30)}`, 'health, nights 10/20/30']);
    out.push([`x${f.speed.toFixed(2).replace(/\.?0+$/, '')}`, 'the night\'s speed']);
    if (c && c.scale) out.push([c.scale.toFixed(2), 'size']);
    if (c && c.race) out.push([c.race, 'race']);
    return out.map(([b, s]) => `<div><b>${esc(String(b))}</b><span>${esc(s)}</span></div>`).join('');
  };
  const capOf = f => {
    const c = f.cap; if (!c) return '<p class="nalso">Its own weapons, spells and attacks: being read in the game.</p>';
    const parts = [];
    if (c.hands && c.hands.length) parts.push(`<div><b>Weapons</b> ${c.hands.map(h => esc(`${h.name} (${h.hand}${h.damage != null ? `, ${h.damage} base damage, reach ${h.reach}, speed ${h.speed}` : ''})`)).join('; ')}</div>`);
    if (c.spells && c.spells.length) parts.push(`<div><b>Spells and abilities</b> ${c.spells.map(x => esc(x.name + (x.fx ? ' - ' + x.fx : ''))).join('; ')}</div>`);
    if (c.shouts && c.shouts.length) parts.push(`<div><b>Shouts</b> ${c.shouts.map(esc).join(', ')} (taken away from the night's dead)</div>`);
    const kd = (c.attacks || []).filter(a => a.knock > 0), pw = (c.attacks || []).filter(a => a.power);
    if (c.attacks && c.attacks.length) parts.push(`<div class="${kd.length ? 'knock' : ''}"><b>Its own attacks</b> ${c.attacks.length} (${pw.length} power attacks)${kd.length ? ` - <b>${kd.length} knock you down</b>: ${kd.map(a => esc(a.ev)).join(', ')}` : ', none knocks you down'}</div>`);
    return `<div class="fmoves">${parts.join('')}</div>${c.attacks && c.attacks.length ? `<details><summary>Every attack it has</summary><ul>${c.attacks.map(a => `<li>${esc(a.ev)}: damage x${a.dmg}${a.power ? ', power' : ''}${a.bash ? ', bash' : ''}${a.charge ? ', charge' : ''}${a.rot ? ', spinning' : ''}${a.knock > 0 ? `, <b>knock-down ${a.knock}</b>` : ''}${a.spell ? ', casts ' + esc(a.spell) : ''}</li>`).join('')}</ul></details>` : ''}`;
  };
  const card = f => `<article class="foe" id="foe-${esc(f.id)}" data-fid="${esc(f.id)}"><div class="fimg">${f.img ? `<img src="${esc(f.img)}" alt="${esc(f.name)} in the game" loading="lazy">` : 'Photo being taken in the game'}</div>
<div class="fbody"><h4>${esc(f.title || f.name)}${f.title && f.title !== f.name ? `<small>${esc(f.name)}</small>` : ''}<small>${esc(f.plugin.replace(/\.es[mp]$/, ''))}</small></h4>
<ul class="fwhere">${[...new Set(f.where)].map(w => `<li>${esc(w)}</li>`).join('')}</ul>
<div class="fstats">${statsOf(f)}</div>
<div class="fmoves">${f.moves.map(m => `<div class="${/KNOCK/.test(m.t) ? 'knock' : ''}"><b>${esc(m.n)}</b> ${esc(m.t)}</div>`).join('')}${f.bosskit ? `<div><b>The boss's moves</b> all of the boss moves below the table (Fire Breath, Rending Flurry, Wyrm Leap, Grave Slam, Grave Eruption, summons, enraged Ash Fall).</div>` : ''}${!f.groups.includes('boss') ? `<div><b>Its blows</b> ${esc(L.blow)}</div>` : ''}</div>
${capOf(f)}
<div class="fnote"><textarea rows="1" placeholder="What to change about it (optional)" aria-label="Note on ${esc(f.name)}"></textarea><span class="saved"></span></div></div></article>`;
  const shown = new Set();
  const groups = L.groups.map(g => { const list = L.foes.filter(f => f.groups[0] === g.id); list.forEach(f => shown.add(f.id));
    return list.length ? `<div class="ngroup" id="ng-${g.id}"><h3>${esc(g.name)}</h3><p>${esc(g.about)}</p></div><div class="foegrid">${list.map(card).join('')}</div>` : ''; }).join('');
  el.innerHTML = `<h2 class="sec">Nights &amp; enemies</h2>
<p class="lead">Every night from 1 to ${L.rules.last} and who comes with it, worked out from the game's own rules - then every enemy, photographed in the game, with what it does and its numbers read from it there. Hound nights are every ${L.rules.every}th from night ${L.rules.first}; the boss comes the same nights. Tap a name to jump to it.</p>
<nav class="jumpnav"><a href="#nights" data-j="nlist">Night by night</a><a href="#nights" data-j="nknock">Your note: the knockdowns and wind blasts</a>${L.groups.map(g => `<a href="#nights" data-j="ng-${g.id}">${esc(g.name)}</a>`).join('')}<a href="#nights" data-j="nbosskit">The boss's moves</a></nav>
${L.answer ? `<div class="callout" id="nknock"><h3>Your note: the knockdowns and wind blasts</h3>${L.answer.map(t => `<p>${esc(t)}</p>`).join('')}</div>` : ''}
<div class="ngroup" id="nlist"><h3>Night by night</h3><p>Waves are solo (each friend in co-op brings half again). Health is a plain zombie's; every enemy's own is a multiple of it (its card). "Blows" is how hard the dead hit on that night next to full. NEW marks the night something first rises.</p></div>
<div class="tablewrap"><table class="ntable"><thead><tr><th>Night</th><th>Waves</th><th>The dead</th><th>Who rises (share of the night)</th><th>Boss, and what else can come</th></tr></thead><tbody>${rows}</tbody></table></div>
<p class="nalso">Past night ${L.rules.last} it goes on the same way: waves stay at 8, each night's first wave 5 bigger, health 8% more a night, the bosses in turn every 5th night.</p>
${groups}
<div class="ngroup" id="nbosskit"><h3>The boss's moves</h3><p>Every boss night's boss - night 5's kept mini-boss included - fights with these, on top of its own swings. A dragon flies as Skyrim flies it: no leap, no stepping through the earth.</p></div>
<div class="foe" style="grid-template-columns:1fr"><div class="fbody"><div class="fmoves">${L.bosskit.map(m => `<div><b>${esc(m.n)}</b> ${esc(m.t)}</div>`).join('')}</div></div></div>`;
  el.onclick = e => {
    const j = e.target.closest('[data-j]'); if (j) { e.preventDefault(); const t = $('#' + j.dataset.j); if (t) t.scrollIntoView({ behavior: 'smooth', block: 'start' }); return; }
    const c = e.target.closest('[data-foe]'); if (c) { e.preventDefault(); const t = $('#foe-' + CSS.escape(c.dataset.foe)); if (t) { t.scrollIntoView({ behavior: 'smooth', block: 'center' }); t.animate([{ outline: '2px solid var(--ember)' }, { outline: '2px solid transparent' }], 1600); } }
  };
  el.onchange = async e => { if (e.target.tagName !== 'TEXTAREA') return; const card = e.target.closest('[data-fid]'); await saveTo('foenote', card.dataset.fid, { note: e.target.value.slice(0, 2000) }, $('.saved', card)); };
  paintNights();
}
function paintNights() {
  if (!drawn.nights) return;
  $$('[data-fid]').forEach(card => { const p = DB.get('foenote', card.dataset.fid) || {}; const ta = $('textarea', card); if (ta && document.activeElement !== ta) ta.value = p.note || ''; });
}


// ================================================================ SPELLS & ABILITIES (Noah, Dec 6: "make a new tab ... titled Spells & Abilities to show all of
// them including the casting animations" - each filmed in the game: a flat open place, one of the dead, a close camera, nothing in the way)
let sabFilter = 'all';
function drawSpellsAb() {
  const el = $('section[data-s="spells"]'), S = D.sab;
  if (!S) { el.innerHTML = '<h2 class="sec">Spells &amp; Abilities</h2><p class="hint">Nothing yet.</p>'; return; }
  const all = S.groups.flatMap(g => g.items), filmed = all.filter(i => i.clip).length;
  el.innerHTML = `<h2 class="sec">Spells &amp; Abilities</h2>
<p class="lead">Every spell, weapon move, relic, Tablet weapon, wonder, flask and casting animation, each as a clip filmed in the game. ${esc(S.rig)}</p>
<p class="hint"><b>${filmed}</b> of ${all.length} filmed so far. The rest show where they stand. Keep or Redo each clip, with a note on what to change.</p>
<div class="chips" id="sabchips">${[['all', 'All'], ...S.groups.map(g => [g.id, g.title])].map(([id, t]) => `<button class="chip" data-sabg="${id}" aria-pressed="${id === sabFilter}">${esc(t)}</button>`).join('')}</div>
<div id="sabbody">${S.groups.map(g => `<section class="sabg" data-g="${g.id}"><h3 class="sub">${esc(g.title)}</h3><p class="hint">${esc(g.about)}</p>
${[...new Set(g.items.map(i => i.grp))].map(gr => `<h4 style="margin:16px 0 8px">${esc(gr)}</h4><div class="sabgrid two">${g.items.filter(i => i.grp === gr).map(i => `<article class="cat sab" data-sab="${esc(i.id)}">
${i.clip ? `<div class="sabviews">${(i.clips || [['far', i.clip]]).map(([k, u]) => `<figure><video muted loop playsinline preload="none" data-src="${esc(u)}" aria-label="${esc(i.name)} in the game, ${k === 'close' ? 'close up' : 'far view'}"></video><figcaption>${k === 'close' ? 'Close up' : 'Far view'}</figcaption></figure>`).join('')}</div>` : `<div class="sabwait" data-st="${esc(i.status)}"><span>${esc(S.status[i.status] || '')}</span></div>`}
<div class="sabtx"><b>${esc(i.name)}</b>${i.was ? ` <span class="muted">(was ${esc(i.was)})</span>` : ''}<div class="muted" style="font-size:12px">${esc(i.sub)}</div>${i.what ? `<p style="font-size:13px;margin:4px 0 0">${esc(i.what)}</p>` : ''}${i.check ? `<p style="font-size:12px;margin:4px 0 0;color:#e8703f"><b>My check:</b> ${esc(i.check)}</p>` : ''}</div>
<details class="refwrap"><summary>Reference images</summary>${refBox(i.id, i.name)}</details>
${i.clip ? `<div class="marks"><button class="btn neutral" data-sk="keep" aria-pressed="false">Keep</button><button class="btn neutral" data-sk="redo" aria-pressed="false">Redo</button></div><textarea rows="1" placeholder="What to change (optional)" aria-label="Note on ${esc(i.name)}"></textarea><span class="saved"></span>` : ''}
</article>`).join('')}</div>`).join('')}</section>`).join('')}</div>`;
  const paintFilter = () => { $$('#sabchips .chip').forEach(c => c.setAttribute('aria-pressed', String(c.dataset.sabg === sabFilter))); $$('.sabg', el).forEach(s => s.hidden = sabFilter !== 'all' && s.dataset.g !== sabFilter); };
  $('#sabchips').addEventListener('click', e => { const c = e.target.closest('[data-sabg]'); if (!c) return; sabFilter = c.dataset.sabg; paintFilter(); });
  paintFilter();
  wireRefs(el);
  // the clips play only while on screen (and load only then)
  const io = 'IntersectionObserver' in window ? new IntersectionObserver(es => es.forEach(en => { const v = en.target;
    if (en.isIntersecting) { if (!v.src) v.src = v.dataset.src; v.play().catch(() => {}); } else v.pause(); }), { rootMargin: '200px' }) : null;
  $$('video[data-src]', el).forEach(v => { if (io) io.observe(v); else { v.src = v.dataset.src; v.controls = true; } });
  $$('.sab', el).forEach(box => { if (!$('textarea', box)) return;
    const id = box.dataset.sab; let cur = {};
    try { cur = DB.get('sab', id) || {}; } catch (er) {}
    const paint = () => $$('button[data-sk]', box).forEach(b => b.setAttribute('aria-pressed', String(cur.pick === b.dataset.sk)));
    paint(); $('textarea', box).value = cur.note || '';
    const save = () => saveTo('sab', id, cur, $('.saved', box));
    box.addEventListener('click', e => { const b = e.target.closest('button[data-sk]'); if (!b) return; cur = { ...(DB.get('sab', id) || cur), pick: cur.pick === b.dataset.sk ? '' : b.dataset.sk }; paint(); save(); });
    $('textarea', box).addEventListener('change', () => { cur = { ...cur, note: $('textarea', box).value.slice(0, 2000) }; save(); }); });
}

// ================================================================ RULES: his build rules and quality standards (CLAUDE.md, the sheet every build follows)
function drawRules() {
  const el = $('section[data-s="rules"]');
  const md = D.rules || '';
  const inline = t => esc(t).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/`(.+?)`/g, '<code>$1</code>').replace(/(https:\/\/claude\.ai\/[^\s<]+)/g, '<a href="$1">$1</a>');
  const out = []; let list = null, para = [];
  const flush = () => { if (para.length) { out.push(`<p>${inline(para.join(' '))}</p>`); para = []; } if (list) { out.push(`<ul>${list.map(x => `<li>${inline(x)}</li>`).join('')}</ul>`); list = null; } };
  for (const raw of md.split('\n')) {
    const line = raw.replace(/\s+$/, '');
    if (/^# /.test(line)) { flush(); out.push(`<h2 class="sec">${inline(line.slice(2))}</h2>`); }
    else if (/^## /.test(line)) { flush(); out.push(`<h3 class="sub">${inline(line.slice(3))}</h3>`); }
    else if (/^- /.test(line)) { if (para.length) flush(); (list = list || []).push(line.slice(2)); }
    else if (/^\s+\S/.test(line) && list) list[list.length - 1] += ' ' + line.trim();
    else if (!line.trim()) flush();
    else { if (list) flush(); para.push(line.trim()); }
  }
  flush();
  el.innerHTML = `<div class="rulesheet" style="max-width:860px">${out.join('')}</div>`;
}

// ================================================================ EFFECT REFERENCES (Noah, Dec 7: "I want to give you a reference for each weapon effect
// style ... list all of the different effects for me to add an image as reference for you to use when making them") one box per effect -
// his pictures and a note - shared with the same effect's card on Spells & Abilities
function refBox(id, name) {
  const v = DB.get('refs', id) || {};
  const draft = (D.refdrafts || {})[id];
  const dr = draft ? `<figure class="refdraft"><img src="${esc(draft)}" alt="Our model for ${esc(name)} beside your reference" loading="lazy"><figcaption>Our model, first draft beside your reference (the model only: its flames, glows and particles are its look, added on top). Tell me what to change in the box below.</figcaption></figure>` : '';
  return `<div class="refbox" data-ref="${esc(id)}">${dr}<div class="refimgs">${(v.media || []).map((m, k) => `<figure><img src="${esc(m.url)}" alt="Reference for ${esc(name)}: ${esc(m.name || '')}" loading="lazy"><button class="x" data-unref="${k}" aria-label="Remove this reference">&times;</button></figure>`).join('')}</div>
<label class="btn sm refadd">Add reference image<input type="file" accept="image/*,video/*" multiple hidden></label><span class="up muted" style="font-size:12px"></span>
<textarea rows="1" placeholder="What to take from it (optional)" aria-label="Reference note for ${esc(name)}">${esc(v.note || '')}</textarea><span class="saved"></span></div>`;
}
function wireRefs(root) {
  root.addEventListener('change', async e => {
    const box = e.target.closest('.refbox'); if (!box) return;
    const id = box.dataset.ref, prev = DB.get('refs', id) || {};
    if (e.target.type === 'file') {
      const files = [...e.target.files]; e.target.value = ''; const up = $('.up', box);
      const a = await assetsReady; if (!a) { up.textContent = 'Adding pictures works when this page is opened in Claude.'; return; }
      const added = [];
      for (const f of files) {
        if (f.size > 20 * 1024 * 1024) { up.textContent = `${f.name} is over 20 MB.`; continue; }
        up.textContent = `Adding ${f.name}...`;
        try { const r = await a.upload(f); added.push({ id: r.id, url: r.url, name: f.name.slice(0, 120) }); up.textContent = ''; }
        catch (er) { up.textContent = er && er.code === 'not_granted' ? 'You can view this page but not add to it.' : `${f.name} didn't upload. Try again.`; }
      }
      if (added.length) { await saveTo('refs', id, Object.assign({}, prev, { media: (prev.media || []).concat(added).slice(0, 12) }), $('.saved', box)); paintRefs(); }
    } else if (e.target.tagName === 'TEXTAREA') {
      await saveTo('refs', id, Object.assign({}, prev, { note: e.target.value.slice(0, 2000) }), $('.saved', box));
    }
  });
  root.addEventListener('click', async e => {
    const b = e.target.closest('button[data-unref]'); if (!b) return;
    const box = b.closest('.refbox'), id = box.dataset.ref, prev = DB.get('refs', id) || {}, media = (prev.media || []).slice(), gone = media.splice(+b.dataset.unref, 1)[0];
    await saveTo('refs', id, Object.assign({}, prev, { media }), $('.saved', box));
    const a = await assetsReady; if (a && gone && gone.id) { try { await a.delete(gone.id); } catch (er) {} }
    paintRefs();
  });
}
function paintRefs() {
  $$('.refbox').forEach(box => { const id = box.dataset.ref, v = DB.get('refs', id) || {};
    const imgs = $('.refimgs', box); const name = (box.closest('[data-name]') || {}).dataset ? box.closest('[data-name]').dataset.name : '';
    imgs.innerHTML = (v.media || []).map((m, k) => `<figure><img src="${esc(m.url)}" alt="Reference: ${esc(m.name || '')}" loading="lazy"><button class="x" data-unref="${k}" aria-label="Remove this reference">&times;</button></figure>`).join('');
    const ta = $('textarea', box); if (ta && document.activeElement !== ta) ta.value = v.note || ''; });
}
function drawRefs() {
  const box = $('#wbody'), S = D.sab; if (!S) return;
  const groups = S.groups.filter(g => g.id !== 'spells' && g.id !== 'casting');
  const n = groups.reduce((a, g) => a + g.items.length, 0);
  box.innerHTML = `<p class="hint">Every weapon effect, ${n} in all: add a picture (or a short clip) of the style you want for each, and a note on what to take from it. I build each effect from your reference, under the rules on the Rules tab. The same box is on its card in Spells &amp; Abilities.</p>
${groups.map(g => `<h3 class="sub">${esc(g.title)}</h3>${[...new Set(g.items.map(i => i.grp))].map(gr => `<h4 style="margin:14px 0 8px">${esc(gr)}</h4><div class="refgrid">${g.items.filter(i => i.grp === gr).map(i => `<article class="cat refcard" data-name="${esc(i.name)}" style="padding:10px"><b>${esc(i.name)}</b>${i.sub ? `<div class="muted" style="font-size:12px">${esc(i.sub)}</div>` : ''}${i.what ? `<p style="font-size:13px;margin:4px 0 8px">${esc(i.what)}</p>` : ''}${refBox(i.id, i.name)}</article>`).join('')}</div>`).join('')}`).join('')}`;
  if (!box.dataset.refwired) { wireRefs(box); box.dataset.refwired = '1'; }
}
DB.watch('refs', paintRefs);
const DRAW = { now: drawNow, systems: drawSystems, nights: drawNights, weapons: drawWeapons, spells: drawSpellsAb, ui: drawUI, sounds: drawSounds, lore: drawLore, release: drawRelease, history: drawHistory, rules: drawRules };
// (everything marked anywhere repaints what shows it)
DB.watch('marks', () => { paintBadge(); paintNow(); paintSystems(); paintHistory(); });
// (Dec 6: the gallery's, the steps' and Spells & Abilities' saved marks read back - they were saved but never loaded on a fresh open)
const repaintMarks = (coll, sel, key, btn) => () => $$(sel).forEach(box => { const v = DB.get(coll, box.dataset[key]) || {};
  $$(`button[${btn}]`, box).forEach(b => b.setAttribute('aria-pressed', String(v.pick === b.getAttribute(btn)))); const ta = $('textarea', box); if (ta && document.activeElement !== ta) ta.value = v.note || ''; });
DB.watch('gallery', repaintMarks('gallery', '#gallery .gal', 'gal', 'data-gk'));
DB.watch('sab', repaintMarks('sab', '.sab', 'sab', 'data-sk'));
DB.watch('steps', () => $$('#steps .step').forEach(row => { const v = DB.get('steps', row.dataset.step); const cb = $('input', row); if (cb) cb.checked = !!(v && v.done); }));
DB.watch('groups', () => { paintBadge(); paintNow(); paintSystems(); });
DB.watch('decisions', () => { paintBadge(); paintNow(); });
DB.watch('mods', () => paintMods());
DB.watch('foenote', () => paintNights());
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
DB.watch('ssset', () => { if (drawn.weapons && wTab === 'armour' && curArm === 'spellsword') ssSetsPaint($('#armbody')); });
DB.watch('wandspell', () => { if (drawn.weapons && wTab === 'wand') paintWand(); });
DB.watch('trialfx', () => { if (drawn.weapons && wTab === 'trials') paintTrials(); });
DB.watch('flasks', () => { if (drawn.weapons && wTab === 'flasks') paintFlasks(); });
DB.watch('armourlook', () => { if (drawn.weapons && wTab === 'armour') paintArmour(); });
DB.watch('wonders', () => { if (drawn.weapons && wTab === 'wonders') paintWonders(); });
DB.watch('relics', () => { if (drawn.weapons && wTab === 'relics') paintRelics(); });
DB.watch('abil', () => { if (drawn.weapons && wTab === 'classes' && curCls) paintAbil(D.classes.find(c => c.id === curCls)); });
DB.watch('uicursor', () => { if (drawn.ui && uTab === 'cursor') paintCursor(); if (drawn.ui && uTab === 'diary') paintDiary(); });
DB.watch('dddm', () => { if (drawn.ui && uTab === 'diary') paintDiary(); });
DB.watch('uidir', () => { if (drawn.ui) paintUI(false); });
DB.watch('uiscreens', () => { if (drawn.ui && (uTab === 'screens' || uTab === 'diary')) paintUI(false); });
paintBadge();
route();
