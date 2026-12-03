// ================================================================ Dec 3: the open picks from his Dec 2 night (the "being built" list)
// 1. the Spellsword's new set, four of Skyrim's own (Armour looks > Spellsword): his "Show me several styles" / "Skyrim's own pieces only"
// 2. three more lights beside the Dragonborn Cloak, on you in 3D (Light source): his "3 more genius fitting ideas ... on a realistic player model"
// 3. the Carian Wand's held spell, eight to choose from at each tier (Carian Wand): his "hold fires a spell every half a second ... 8 options"
// 4. the four trials remade - their steps and their look (Trials remade): his "Trials visuals completely remade"

// ---------------------------------------------------------------- 1. the Spellsword's set
// (the four sets' models and textures are the artifact's own uploads: its 512 published files are full - zombies.js zomData reads this)
const LIVE_ASSET = { plr_ss_elven: '/_blob/0b06db7e59336979865547389e768b43', plr_ss_glass: '/_blob/84b41ada4f76aa988820eaa81eaf9b98',
  plr_ss_stalhrim: '/_blob/19dc38ea267b5df1ff38cc8c1387f7f6', plr_ss_nordic: '/_blob/745ad50d0d3a4f0892bfbf9cca79c93b' };
const SS_SETS = [
  { id: 'elven', name: 'Elven', kind: 'Light', about: 'Gilded Altmer plates over a fitted leather coat: light, bright and quick. Gold trim that takes the class\'s blue sheen well.' },
  { id: 'glass', name: 'Glass', kind: 'Light', about: 'Malachite plates edged in green glass over dark leather: the light set that looks the most magical without any effect on it.' },
  { id: 'stalhrim', name: 'Stalhrim (light)', kind: 'Light', about: 'Solstheim\'s enchanted ice, carved into plates over fur and leather: pale blue already, the closest to the Spellsword\'s azure.' },
  { id: 'nordic', name: 'Nordic Carved', kind: 'Heavy', about: 'Carved Nord steel plate, gilt and engraved: the battlemage end of the range - broad shoulders, a full chest plate, the heaviest look.' },
];
function ssSetsBlock() {
  return `<h3 class="sub">The set itself: four to choose from</h3><p class="hint">Your note (Dec 2): the trousers cut through your body. Four of Skyrim's own sets (your answer: Skyrim's own pieces only, so they fit every body and can go on Nexus), each worn whole - cuirass, gauntlets and boots - on the same Nord as every picture here, read from your game. Drag to turn one. The look you pick below is laid over whichever set you choose.</p>
<div class="wgrid">${SS_SETS.map(s => `<article class="wcard" data-ss="${s.id}"><canvas aria-label="The ${esc(s.name)} set on you, turning"></canvas><div class="wb"><h4>${esc(s.name)} <small class="muted">${s.kind}</small></h4><p>${esc(s.about)}</p><div class="row"><button class="btn pass" data-sspick="${s.id}" aria-pressed="false">Pick this set</button></div></div></article>`).join('')}</div>
<textarea rows="2" data-note="ssset" placeholder="Anything about the Spellsword's set (optional)" aria-label="Note on the Spellsword's set" style="margin-top:12px"></textarea><span class="saved" data-sv="ssset"></span>
<h3 class="sub" style="margin-top:22px">Its look</h3>`;
}
function ssSetsWire(box) {
  $$('.wcard[data-ss]', box).forEach(a => { if (!GL.ok) return; const v = armourView($('canvas', a), 'ss_' + a.dataset.ss, 'frost'); VIEWS.push(v); v.show('sheen', 0); });
  box.addEventListener('click', async e => { const b = e.target.closest('button[data-sspick]'); if (!b) return; const p = DB.get('ssset', 'pick') || {};
    await saveTo('ssset', 'pick', Object.assign({}, p, { pick: p.pick === b.dataset.sspick ? '' : b.dataset.sspick }), $('[data-sv="ssset"]', box)); ssSetsPaint(box); });
  box.addEventListener('change', async e => { if (e.target.dataset.note !== 'ssset') return; const p = DB.get('ssset', 'pick') || {};
    await saveTo('ssset', 'pick', Object.assign({}, p, { note: e.target.value.slice(0, 2000) }), $('[data-sv="ssset"]', box)); });
  ssSetsPaint(box);
}
function ssSetsPaint(box) {
  if (!box) return; const p = DB.get('ssset', 'pick') || {};
  $$('.wcard[data-ss]', box).forEach(a => { const on = p.pick === a.dataset.ss; a.dataset.picked = String(on); const b = $('button', a); b.setAttribute('aria-pressed', String(on)); b.textContent = on ? 'Your pick' : 'Pick this set'; });
  const ta = $('[data-note="ssset"]', box); if (ta && document.activeElement !== ta) ta.value = p.note || '';
}

// ---------------------------------------------------------------- 2. lights on you, in 3D
// (each moves with you: you walk a slow loop so you can see what trails behind and what keeps up)
const LIGHTS3D = [
  { id: 'cloak', name: 'Dragonborn Cloak (your pick, in the game now)', col: '#ff9a4a', about: 'For comparison: the embers drifting up round you from your feet to your shoulders, as built.' },
  { id: 'halo', name: 'Ember Halo', col: '#ffb24a', about: 'A slow ring of embers turning above your head, like a crown of the Dragonborn\'s fire. It lights you and the ground from above, so nothing glares in your eyes, and it leans and lags a little as you turn. Taken off, the ring falls in as sparks.' },
  { id: 'motes', name: 'Kynareth\'s Motes', col: '#ffe08a', about: 'A loose swarm of small gold motes, like fireflies, drifting round your chest and shoulders. When you move they stream after you and catch up; standing, they wander out a little and come back. Soft light all round, never one bright point.' },
  { id: 'wake', name: 'Ashen Wake', col: '#ff7a32', about: 'Every step leaves a glowing footprint of embers that cools to ash over three seconds: a trail of light behind you, and a low glow round your feet. It lights the ground you walk on and shows where you\'ve been in the dark.' },
];
let DOT_TEX = null;
function dotTex() {
  if (DOT_TEX) return DOT_TEX;
  const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
  g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(.25, 'rgba(255,255,255,.85)'); g.addColorStop(.6, 'rgba(255,255,255,.18)'); g.addColorStop(1, 'rgba(255,255,255,0)');
  x.fillStyle = g; x.fillRect(0, 0, 64, 64); DOT_TEX = new THREE.CanvasTexture(c); return DOT_TEX;
}
// CPU motes: each a point with its own position, colour and life (drawn additive, soft)
function moteCloud(n, size) {
  const g = new THREE.BufferGeometry(), P = new Float32Array(n * 3), C = new Float32Array(n * 3);
  g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('color', new THREE.BufferAttribute(C, 3));
  const m = new THREE.PointsMaterial({ size, map: dotTex(), vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true });
  const pts = new THREE.Points(g, m); pts.frustumCulled = false; pts.renderOrder = 6; pts.layers.enable(1);
  return { pts, P, C, n, done: () => { g.attributes.position.needsUpdate = true; g.attributes.color.needsUpdate = true; } };
}
function lightView(cv, id) {
  const v = fxStage(cv, { az: 2.7, el: .2, r: 330, ty: 85 });
  const scene = v.scene, L = LIGHTS3D.find(x => x.id === id), col = new THREE.Color(L.col);
  let z = null; const pinfo = { home: new THREE.Vector3(), face: 0 };
  zomData('destruction', 'plr').then(([sk, body]) => { z = makeZombie(sk, body, .5); scene.add(z.holder); plrPose(z, 0, [], pinfo); }).catch(e => console.warn('light', e));
  const lamp = new THREE.PointLight(L.col, 0, 520, 2); scene.add(lamp);
  const M = moteCloud(id === 'wake' ? 260 : id === 'cloak' ? 140 : id === 'halo' ? 34 : 46, id === 'motes' ? 5 : id === 'halo' ? 6 : 4.2); scene.add(M.pts);
  const st = Array.from({ length: M.n }, (_, i) => ({ p: new THREE.Vector3(), age: 99, life: 1, ph: Math.random() * 6.283, r: Math.random(), k: Math.random() }));
  const here = new THREE.Vector3(), lagged = new THREE.Vector3(), prevHere = new THREE.Vector3();
  let last = null, stepT = 0, foot = 0;
  v.play({ g: new THREE.Group(), dur: 60, lightAt: new THREE.Vector3(0, 0, 0), col: L.col, f: () => {}, light: () => 0 });
  const base = v.tick;
  v.tick = t => {
    base(t);
    const dt = last == null ? .016 : Math.min(.05, t - last); last = t;
    // you walk a slow loop: half the time walking, half standing
    const w = (Math.sin(t * .35) + 1) / 2, s = t * .5;
    here.set(Math.sin(s) * 70 * w, 0, Math.sin(s * 2) * 30 * w);
    const vel = here.clone().sub(prevHere).divideScalar(Math.max(dt, .001)); prevHere.copy(here);
    lagged.lerp(here, 1 - Math.exp(-dt * 3.2));
    if (z) { z.holder.position.copy(here); if (vel.lengthSq() > 40) z.holder.rotation.y = Math.atan2(vel.x, vel.z); plrPose(z, t, [], pinfo); }
    v.tgt.set(here.x, 85, here.z);
    const fl = .85 + .15 * Math.sin(t * 13) * Math.sin(t * 7.3);
    for (let i = 0; i < M.n; i++) {
      const q = st[i];
      if (id === 'halo') {   // a ring over the head, turning, held a moment behind
        const a = q.ph + t * .7 + i / M.n * 6.283; q.p.set(lagged.x + Math.cos(a) * 26, 150 + Math.sin(t * 2 + i) * 1.6, lagged.z + Math.sin(a) * 26);
        q.age = .5; q.life = 1;
      } else if (id === 'motes') {   // a loose swarm round the chest, each on its own slow orbit, streaming after you
        const a = q.ph + t * (.35 + q.k * .4), r = 34 + q.r * 34 + 10 * Math.sin(t * .9 + q.ph), y = 80 + 50 * q.k + 12 * Math.sin(t * 1.3 + q.ph * 2);
        const tgt = new THREE.Vector3(here.x + Math.cos(a) * r, y, here.z + Math.sin(a) * r);
        if (q.age > 98) q.p.copy(tgt); q.p.lerp(tgt, 1 - Math.exp(-dt * (1.2 + q.k * 1.6))); q.age = .5; q.life = 1;
      } else if (id === 'cloak') {   // embers rising round you, born at your feet as you go
        q.age += dt; if (q.age > q.life) { const a = Math.random() * 6.283, r = 30 + Math.random() * 16; q.p.set(here.x + Math.cos(a) * r, 4 + Math.random() * 60, here.z + Math.sin(a) * r); q.age = 0; q.life = 1.4 + Math.random() * 1.4; }
        q.p.y += dt * 38; q.p.x += Math.sin(t * 2 + q.ph) * dt * 6;
      } else {   // each step a footprint of embers, cooling where it fell
        q.age += dt;
      }
    }
    if (id === 'wake') {   // a footprint every 0.45 s you walk
      stepT += dt; if (vel.lengthSq() > 60 && stepT > .45) { stepT = 0; foot ^= 1;
        const f = new THREE.Vector3(vel.z, 0, -vel.x).normalize().multiplyScalar(foot ? 9 : -9);
        for (let k = 0, made = 0; k < M.n && made < 14; k++) if (st[k].age > st[k].life) { const q = st[k]; q.p.set(here.x + f.x + (Math.random() - .5) * 9, 1.5, here.z + f.z + (Math.random() - .5) * 14); q.age = 0; q.life = 2.6 + Math.random(); made++; } }
    }
    for (let i = 0; i < M.n; i++) {
      const q = st[i], a = q.age >= q.life ? 0 : id === 'wake' ? Math.pow(1 - q.age / q.life, 1.6) : id === 'cloak' ? Math.sin(Math.PI * q.age / q.life) : fl * (.6 + .4 * Math.sin(t * 3 + q.ph));
      M.P[i * 3] = q.p.x; M.P[i * 3 + 1] = q.p.y; M.P[i * 3 + 2] = q.p.z;
      const hot = id === 'wake' ? 1 - q.age / q.life : 1;
      M.C[i * 3] = col.r * a; M.C[i * 3 + 1] = col.g * a * (.55 + .45 * hot); M.C[i * 3 + 2] = col.b * a * (.4 + .6 * hot);
    }
    M.done();
    if (id === 'halo') lamp.position.set(lagged.x, 155, lagged.z); else if (id === 'motes') lamp.position.set(here.x, 110, here.z); else lamp.position.set(here.x, id === 'wake' ? 14 : 60, here.z);
    lamp.intensity = (id === 'wake' ? 1.5 : id === 'motes' ? 1.7 : 2.1) * fl;
  };
  return v;
}
function lights3dBlock() {
  return `<h3 class="sub" style="margin-top:24px">Three more, on you in 3D (Dec 3)</h3><p class="hint">Your ask (Dec 2): three more fitting ideas beside the Dragonborn Cloak, each on a real player model. You in the Destruction set, read from your game, walking a slow loop at night and stopping, so you can see what keeps up with you and what trails behind. The Cloak is first, as it is in the game now. Drag to turn.</p>
<div class="wgrid">${LIGHTS3D.map(l => `<article class="wcard" data-l3="${l.id}"><canvas aria-label="${esc(l.name)} on you, at night"></canvas><div class="wb"><h4>${esc(l.name)}</h4><p>${esc(l.about)}</p>${l.id === 'cloak' ? '' : `<div class="row"><button class="btn pass" data-lpick="${l.id}" aria-pressed="false">Pick this light</button></div>`}</div></article>`).join('')}</div>`;
}
function lights3dWire(box) { $$('.wcard[data-l3]', box).forEach(a => { if (!GL.ok) return; const v = lightView($('canvas', a), a.dataset.l3); VIEWS.push(v); }); }

// ---------------------------------------------------------------- 3. the Carian Wand's held spell
// (his ask: hold attack fires a spell every 0.5 s, a different spell each tier - eight to choose from at each)
const WAND_TIERS = [
  ['t0', 'Base', [
    ['glint', 'arcane', 'Glintstone Bolt', 'Today\'s: a small blue bolt straight from the tip.'],
    ['seeker', 'arcane', 'Seeker Mote', 'A slow mote of magicka that curves to the nearest of the dead.'],
    ['firedart', 'fire', 'Fire Dart', 'A quick spark of flame; sets the struck alight for 2 s.'],
    ['frostneedle', 'frost', 'Frost Needle', 'A thin shard of ice, fast; slows what it hits.'],
    ['spark', 'shock', 'Spark', 'A crackle of lightning to the first in line; drains a little magicka.'],
    ['twin', 'arcane', 'Twin Pebbles', 'Two tiny glintstones, side by side.'],
    ['embers', 'fire', 'Ember Spray', 'Three small fire darts in a narrow fan.'],
    ['pop', 'shock', 'Static Pop', 'A short-range burst at the tip: everything within 3 m jolts.'],
  ]],
  ['t1', 'Tier I', [
    ['firebolt', 'fire', 'Firebolt', 'Skyrim\'s own: a bolt of fire that sets the struck alight.'],
    ['icespike', 'frost', 'Ice Spike', 'Skyrim\'s own: a spike of ice that slows.'],
    ['lbolt', 'shock', 'Lightning Bolt', 'Skyrim\'s own: instant, the length of the street.'],
    ['greatglint', 'arcane', 'Great Glintstone', 'A larger glintstone that knocks the struck back a step.'],
    ['lance', 'frost', 'Frost Lance', 'A lance of ice that goes through one and on to the next.'],
    ['arc', 'shock', 'Arc', 'A spark that leaps on to one more.'],
    ['firerune', 'fire', 'Fire Rune Shot', 'Lands as a fire rune on the ground where it strikes.'],
    ['slicer', 'arcane', 'Carian Slicer', 'A short sweep of blue light in front of you, like a blade.'],
  ]],
  ['t2', 'Tier II', [
    ['fireball', 'fire', 'Fireball', 'Skyrim\'s own: bursts where it lands, burning all near.'],
    ['icyspear', 'frost', 'Icy Spear', 'Skyrim\'s own: pierces two in a line.'],
    ['chain', 'shock', 'Chain Lightning', 'Skyrim\'s own: leaps to two more.'],
    ['comet', 'arcane', 'Comet', 'A slow, heavy star of magicka that bursts on the first it meets.'],
    ['frostnova', 'frost', 'Frost Nova Shot', 'Bursts into a ring of ice where it lands, freezing the close ones a moment.'],
    ['thunder', 'shock', 'Thunderbolt', 'Skyrim\'s own: a great bolt, far and hard.'],
    ['starshower', 'arcane', 'Star Shower', 'Three small stars that fall on the nearest ahead.'],
    ['firewall', 'fire', 'Flame Trail', 'Leaves a short line of fire behind it as it flies.'],
  ]],
  ['t3', 'Tier III', [
    ['incinerate', 'fire', 'Incinerate', 'Skyrim\'s own: a great flame that hurts more the more it burns.'],
    ['icestorm', 'frost', 'Ice Storm', 'Skyrim\'s own: a slow, rolling storm of frost through the dead.'],
    ['ball', 'shock', 'Ball Lightning', 'A slow orb that zaps everything it passes.'],
    ['meteor', 'fire', 'Meteor Shard', 'Falls from above on where you aim, a small crater of fire.'],
    ['glacial', 'frost', 'Glacial Lance', 'Pierces every one in a line, leaving them frozen a moment.'],
    ['azur', 'arcane', 'Azur\'s Comet', 'A brighter, faster comet that pierces.'],
    ['stars', 'arcane', 'Starfall Bolt', 'Each bolt splits into three as it nears the dead.'],
    ['stormcall', 'shock', 'Storm Call', 'A bolt of lightning from the sky on where you aim.'],
  ]],
  ['t4', 'Legendary', [
    ['firestorm', 'fire', 'Fire Storm Bolt', 'Each bolt bursts into a ring of fire round what it hits.'],
    ['blizzard', 'frost', 'Blizzard Bolt', 'Each leaves a small blizzard where it lands for 3 s.'],
    ['lstorm', 'shock', 'Lightning Storm', 'Skyrim\'s own beam, in short bursts every half second.'],
    ['rockstars', 'arcane', 'Rock of Stars', 'A spinning rock of starlight that bounces between the dead.'],
    ['nightcomet', 'arcane', 'Night Comet', 'Unseen in flight - it shows only as it strikes.'],
    ['dragonfire', 'fire', 'Dragonfire Bolt', 'A bolt of a dragon\'s own fire, the shout\'s look.'],
    ['moonblade', 'frost', 'Moonblade Wave', 'A crescent of frost light that sweeps forward.'],
    ['greatsword', 'arcane', 'Carian Greatsword', 'A great sword of blue light swung where you aim.'],
  ]],
];
function wandBlock() {
  return `<p class="hint">Your ask (Dec 2): holding attack fires a spell every half a second again, at every tier - built, the next build has it (today it fires the Glintstone Bolt at every tier) - and each tier fires its own spell, eight to choose from at each. Pick one per tier; the element dot is its colour.</p>
${WAND_TIERS.map(([t, tn, opts]) => `<div class="wtier" data-wt="${t}"><h4 style="margin:16px 0 8px">${tn}</h4><div class="mvopts wandopts">${opts.map(([id, el, n, w]) => `<button class="mvopt" data-wo="${id}"><b><span class="dot" style="background:${ELEM[el].light}"></span> ${esc(n)}</b><span>${esc(w)}</span></button>`).join('')}</div></div>`).join('')}
<textarea rows="2" id="wandnote" placeholder="Anything about the wand's spells (optional)" aria-label="Note on the wand's spells" style="margin-top:12px"></textarea><span class="saved" id="wandsv"></span>`;
}
function drawWand() {
  clearViews(); const box = $('#wbody'); box.innerHTML = wandBlock();
  box.onclick = async e => { const b = e.target.closest('button[data-wo]'); if (!b) return; const t = b.closest('[data-wt]').dataset.wt, p = DB.get('wandspell', 'pick') || {};
    await saveTo('wandspell', 'pick', Object.assign({}, p, { [t]: p[t] === b.dataset.wo ? '' : b.dataset.wo }), $('#wandsv')); paintWand(); };
  box.onchange = async e => { if (e.target.id !== 'wandnote') return; const p = DB.get('wandspell', 'pick') || {}; await saveTo('wandspell', 'pick', Object.assign({}, p, { note: e.target.value.slice(0, 2000) }), $('#wandsv')); };
  paintWand();
}
function paintWand() {
  const box = $('#wbody'); if (!box || wTab !== 'wand') return; const p = DB.get('wandspell', 'pick') || {};
  $$('[data-wt]', box).forEach(r => $$('button[data-wo]', r).forEach(b => b.setAttribute('aria-pressed', String(p[r.dataset.wt] === b.dataset.wo))));
  const n = $('#wandnote'); if (n && document.activeElement !== n) n.value = p.note || '';
}

// ---------------------------------------------------------------- 4. the trials remade
// (his notes: "The ring is still invisible for all the quests"; Lay the Restless to Rest "very visually wrong, the circle is invisible ...
// the audio effects are overwhelming"; "the seals for the last trial are just magic ability visuals") each trial's steps as they'd play,
// and three looks for it on the real Echo Altar, drawn from every side
const TRIALS = [
  { id: 'restless', name: 'Slay the Undead', now: 'Lay 15-40 of the risen to rest in the altar\'s light.', note: 'The circle is invisible; the audio effects are overwhelming.',
    steps: ['At dusk the altar\'s light marks the ground round it: you can see from far off exactly where the dead must fall.', 'Each of the dead slain inside gives up its soul: it rises out of the body and drifts into the altar.', 'One soft chime per soul (never two at once, never a loop); the count over the altar goes up.', 'The last soul in: the light flares up the altar and the trial is done.'],
    opts: [['ring', 'Ember ring', 'A wide ring of carved runes on the ground in the altar\'s blue, bright at its edge: inside it is lit, outside dark. Souls rise as blue wisps and stream into the stone.'],
           ['pillar', 'Pillar of light', 'A soft column of light standing over the altar, seen across the city, with a faint ring at its foot; each soul flies into the column and it brightens.'],
           ['mist', 'Wall of mist', 'A low wall of glowing mist round the edge of the light, knee high: the boundary is unmistakable. Souls rise straight up through the mist.']] },
  { id: 'whisper', name: 'The Stone\'s Whisper', now: 'Runes on the altar name a place in the city; hold it against the dead.', note: '',
    steps: ['At night runes glow on the altar, read as a riddle when you stand at it.', 'A thread of light leaves the altar toward the place, fading after a few steps (a hint, not a marker).', 'At the place, the same ring of light marks where to stand; the dead come for you there.', 'Slay the count inside it: the place\'s rune burns out and the altar answers.'],
    opts: [['ring', 'The same ring', 'The place is marked as the altar is: the carved ring in blue, so every trial reads the same.'],
           ['pillar', 'A beacon', 'A thin beam of light stands at the place, seen over the rooftops once you\'re near.'],
           ['mist', 'Whispering mist', 'Pale mist pools at the place, the runes turning in it; it thins as the dead fall.']] },
  { id: 'echo', name: 'Hold the Light', now: 'Stand in the altar\'s light as it closes round the stone; step out and it slips back.', note: 'The ring is still invisible.',
    steps: ['Step into the light: the ring of runes on the ground begins to draw in toward the stone.', 'Every one of the risen in the city comes for you; the ring keeps closing while you stand inside.', 'Step out: the ring stops and slips back a little, flickering - you see at once what you\'re losing.', 'It closes on the stone: a flash up the altar and the trial is done.'],
    opts: [['ring', 'Closing ring', 'The carved ring itself shrinks toward the stone, its runes turning faster as it closes.'],
           ['pillar', 'Closing pillars', 'Six standing lights round the ring walk in toward the stone as you hold it.'],
           ['mist', 'Closing dome', 'A dome of soft light over the ring sinks toward the stone.']] },
  { id: 'seals', name: 'Break the Priest\'s Seals', now: 'Three seals at the city\'s great places, each kept by a guard; kill it and strike the seal.', note: 'The seals are just magic ability visuals.',
    steps: ['Each seal stands at one of the city\'s great places: a real thing in the world, seen from a distance.', 'Its guard stands by it; while the guard lives, the seal can\'t be struck (it rings and throws you back a step).', 'Guard dead: strike the seal - it cracks once per hit, three hits, and shatters.', 'The third seal breaks: the priest comes out to meet you.'],
    opts: [['ring', 'Floating rune seal', 'A great disc of dragon script standing upright, turning slowly over a cracked stone, chained to the ground at three points.'],
           ['pillar', 'Sealed obelisk', 'A black stone obelisk carved with the priest\'s script, glowing from inside; it cracks along the script as you strike it.'],
           ['mist', 'Bound brazier', 'A Nordic brazier burning cold blue fire inside a cage of light; each hit breaks a bar of the cage.']] },
];
function trialView(cv, tr, opt) {
  const v = fxStage(cv, { az: .9, el: .38, r: 760, ty: 80 }), scene = v.scene, g = new THREE.Group(), ticks = [];
  const inner = new THREE.Group(); inner.rotation.x = -Math.PI / 2; scene.add(inner);
  const stone = gg => { gg.traverse(o => { if (o.isMesh && o.material && o.material.isMeshStandardMaterial) { o.material.metalness = .05; o.material.roughness = .9; } }); return gg; };
  const altar = tr !== 'seals' && tr !== 'whisper';
  if (altar) loadWeapon('altar').then(d => inner.add(stone(weaponModel(d).g))).catch(() => {});
  const R = tr === 'whisper' ? 170 : 300, el = tr === 'seals' ? 'shadowfire' : 'arcane';
  const souls = Particles({ el: 'spirit', cap: 220, loop: true, gain: 2.2, psz: 2.8, turb: 10 });
  if (opt === 'ring' && tr !== 'seals') {
    const d = RuneDisc(el, R); g.add(d); const edge = new THREE.Mesh(new THREE.RingGeometry(R - 5, R, 96), new THREE.MeshBasicMaterial({ color: '#6aa8ff', transparent: true, opacity: .8, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
    edge.rotation.x = -Math.PI / 2; edge.position.y = 1.6; g.add(edge);
    ticks.push(t => { d.u.time.value = t * .5; d.u.on.value = 1; const k = tr === 'echo' ? 1 - .55 * ((t % 8) / 8) : 1; d.scale.setScalar(k); edge.scale.setScalar(k); });
  } else if (opt === 'pillar' && tr !== 'seals') {
    const x = Volume({ el: 'spirit', shape: 1, sp: [.32, .95, 0, 0], dens: 1.4, cut: .35, swirl: .6, rise: 1.1, gain: .55 }); x.position.set(0, 260, 0); x.scale.set(tr === 'whisper' ? 30 : 70, 260, tr === 'whisper' ? 30 : 70); g.add(x);
    ticks.push(t => { x.u.time.value = t; x.u.life.value = .8; });
    const d = RuneDisc(el, R * .6); d.u.on.value = .45; g.add(d); ticks.push(t => d.u.time.value = t * .4);
    if (tr === 'echo') for (let i = 0; i < 6; i++) { const p = Volume({ el: 'spirit', shape: 1, sp: [.3, .95, 0, 0], dens: 1.6, cut: .3, rise: 1, gain: .5 }); p.scale.set(16, 70, 16); g.add(p);
      ticks.push(t => { const k = 1 - .55 * ((t % 8) / 8), a = i / 6 * 6.283; p.position.set(Math.cos(a) * R * k, 70, Math.sin(a) * R * k); p.u.time.value = t; p.u.life.value = .8; }); }
  } else if (opt === 'mist' && tr !== 'seals') {
    const x = Volume({ el: 'spirit', shape: tr === 'echo' ? 0 : 2, sp: [.9, .4, 0, 0], dens: 1.1, cut: .4, swirl: .5, rise: .3, gain: .45, smoke: true });
    x.position.set(0, tr === 'echo' ? 60 : 24, 0); x.scale.set(R, tr === 'echo' ? 160 : 26, R); g.add(x);
    ticks.push(t => { x.u.time.value = t; x.u.life.value = .8; if (tr === 'echo') { const k = 1 - .55 * ((t % 8) / 8); x.scale.set(R * k, 160 * k, R * k); } });
  }
  if (tr === 'seals') {   // the seal itself
    if (opt === 'ring') { const d = RuneDisc('shadowfire', 90); d.rotation.x = 0; d.position.set(0, 140, 0); g.add(d); ticks.push(t => { d.u.time.value = t * .3; d.rotation.y = t * .25; });
      for (let i = 0; i < 3; i++) { const a = i / 3 * 6.283, ch = new THREE.Mesh(new THREE.CylinderGeometry(1.6, 1.6, 170, 6), new THREE.MeshStandardMaterial({ color: '#2a2a30', metalness: .7, roughness: .4 }));
        ch.position.set(Math.cos(a) * 60, 70, Math.sin(a) * 60); ch.lookAt(0, 140, 0); ch.rotateX(Math.PI / 2); g.add(ch); } }
    else if (opt === 'pillar') { const ob = new THREE.Mesh(new THREE.CylinderGeometry(22, 36, 220, 4), new THREE.MeshStandardMaterial({ color: '#141216', roughness: .85, emissive: '#5a1cff', emissiveIntensity: .25 })); ob.position.y = 110; g.add(ob);
      ticks.push(t => ob.material.emissiveIntensity = .25 + .2 * Math.sin(t * 2)); }
    else { const br = new THREE.Mesh(new THREE.CylinderGeometry(40, 26, 60, 12), new THREE.MeshStandardMaterial({ color: '#3a3026', roughness: .9 })); br.position.y = 30; g.add(br);
      const f = Volume({ el: 'frost', shape: 1, sp: [.4, .95, 0, 0], dens: 2.4, cut: .3, rise: 1.6, gain: .7 }); f.position.set(0, 110, 0); f.scale.set(34, 60, 34); g.add(f); ticks.push(t => { f.u.time.value = t; f.u.life.value = 1; });
      for (let i = 0; i < 8; i++) { const a = i / 8 * 6.283, bar = new THREE.Mesh(new THREE.CylinderGeometry(1.4, 1.4, 150, 6), new THREE.MeshBasicMaterial({ color: '#8fb4ff', transparent: true, opacity: .7, blending: THREE.AdditiveBlending, depthWrite: false }));
        bar.position.set(Math.cos(a) * 50, 105, Math.sin(a) * 50); g.add(bar); } }
  } else {   // souls rising into the altar (or the place)
    for (let i = 0; i < 200; i++) { const a = Math.random() * 6.283, r = R * (.3 + Math.random() * .6);
      souls.add1([Math.cos(a) * r, 20, Math.sin(a) * r], [-Math.cos(a) * r * .32, 60 + Math.random() * 30, -Math.sin(a) * r * .32], Math.random() * 6, 2.8, 4, 1.4, .1, 0); }
    g.add(souls); ticks.push(t => souls.u.time.value = t);
  }
  scene.add(g);
  v.play({ g: new THREE.Group(), dur: 60, lightAt: new THREE.Vector3(0, 160, 0), col: tr === 'seals' ? '#9a5bff' : '#8fb4ff', f: () => {}, light: () => .7 });
  const base = v.tick; v.tick = t => { base(t); ticks.forEach(f => f(t)); };
  return v;
}
function drawTrials() {
  clearViews(); const box = $('#wbody');
  box.innerHTML = `<p class="hint">Your ask (Dec 2): the trials' look made again, here with you first. Each trial's steps as it would play, then three looks for it on the real Echo Altar (drag to turn). Pick a look for each and change any step in its note; one ring and one sound for every trial unless you pick otherwise. Today's problems from your tests are under each name.</p>
${TRIALS.map(tr => `<section class="trial" data-tr="${tr.id}"><div class="classhead"><h4>${esc(tr.name)}</h4><span>${esc(tr.now)}</span></div>${tr.note ? `<p class="muted">Your test: "${esc(tr.note)}"</p>` : ''}
<ol class="tsteps">${tr.steps.map(s => `<li>${esc(s)}</li>`).join('')}</ol>
<div class="wgrid">${tr.opts.map(([id, n, w]) => `<article class="wcard" data-to="${id}"><canvas aria-label="${esc(n)}, ${esc(tr.name)}"></canvas><div class="wb"><h4>${esc(n)}</h4><p>${esc(w)}</p><div class="row"><button class="btn pass" data-tpick="${id}" aria-pressed="false">Pick this look</button></div></div></article>`).join('')}</div>
<textarea rows="2" data-tnote="${tr.id}" placeholder="What to change in ${esc(tr.name)}'s steps or look (optional)" aria-label="Note on ${esc(tr.name)}"></textarea><span class="saved"></span></section>`).join('')}`;
  $$('section.trial', box).forEach(s => $$('.wcard[data-to]', s).forEach(a => { if (!GL.ok) return; const v = trialView($('canvas', a), s.dataset.tr, a.dataset.to); VIEWS.push(v); }));
  box.onclick = async e => { const b = e.target.closest('button[data-tpick]'); if (!b) return; const s = b.closest('section.trial'), p = DB.get('trialfx', s.dataset.tr) || {};
    await saveTo('trialfx', s.dataset.tr, Object.assign({}, p, { look: p.look === b.dataset.tpick ? '' : b.dataset.tpick }), $('.saved', s)); paintTrials(); };
  box.onchange = async e => { const id = e.target.dataset.tnote; if (!id) return; const s = e.target.closest('section.trial'), p = DB.get('trialfx', id) || {};
    await saveTo('trialfx', id, Object.assign({}, p, { note: e.target.value.slice(0, 2000) }), $('.saved', s)); };
  paintTrials();
}
function paintTrials() {
  const box = $('#wbody'); if (!box || wTab !== 'trials') return;
  $$('section.trial', box).forEach(s => { const p = DB.get('trialfx', s.dataset.tr) || {};
    $$('.wcard[data-to]', s).forEach(a => { const on = p.look === a.dataset.to; a.dataset.picked = String(on); const b = $('button', a); b.setAttribute('aria-pressed', String(on)); b.textContent = on ? 'Your pick' : 'Pick this look'; });
    const ta = $('textarea', s); if (ta && document.activeElement !== ta) ta.value = p.note || ''; });
}
