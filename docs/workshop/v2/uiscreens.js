// Every in-game screen of the mod, drawn over a real frame of Noah's own game (his NVIDIA clips at 2560x1600, our old HUD
// painted out) at true size: the page is 16:10 like his screen, and every size is in cqw (1cqw = 25.6 px on his screen). Each
// screen is made of the same parts (the night, the quests, the essence...), and the direction picked styles those parts
// (Ember Tally .dA, Dragonbone .dD, Echo Glass .dE) - so picking a direction redraws every screen in it.
const ROMAN = n => { const r = [[10, 'X'], [9, 'IX'], [5, 'V'], [4, 'IV'], [1, 'I']]; let s = ''; for (const [v, c] of r) while (n >= v) { s += c; n -= v; } return s; };
function tallySvg(n) {   // BO3's round tally - four strokes and a slash through them - (Noah, Nov 28: "Carved runes") cut in stone, ember deep in each groove
  let s = '', x = 6; const r = i => ((Math.sin(i * 12.9898 + 3.1) * 43758.5453) % 1 + 1) % 1;
  const seg = (k, x0, y0, x1, y1, last) => { const L = Math.hypot(x1 - x0, y1 - y0), a = Math.atan2(y1 - y0, x1 - x0) * 180 / Math.PI;
    return `<g transform="translate(${x0} ${y0}) rotate(${a})"${last ? ' class="cut"' : ''}><image href="${ART('tally_' + (k % 4) + '.png')}" x="0" y="-7" width="${L}" height="14" preserveAspectRatio="none"/></g>`; };
  for (let i = 0; i < n; i++) {
    if (i % 5 === 4) { const x0 = x - 4 * 13 - 3; s += seg(i, x0, 44 - r(i) * 5, x - 8, 17 + r(i + 3) * 4, i === n - 1); x += 15; continue; }
    s += seg(i, x + r(i) * 3, 8 + r(i + 1) * 5, x + 2 - r(i + 2) * 3, 54 - r(i + 5) * 5, i === n - 1); x += 13;
  }
  return `<svg class="tally" viewBox="0 0 ${x + 6} 62" preserveAspectRatio="xMinYMid meet" aria-hidden="true">${s}</svg>`;
}
const UIP = {
  night: (n, wave, left) => `<div class="c-night"><small>NIGHT</small>${tallySvg(n)}<b class="num">${n}</b><b class="rom">${ROMAN(n)}</b><span class="sub">Wave ${wave} &middot; ${left} left</span></div>`,
  quests: list => `<div class="c-quests">${list.map(([t, l, v]) => `<div class="q"><b>${t}</b><span>${l}</span>${v != null ? `<i style="--v:${v * 100}%"></i>` : ''}</div>`).join('')}</div>`,
  compass: () => `<div class="c-comp"><span>W</span><em class="m">&#9670;</em><span>N</span><em class="r">&#9679;</em><em class="r">&#9679;</em><span>E</span></div>`,
  // (Noah, Nov 28: "use the current Cursed essence UI our old blue look and kill pops") the blue soul in its turning dragon-script
  essence: (v, pop) => `<div class="c-ess blue">${pop ? `<span class="pop">${pop}</span>` : ''}<div class="et"><small>CURSED ESSENCE</small><b>${v}</b></div><i class="soul" style="background-image:url('${ART('essence.png')}')"></i></div>`,
  // (Noah, Nov 29: "the old brew empty and filled slots ... on the bottom left ... make the perk limit 5") five slots: your brews, then the empty ones
  brews: n => `<div class="c-brews">${[['#c0392b', '&#x16A0;'], ['#3f78c9', '&#x16B1;'], ['#6f9e4a', '&#x16C9;'], ['#d6a63a', '&#x16DF;'], ['#8a5cc9', '&#x16D2;']].slice(0, n).map(([c, r]) => `<span style="--bc:${c}"><i>${r}</i></span>`).join('')}${'<span class="empty"></span>'.repeat(Math.max(0, 5 - n))}</div>`,
  kill: (x, y, t) => `<span class="c-kill" style="left:${x}%;top:${y}%">${t}</span>`,
  boss: (name, v) => `<div class="c-boss"><b>${name}</b><i style="--v:${v * 100}%"></i></div>`,
  foe: (x, y, v, name) => `<div class="c-foe${name ? ' big' : ''}" style="left:${x}%;top:${y}%">${name ? `<b>${name}</b>` : ''}<i style="--v:${v * 100}%"></i></div>`,
  hit: () => `<div class="c-vig"></div><div class="c-arc"></div>`,
  prompt: (key, text, cost) => `<div class="c-prompt"><kbd>${key}</kbd>${text}${cost ? `<small>${cost}</small>` : ''}</div>`,
  hold: (v, text) => `<div class="c-hold"><i style="--v:${v * 100}%"></i><span>${text}</span></div>`,
  center: (small, big, sub) => `<div class="c-center"><small>${small}</small><b>${big}</b>${sub ? `<span>${sub}</span>` : ''}</div>`,
  card: (small, big, sub) => `<div class="c-card"><small>${small}</small><b>${big}</b><span>${sub}</span></div>`,
  subs: (who, text) => `<div class="c-subs"><small>${who}</small>${text}</div>`,
  // (Noah, Nov 29) YOU DIED and the night; the bar fills, then the prompt comes up: Press Any Key To Continue (your last save)
  death: (night, kills, v) => `<div class="c-death died"><b>YOU DIED</b><span>Night ${night}</span><i style="--v:${v * 100}%"></i>${v >= 1 ? '<small class="resp">Press Any Key To Continue</small>' : '<small class="resp wait">&nbsp;</small>'}</div>`,
  msg: (title, btns) => `<div class="c-msg"><b>${title}</b>${btns.map((x, i) => `<span class="${i === 0 ? 'on' : ''}">${x}</span>`).join('')}</div>`,
  panel: (title, rows, cls) => `<div class="c-panel ${cls || ''}"><div class="ph">${title}</div>${rows.map(([a, b, on]) => `<div class="row${on ? ' on' : ''}"><span>${a}</span><em>${b || ''}</em></div>`).join('')}</div>`,
  text: (title, body, cls) => `<div class="c-panel ${cls || ''}"><div class="ph">${title}</div><p>${body}</p></div>`,
  dim: () => `<div class="c-dim"></div>`,
  // (Noah, Nov 28: his pick A, "lined up next to the health bar on the left side of the screen so to the left of the Magika bar")
  // (Noah, Nov 29) centred over the health bar, as wide
  uses: (name, n, v, col) => `<div class="c-uses mid" style="--c:${col}"><div class="uh"><b>${name}</b><em><small>USES</small> ${n}</em></div><i style="--v:${v * 100}%"></i></div><div class="c-hpbar"><i style="--v:82%"></i></div>`,
  rings: list => `<div class="c-rings">${list.map(([v, t]) => `<span><i style="--v:${v * 100}%"></i>${t}</span>`).join('')}</div>`,
  countdown: (n) => `<div class="c-center count"><small>THE NIGHT BEGINS IN</small><b>${n}</b></div>`,
  classes: (list, on) => `<div class="c-classes">${list.map(([a, b], i) => `<div class="${i === on ? 'on' : ''}"><b>${a}</b><span>${b}</span></div>`).join('')}</div>`,
  words: (w, n) => `<div class="c-words">${w.map((x, i) => `<b class="${i < n ? 'on' : ''}">${x}</b>`).join('')}</div>`,
  title: () => `<div class="c-title"><b>THE CURSE OF ALDUIN</b><i></i><small>PRESS ANY KEY</small></div>`,
  loadline: t => `<div class="c-load"><span>${t}</span><i></i></div>`,
  // (Noah: "the tracked quests should only show under the night counter and for the echo altar quests it should only show above the echo altar")
  altarq: (x, y, t, l, v) => `<div class="c-altarq" style="left:${x}%;top:${y}%"><b>${t}</b><span>${l}</span>${v != null ? `<i style="--v:${v * 100}%"></i>` : ''}</div>`,
  // co-op (1-4 players): BO3's four colours - white, blue, yellow, green
  team: list => `<div class="c-team">${list.map(([n, c, ess, hp, down]) => `<div class="tm${down ? ' down' : ''}" style="--pc:${c}"><b>${n}</b><em>${ess}</em><i style="--v:${hp * 100}%"></i></div>`).join('')}</div>`,
  revive: (x, y, name, v) => `<div class="c-revive" style="left:${x}%;top:${y}%"><span class="ico"></span><b>${name} is down</b><i style="--v:${v * 100}%"></i></div>`,
  // (Noah, Nov 29) the death screen's bar reversed: full, draining green - yellow - red over 45 s; a friend's 10 s revive under it
  bleed: (v, n, rv) => `<div class="c-bleed bar"><b>YOU ARE DOWN</b><i class="bb" style="--v:${v * 100}%;--bc:${v > .5 ? `color-mix(in srgb, #46cd5a ${Math.round((v - .5) * 200)}%, #f0cd3c)` : `color-mix(in srgb, #f0cd3c ${Math.round(v * 200)}%, #dc2d23)`}"></i><em>${Math.ceil(v * 45)}s</em>${rv != null ? `<strong>${n.toUpperCase()} IS REVIVING YOU</strong><i class="rb" style="--v:${rv * 100}%"></i><em>${Math.ceil((1 - rv) * 10)}s</em>` : `<span>${n}</span>`}</div>`,
  // a friend down, seen from any range: their name over their bar, and a revive under it if someone is lifting them
  downmark: (x, y, name, v, rv) => `<div class="c-downmark" style="left:${x}%;top:${y}%"><b>${name.toUpperCase()}</b><i class="bb" style="--v:${v * 100}%;--bc:${v > .5 ? '#7fcf4a' : v > .2 ? '#f0cd3c' : '#dc2d23'}"></i>${rv != null ? `<i class="rb" style="--v:${rv * 100}%"></i>` : ''}<span class="ico"></span></div>`,
  reviving: (name, rv) => `<div class="c-reviving"><b>REVIVING ${name.toUpperCase()}</b><i class="rb" style="--v:${rv * 100}%"></i><em>${Math.ceil((1 - rv) * 10)}s</em></div>`,
  // (Noah, Nov 29) the essence a kill gives, over the head of the one killed, in the essence's blue
  esspop: (x, y, n) => `<span class="c-esspop" style="left:${x}%;top:${y}%"><i style="background-image:url('${ART('essence.png')}')"></i>+${n}</span>`,
  plate: (x, y, name, cls, c) => `<div class="c-plate" style="left:${x}%;top:${y}%;--pc:${c}"><b>${name}</b><small>${cls}</small></div>`,
  score: (night, rows) => `<div class="c-score"><div class="sh"><b>NIGHT ${night}</b><span>ESSENCE</span><span>KILLS</span><span>DOWNS</span><span>REVIVES</span><span>TRIALS</span></div>${rows.map(([n, c, cls, ...v]) => `<div class="sr" style="--pc:${c}"><b>${n}<small>${cls}</small></b>${v.map(x => `<span>${x}</span>`).join('')}</div>`).join('')}</div>`,
  feed: lines => `<div class="c-feed">${lines.map(([c, t]) => `<span style="--pc:${c}">${t}</span>`).join('')}</div>`,
  // the Echo Altar, rich (Noah: "include the class images and perk and tab icons - the preview looks too bland")
  altar: (tab, body) => `<div class="c-altar"><div class="at">${ALTAR_TABS.map(([id, n, ico]) => `<span class="${id === tab ? 'on' : ''}">${ico}<b>${n}</b></span>`).join('')}</div><div class="ab">${body}</div></div>`,
  // Skyrim's own menus, ours: recoloured (Untarnished UI's layout in the Curse's colours) or remade (our own pages)
  inv: (mode, kind) => INV[kind](mode),
  mainmenu: () => `<div class="c-title menu"><b>THE CURSE OF ALDUIN</b><i></i>${['CONTINUE', 'NEW', 'LOAD', 'CO-OP PARTY', 'SETTINGS', 'QUIT'].map((x, i) => `<small class="${i === 1 ? 'on' : ''}">${x}</small>`).join('')}</div>` + EMBERS() + MHINTS([['ARROWS', 'CHOOSE'], ['ENTER', 'SELECT']]),
  // (Noah, Nov 27 test of 2b534e1: the main menu's own pages, in the same look - Load, Settings, the party, its questions)
  mload: () => `<div class="c-mpage"><div class="mph"><b>LOAD</b><i></i></div><div class="mpf">&lsaquo;&nbsp;&nbsp; ALL CHARACTERS &nbsp;&nbsp;&rsaquo;</div>
    <div class="mpl">${[['PRISONER', 'Level 24 &middot; Whiterun', 'Nov 27, 2026  11:04 PM', 'SAVE', 1], ['PRISONER', 'Level 24 &middot; Dragonsreach', 'Nov 27, 2026  10:41 PM', 'AUTOSAVE'], ['PRISONER', 'Level 23 &middot; Riverwood', 'Nov 26, 2026  09:12 PM', 'SAVE'], ['ARVEL', 'Level 7 &middot; Helgen', 'Nov 25, 2026  06:30 PM', 'SAVE'], ['ARVEL', 'Level 6 &middot; Bleak Falls Barrow', 'Nov 25, 2026  05:58 PM', 'AUTOSAVE']].map(([n, l, d, t, on]) => `<div class="mr${on ? ' on' : ''}"><b>${n}</b><em>${d}</em><span>${l}</span><small class="${t === 'AUTOSAVE' ? 'auto' : ''}">${t}</small></div>`).join('')}</div>
    <div class="mpd"><div class="shot" style="background-image:url('frames/village.jpg')"></div><b>PRISONER</b><span>Level 24 &middot; Dark Elf</span><span>Whiterun</span><small>Nov 27, 2026  11:04 PM &middot; Played 14h 22m</small><div class="mpb"><span class="on">LOAD</span><span class="del">DELETE</span></div></div></div>` + MHINTS([['ENTER', 'LOAD'], ['DEL', 'DELETE'], ['PGUP PGDN', 'CHARACTER'], ['ESC', 'BACK']]),
  msettings: () => `<div class="c-mpage"><div class="mph"><b>SETTINGS</b><i></i></div><div class="mpt">${['GRAPHICS', 'DISPLAY', 'GAMEPLAY', 'CONTROLS', 'KEYBINDS', 'AUDIO'].map((t, i) => `<span class="${i === 1 ? 'on' : ''}">${t}</span>`).join('')}</div>
    <div class="mps">${[['RESOLUTION', '2560 x 1600', 0, 1, 1], ['DISPLAY MODE', 'BORDERLESS', 0, 1], ['FRAME RATE CAP', '120', 0, 0], ['VSYNC', 'OFF', 0, 0], ['FIELD OF VIEW - FIRST PERSON', '130', .89], ['FIELD OF VIEW - THIRD PERSON', '120', .74]].map(([l, v, sl, rs, on]) => `<div class="ms${on ? ' on' : ''}"><b>${l}${rs ? '<small>RESTART</small>' : ''}</b>${sl ? `<i style="--v:${sl * 100}%"></i><em>${v}</em>` : `<em class="ch">&lsaquo;&nbsp; ${v} &nbsp;&rsaquo;</em>`}</div>`).join('')}</div>
    <p class="mpn">Settings marked RESTART take effect the next time you start Skyrim.</p></div>` + MHINTS([['Q  E', 'TAB'], ['ARROWS', 'CHANGE'], ['ESC', 'BACK']]),
  // (Noah, Nov 28: "a keybinds section for controller and keyboard and mouse in the menu settings and in game settings" - his picks: ours and
  // Skyrim's, every one rebindable; the same page in game)
  mkeys: () => `<div class="c-mpage"><div class="mph"><b>SETTINGS</b><i></i></div><div class="mpt">${['GRAPHICS', 'DISPLAY', 'GAMEPLAY', 'CONTROLS', 'KEYBINDS', 'AUDIO'].map((t, i) => `<span class="${i === 4 ? 'on' : ''}">${t}</span>`).join('')}</div>
    <div class="mpk"><div class="kh"><span></span><span>KEYBOARD &amp; MOUSE</span><span>CONTROLLER</span></div><div class="ksec">THE CURSE OF ALDUIN</div>${[['Take a perk (altar)', '3', '-'], ['Learn the Thu\'um (altar)', '4', '-'], ['Leave the altar', 'BACKSPACE', '-'], ['Open the Codex', 'F1', '-'], ['Co-op party', 'P', 'Y', 1]].map(([l, k, p, on]) => `<div class="kr${on ? ' on' : ''}"><b>${l}</b><em${on ? ' class="sel"' : ''}>${k}</em><em>${p}</em></div>`).join('')}<div class="ksec">SKYRIM</div>${[['Forward', 'W', 'LEFT STICK'], ['Jump', 'SPACE', 'Y'], ['Sprint', 'L ALT', 'LB'], ['Activate', 'E', 'A'], ['Attack / block, right hand', 'LEFT CLICK', 'RT'], ['Shout / power', 'Z', 'RB']].map(([l, k, p]) => `<div class="kr"><b>${l}</b><em>${k}</em><em${p === 'LEFT STICK' ? ' class="fix"' : ''}>${p}</em></div>`).join('')}</div></div>` + MHINTS([['ENTER', 'CHANGE'], ['DEL', 'CLEAR'], ['Q  E', 'TAB'], ['ESC', 'BACK']]),
  mparty: () => `<div class="c-mpage"><div class="mph"><b>CO-OP PARTY</b><i></i></div><p class="mpst">In a party &middot; 2 in the party</p><div class="mpw"><span class="on">INVITE FRIENDS</span><span class="red">CLOSE THE PARTY</span></div>
    <div class="mpt2"><div class="hd"><span>PLAYER</span><span>KILLS</span><span>TRIALS</span><span>STREAK</span><span>ESSENCE</span><span>REVIVES</span></div><div><span>Prisoner (you)</span><span>431</span><span>2</span><span>42</span><span>12,480</span><span>5</span></div><div><span>Shane</span><span>302</span><span>1</span><span>27</span><span>9,215</span><span>3</span></div></div>
    <div class="mpx"><b>RECORDS</b></div><div class="mprec">${[['14', 'BEST NIGHT'], ['63', 'NIGHTS SURVIVED'], ['9,881', 'KILLS'], ['17', 'TRIALS COMPLETED'], ['38', 'BEST STREAK'], ['6', 'MINI-BOSSES'], ['2', 'WONDERS WON'], ['3', 'PATH SECRETS']].map(([v, n]) => `<div><b>${v}</b><span>${n}</span></div>`).join('')}</div></div>` + MHINTS([['ARROWS', 'CHOOSE'], ['ENTER', 'SELECT'], ['ESC', 'CLOSE']]),
  // (Noah, Nov 28: "Replace, then remove" Edge UI - "Workshop first", "HUD leftovers" first) what Edge UI still draws on a night
  shout: (v, word, name) => `<div class="c-shout"><span class="ring" style="--v:${v * 100}%"><b>${word}</b></span><small>${name}</small></div>`,
  notify: (small, big) => `<div class="c-notify"><small>${small}</small><b>${big}</b><i></i></div>`,
  levelup: (n, skill) => `<div class="c-levelup"><small>LEVEL UP</small><b>${n}</b><span>${skill}</span></div>`,
  mask: () => `<div class="c-mask"><b>START A NEW GAME?</b><div><span class="on">YES</span><span>NO</span></div></div>` + MHINTS([['ENTER', 'CHOOSE'], ['ESC', 'NO']]),
};
// (Noah, Nov 27: "more dense realistic embers not blinking circles") the main menu's sparks: short bright streaks rising and cooling
function EMBERS() {
  const r = i => ((Math.sin(i * 91.7 + 1.3) * 43758.5453) % 1 + 1) % 1;
  let s = '';
  for (let i = 0; i < 90; i++) {
    const x = r(i) * 100, y = 30 + r(i + 7) * 70, l = 0.4 + r(i + 3) * 1.4, a = -8 - r(i + 11) * 22, o = .35 + r(i + 5) * .65, h = r(i + 13);
    s += `<i style="left:${x.toFixed(1)}%;top:${y.toFixed(1)}%;--l:${l.toFixed(2)};--a:${a.toFixed(0)}deg;--o:${o.toFixed(2)};--c:${h > .6 ? '#ffe2a8' : h > .25 ? '#ff9a3c' : '#c8401c'};animation-delay:-${(r(i + 17) * 6).toFixed(2)}s;animation-duration:${(4 + r(i + 19) * 5).toFixed(2)}s"></i>`;
  }
  return `<div class="c-embers" aria-hidden="true">${s}</div>`;
}
// (Noah, Nov 28: "remove the control prompts that show up on the bottom of the screen in the menu" - right-click / Esc / B back out)
const MHINTS = list => '';
// the HUD of a night, as it stands (every night screen starts from it)
// (Noah, Nov 28: "I also want the quest border to look a lot cleaner than just a gradient black oval" - "Show me previews first")
UIP.questsB = (variant, list) => `<div class="c-quests qb qb-${variant}">${list.map(([t, l]) => `<div class="q"><b>${t}</b><span>${l}</span></div>`).join('')}</div>`;
// (Noah, Nov 28: his pick B) every HUD's quest list wears the gold rule now
UIP.quests = list => UIP.questsB('b', list);
const QB_LIST = [['BEFORE THE STORM', 'Talk to the Jarl of Whiterun'], ['THE CURSE OF RIVERWOOD', 'Slay the Undead  12 / 25']];
// (Noah, Nov 28: "Build ours now") our own journal over the Esc menu: QUESTS, STATS, SYSTEM
UIP.journal = tab => `<div class="c-journal"><div class="jt">${['QUESTS', 'STATS', 'SYSTEM'].map(t => `<span class="${t === tab ? 'on' : ''}">${t}</span>`).join('')}</div>${tab === 'QUESTS'
  ? `<div class="jq gold"><div class="jl">${[['THE CURSE OF ALDUIN'], ['The Curse of Alduin', 'Night 4 &middot; 1 of 10 cities freed', 1, 0], ['The Stone\'s Whisper', 'A whisper of the Echo Altar', 1, 0], ['MAIN QUEST'], ['Before the Storm', 'Main quest', 1, 1], ['FACTIONS'], ['Take Up Arms', 'Companions', 0, 0], ['SIDE QUESTS'], ['The Golden Claw', 'Side quest', 0, 0], ['MISCELLANEOUS'], ['Bring Lucan\'s claw back', 'Miscellaneous', 0, 0], ['COMPLETED'], ['Unbound', 'Main quest', 0, 0]].map(([t, k, a, on]) => k === undefined ? `<h6>${t}</h6>` : `<div class="${on ? 'on' : ''}">${a ? '<i></i>' : ''}<b>${t}</b><small>${k}</small></div>`).join('')}</div><div class="jg"><b>BEFORE THE STORM</b><small class="jk">MAIN QUEST</small><hr class="jr"><p class="jd">The dragon at Helgen has the people of Riverwood afraid. Gerdur asked me to tell the Jarl of Whiterun, and ask him to send soldiers to defend the village.</p><small class="jo">OBJECTIVES</small><p><i></i>Talk to the Jarl of Whiterun</p><p class="done"><i></i>Speak to Gerdur</p></div></div>`
  : tab === 'STATS' ? `<div class="js"><b class="who">PRISONER</b><small>DESTRUCTION &middot; NORD &middot; LEVEL 12</small>${[['SKYRIM', [['212 / 240', 'HEALTH'], ['180 / 180', 'MAGICKA'], ['140 / 150', 'STAMINA'], ['96', 'ARMOUR']]], ['', [['143 / 300', 'CARRYING'], ['1,240', 'GOLD'], ['3', 'DRAGON SOULS'], ['6', 'DAYS PASSED']]], ['YOUR BEST SKILLS', [['54', 'DESTRUCTION'], ['41', 'RESTORATION'], ['33', 'LIGHT ARMOR'], ['28', 'ALTERATION']]], ['THE CURSE', [['4', 'NIGHT'], ['1 of 10', 'CITIES FREED'], ['12,480', 'CURSED ESSENCE'], ['TIER 1', 'CLASS SET']]], ['RECORDS', [['14', 'BEST NIGHT'], ['63', 'NIGHTS SURVIVED'], ['9,881', 'KILLS'], ['17', 'TRIALS COMPLETED']]]].map(([h, f]) => `<h5>${h}</h5><div class="jgrid">${f.map(([v, n]) => `<div><b>${v}</b><span>${n}</span></div>`).join('')}</div>`).join('')}</div>`
  : `<div class="jy tiles">${[['RESUME', 'Back to Skyrim', '&#9654;'], ['SAVE', 'Write a new save', '&#9635;'], ['LOAD', 'Your saves', '&#9636;'], ['SETTINGS', 'Display, sound and controls', '&#9881;'], ['MOD CONFIGURATION', 'Every mod\'s own pages', '&#9776;'], ['CO-OP PARTY', 'Play the nights with friends', '&#9817;&#9817;'], ['QUIT TO THE MAIN MENU', 'Leave this game', '&#8676;'], ['QUIT TO THE DESKTOP', 'Close Skyrim', '&#10005;']].map(([t, d, g], i) => `<div class="${i === 1 ? 'on' : ''}"><span class="g">${g}</span><b>${t}</b><small>${d}</small></div>`).join('')}</div>`}</div>`;
// (Noah, Nov 29: "give me 3 really well made stat bars for the Magika stamina and health. As well as the shout bar apart of the same
// stat bar box somehow like how it is now") three ways for the bottom of the screen: health, magicka and stamina in one box, the shout's
// recharge part of it. hp/mp/sp 0..1, sh: the shout's recharge 0..1 (1 ready), w: its first word
const SB_ICO = { mp: '<svg viewBox="0 0 24 24"><path d="M12 3c3 4 6 6.5 6 10a6 6 0 0 1-12 0c0-3.5 3-6 6-10z M12 9c1.4 2 2.6 3.2 2.6 4.8a2.6 2.6 0 0 1-5.2 0c0-1.6 1.2-2.8 2.6-4.8z"/></svg>',
  hp: '<svg viewBox="0 0 24 24"><path d="M12 20.5 4.6 13.2a4.6 4.6 0 0 1 6.5-6.5l.9.9.9-.9a4.6 4.6 0 0 1 6.5 6.5z"/></svg>',
  sp: '<svg viewBox="0 0 24 24"><path d="M13.5 2.5 6 13.2h5l-1.2 8.3 7.7-11h-5z"/></svg>' };
const SB_BAR = (k, v, ghost) => `<span class="sbb ${k}" style="--v:${v * 100}%${ghost != null ? `;--g:${ghost * 100}%` : ''}"><i class="gh"></i><i class="fl"></i><i class="tk"></i></span>`;
UIP.stats = (variant, hp, mp, sp, sh, w) => {
  const ready = sh >= 1, shc = `c-shoutp${ready ? ' ready' : ''}`;
  if (variant === 'a') return `<div class="c-stats sa"><em class="ic mp">${SB_ICO.mp}</em>${SB_BAR('mp', mp)}<div class="mid">${SB_BAR('hp', hp, hp + .12)}<div class="${shc}" style="--v:${sh * 100}%"><i></i><b>${w}</b></div></div>${SB_BAR('sp', sp)}<em class="ic sp">${SB_ICO.sp}</em></div>`;
  if (variant === 'b') return `<div class="c-stats sb"><div class="top">${SB_BAR('mp', mp)}<div class="gem ${shc}" style="--v:${sh * 100}%"><i></i><b>${w}</b></div>${SB_BAR('sp', sp)}</div>${SB_BAR('hp', hp, hp + .12)}<span class="cap l"></span><span class="cap r"></span></div>`;
  return `<div class="c-stats sc"><div class="half l">${SB_BAR('hp', hp, hp + .12)}${SB_BAR('mp', mp)}</div><div class="ring ${shc}" style="--v:${sh * 100}%"><b>${w}</b><small>${ready ? 'READY' : Math.round(sh * 100) + '%'}</small></div><div class="half r">${SB_BAR('hp', hp, hp + .12)}${SB_BAR('sp', sp)}</div></div>`;
};
// (Noah, Nov 29 morning: "Can you remake the health bar options? The current health bar still looks better than those ones") the
// bars drawn the way the game draws them (src/Hud.cpp, the plate, the three bars, the sigils, the shout in the rim), at their real
// size on the still - "yours now" exactly, and three remakes built on it, each keeping what makes yours good
UIP.bars = (v, hp, mp, sp, cd) => {
  const k = .93, cx = 800, y = 1000 - 64 * k, hw = 360 * k, sw = 220 * k, h = 16 * k, sh = 10 * k, gap = 30 * k;
  const L = cx - hw / 2 - gap - sw - 26 * k, R = cx + hw / 2 + gap + sw + 26 * k, t = y - 13 * k, b = y + h + 13 * k, m = (t + b) / 2, e = 18 * k;
  const id = 'sb' + v, f = n => n.toFixed(1);
  const G = { gold: 'rgb(196,170,112)', dim: 'rgba(196,170,112,.41)' };
  let o = `<svg class="c-bars" viewBox="0 0 1600 1000" preserveAspectRatio="none" aria-hidden="true"><defs>
<linearGradient id="${id}hp" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="rgb(220,42,36)"/><stop offset="1" stop-color="rgb(110,8,10)"/></linearGradient>
<linearGradient id="${id}mp" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="rgb(80,150,255)"/><stop offset="1" stop-color="rgb(24,52,140)"/></linearGradient>
<linearGradient id="${id}sp" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="rgb(110,210,90)"/><stop offset="1" stop-color="rgb(30,100,30)"/></linearGradient>
<linearGradient id="${id}pl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${v === 'c' ? 'rgb(30,27,26)' : 'rgb(20,18,22)'}"/><stop offset="1" stop-color="rgb(6,5,7)"/></linearGradient>
<linearGradient id="${id}bone" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f1e3c2"/><stop offset=".55" stop-color="#cbb488"/><stop offset="1" stop-color="#7d6a49"/></linearGradient>
<filter id="${id}gl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="${f(2.2 * k)}"/></filter></defs>`;
  // the plate (yours: flat black iron, a bronze rim, points at both ends)
  const plate = [[L - e, m], [L, t], [R, t], [R + e, m], [R, b], [L, b]].map(q => q.map(f).join(',')).join(' ');
  if (v === 'now') o += `<polygon points="${plate}" fill="rgba(10,9,11,.8)" stroke="${G.dim}" stroke-width="${f(1.4 * k)}"/>`;
  else o += `<polygon points="${plate}" fill="url(#${id}pl)" fill-opacity=".86" stroke="${v === 'b' ? `url(#${id}bone)` : G.gold}" stroke-opacity="${v === 'b' ? .95 : .75}" stroke-width="${f((v === 'b' ? 2 : 1.4) * k)}"/>
<polygon points="${[[L - e + 5 * k, m], [L + 3 * k, t + 3 * k], [R - 3 * k, t + 3 * k], [R + e - 5 * k, m], [R - 3 * k, b - 3 * k], [L + 3 * k, b - 3 * k]].map(q => q.map(f).join(',')).join(' ')}" fill="none" stroke="rgba(255,226,170,.16)" stroke-width="${f(k)}"/>`;
  o += `<line x1="${f(L + 6 * k)}" y1="${f(t + 3 * k)}" x2="${f(R - 6 * k)}" y2="${f(t + 3 * k)}" stroke="rgba(255,220,160,.1)" stroke-width="${f(k)}"/>`;
  // C: the plate a Word Wall - dragon script cut faintly into it, between and round the bars
  if (v === 'c') { let rs = ''; for (let i = 0; i < 46; i++) { const x = L + 8 * k + i * (R - L - 16 * k) / 46, r = (Math.sin(i * 12.9898) * 43758.5453) % 1, q = Math.abs(r);
      const yy = i % 2 ? b - 6 * k : t + 6 * k; rs += `<path d="M${f(x)} ${f(yy - 3 * k)} l${f(2.2 * k)} ${f(3 * k)} l${f(-2.2 * k)} ${f(3 * k)}${q > .5 ? ` m${f(3.2 * k)} ${f(-6 * k)} l${f(0)} ${f(6 * k)}` : ''}" />`; }
    o += `<g fill="none" stroke="rgba(214,190,140,.16)" stroke-width="${f(.9 * k)}">${rs}</g>`; }
  // B: the points are a dragon's horns - bone, swept back, a ridge of small spines along the top
  if (v === 'b') {   // the points become a pair of ridged bone horns sweeping out and back, above and below
    const horn = (s2, up) => { const X = s2 < 0 ? L - e + 2 * k : R + e - 2 * k, d = s2, u = up ? -1 : 1, Y = m;
      const tip = [X + d * 26 * k, Y + u * 30 * k], c1 = [X + d * 4 * k, Y + u * 18 * k], c2 = [X + d * 22 * k, Y + u * 30 * k];
      const o1 = `M${f(X - d * 6 * k)} ${f(Y + u * 2 * k)} C${f(c1[0] - d * 6 * k)} ${f(c1[1])} ${f(c2[0] - d * 6 * k)} ${f(c2[1] + u * 2 * k)} ${f(tip[0])} ${f(tip[1])} C${f(c2[0] - d * 4 * k)} ${f(c2[1] - u * 6 * k)} ${f(c1[0] + d * 6 * k)} ${f(c1[1] - u * 10 * k)} ${f(X + d * 4 * k)} ${f(Y)} Z`;
      let rings = ''; for (let i = 1; i < 5; i++) { const q = i / 5, bx = X + d * (q * 20 * k), by = Y + u * (2 + q * 22) * k; rings += `<path d="M${f(bx - d * 4 * (1 - q) * k)} ${f(by + u * (1 - q) * 2 * k)} q${f(d * 4 * k)} ${f(-u * 3 * k)} ${f(d * 7 * (1 - q * .6) * k)} ${f(-u * 6 * (1 - q * .5) * k)}" stroke="rgba(70,50,26,.7)" stroke-width="${f(.9 * k)}" fill="none"/>`; }
      return `<path d="${o1}" fill="url(#${id}bone)" stroke="rgba(40,28,14,.95)" stroke-width="${f(1.1 * k)}"/>${rings}`; };
    o = o.replace('</defs>', '</defs>') + horn(-1, true) + horn(-1, false) + horn(1, true) + horn(1, false);
    let sp2 = ''; for (const s0 of [-1, 1]) for (let i = 0; i < 7; i++) { const x = cx + s0 * (hw / 2 + 14 * k + i * 34 * k); if ((s0 < 0 && x < L + 10 * k) || (s0 > 0 && x > R - 10 * k)) continue; const hh = (14 - i * 1.3) * k; sp2 += `<path d="M${f(x - 6 * k)} ${f(t + .6)} Q${f(x - s0 * 1 * k)} ${f(t - hh * .5)} ${f(x + s0 * 5 * k)} ${f(t - hh)} Q${f(x + s0 * 2 * k)} ${f(t - hh * .4)} ${f(x + 6 * k)} ${f(t + .6)} Z"/>`; }
    o += `<g fill="url(#${id}bone)" stroke="rgba(40,28,14,.9)" stroke-width="${f(.8 * k)}">${sp2}</g>`;
  }
  // a bar: its trough, the trailing wound, the fill (lit top, deep bottom), a sheen, notches, a bronze rim
  const bar = (x0, w, top, bh, fr, ghost, key, notches, label) => {
    const x1 = x0 + w; let q = `<rect x="${f(x0 - 2 * k)}" y="${f(top - 2 * k)}" width="${f(w + 4 * k)}" height="${f(bh + 4 * k)}" rx="${f(2 * k)}" fill="rgba(0,0,0,.78)"/>
<rect x="${f(x0)}" y="${f(top)}" width="${f(w)}" height="${f(bh)}" rx="${f(k)}" fill="rgba(28,12,12,.9)"/>`;
    if (ghost > fr) q += `<rect x="${f(x0)}" y="${f(top)}" width="${f(w * Math.min(1, ghost))}" height="${f(bh)}" fill="rgba(236,214,178,.47)"/>`;
    q += `<rect x="${f(x0)}" y="${f(top)}" width="${f(w * fr)}" height="${f(bh)}" fill="url(#${id}${key})"/><rect x="${f(x0)}" y="${f(top + k)}" width="${f(w * fr)}" height="${f(bh * .38 - k)}" fill="rgba(255,255,255,.13)"/>`;
    if (v !== 'now') {   // (the remakes: a soft glow off the fill, a bevel and a bright leading edge on every bar)
      const lead = x0 + w * fr, col = { hp: '255,150,120', mp: '160,205,255', sp: '190,255,160' }[key];
      q = `<rect x="${f(x0)}" y="${f(top - 1 * k)}" width="${f(w * fr)}" height="${f(bh + 2 * k)}" fill="rgba(${col},.32)" filter="url(#${id}gl)"/>` + q;
      q += `<rect x="${f(x0)}" y="${f(top + bh - 1.2 * k)}" width="${f(w * fr)}" height="${f(1.2 * k)}" fill="rgba(0,0,0,.35)"/>`;
      if (fr < .999) q += `<rect x="${f(lead - 6 * k)}" y="${f(top)}" width="${f(6 * k)}" height="${f(bh)}" fill="rgba(${col},.55)" filter="url(#${id}gl)"/><rect x="${f(lead - 1.2 * k)}" y="${f(top)}" width="${f(1.2 * k)}" height="${f(bh)}" fill="rgba(${col},.95)"/>`;
    }
    for (let n = 1; n < notches; n++) { const nx = x0 + w * n / notches; q += `<line x1="${f(nx)}" y1="${f(top + k)}" x2="${f(nx)}" y2="${f(top + bh - k)}" stroke="rgba(0,0,0,.47)" stroke-width="${f(k)}"/>`; }
    q += `<rect x="${f(x0 - 2 * k)}" y="${f(top - 2 * k)}" width="${f(w + 4 * k)}" height="${f(bh + 4 * k)}" rx="${f(2 * k)}" fill="none" stroke="${G.dim}" stroke-opacity=".8" stroke-width="${f(k)}"/>`;
    if (label) q += `<text x="${f(x0 + w / 2)}" y="${f(top + bh / 2 + 3.4 * k)}" text-anchor="middle" font-size="${f(9.5 * k)}" font-weight="700" fill="#fff4e6" style="font-family:Philosopher,serif;paint-order:stroke fill" stroke="rgba(0,0,0,.75)" stroke-width="${f(2.2 * k)}" stroke-linejoin="round">${label}</text>`;
    return q;
  };
  const ghostHp = hp + .12;
  o += bar(cx - hw / 2, hw, y, h, hp, ghostHp, 'hp', 10, '');
  o += bar(cx - hw / 2 - gap - sw, sw, y + (h - sh) / 2, sh, mp, mp, 'mp', 5, v === 'a' && mp < 1 ? `${Math.round(mp * 180)} / 180` : '');
  o += bar(cx + hw / 2 + gap, sw, y + (h - sh) / 2, sh, sp, sp, 'sp', 5, v === 'a' && sp < 1 ? `${Math.round(sp * 150)} / 150` : '');
  o += `<text x="${cx}" y="${f(y + h / 2 + 4.6 * k)}" text-anchor="middle" font-size="${f(13 * k)}" fill="rgba(255,238,220,.92)" style="font-family:Philosopher,serif${v === 'now' ? '' : ';paint-order:stroke fill'}"${v === 'now' ? '' : ` stroke="rgba(0,0,0,.6)" stroke-width="${f(2.2 * k)}" stroke-linejoin="round" font-weight="700"`}>${Math.ceil(hp * 240)} / 240</text>`;
  // A: small bronze diamonds where the bars meet; C/B: their own studs
  if (v !== 'now') for (const s0 of [-1, 1]) { const dx = cx + s0 * (hw / 2 + gap / 2), dy = y + h / 2, r = 4 * k;
    o += v === 'b' ? `<ellipse cx="${f(dx)}" cy="${f(dy)}" rx="${f(5 * k)}" ry="${f(7 * k)}" fill="url(#${id}bone)" stroke="rgba(40,28,14,.9)" stroke-width="${f(.8 * k)}"/><ellipse cx="${f(dx)}" cy="${f(dy)}" rx="${f(1.6 * k)}" ry="${f(3 * k)}" fill="rgba(60,40,20,.8)"/>`
      : `<path d="M${f(dx)} ${f(dy - r * 1.4)} L${f(dx + r)} ${f(dy)} L${f(dx)} ${f(dy + r * 1.4)} L${f(dx - r)} ${f(dy)} Z" fill="rgb(40,32,22)" stroke="${G.gold}" stroke-width="${f(k)}"/>`; }
  // the sigils at the outer ends: an arcane seal for magicka, a whirlwind for stamina (turning, as in the game)
  const r = 9 * k, mc = [cx - hw / 2 - gap - sw - 14 * k, y + h / 2], sc = [cx + hw / 2 + gap + sw + 14 * k, y + h / 2];
  const tri = (c, rr, rot) => [0, 1, 2].map(q => { const an = rot + q * 2.0944 - 1.5708; return f(c[0] + Math.cos(an) * rr) + ',' + f(c[1] + Math.sin(an) * rr); }).join(' ');
  o += `<g><circle cx="${f(mc[0])}" cy="${f(mc[1])}" r="${f(r)}" fill="rgb(14,12,14)" stroke="${G.gold}" stroke-width="${f(1.3 * k)}"/><circle cx="${f(mc[0])}" cy="${f(mc[1])}" r="${f(r * .8)}" fill="rgba(40,80,200,.3)"/><circle cx="${f(mc[0])}" cy="${f(mc[1])}" r="${f(r * .66)}" fill="none" stroke="rgb(90,160,255)" stroke-width="${f(1.1 * k)}"/>
<g><polygon points="${tri(mc, r * .66, 0)}" fill="none" stroke="rgb(170,210,255)" stroke-width="${f(1.1 * k)}"/><polygon points="${tri(mc, r * .66, Math.PI)}" fill="none" stroke="rgb(170,210,255)" stroke-width="${f(1.1 * k)}"/><animateTransform attributeName="transform" type="rotate" from="0 ${f(mc[0])} ${f(mc[1])}" to="360 ${f(mc[0])} ${f(mc[1])}" dur="18s" repeatCount="indefinite"/></g>
<circle cx="${f(mc[0])}" cy="${f(mc[1])}" r="${f(r * .17)}" fill="rgb(230,245,255)"/></g>`;
  let arms = ''; for (let a = 0; a < 2; a++) { const pts = []; for (let q = 0; q <= 28; q++) { const t0 = q / 28, ra = r * (.12 + .7 * t0), aa = a * Math.PI + t0 * 4.4; pts.push(f(sc[0] + Math.cos(aa) * ra) + ',' + f(sc[1] + Math.sin(aa) * ra * .92)); } arms += `<polyline points="${pts.join(' ')}" fill="none" stroke="rgb(120,220,100)" stroke-width="${f(1.5 * k)}" stroke-linecap="round"/>`; }
  o += `<g><circle cx="${f(sc[0])}" cy="${f(sc[1])}" r="${f(r)}" fill="rgb(14,12,14)" stroke="${G.gold}" stroke-width="${f(1.3 * k)}"/><g>${arms}<animateTransform attributeName="transform" type="rotate" from="0 ${f(sc[0])} ${f(sc[1])}" to="360 ${f(sc[0])} ${f(sc[1])}" dur="4.5s" repeatCount="indefinite"/></g><circle cx="${f(sc[0])}" cy="${f(sc[1])}" r="${f(r * .12)}" fill="rgb(220,255,210)"/></g>`;
  // the shout: yours - the rim lit blue when you shout, going out from the middle to both points as it comes back (what's still lit is
  // what's left of the wait). cd: what's left (0 ready)
  if (cd > 0) {
    const runs = [[[cx, t], [R, t], [R + e, m]], [[cx, b], [R, b], [R + e, m]], [[cx, t], [L, t], [L - e, m]], [[cx, b], [L, b], [L - e, m]]];
    const seg = (rn, s0) => { const l0 = Math.hypot(rn[1][0] - rn[0][0], rn[1][1] - rn[0][1]), l1 = Math.hypot(rn[2][0] - rn[1][0], rn[2][1] - rn[1][1]), LL = l0 + l1, d = s0 * LL;
      const at = d <= l0 ? [rn[0][0] + (rn[1][0] - rn[0][0]) * d / l0, rn[0][1] + (rn[1][1] - rn[0][1]) * d / l0] : [rn[1][0] + (rn[2][0] - rn[1][0]) * (d - l0) / l1, rn[1][1] + (rn[2][1] - rn[1][1]) * (d - l0) / l1];
      return [at].concat(d < l0 ? [rn[1]] : []).concat([rn[2]]).map(q => q.map(f).join(',')).join(' '); };
    for (const rn of runs) { const pts = seg(rn, 1 - cd); o += `<polyline points="${pts}" fill="none" stroke="rgba(60,150,255,.27)" stroke-width="${f(5 * k)}"/><polyline points="${pts}" fill="none" stroke="rgba(150,205,255,.92)" stroke-width="${f(1.8 * k)}"/>`; }
  }
  // A: a keystone at the top of the rim, the shout's own - dark while it comes back, frost-bright when it's ready
  if (v === 'a') { const kx = cx, ky = t, r2 = 9 * k, ready = cd <= 0;
    o += `<path d="M${f(kx)} ${f(ky - r2 * 1.25)} L${f(kx + r2)} ${f(ky)} L${f(kx)} ${f(ky + r2 * 1.25)} L${f(kx - r2)} ${f(ky)} Z" fill="rgb(20,18,22)" stroke="${G.gold}" stroke-width="${f(1.3 * k)}"/>
<path d="M${f(kx)} ${f(ky - r2 * .7)} L${f(kx + r2 * .55)} ${f(ky)} L${f(kx)} ${f(ky + r2 * .7)} L${f(kx - r2 * .55)} ${f(ky)} Z" fill="${ready ? 'rgb(160,212,255)' : 'rgb(40,46,60)'}"${ready ? ' filter="drop-shadow(0 0 4px rgba(120,190,255,1))"' : ''}/>`; }
  // B: a bone medallion at the top of the rim with a dragon's three claw marks in it - they light frost when the shout is ready
  if (v === 'b') { const kx = cx, ky = t - 3 * k, R2 = 11 * k, ready = cd <= 0, cl = ready ? 'rgb(175,222,255)' : 'rgba(70,48,24,.95)';
    o += `<circle cx="${f(kx)}" cy="${f(ky)}" r="${f(R2)}" fill="url(#${id}bone)" stroke="rgba(40,28,14,.95)" stroke-width="${f(1.2 * k)}"/><circle cx="${f(kx)}" cy="${f(ky)}" r="${f(R2 - 2.4 * k)}" fill="rgb(22,18,16)"/>
<g stroke="${cl}" stroke-width="${f(1.8 * k)}" stroke-linecap="round" fill="none"${ready ? ' filter="drop-shadow(0 0 3px rgba(120,190,255,1))"' : ''}>${[-3.6, 0, 3.6].map(dx => `<path d="M${f(kx + dx * k - 2.4 * k)} ${f(ky - 5.4 * k)} Q${f(kx + dx * k + .6 * k)} ${f(ky)} ${f(kx + dx * k + 2 * k)} ${f(ky + 5.4 * k)}"/>`).join('')}</g>`; }
  // C: the shout's three words cut over the middle of the plate, lighting one by one as it comes back; all three bright when ready
  if (v === 'c') { const lit = cd <= 0 ? 3 : Math.floor((1 - cd) * 3), TW = 38 * k, TH = 15 * k, ty = t - TH + 2 * k;
    // (three words in the dragon tongue's claw script: strokes and dots, as on Skyrim's Word Walls)
    const glyphs = [`M-4 -5 L0 1 L4 -5 M0 1 L0 5 M-3 5 L3 5`, `M-4 -4 L4 -4 M-2 -4 L-4 4 M2 -4 L4 4 M0 0 L0 1`, `M-4 5 L0 -5 L4 5 M-2 1 L2 1 M0 -1 L0 -1`];
    const word = (x, gI, on) => `<g transform="translate(${f(x)} ${f(ty + TH / 2)}) scale(${f(k)})" stroke="${on ? 'rgb(178,222,255)' : 'rgba(214,190,140,.5)'}" stroke-width="1.5" fill="none" stroke-linecap="round" stroke-linejoin="round"${on ? ' filter="drop-shadow(0 0 2.5px rgba(120,190,255,1))"' : ''}><path d="${glyphs[gI]}"/></g>`;
    o += `<path d="M${f(cx - TW / 2 - 8 * k)} ${f(t + .6)} L${f(cx - TW / 2)} ${f(ty)} L${f(cx + TW / 2)} ${f(ty)} L${f(cx + TW / 2 + 8 * k)} ${f(t + .6)} Z" fill="url(#${id}pl)" stroke="${G.gold}" stroke-opacity=".8" stroke-width="${f(1.2 * k)}"/>`
      + word(cx - 12.5 * k, 0, lit >= 1) + word(cx, 1, lit >= 2) + word(cx + 12.5 * k, 2, lit >= 3); }
  return o + '</svg>';
};
const NIGHT_HUD = () => UIP.night(12, 3, 17) + UIP.quests([['BEFORE THE STORM', 'Talk to the Jarl of Whiterun']]) + UIP.compass() + UIP.essence('12,480') + UIP.brews(4);
// [group id, group name, [[id, name, what it is, frame, draw]]] - frame: the real still behind it (frames/<name>.jpg)
const UI_SCREENS = [
  ['hud', 'During a night', [
    ['night', 'Night counter', 'The night, its wave and the dead left, top left - BO3\'s round counter in the Curse\'s look.', 'night', () => NIGHT_HUD()],
    ['quests', 'Quests and trials', 'Your note: the quests you track sit only under the night counter; an Echo Altar trial shows only above its altar, in the world, where you see it.', 'trial', () => UIP.night(4, 1, 9) + UIP.quests([['BEFORE THE STORM', 'Talk to the Jarl of Whiterun']]) + UIP.altarq(50, 21, 'LAY THE RESTLESS TO REST', 'Slay the risen in the altar\'s light  8 / 25', 0.32) + UIP.compass() + UIP.essence('109,283') + UIP.brews(3)],
    ['compass', 'Compass', 'Top centre: N, E, S and W only (your note, Nov 29: the NE / SE / SW / NW are gone; the in-betweens are small ticks), the quest marker, the altars and the dead as dots.', 'night2', () => UIP.compass()],
    ['essence', 'Cursed Essence and kill pops', 'Your note (Nov 29): the essence each kill gives pops up over the head of the one killed, in the essence\'s blue with its soul, rises a little and fades; your total bottom right.', 'night', () => UIP.essence('12,480') + UIP.foe(46, 50, 0) + UIP.esspop(46.6, 41, 60) + UIP.foe(62, 46, 0) + UIP.esspop(62.6, 37.5, 100)],
    ['perks', 'Brews (perks)', 'Your note (Nov 29): five slots, bottom left - the brews you\'ve drunk glowing in theirs, the empty ones as carved sockets after them (the limit is 5 now).', 'night', () => UIP.brews(3)],
    ['boss', 'Boss bar', 'Top centre under the compass: the boss\'s name and its long bar.', 'boss', () => UIP.compass() + UIP.boss('GRAHZAH, ALDUIN\'S GRAVE-WING', 0.62)],
    ['foehp', 'Health over enemies', 'Your note, yes: small bars over every wounded enemy near you in all of Skyrim, night or day; a name over the great ones.', 'night', () => UIP.foe(36, 36, 0.4) + UIP.foe(55, 30, 0.8, 'Minotaur Lord')],
    ['hit', 'Getting hit', 'A red edge after a hit, and an arc toward a blow you can\'t see.', 'night2', () => UIP.hit()],
    ['marker', 'Prompts at the altar and the Tablet', 'What a held Activate does at one of ours: the Tablet, the altar.', 'altar', () => UIP.prompt('E', 'Hold to turn the Tablet', '1,500') + UIP.hold(0.45, '')],
    ['between', 'Before the night', 'Dusk: a 10 s count before the night; nothing between waves.', 'village', () => UIP.countdown(10) + UIP.essence('115,973') + UIP.compass()],
    ['e_compass', 'Compass (now Edge UI\'s)', 'To replace Edge UI: our own compass across the top - the directions, your quest marker in ember, the altars and the dead as red dots, the line under it.', 'night2', () => UIP.compass()],
    ['e_shout', 'Shout meter (now Edge UI\'s)', 'To replace Edge UI: your shout as a thin ember ring bottom left above your brews, its first word in the middle, its name under it; it fills as it recharges and glows when ready.', 'night', () => UIP.shout(0.7, 'FUS', 'UNRELENTING FORCE') + UIP.brews(4)],
    ['e_subs', 'Subtitles (now Edge UI\'s line)', 'To replace Edge UI: every spoken line (Felldir, your character, people of Skyrim) centred low, the speaker small in gold above.', 'village', () => UIP.subs('JARL BALGRUUF', 'So, you\'re the one who survived the night at the gates. I owe you my thanks.')],
    ['e_notify', 'Quest and location notices (now Edge UI\'s)', 'To replace Edge UI: Quest started / completed, a place discovered - small capitals in ember over the name, under the compass, fading in and out.', 'night2', () => UIP.compass() + UIP.notify('QUEST STARTED', 'Before the Storm')],
    ['e_levelup', 'Level up notice (now Edge UI\'s)', 'To replace Edge UI: LEVEL UP small, your new level large in gold, the skill that raised it under it - top centre for 3 s.', 'village', () => UIP.compass() + UIP.levelup(25, 'Destruction rose to 62')],
    ['e_prompt', 'Activate prompts (now Edge UI\'s)', 'To replace Edge UI: what Activate does on Skyrim\'s own things (open, talk, take) in the same style as ours at the altar.', 'village', () => UIP.prompt('E', 'Open  &middot;  Chest')],
    ['qb_a', 'Quest list: A, no backing', 'Your note (Nov 28): cleaner than the black oval. A: no dark at all - the words alone, each letter with a tight dark edge so it reads on snow and sky.', 'village', () => UIP.night(4, 1, 9) + UIP.questsB('a', QB_LIST) + UIP.compass()],
    ['qb_b', 'Quest list: B, an ember rule', 'B: a slim gold line down the left of the list, the words beside it - no dark area.', 'village', () => UIP.night(4, 1, 9) + UIP.questsB('b', QB_LIST) + UIP.compass()],
    ['qb_c', 'Quest list: C, a straight fade', 'C: a clean straight-edged strip behind the list, dark at the left fading to nothing at the right - no rounded oval.', 'village', () => UIP.night(4, 1, 9) + UIP.questsB('c', QB_LIST) + UIP.compass()],
    ['sb_now', 'Stat bars: yours now', 'Your bars as the game draws them today, for side-by-side: the black iron plate pointed at both ends, health in the middle with its number, magicka and stamina with their turning sigils, and the shout in the rim - it lights blue when you shout and goes out from the middle to both points as it comes back. Pick this to keep them as they are.', 'night_clean', () => UIP.bars('now', .78, .55, .9, .55)],
    ['sb_a', 'Stat bars: A, Tempered', 'Yours, finished more finely - the same plate, size and places. The iron shaded top to bottom with a fine inner rim; a bevel and a bright leading edge on each bar, so you see where it is draining; magicka and stamina show their numbers while they are down; small bronze diamonds where the bars meet. The shout stays in the rim as now, plus a keystone at the top: dark while it comes back, frost-bright when it is ready.', 'night_clean', () => UIP.bars('a', .78, .55, .9, .55)],
    ['sb_b', 'Stat bars: B, Dragonbone', 'Yours with a dragon\'s bones: the plate\'s points become swept bone horns above and below, a ridge of small spines runs along its top, and bone knuckles sit where the bars meet. The bars as A. The shout stays in the rim as now, with a small dragon skull at the top whose eyes light frost when it is ready.', 'night_clean', () => UIP.bars('b', .78, .55, .9, 0)],
    ['sb_c', 'Stat bars: C, Word Wall', 'Yours cut from a Word Wall: dragon script carved faintly into the stone of the plate, round the bars. The bars as A. The shout stays in the rim as now, and over the middle sit its three words, carved: they light one by one as it comes back, all three bright when it is ready.', 'night_clean', () => UIP.bars('c', .78, .55, .9, .4)],
    ['weapon', 'A Tablet weapon\'s uses', 'Your note (Nov 29): the brews are bottom left now, so the bar sits centred over the health bar, as wide - the weapon\'s name at the left, its uses at the right, in its rarity\'s colour.', 'firstperson', () => UIP.uses('FROSTMOURN', 66, 0.66, '#a84dff')],
  ]],
  ['pop', 'Pop-ups and words', [
    ['slain', 'Dragon Priest slain', 'The relic card: the priest\'s name and the relic you received.', 'boss', () => UIP.card('DRAGON PRIEST SLAIN', 'Vahlok the Jailor', 'Jailor\'s Keyhammer received')],
    ['subs', 'Subtitles', 'Felldir\'s words at his altar, centred low, his name small above.', 'altar', () => UIP.subs('FELLDIR THE OLD', 'The city is yours again. Ask, and I will answer.')],
    ['death', 'Falling', 'Your note (Nov 29): YOU DIED and the night under it, fading in slowly and growing a little the whole time, with an eerie toll as it comes up; the bar fills, then "Press Any Key To Continue" comes up (your note, Nov 29) - any key loads your most recent save (nothing happens on its own).', 'night', () => UIP.death(12, 431, 1), 'grey'],
    ['msg', 'Message boxes', 'Choices from the mod (the Tester\'s Kit): a short list of buttons.', 'altar2', () => UIP.dim() + UIP.msg('Tester\'s Kit', ['Weapons', 'The night', 'Stay alive', 'The dead', 'Close'])],
  ]],
  ['altar', 'The Echo Altar', [
    ['altarmenu', 'The altar menu', 'Your note: the class painting, the tab icons along the top, every brew with its own icon. (Or keep your current altar menu: say so in the note.)', 'altar', () => UIP.dim() + UIP.altar('kit', ALTAR_BODY.kit())],
    ['armory', 'Armory and upgrades', 'Each item with its element icon, its tier as pips, the cost on the right; locked ones faint.', 'altar', () => UIP.dim() + UIP.altar('armory', ALTAR_BODY.armory())],
    ['perkmenu', 'Brews', 'Every brew with its own icon (the ones in your game), what it does, its price; the ones you have glow.', 'altar', () => UIP.dim() + UIP.altar('brews', ALTAR_BODY.brews())],
    ['thuum', 'Thu\'um', 'The city\'s shout, its words lighting as you learn them, the dragon you face for the last one.', 'altar2', () => UIP.dim() + UIP.altar('thuum', ALTAR_BODY.thuum())],
    ['trialsmenu', 'Trials', 'The four trials as a path, the one to take next lit, the party\'s progress.', 'altar', () => UIP.dim() + UIP.altar('trials', ALTAR_BODY.trials())],
    ['talk', 'Talk', 'Felldir\'s topics, each with how many you haven\'t asked; his words open on the right.', 'altar', () => UIP.dim() + UIP.altar('talk', ALTAR_BODY.talk())],
    ['tablet', 'Tablet of Mysteries', 'Hold to turn: the won weapon\'s name in its rarity colour and its uses come up.', 'altar2', () => UIP.center('THE TABLET OF MYSTERIES &middot; EPIC', 'Frostmourn', 'Glass claws &middot; 100 uses')],
    ['classpick', 'Choosing your class', 'Each class on its painting (the ones in your game); the one you point at grows and shows its words.', 'altar', () => UIP.dim() + CLASSPICK()],
    ['codex', 'The Codex', 'Your note: keep the current Codex book as it is in your game.', 'altar2', () => UIP.dim() + UIP.panel('CODEX', [['I. The Curse'], ['II. The Nights', '', 1], ['III. The Classes'], ['IV. Waking an Altar']], 'left') + UIP.text('THE NIGHTS', 'Each night the dead come down red beams of light. Waves climb; every fifth night a boss.', 'right')],
  ]],
  ['start', 'Starting the game', [
    ['boot', 'Launch screen', 'The Alduin painting, the title, PRESS ANY KEY. Your note: new menu music - pick it under Menu music below.', 'title', () => UIP.title()],
    ['main', 'Main menu', 'Your notes (Nov 27): denser, real embers (sparks streaking up and cooling, no circles); the title\'s glow a soft haze, not blocky; the orange line clear of the letters; the words larger. Continue, New, Load, Co-op Party, Settings, Quit.', 'title', () => UIP.mainmenu()],
    ['m_load', 'Load', 'Your picks: every save with its picture, Delete (asked first; the save is put aside in Saves\\Deleted) and a filter by character.', 'title', () => UIP.mload()],
    ['m_settings', 'Settings', 'Your pick: tabs on one page - Graphics, Display, Gameplay, Controls, Keybinds, Audio - centred with the screen and SETTINGS (your note). What needs a restart is saved now and marked RESTART. The same page opens from the Esc menu\'s Settings in game.', 'title', () => UIP.msettings()],
    ['m_keys', 'Settings: Keybinds', 'Your picks: the Curse\'s keys and Skyrim\'s controls, keyboard & mouse and controller, every one rebindable - choose one, press the new key (Esc cancels); the same key twice shows red; Reset all at the end. In the main menu and in game; the Mod Configuration menu keeps the Curse\'s keyboard keys in step.', 'title', () => UIP.mkeys()],
    ['m_party', 'Co-op party', 'Your note: the party page in the same look as the menu, your cursor over it.', 'title', () => UIP.mparty()],
    ['m_ask', 'Questions', 'Your note: Skyrim\'s questions (Start a new game?) in our words, YES and NO.', 'title', () => UIP.mask()],
    ['setup', 'New character', 'Your note: keep the current screen as it is.', 'racemenu', () => UIP.dim() + UIP.panel('A NEW LIFE', [['Ralof', '', 1], ['Hadvar'], ['Survival Mode', 'On']], 'mid')],
    ['loading', 'Loading screens', 'Your note: the painting always covers the whole screen on your monitor and your laptop (any shape of screen: it fills, never letterboxed). A line of lore, a thin progress line.', 'loadscreen', () => UIP.loadline('The souls Alduin holds are restless. Free a city and its dead sleep.')],
  ]],
  ['coop', 'Co-op (1-4 players)', [
    ['co_team', 'The party', 'Bottom right above your essence: each player\'s name in their colour (BO3\'s white, blue, yellow, green), their essence and health.', 'night', () => NIGHT_HUD() + UIP.team([['Noah', '#f2efe6', '12,480', .9], ['Shane', '#5aa7ff', '9,215', .55], ['Kade', '#f2d14a', '14,030', .3, 1], ['Mira', '#5fd16a', '6,870', 1]])],
    ['co_down', 'A friend is down', 'Your note (Nov 29): over them, from any range - pinned to the screen\'s edge when they\'re off it - their name over their bleed-out bar; hold Activate by them for 10 s to lift them, and both of you see the revive fill (their bar stops draining while you do; let go and it starts over).', 'night2', () => UIP.compass() + UIP.downmark(52, 40, 'Kade', .55, .4) + UIP.reviving('Kade', .4)],
    ['co_bleed', 'You are down', 'Your note (Nov 29): the death screen\'s bar reversed - full, draining over 45 s from green to yellow halfway to red at the end. A friend reviving you holds it and you see their 10 s fill. Empty: you\'re dead until the night ends, watching the others from behind them; if everyone falls, every game loads the host\'s last dawn save.', 'night', () => UIP.bleed(.62, 'Shane', .4), 'grey'],
    ['co_plates', 'Names over the party', 'Each player\'s name and class over their head, in their colour; fades out past 40 m.', 'village', () => UIP.plate(38, 40, 'Shane', 'Summoner', '#5aa7ff') + UIP.plate(63, 46, 'Mira', 'Spellsword', '#5fd16a')],
    ['co_score', 'The scoreboard', 'Hold Tab (or Back): BO3\'s scoreboard - each player\'s essence, kills, downs, revives and the trial steps they did (your note: no headshots).', 'night2', () => UIP.dim() + UIP.score(12, [['Noah', '#f2efe6', 'Destruction', '12,480', 431, 2, 5, 6], ['Shane', '#5aa7ff', 'Summoner', '9,215', 302, 4, 3, 4], ['Kade', '#f2d14a', 'Alchemist', '14,030', 455, 1, 6, 7], ['Mira', '#5fd16a', 'Spellsword', '6,870', 210, 3, 1, 2]])],
    ['co_trial', 'A shared trial', 'Above the altar: the trial\'s count for the whole party, and who helped.', 'trial', () => UIP.altarq(50, 21, 'LAY THE RESTLESS TO REST', 'The party: 18 / 25  &middot;  Noah 7  Shane 5  Kade 4  Mira 2', .72)],
    ['co_feed', 'Joins and falls', 'Top right, small, fading on its own: who joined, who fell, who was lifted.', 'village', () => UIP.feed([['#5aa7ff', 'Shane joined the night'], ['#f2d14a', 'Kade fell'], ['#f2efe6', 'Noah lifted Kade']])],
  ]],
  ['skyrim', 'Skyrim\'s menus, ours', [
    ['inv_re', 'Inventory: recoloured', 'Untarnished UI\'s layout as you have it, in the Curse\'s colours and type.', 'night2', () => UIP.inv('re', 'items'), 'blur'],
    ['inv_new', 'Inventory: remade', 'Your notes (Nov 29): no words under the model, and the model much larger, nearly filling the card\'s bottom right - for every item, Skyrim\'s and every mod\'s (it\'s the game\'s own model of each). Every one of Skyrim\'s categories is here (they\'re read from the game), so the whole of Skyrim can be played from it.', 'night2', () => UIP.inv('new', 'items'), 'blur'],
    ['mag_re', 'Magic: recoloured', 'Untarnished UI\'s magic list in the Curse\'s colours, each spell its element icon.', 'firstperson', () => UIP.inv('re', 'magic'), 'blur'],
    ['mag_new', 'Magic: remade', 'Your notes (Nov 29): every school as a tab - Alteration, Illusion, Destruction, Conjuration, Restoration, Powers, Shouts, Active Effects (read from the game, so every spell of Skyrim\'s and every mod\'s) - and the spell\'s own model large under its card at the bottom right: Skyrim\'s own spell model, as its magic menu shows it (your note, Nov 29) - here Chain Lightning\'s ball of crackling lightning.', 'firstperson', () => UIP.inv('new', 'magic'), 'blur'],
    ['tab_re', 'Tab menu: recoloured', 'Skyrim\'s Tab menu (Items, Magic, Quests, Map, Level up) in the Curse\'s colours.', 'tween', () => UIP.inv('re', 'tab')],
    ['j_quests', 'Your journal: Quests', 'Your notes (Nov 29): gold, not orange; the list and the page each half of the window, the page centred; no compass line; no Lore (the altar and the book tell it). Every Skyrim quest you have - main, factions, Daedric, side, miscellaneous, completed, the DLCs\' and other mods\' too - with its description (the newest entry of Skyrim\'s own journal for it) and its objectives; the Curse\'s own on top.', 'village', () => UIP.dim() + UIP.journal('QUESTS')],
    ['j_stats', 'Your journal: Stats', 'Built (Nov 28 night, your note): Skyrim\'s figures first - health, magicka, stamina, armour, carrying, gold, dragon souls, your best skills - then the Curse\'s and your records.', 'village', () => UIP.dim() + UIP.journal('STATS')],
    ['j_system', 'Your journal: System', 'Your note (Nov 29): not words stacked - eight tiles in two columns, each with its glyph, its name and a line on what it does (Save says why when you can\'t: not at night). Up / down a row, left / right a column, or the mouse.', 'village', () => UIP.dim() + UIP.journal('SYSTEM')],
    ['tab_new', 'Tab menu: remade', 'Our own: four carved medallions round you - Skills, Items, Map and Magic, as in the game - your class and level above (your note, Nov 28), the level\'s progress under it. Each sign is alive (your note, Nov 29): the skills\' bars rising in turn, the pack swaying with a coin flashing out, the map\'s route drawing itself under a swinging needle, and on Magic an arcane circle turning round a living flame with sparks orbiting it.', 'village', () => UIP.inv('new', 'tab')],
  ]],
];
// where each stands: in the game now (in its old look), kept, next (to be built in the picked direction), Skyrim's own
const UI_STATE = { night: 'next', quests: 'next', compass: 'next', essence: 'next', perks: 'next', boss: 'next', foehp: 'next', hit: 'in', marker: 'next', between: 'in',
  e_compass: 'edge', e_shout: 'edge', e_subs: 'edge', e_notify: 'edge', e_levelup: 'edge', e_prompt: 'edge', weapon: 'next', slain: 'next', subs: 'in', death: 'next', msg: 'next', altarmenu: 'next', armory: 'next', perkmenu: 'next', thuum: 'next', trialsmenu: 'next', talk: 'next',
  tablet: 'next', classpick: 'next', codex: 'keep', boot: 'in', main: 'in', m_load: 'in', m_settings: 'in', m_keys: 'in', m_party: 'in', m_ask: 'in', setup: 'keep', loading: 'in',
  co_team: 'next', co_down: 'next', co_bleed: 'next', co_plates: 'next', co_score: 'next', co_trial: 'next', co_feed: 'next',
  sb_now: 'pick3', sb_a: 'pick3', sb_b: 'pick3', sb_c: 'pick3', inv_re: 'menu', inv_new: 'menu', mag_re: 'menu', mag_new: 'menu', tab_re: 'menu', tab_new: 'menu' };
// the two ways for each of Skyrim's menus (pick one of each pair)
const MENU_PAIRS = { sb_now: 'sb', sb_a: 'sb', sb_b: 'sb', sb_c: 'sb', inv_re: 'inv', inv_new: 'inv', mag_re: 'mag', mag_new: 'mag', tab_re: 'tab', tab_new: 'tab' };
function uiStage(frame, dir, inner, extra) {   // (D and E are built on A's places: the same screen, a new look)
  const cls = dir === 'A' ? 'dA' : 'dA d' + dir;
  return `<div class="stage ${cls}${extra ? ' ' + extra : ''}"><div class="bg" style="background-image:url('frames/${frame}.jpg')"></div>${inner}</div>`;
}
// ---- the Echo Altar's own art: tab icons, the class painting, every brew's icon
const ico = d => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
const ALTAR_TABS = [
  ['kit', 'Your Kit', ico('M12 2l7 3v6c0 5-3.5 9-7 11-3.5-2-7-6-7-11V5z M12 6v12 M8 10h8')],
  ['armory', 'Armory', ico('M5 19L19 5 M15 5h4v4 M5 15l4 4 M3 21l3-3 M9 9l-4-4 M5 5v3 M5 5h3')],
  ['brews', 'Brews', ico('M9 3h6 M10 3v5l-4 8a3 3 0 003 5h6a3 3 0 003-5l-4-8V3 M7.5 14h9')],
  ['thuum', 'Thu\'um', ico('M4 12c3-6 6-6 8 0s5 6 8 0 M4 7c3-4 6-4 8 0 M12 17c2 4 5 4 8 0')],
  ['trials', 'Trials', ico('M12 3a9 9 0 110 18 9 9 0 010-18z M12 7v5l3 3 M3 12h2 M19 12h2')],
  ['talk', 'Talk', ico('M4 5h16v10H9l-5 4z M8 9h8 M8 12h5')],
];
const ART = n => `art/${n}`;
const BREWS = [['trollshide', 'Troll\'s Hide Mead', '+50 health', '3,000', 1], ['stormrunner', 'Stormrunner Brew', 'Run faster, sprint longer', '3,000', 1], ['laststand', 'Last Stand Ale', 'Fight on the ground when you fall', '3,000', 1],
  ['quickrevive', 'Quick Revive Draught', 'Lift a friend twice as fast', '3,000'], ['dragonsblood', 'Dragonsblood Cider', 'Shouts recover faster', '3,000'], ['manafont', 'Mana Font Draught', 'Magicka flows back faster', '3,000'],
  ['bladesong', 'Bladesong Mead', 'Faster swings', '3,000'], ['spellguard', 'Spellguard Ale', 'Less harm from magic', '3,000']];
const ALTAR_BODY = {
  kit: () => `<div class="akit"><div class="apaint" style="background-image:url('${ART('cls_magicschooldestruction.jpg')}')"><b>DESTRUCTION</b><small>Tier II &middot; Battle-mage</small></div>
    <div class="alist"><div class="arow on"><img src="${ART('el_arcane.png')}" alt=""><span>Carian Wand<small>Glintstone Mist &middot; Tier II</small></span><em>Upgrade &middot; 8,000</em></div>
    <div class="arow"><img src="${ART('el_fire.png')}" alt=""><span>Destruction Set<small>Arch-Mage\'s robes &middot; Tier I</small></span><em>Claim</em></div>
    <div class="arow"><img src="${ART('el_shock.png')}" alt=""><span>Spells<small>6 learned &middot; 2 to claim</small></span><em>Open</em></div>
    <div class="abrews">${BREWS.filter(b => b[4]).map(b => `<img src="${ART(b[0] + '.png')}" alt="${b[1]}" title="${b[1]}">`).join('')}<small>Your brews</small></div></div></div>`,
  armory: () => `<div class="alist wide">${[['el_fire', 'Fire Flask', 3, '4,000'], ['el_frost', 'Frost Flask', 2, '3,000'], ['el_shock', 'Shock Flask', 1, '2,000', 1], ['el_poison', 'Acid Flask', 0, 'locked'], ['el_sun', 'Holy Water', 0, 'locked']].map(([i, n, t, c, on]) => `<div class="arow${on ? ' on' : ''}${c === 'locked' ? ' lock' : ''}"><img src="${ART(i + '.png')}" alt=""><span>${n}<small class="pips">${[1, 2, 3].map(k => `<i class="${k <= t ? 'f' : ''}"></i>`).join('')}</small></span><em>${c}</em></div>`).join('')}</div>`,
  brews: () => `<div class="agrid">${BREWS.map(([id, n, d, c, have], i) => `<div class="abrew${have ? ' have' : ''}${i === 3 ? ' on' : ''}"><img src="${ART(id + '.png')}" alt=""><b>${n}</b><span>${d}</span><em>${have ? 'Drunk' : c}</em></div>`).join('')}</div>`,
  thuum: () => `<div class="athu"><b>UNRELENTING FORCE</b><small>Whiterun &middot; 2 of 3 words</small><div class="c-words" style="position:static;transform:none;justify-content:center;margin-top:calc(1.6 * var(--u))">${['FUS', 'RO', 'DAH'].map((w, i) => `<b class="${i < 2 ? 'on' : ''}">${w}</b>`).join('')}</div><p>The last word: slay the dragon that comes on night 15.</p></div>`,
  trials: () => `<div class="apath">${[['Lay the Restless to Rest', 'done'], ['The Stone\'s Whisper', 'next'], ['Repeat the Echo', ''], ['Break the Priest\'s Seals', '']].map(([n, st], i) => `<div class="ast ${st}"><span>${['I', 'II', 'III', 'IV'][i]}</span><b>${n}</b><small>${st === 'done' ? 'Done' : st === 'next' ? 'Next - tonight' : 'Locked'}</small></div>`).join('<i></i>')}</div>`,
  talk: () => `<div class="atalk"><div class="alist">${[['The story so far', '2 new', 1], ['This city', '1 new'], ['Your path', ''], ['Who are you?', '']].map(([n, c, on]) => `<div class="arow${on ? ' on' : ''}"><span>${n}</span><em>${c}</em></div>`).join('')}</div><p class="aq">"Alduin feeds on the dead of Skyrim. Each city you free takes a mouthful back from him."<small>FELLDIR THE OLD</small></p></div>`,
};
const CLASSPICK = () => `<div class="c-classart">${[['cls_magicconjurer.jpg', 'Summoner', 'Radiant Quarterstaff'], ['cls_magicschooldestruction.jpg', 'Destruction', 'Carian Wand'], ['cls_skillalchemyalchemist.jpg', 'Alchemist', 'Shadowflame Scythe'], ['cls_magicbattlemage.jpg', 'Spellsword', 'Spellbound Rapier']].map(([p, n, w], i) => `<div class="${i === 2 ? 'on' : ''}" style="background-image:url('${ART(p)}')"><b>${n}</b><span>${w}</span></div>`).join('')}</div><div class="c-classhead"><b>CHOOSE YOUR PATH</b><small>Each player picks their own path.</small></div>`;
// ---- Skyrim's menus: recoloured (Untarnished UI's layout) or remade (ours)
const SPELLS = [['el_fire', 'Fireball', 'Adept', '45'], ['el_frost', 'Ice Spike', 'Apprentice', '27'], ['el_shock', 'Chain Lightning', 'Adept', '52'], ['el_arcane', 'Arcane Cascade', 'Apprentice', '20'], ['el_sun', 'Searing Grasp', 'Expert', '45/s'], ['el_fire', 'Wall of Flames', 'Adept', '38']];
// (Noah, Nov 30, the new Magic menu: "This needs to be updated to the new inventory models") each spell's own model, as the game shows it
// (tools/spellmenu.py, the Spell models tab): the list's small ones and the big one turning beside the chosen spell
const SPELL_MODEL = { 'Fireball': 'destruction_fire_2', 'Ice Spike': 'destruction_frost_1', 'Chain Lightning': 'destruction_shock_1', 'Arcane Cascade': 'spellsword_blood_3', 'Searing Grasp': 'spellsword_sun_3', 'Wall of Flames': 'destruction_walls_1' };
// (Noah, Nov 30, the new Inventory: "show the actual model for the weapon with its finalized look animations") its chosen item a
// Legendary that wears its look in the game - Soulrender, in the look you picked, turning, centred in the card's box
const INV_NEW = [['Carian Wand', 'Wand', '24', 'Epic'], ['Destruction Set: Robes', 'Robes', '', ''], ['Soulrender', 'Tablet &middot; 30 uses', '', 'Legendary'], ['Fire Flask', 'Flask', '3', '']];
const ITEMS = [['Carian Wand', 'Wand', '24', 'Epic'], ['Destruction Set: Robes', 'Robes', '', ''], ['Frostmourn', 'Tablet &middot; 66 uses', '31', 'Epic'], ['Fire Flask', 'Flask', '3', ''], ['Sweetroll', 'Food', '', ''], ['Troll\'s Hide Mead', 'Brew', '', '']];
// (Noah, Nov 29: "make the icons for each category animated that makes sense for the menu"; Nov 30: "the animations for the icons
// should be very high quality with 4k effects and 60fps so it's smooth and has a clean loop of the animation") the Tab menu's four
// medallions as the game draws them (src/HudMenus.inl: Skills above, Items right, Map below, Magic left): each sign a flipbook drawn
// ahead (tools/tabicons.py) - 120 frames, a 2 s loop at 60 fps - the skills' bars rising in turn under drifting embers, the pack
// swaying with a coin flipping out of it, the map's route drawing itself to its mark under a swinging needle, an arcane circle
// turning round a living flame with sparks orbiting it (here at 128 px a frame; the game's at 256)
const TAB_ICONS = ['SKILLS', 'ITEMS', 'MAP', 'MAGIC'].map((t, i) => [t, `<i class="tsign" data-k="${i}"></i>`]);
// (Nov 30) the menus' turning models: the Inventory's weapon in its look, the Magic menu's spells in 3D - set going as a screen shows
// them, let go when it's gone
const UI3D = [];
setInterval(() => {
  if (typeof GL === 'undefined' || !GL.ok) return;
  for (let i = UI3D.length - 1; i >= 0; i--) if (!UI3D[i].cv.isConnected) { GL.remove(UI3D[i]); UI3D.splice(i, 1); }
  document.querySelectorAll('canvas[data-sp3d]').forEach(cv => { if (cv.__view) return; const m = ((typeof D !== 'undefined' && D.spellmodels) || {})[cv.dataset.sp3d]; if (m) UI3D.push(spellView(cv, m, { fill: cv.classList.contains('mini') ? 1.1 : 0.92 })); });
  document.querySelectorAll('canvas[data-inv3d]').forEach(cv => { if (cv.__view || cv.__v) return; const v = view3d(cv, cv.dataset.inv3d, { look: cv.dataset.look || 'o1', spin: true }); if (v) { v.scene.background = null; UI3D.push(v); } });
}, 400);
(function tabSignLoop() {
  const f = Math.floor(performance.now() / 1000 * 60) % 120, c = f % 12, r = Math.floor(f / 12);
  document.querySelectorAll('.tsign').forEach(el => { if (el.offsetParent) el.style.backgroundPosition = `${c / 11 * 100}% ${(+el.dataset.k * 10 + r) / 39 * 100}%`; });
  requestAnimationFrame(tabSignLoop);
})();
// (Noah, Nov 29: "the magic model previews needs to look like the base skyrim element inventory models") Skyrim's own magic menu
// shows each spell's own model turning: a ball of its element - for lightning a white-hot core inside a sphere of arcs that crack
// and jump every instant, for fire a churning ball of flame, for frost a cold mist round ice - drawn live here the way it looks
function skSpellFrame(cv, t) {
  const x = cv.getContext('2d'), W = cv.width, c = W / 2, R = W * .3, el = cv.dataset.el || 'shock';
  x.clearRect(0, 0, W, W); x.globalCompositeOperation = 'lighter';
  const pal = { shock: ['rgba(120,170,255,', 'rgba(210,230,255,'], fire: ['rgba(255,110,30,', 'rgba(255,220,140,'], frost: ['rgba(110,190,255,', 'rgba(230,248,255,'] }[el];
  const halo = x.createRadialGradient(c, c, 0, c, c, R * 1.6); halo.addColorStop(0, pal[1] + '.9)'); halo.addColorStop(.25, pal[0] + '.55)'); halo.addColorStop(1, pal[0] + '0)');
  x.fillStyle = halo; x.beginPath(); x.arc(c, c, R * 1.6, 0, 7); x.fill();
  if (el === 'shock') {
    const seed = Math.floor(t * 14); let r = seed * 9301 + 49297; const rnd = () => ((r = (r * 9301 + 49297) % 233280) / 233280);
    for (let a = 0; a < 9; a++) {   // the arcs: from the core out to the sphere, jagged, every one new each instant
      const an = rnd() * 6.283, el2 = (rnd() - .5) * 2.4, ex = c + Math.cos(an) * R * Math.cos(el2 * .5), ey = c + Math.sin(an) * R * .95 + Math.sin(el2) * R * .2;
      x.beginPath(); x.moveTo(c, c); const n = 7;
      for (let i = 1; i <= n; i++) { const q = i / n, j = (1 - q) * q * R * .5; x.lineTo(c + (ex - c) * q + (rnd() - .5) * j, c + (ey - c) * q + (rnd() - .5) * j); }
      x.strokeStyle = pal[0] + '.5)'; x.lineWidth = W * .018; x.stroke(); x.strokeStyle = pal[1] + '.95)'; x.lineWidth = W * .006; x.stroke();
    }
    x.strokeStyle = pal[0] + '.35)'; x.lineWidth = W * .004; x.beginPath(); x.ellipse(c, c, R, R * .95, t * .7, 0, 7); x.stroke();
  }
  const core = x.createRadialGradient(c, c, 0, c, c, R * .35); core.addColorStop(0, 'rgba(255,255,255,1)'); core.addColorStop(.5, pal[1] + '.8)'); core.addColorStop(1, pal[1] + '0)');
  x.fillStyle = core; x.beginPath(); x.arc(c, c, R * (.33 + .04 * Math.sin(t * 23)), 0, 7); x.fill();
  x.globalCompositeOperation = 'source-over';
}
(function skSpellLoop() {
  const t = performance.now() / 1000, M = (typeof D !== 'undefined' && D.spellmodels) || {};
  document.querySelectorAll('canvas.sk-spell').forEach(cv => {
    if (!cv.offsetParent) return;
    if (cv.dataset.sp && M[cv.dataset.sp] && typeof spDraw === 'function') spDraw(cv, M[cv.dataset.sp], t, true);   // (our own spell models)
    else skSpellFrame(cv, t);
  });
  requestAnimationFrame(skSpellLoop);
})();
const INV = {
  items: m => m === 're'
    ? `<div class="m-re"><div class="mh"><b>ALL</b><span>FILTER</span><span>SETTINGS</span></div><div class="mcol"><span>NAME</span><span>TYPE</span><span>DMG</span><span>VALUE</span></div>${ITEMS.map((r, i) => `<div class="mrow${i === 2 ? ' on' : ''}"><span>${r[0]}</span><span>${r[1]}</span><span>${r[2]}</span><span>${r[3]}</span></div>`).join('')}<div class="mcard"><b>FROSTMOURN</b><span>Every 3rd hit chains lightning to 2 more.</span></div></div>`
    : `<div class="m-new"><div class="mtabs">${['ALL', 'FAVORITES', 'WEAPONS', 'APPAREL', 'POTIONS', 'SCROLLS', 'FOOD', 'INGREDIENTS', 'BOOKS', 'KEYS', 'MISC'].map((t, i) => `<span class="${i === 1 ? 'on' : ''}">${t}</span>`).join('')}</div><div class="mlist">${INV_NEW.map((r, i) => `<div class="mrow${i === 2 ? ' on' : ''}"><i class="${r[3] ? 'r-' + r[3].toLowerCase() : ''}"></i><span>${r[0]}<small>${r[1]}</small></span><em>${r[2]}</em></div>`).join('')}</div><div class="mdet"><small class="r-legendary">LEGENDARY &middot; TABLET OF MYSTERIES</small><b>Soulrender</b><div class="mstats"><span>Uses<b>30</b></span><span>Souls<b>4/10</b></span><span>Element<b>Spirit</b></span></div><p>Every kill traps a soul. Heavy with a full gem: three spectral warriors rise and fight beside you.</p><div class="muse"><i style="--v:100%"></i></div><div class="mmodel big model3d"><canvas data-inv3d="tab_soulrender" data-look="${((typeof DB !== 'undefined' && DB.get('tabnew', 'soulrender')) || {}).look || 'o2'}" aria-label="Soulrender, turning, wearing its look"></canvas></div></div></div>`,
  magic: m => m === 're'
    ? `<div class="m-re"><div class="mh"><b>DESTRUCTION</b><span>FILTER</span><span>SETTINGS</span></div><div class="mcol"><span>NAME</span><span>LEVEL</span><span>COST</span></div>${SPELLS.map((r, i) => `<div class="mrow${i === 2 ? ' on' : ''}"><span><img src="${ART(r[0] + '.png')}" alt="">${r[1]}</span><span>${r[2]}</span><span>${r[3]}</span></div>`).join('')}<div class="mcard"><b>CHAIN LIGHTNING</b><span>Lightning that leaps to 2 more of the dead.</span></div></div>`
    : `<div class="m-new"><div class="mtabs">${['ALL', 'FAVORITES', 'ALTERATION', 'ILLUSION', 'DESTRUCTION', 'CONJURATION', 'RESTORATION', 'POWERS', 'SHOUTS', 'ACTIVE EFFECTS'].map((t, i) => `<span class="${i === 4 ? 'on' : ''}">${t}</span>`).join('')}</div><div class="mlist">${SPELLS.map((r, i) => `<div class="mrow${i === 2 ? ' on' : ''}"><canvas class="sk3d mini" data-sp3d="${SPELL_MODEL[r[1]]}"></canvas><span>${r[1]}<small>${r[2]}</small></span><em>${r[3]}</em></div>`).join('')}</div><div class="mdet"><small>DESTRUCTION &middot; ADEPT</small><b>Chain Lightning</b><div class="mstats"><span>Magicka<b>52</b></span><span>Damage<b>40</b></span><span>Leaps<b>2</b></span></div><p>Lightning that strikes one of the dead and leaps to 2 more.</p><div class="mmodel big model3d spell3d" aria-hidden="true"><canvas class="sk3d" data-sp3d="destruction_shock_1"></canvas></div></div></div>`,
  tab: m => m === 're'
    ? `<div class="m-tabre"><div class="mlvl">LEVEL 24 <i style="--v:62%"></i><span>Night 12 &middot; Whiterun</span></div><div class="mitems">${['ITEMS', 'MAGIC', 'QUESTS', 'MAP', 'LEVEL UP'].map((t, i) => `<span class="${i === 0 ? 'on' : ''}">${t}</span>`).join('')}</div></div>`
    : `<div class="m-tabnew"><div class="mtop"><b>DESTRUCTION</b><span>LEVEL 24</span></div>${TAB_ICONS.map(([t, svg], i) => `<div class="medal m${i}${i === 3 ? ' on' : ''}">${svg}<b>${t}</b></div>`).join('')}<div class="mbot"><i style="--v:62%"></i></div></div>`,
};

// ---- (Dec 3) his ask: "can you also give me previews for what the crosshair could look like?" - today there is none (his note:
// "remove the crosshair from the UI it looks cleaner without it"); eight to choose from, drawn at true size over his own frames
const XH_SVG = {
  none: '',
  dot: '<circle cx="50" cy="50" r="3.2" class="f"/>',
  ticks: '<path d="M50 30v12M50 58v12M30 50h12M58 50h12" class="s"/>',
  ring: '<path d="M50 34a16 16 0 0 1 16 16M66 50a16 16 0 0 1-16 16M50 66a16 16 0 0 1-16-16M34 50a16 16 0 0 1 16-16" class="s ring"/><circle cx="50" cy="50" r="1.8" class="f"/>',
  eye: '<path d="M50 36 59 50 50 64 41 50z" class="s thin"/><path d="M50 43.5v13" class="s"/>',
  chevron: '<path d="M41 57 50 47 59 57" class="s"/><circle cx="50" cy="40" r="1.6" class="f"/>',
  dynamic: '<g class="dyn"><path d="M50 28v12" class="s t"/><path d="M50 60v12" class="s b"/><path d="M28 50h12" class="s l"/><path d="M60 50h12" class="s r"/></g><circle cx="50" cy="50" r="1.5" class="f"/>',
  sigil: '<circle cx="50" cy="50" r="13" class="s thin dash"/><path d="M50 41v18M45 46l10 8M55 46l-10 8" class="s thin"/>',
};
UIP.cross = id => `<div class="c-xh x-${id}"><svg viewBox="0 0 100 100" aria-hidden="true">${XH_SVG[id]}</svg></div>`;
const XH_LIST = [
  ['none', 'None', 'Before your pick: no crosshair (your note, Nov 24: "it looks cleaner without it"). The wands, the bow and the Javelin still aim at the centre of the screen.'],
  ['dot', 'Ember dot (your pick, in the game)', 'Your pick, built in d35d5af. A single small dot in the Curse\'s ember gold with a thin dark edge, so it reads on snow and on night sky. The least you can have.'],
  ['ticks', 'Four ticks', 'Four short strokes round an empty centre - the classic, kept thin and small so nothing under it is covered.'],
  ['ring', 'Broken ring', 'A thin ring in four arcs with a dot in the middle, like the altar\'s rune ring in small.'],
  ['eye', 'Dragon\'s eye', 'A narrow diamond with a slit through it, a dragon\'s eye: the Curse\'s own shape.'],
  ['chevron', 'Chevron', 'BO3\'s chevron: a small point-up V with a dot over it.'],
  ['dynamic', 'Opening ticks', 'Four ticks that spread apart as you move, swing or cast and close again when you stand still - it shows when your aim is steady.'],
  ['sigil', 'Rune sigil', 'A faint dashed circle with a dragon-script mark in it, barely there until you look for it.'],
];
UI_SCREENS[0][2].push(...XH_LIST.map(([id, n, w], i) => ['xh_' + id, 'Crosshair: ' + n, w, i % 2 ? 'night2' : 'firstperson', () => UIP.cross(id)]));
XH_LIST.forEach(([id]) => { UI_STATE['xh_' + id] = 'pickx'; MENU_PAIRS['xh_' + id] = 'xh'; });

// ---- (Dec 3) the Skills and the Map in our look (his pick, Dec 2: "Yes, design them in the workshop first") - two ways each
const SKILLS = [['Destruction', 62, .4, 1], ['Conjuration', 34, .7], ['Alteration', 28, .2], ['Restoration', 31, .5], ['Illusion', 19, .1], ['Enchanting', 22, .3],
  ['One-handed', 45, .6], ['Two-handed', 18, .1], ['Archery', 26, .8], ['Block', 21, .2], ['Heavy Armor', 15, 0], ['Smithing', 24, .4],
  ['Light Armor', 38, .3], ['Sneak', 29, .5], ['Lockpicking', 17, .1], ['Pickpocket', 15, 0], ['Speech', 23, .6], ['Alchemy', 27, .2]];
const PERKS = [['Novice Destruction', 1, 50, 55], ['Apprentice Destruction', 1, 50, 38], ['Adept Destruction', 1, 50, 21], ['Expert Destruction', 0, 50, 6],
  ['Augmented Flames', 1, 28, 44], ['Augmented Frost', 1, 72, 44], ['Augmented Shock', 0, 50, 70], ['Intense Flames', 0, 22, 26], ['Deep Freeze', 0, 78, 26], ['Impact', 0, 64, 62]];
const PERK_LINKS = [[0, 1], [1, 2], [2, 3], [0, 4], [0, 5], [0, 6], [4, 7], [5, 8], [6, 9]];
const perkSky = () => `<svg class="pk" viewBox="0 0 100 80" aria-hidden="true">${PERK_LINKS.map(([a, b]) => `<line x1="${PERKS[a][2]}" y1="${PERKS[a][3]}" x2="${PERKS[b][2]}" y2="${PERKS[b][3]}" class="${PERKS[a][1] && PERKS[b][1] ? 'on' : ''}"/>`).join('')}${PERKS.map(([n, on, x, y], i) => `<g class="${on ? 'on' : ''}${i === 2 ? ' sel' : ''}"><circle cx="${x}" cy="${y}" r="${i === 2 ? 2.6 : 1.8}"/><text x="${x}" y="${y + 5.5}">${n}</text></g>`).join('')}</svg>`;
UIP.skills = m => m === 'a'
  ? `<div class="m-skA"><div class="top"><b>DESTRUCTION</b><span>LEVEL 24 &middot; 2 PERKS TO SPEND</span><i style="--v:62%"></i></div>${perkSky()}<div class="row">${SKILLS.slice(0, 7).map(([n, l, v], i) => `<div class="sk${i === 0 ? ' on' : ''}"><b>${l}</b><span>${n}</span><i style="--v:${v * 100}%"></i></div>`).join('')}</div><div class="card"><small>ADEPT DESTRUCTION &middot; NEEDS 50</small><b>Adept Destruction</b><p>Cast Adept level Destruction spells for half magicka.</p></div></div>`
  : `<div class="m-skB"><div class="top"><b>SKILLS</b><span>LEVEL 24 &middot; 2 PERKS TO SPEND</span><i style="--v:62%"></i></div><div class="cols">${[['MAGE', 0], ['WARRIOR', 6], ['THIEF', 12]].map(([h, o]) => `<div class="col"><small>${h}</small>${SKILLS.slice(o, o + 6).map(([n, l, v, on]) => `<div class="sk${on ? ' on' : ''}"><span>${n}</span><b>${l}</b><i style="--v:${v * 100}%"></i></div>`).join('')}</div>`).join('')}</div><div class="tree"><small>DESTRUCTION &middot; 62</small>${perkSky()}<p><b>Adept Destruction</b> - cast Adept level Destruction spells for half magicka.</p></div></div>`;
const MAP_PINS = [['Whiterun', 47, 52, 'free'], ['Riverwood', 44, 63, 'free'], ['Solitude', 30, 18, 'curse'], ['Windhelm', 72, 33, 'curse'], ['Markarth', 9, 50, 'curse'], ['Riften', 78, 74, 'curse'], ['Falkreath', 33, 78, 'curse'], ['Morthal', 37, 30, 'curse'], ['Dawnstar', 50, 18, 'curse'], ['Winterhold', 75, 16, 'curse']];
const mapBg = () => `<div class="mapbg" aria-hidden="true"><svg viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M2 14 C14 8 30 12 42 9 S70 6 86 9 98 16 98 16 L98 92 L2 92Z" class="land"/><path d="M8 40c10 4 20-2 30 4s22 2 30 8 18 0 28 6" class="ridge"/><path d="M4 66c12-3 18 5 30 1s20 6 32 2 18 4 30 0" class="ridge"/><path d="M40 52c6 6 2 14 8 22" class="river"/></svg><span class="note">Skyrim's own 3D map shows here</span></div>`;
const mapPins = () => MAP_PINS.map(([n, x, y, k]) => `<div class="pin ${k}" style="left:${x}%;top:${y}%"><i></i><span>${n}</span></div>`).join('') + `<div class="pin tab" style="left:51%;top:58%"><i></i><span>Tablet of Mysteries</span></div><div class="pin you" style="left:45%;top:61%"><i></i></div>`;
UIP.mapui = m => m === 'a'
  ? `<div class="m-mapA">${mapBg()}${mapPins()}<div class="top"><b>WHITEBRIDGE &middot; WHITERUN HOLD</b><span>NIGHT 12 IN 2 HOURS</span></div><div class="rose">N</div><div class="legend"><span class="free"><i></i>Echo Altar, freed</span><span class="curse"><i></i>Echo Altar, cursed</span><span class="tab"><i></i>Tablet of Mysteries</span><span class="q"><i></i>Your quest</span></div></div>`
  : `<div class="m-mapB">${mapBg()}${mapPins()}<div class="side"><small>THE CITIES</small>${MAP_PINS.map(([n, , , k], i) => `<div class="city ${k}${i === 2 ? ' on' : ''}"><b>${n}</b><span>${k === 'free' ? 'Freed' : i === 2 ? 'Cursed &middot; 2 of 4 trials' : 'Cursed'}</span></div>`).join('')}<p>Select a freed city to travel to its Echo Altar.</p></div></div>`;
UI_SCREENS.find(g => g[0] === 'skyrim')[2].push(
  ['sk_a', 'Skills: A, the stars kept', 'Your pick, in the game (d32f9ab), with Skyrim\'s own perk stars and lines (your answer). Skyrim\'s own constellations stay (its 3D sky behind), in our look: each skill a carved tablet along the bottom with its level and a thin ember bar, the chosen skill\'s perks as gold stars and lines above, the perk you point at in a card at the right; your level and perks to spend at the top.', 'night2', () => UIP.dim() + UIP.skills('a')],
  ['sk_b', 'Skills: B, our own page', 'All ours, like the journal: the eighteen skills in three columns (Mage, Warrior, Thief) with their levels and bars; the chosen skill\'s perk tree opens on the right as a constellation in ember, the perk you point at described under it. Up / down a skill, left / right a column, or the mouse.', 'village', () => UIP.dim() + UIP.skills('b')],
  ['map_a', 'Map: A, its frame ours', 'Skyrim\'s 3D map stays, with our parts over it: the place and hold at the top with when the next night falls, a carved compass rose, the Curse\'s markers (every Echo Altar, freed in blue or cursed in red, the Tablet, your quest in ember) and a legend at the bottom. Our cursor, not Skyrim\'s.', 'night2', () => UIP.mapui('a')],
  ['map_b', 'Map: B, with the cities', 'Your pick, in the game (d32f9ab): Skyrim\'s paper map kept exactly as it looks (your note), freed altars gold, travel as Skyrim\'s fast travel (your answers). As A, plus a panel at the left listing the ten cities: freed or cursed and how many trials are left. Select a freed city to travel straight to its Echo Altar.', 'night2', () => UIP.mapui('b')],
);
['sk_a', 'sk_b'].forEach(k => { UI_STATE[k] = 'menu'; MENU_PAIRS[k] = 'sk'; });
['map_a', 'map_b'].forEach(k => { UI_STATE[k] = 'menu'; MENU_PAIRS[k] = 'map'; });
