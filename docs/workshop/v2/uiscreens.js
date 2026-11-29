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
  // (Noah, Nov 29) YOU DIED and the night; the bar fills, then the prompt comes up: A / X or Left click to Respawn (your last save)
  death: (night, kills, v) => `<div class="c-death died"><b>YOU DIED</b><span>Night ${night}</span><i style="--v:${v * 100}%"></i>${v >= 1 ? '<small class="resp"><kbd>A</kbd> / <kbd>X</kbd> &nbsp;or&nbsp; <kbd>LEFT CLICK</kbd> &nbsp;to Respawn</small>' : '<small class="resp wait">&nbsp;</small>'}</div>`,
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
    ['sb_a', 'Stat bars: A, Ember Line', 'Your note (Nov 29). Closest to yours now: one slim dark-glass box across the bottom with angled ends. Magicka on the left, health in the middle (longest), stamina on the right, each with a bright leading edge and a pale trail where it just dropped. The shout is a thin ember line under the health bar, inside the box, its word in the middle; when it is ready the line burns bright and breathes.', 'night', () => UIP.stats('a', .78, .55, .9, .62, 'FUS'), 'nobar'],
    ['sb_b', 'Stat bars: B, Dragonbone', 'Your note (Nov 29). A carved bone-and-gold frame across the bottom. Magicka and stamina on the top row, with the shout between them as a diamond gem that fills with ember from the bottom and its word inside. Health runs the full width under all three. The gem flares when the shout is ready.', 'night', () => UIP.stats('b', .78, .55, .9, 1, 'FUS'), 'nobar'],
    ['sb_c', 'Stat bars: C, Twin Wings', 'Your note (Nov 29). Symmetric, built round the shout: a ring in the middle of the box, filling clockwise in ember with its word in it. Health drains in from both ends toward the ring. Magicka sits under the left wing, stamina under the right.', 'night', () => UIP.stats('c', .78, .55, .9, .62, 'FUS'), 'nobar'],
    ['weapon', 'A Tablet weapon\'s uses', 'Your note (Nov 29): the brews are bottom left now, so the bar sits centred over the health bar, as wide - the weapon\'s name at the left, its uses at the right, in its rarity\'s colour.', 'firstperson', () => UIP.uses('FROSTMOURN', 66, 0.66, '#a84dff')],
  ]],
  ['pop', 'Pop-ups and words', [
    ['slain', 'Dragon Priest slain', 'The relic card: the priest\'s name and the relic you received.', 'boss', () => UIP.card('DRAGON PRIEST SLAIN', 'Vahlok the Jailor', 'Jailor\'s Keyhammer received')],
    ['subs', 'Subtitles', 'Felldir\'s words at his altar, centred low, his name small above.', 'altar', () => UIP.subs('FELLDIR THE OLD', 'The city is yours again. Ask, and I will answer.')],
    ['death', 'Falling', 'Your note (Nov 29): YOU DIED and the night under it, fading in slowly and growing a little the whole time, with an eerie toll as it comes up; the bar fills, then A / X or Left click to Respawn comes up - a press loads your most recent save (nothing happens on its own).', 'night', () => UIP.death(12, 431, 1), 'grey'],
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
    ['mag_new', 'Magic: remade', 'Your notes (Nov 29): every school as a tab - Alteration, Illusion, Destruction, Conjuration, Restoration, Powers, Shouts, Active Effects (read from the game, so every spell of Skyrim\'s and every mod\'s) - and the spell\'s animated model large under its card at the bottom right.', 'firstperson', () => UIP.inv('new', 'magic'), 'blur'],
    ['tab_re', 'Tab menu: recoloured', 'Skyrim\'s Tab menu (Items, Magic, Quests, Map, Level up) in the Curse\'s colours.', 'tween', () => UIP.inv('re', 'tab')],
    ['j_quests', 'Your journal: Quests', 'Your notes (Nov 29): gold, not orange; the list and the page each half of the window, the page centred; no compass line; no Lore (the altar and the book tell it). Every Skyrim quest you have - main, factions, Daedric, side, miscellaneous, completed, the DLCs\' and other mods\' too - with its description (the newest entry of Skyrim\'s own journal for it) and its objectives; the Curse\'s own on top.', 'village', () => UIP.dim() + UIP.journal('QUESTS')],
    ['j_stats', 'Your journal: Stats', 'Built (Nov 28 night, your note): Skyrim\'s figures first - health, magicka, stamina, armour, carrying, gold, dragon souls, your best skills - then the Curse\'s and your records.', 'village', () => UIP.dim() + UIP.journal('STATS')],
    ['j_system', 'Your journal: System', 'Your note (Nov 29): not words stacked - eight tiles in two columns, each with its glyph, its name and a line on what it does (Save says why when you can\'t: not at night). Up / down a row, left / right a column, or the mouse.', 'village', () => UIP.dim() + UIP.journal('SYSTEM')],
    ['tab_new', 'Tab menu: remade', 'Our own: four carved medallions round you, your class and level above (your note, Nov 28), the level\'s progress under it.', 'village', () => UIP.inv('new', 'tab')],
  ]],
];
// where each stands: in the game now (in its old look), kept, next (to be built in the picked direction), Skyrim's own
const UI_STATE = { night: 'next', quests: 'next', compass: 'next', essence: 'next', perks: 'next', boss: 'next', foehp: 'next', hit: 'in', marker: 'next', between: 'in',
  e_compass: 'edge', e_shout: 'edge', e_subs: 'edge', e_notify: 'edge', e_levelup: 'edge', e_prompt: 'edge', weapon: 'next', slain: 'next', subs: 'in', death: 'next', msg: 'next', altarmenu: 'next', armory: 'next', perkmenu: 'next', thuum: 'next', trialsmenu: 'next', talk: 'next',
  tablet: 'next', classpick: 'next', codex: 'keep', boot: 'in', main: 'in', m_load: 'in', m_settings: 'in', m_keys: 'in', m_party: 'in', m_ask: 'in', setup: 'keep', loading: 'in',
  co_team: 'next', co_down: 'next', co_bleed: 'next', co_plates: 'next', co_score: 'next', co_trial: 'next', co_feed: 'next',
  sb_a: 'pick3', sb_b: 'pick3', sb_c: 'pick3', inv_re: 'menu', inv_new: 'menu', mag_re: 'menu', mag_new: 'menu', tab_re: 'menu', tab_new: 'menu' };
// the two ways for each of Skyrim's menus (pick one of each pair)
const MENU_PAIRS = { sb_a: 'sb', sb_b: 'sb', sb_c: 'sb', inv_re: 'inv', inv_new: 'inv', mag_re: 'mag', mag_new: 'mag', tab_re: 'tab', tab_new: 'tab' };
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
const SPELLS = [['el_fire', 'Fireball', 'Adept', '45'], ['el_frost', 'Ice Spike', 'Apprentice', '27'], ['el_shock', 'Chain Lightning', 'Adept', '52'], ['el_arcane', 'Arcane Cascade', 'Apprentice', '20'], ['el_sun', 'Searing Grasp', 'Expert', '45/s'], ['el_poison', 'Acid Spray', 'Adept', '38']];
const ITEMS = [['Carian Wand', 'Wand', '24', 'Epic'], ['Destruction Set: Robes', 'Robes', '', ''], ['Frostmourn', 'Tablet &middot; 66 uses', '31', 'Epic'], ['Fire Flask', 'Flask', '3', ''], ['Sweetroll', 'Food', '', ''], ['Troll\'s Hide Mead', 'Brew', '', '']];
const INV = {
  items: m => m === 're'
    ? `<div class="m-re"><div class="mh"><b>ALL</b><span>FILTER</span><span>SETTINGS</span></div><div class="mcol"><span>NAME</span><span>TYPE</span><span>DMG</span><span>VALUE</span></div>${ITEMS.map((r, i) => `<div class="mrow${i === 2 ? ' on' : ''}"><span>${r[0]}</span><span>${r[1]}</span><span>${r[2]}</span><span>${r[3]}</span></div>`).join('')}<div class="mcard"><b>FROSTMOURN</b><span>Every 3rd hit chains lightning to 2 more.</span></div></div>`
    : `<div class="m-new"><div class="mtabs">${['ALL', 'FAVORITES', 'WEAPONS', 'APPAREL', 'POTIONS', 'SCROLLS', 'FOOD', 'INGREDIENTS', 'BOOKS', 'KEYS', 'MISC'].map((t, i) => `<span class="${i === 1 ? 'on' : ''}">${t}</span>`).join('')}</div><div class="mlist">${ITEMS.slice(0, 4).map((r, i) => `<div class="mrow${i === 2 ? ' on' : ''}"><i class="${r[3] ? 'r-' + r[3].toLowerCase() : ''}"></i><span>${r[0]}<small>${r[1]}</small></span><em>${r[2]}</em></div>`).join('')}</div><div class="mdet"><small class="r-epic">EPIC &middot; TABLET OF MYSTERIES</small><b>Frostmourn</b><div class="mstats"><span>Damage<b>31</b></span><span>Uses<b>66</b></span><span>Element<b>Frost</b></span></div><p>Every hit chills; the third freezes the one struck solid.</p><div class="muse"><i style="--v:66%"></i></div><div class="mmodel big"><img src="${ART('mdl_item.png')}" alt=""></div></div></div>`,
  magic: m => m === 're'
    ? `<div class="m-re"><div class="mh"><b>DESTRUCTION</b><span>FILTER</span><span>SETTINGS</span></div><div class="mcol"><span>NAME</span><span>LEVEL</span><span>COST</span></div>${SPELLS.map((r, i) => `<div class="mrow${i === 2 ? ' on' : ''}"><span><img src="${ART(r[0] + '.png')}" alt="">${r[1]}</span><span>${r[2]}</span><span>${r[3]}</span></div>`).join('')}<div class="mcard"><b>CHAIN LIGHTNING</b><span>Lightning that leaps to 2 more of the dead.</span></div></div>`
    : `<div class="m-new"><div class="mtabs">${['ALL', 'FAVORITES', 'ALTERATION', 'ILLUSION', 'DESTRUCTION', 'CONJURATION', 'RESTORATION', 'POWERS', 'SHOUTS', 'ACTIVE EFFECTS'].map((t, i) => `<span class="${i === 4 ? 'on' : ''}">${t}</span>`).join('')}</div><div class="mlist">${SPELLS.map((r, i) => `<div class="mrow${i === 2 ? ' on' : ''}"><img src="${ART(r[0] + '.png')}" alt=""><span>${r[1]}<small>${r[2]}</small></span><em>${r[3]}</em></div>`).join('')}</div><div class="mdet"><small>DESTRUCTION &middot; ADEPT</small><b>Chain Lightning</b><div class="mstats"><span>Magicka<b>52</b></span><span>Damage<b>40</b></span><span>Leaps<b>2</b></span></div><p>Lightning that strikes one of the dead and leaps to 2 more.</p><div class="mmodel big spell" aria-hidden="true"><span class="orb"></span><span class="arc a1"></span><span class="arc a2"></span><span class="arc a3"></span></div></div></div>`,
  tab: m => m === 're'
    ? `<div class="m-tabre"><div class="mlvl">LEVEL 24 <i style="--v:62%"></i><span>Night 12 &middot; Whiterun</span></div><div class="mitems">${['ITEMS', 'MAGIC', 'QUESTS', 'MAP', 'LEVEL UP'].map((t, i) => `<span class="${i === 0 ? 'on' : ''}">${t}</span>`).join('')}</div></div>`
    : `<div class="m-tabnew"><div class="mtop"><b>DESTRUCTION</b><span>LEVEL 24</span></div>${[['ITEMS', 'M6 8h12l-1 12H7z M9 8a3 3 0 016 0'], ['MAGIC', 'M12 3c3 4 5 7 5 10a5 5 0 01-10 0c0-3 2-6 5-10z'], ['QUESTS', 'M6 4h10l2 3v13H6z M9 9h6 M9 13h6'], ['MAP', 'M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2z M9 4v14 M15 6v14']].map(([t, d], i) => `<div class="medal m${i}${i === 0 ? ' on' : ''}"><svg viewBox="0 0 24 24"><path d="${d}"/></svg><b>${t}</b></div>`).join('')}<div class="mbot"><i style="--v:62%"></i></div></div>`,
};
