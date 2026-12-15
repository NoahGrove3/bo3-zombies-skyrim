"""The catch-up board (Dec 14): python3 tools/catchup_board.py <out.html> [renders dir]
Every to-do, the last two days, his references beside our models, and the numbered ElevenLabs prompts - each with his picture once he
sends it (references/eleven/NN.png). Tablet weapons he took out of the loot pool are marked."""
import json, sys, base64, io, re, html, os, pathlib
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
os.chdir(ROOT)
OUT = sys.argv[1]; SP = sys.argv[2] if len(sys.argv) > 2 else ''
REMOVED = {7, 8, 11, 12, 14, 16, 18, 20, 23, 24, 27, 28, 29, 30, 32, 33, 34, 35, 37, 38, 39}   # (Noah, Dec 14, 19:37 and 21:48: out of the Tablet of Mysteries' loot pool)
d = json.load(open('docs/workshop/v2/data.json'))
E_ = html.escape
def img(p, w=360):
    try:
        im = Image.open(p).convert('RGB'); im.thumbnail((w, w)); b = io.BytesIO(); im.save(b, 'JPEG', quality=80)
        return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()
    except Exception: return ''
pairs = [("Herbalist's Sickle (Alchemist) - Base, Tier I, II, Legendary", 'references/sickle_eleven.png', 'VIDEO:pv_sickle.mp4', 'Its painted glow and mist shells are gone. Base: the green glass glows (as pictured). Tier I: fine acid motes drift up off the edge. Tier II: + green acid vapour rising off it. Legendary: + bright acid sparks spitting off. 2 s calm, then in a fight with a swing so you see them trail.'),
         ("Necromancer's Scythe - Base, Tier I, II, Legendary", 'references/necroscythe/necro_eleven.png', 'VIDEO:pv_necroscythe.mp4', 'The violet mist shell is gone. Base/Tier I: the runes and eyes glow. Tier II: violet shadow mist rolls off the blade. Legendary: + cold violet motes.'),
         ("Bonelord's Greatblade (wonder)", 'references/bonegreatblade/greatblade_eleven.png', 'VIDEO:pv_bonegreatblade.mp4', 'Violet shadow mist and cold motes off its edges and runes; calm at rest, stronger in a fight.'),
         ("Spectral Javelin (wonder)", 'build/javelin/up.png', 'VIDEO:pv_javelin.mp4', 'Pale ghost wisps and fine motes off the head and butt spike only (the shells gone).'),
         ("Spectral Javelin - thrown: wake and Spectral shatter (real time, then slowed)", 'build/javelin/up.png', 'VIDEO:jav_impact.mp4', 'Your picks: a spectral trail of fine motes and a thin ghost streak in flight; on striking anything (one of the dead, a wall, the ground) a sharp crack of light, fine crystal shards and sparks, a thin shock ring to the burst\'s edge, ghost wisps rising. Then it chains to the nearest unstruck zombie within 14 m (up to 3 at full charge) and flies home.'),
         ("Alduin's Bane (final reward)", 'references/bane/bane_eleven.png', 'VIDEO:pv_bane.mp4', 'Built from Picture 1 (4K): ember cracks, runes, red eyes and gem glowing; embers, small flames and thin ash smoke off its edges and cracks. The flames here are a drawn stand-in for Skyrim\'s own fire. Its new moves are still to ask.'),
         ("Wands, Spellbound Rapier, 15 Tablet weapons, 10 Dragon Priest weapons", 'references/eleven/01.png', '', 'Not built yet - next: each model from your picture, its own effect, and a clip like these per tier.')]
rows = ''.join(f'<div class="pair"><h3>{E_(n)}</h3><div class="imgs"><figure><img src="{img(r)}" alt=""><figcaption>Reference</figcaption></figure>'
               + (f'<figure><video src="{t[6:]}" autoplay loop muted playsinline style="width:100%;max-width:360px;border-radius:6px"></video><figcaption>Ours, its effect playing (preview)</figcaption></figure>' if t.startswith('VIDEO:') else
                  f'<figure><img src="{img(t)}" alt=""><figcaption>Our model now (render)</figcaption></figure>' if t and os.path.exists(t) else '<figure class="empty"><div>Not rendered yet</div><figcaption>Our model now</figcaption></figure>')
               + f'</div><p>{E_(note)}</p></div>' for n, r, t, note in pairs)
spells = ''.join(f'<figure class="sm"><img src="{img("references/spells/" + f, 200)}" alt=""><figcaption>{E_(f[:-4].split("_", 1)[1].title())}</figcaption></figure>' for f in sorted(os.listdir('references/spells')))
STYLE = ("Shown complete from tip to pommel, perfectly straight, flat side view, centered, on a plain neutral grey studio background, sharp focus, "
         "ultra detailed 4K game asset concept, realistic materials, the same design on both faces, no hands, no text.")
def P(name, what, fx): return (name, f"Concept art of a single weapon for a dark Skyrim mod: {name}. {what} {fx} {STYLE}")
pr = [('Wands', [
    P("the Carian Wand, the Battle-mage's class wand", "A slender one-handed wand of pale silver-white wood and moon-blue glass, carved with fine star-map engravings, a faceted blue crystal held in silver prongs at the tip.", 'A faint blue starlight glows inside the crystal with tiny drifting motes.'),
    P("the Catalyst Wand, the Alchemist's wonder", 'A short one-handed wand of dark matte wood bound with aged brass bands and a leather wrap, ending in a sealed clear glass ball held in a brass cage.', 'Inside the glass ball six swirling liquids (green poison, orange fire, ice blue, electric violet, dark spore purple, blood red) twist together and glow.'),
    P('The Wandering Star, a Tablet of Mysteries wand', "A one-handed wand of dark wood and gold filigree shaped like a comet's tail, a small golden star-shaped crystal at its tip.", 'The gold star glows softly with fine golden sparks.')]),
    ('Spellsword', [P("the Spellbound Rapier, the Spellsword's class weapon", 'An elegant one-handed rapier, a long thin bright steel blade, a swept-hilt guard of blackened steel curling round the grip with arcane runes inlaid in silver, a wire-wrapped grip and a round pommel holding a small clear crystal.', 'No effect painted on: plain steel, the crystal faintly lit.')])]
tab = [P(f"{w['name']} ({w['kind'].split(' - ')[0]})", f"Its power: {w['does']}", 'Its look should hint at that power, subtle, no big glowing orbs.') for w in d['tablet'] if not w.get('cut')]
tab += [P(f"{w['name']} ({w['kind']})", f"Design: {w['base']}.", f"Its element is {w['el']}, shown subtly in the materials.") for w in d['tabnew'] + d['tabnew2']]
pr.append(('Tablet of Mysteries weapons', tab))
pr.append(('Dragon Priest weapons', [P(f"{r['name']}, the {r['kind']} of {r['priest']}", f"An ancient Nordic Dragon Priest {r['kind']} of dark iron and dragon bone, dragon-language carvings.", r['looks'][0]['desc']) for r in d['relics']]))
pid = 0; pblocks = ''; have = 0; need = 0
for g, lst in pr:
    items = ''
    for nm, t in lst:
        pid += 1
        pic = f'references/eleven/{pid:02d}.png'
        gone = pid in REMOVED and g.startswith('Tablet')
        if os.path.exists(pic): have += 1
        elif not gone: need += 1
        badge = ('<span class="tag out">Removed from the loot pool</span>' if gone else '') + ('<span class="tag ok">Picture in</span>' if os.path.exists(pic) else ('' if gone else '<span class="tag wait">Picture needed</span>'))
        pv = f'<img class="pic" src="{img(pic, 420)}" alt="">' if os.path.exists(pic) else ''
        items += f'<li class="{"gone" if gone else ""}" value="{pid}"><div class="ph"><b>#{pid} {E_(nm)}</b><span>{badge}<button data-c="p{pid}">Copy</button></span></div>{pv}<p id="p{pid}">{E_(t)}</p></li>'
    pblocks += f'<h3>{E_(g)} ({len(lst)})</h3><ol class="prompts">{items}</ol>'
total = pid
todo = [('Weapon effects, all redone', ['Every weapon effect becomes real 3D effects coming off the blade, moving like real fire, smoke or mist with lifelike motion; never painted onto the model and never stuck rigidly to it.', 'Redo the effects of every class weapon and wonder, because the new models changed their shapes (sickle, necro scythe, greatblade, javelin, wands, rapier).', 'Go back through every finalized reference picture: the in-game model AND the effects around it identical to the picture, checked side by side here before it goes in.']),
        ("Alduin's Bane", ['Model identical to Picture 1: the black dragon-bone blade, serrated edge, gold runes, wing crossguard, dragon skull with red glowing eyes, scaled grip with gold bands, claw pommel holding the ember orb.', 'Glowing ember cracks down the blade, smoke and embers coming off it, the eyes and the orb glowing.', 'New moves - asked before they are built.']),
        ('Wands', ['The wands must look much cooler and better made - new models from his ElevenLabs pictures (#1-3 below).', 'Beams still not connecting to the wand or hand while moving - unfinished; fix so the beam stays on the tip or palm every frame.']),
        ('Spellsword class', ['Polish the whole class: its six touch spells, the imbue on the blade, the rapier model (#4 below), its signature ability and wonder.']),
        ('Tablet of Mysteries', ['Take #7, 8, 11, 12, 14, 16, 18, 20, 23, 24, 27, 28, 29, 30, 32, 33, 34, 35, 37, 38 and 39 out of the loot pool (his picks, Dec 14). 15 stay.', 'Every weapon left in it rebuilt from his picture below, 99% identical.']),
        ('Weapon abilities and bugs (Dec 14, 21:48)', ['Every weapon ability shows on its swing even with no enemy hit (a light ability on any light swing) - except marks and debuffs, which only show on an enemy actually hit.', 'The Echo Altar trial seals: every magic and physical weapon, throwables included (the javelin did not), breaks a seal once the elite has fallen.', 'The fast inventory scrolling only starts after the test kit is used - find what the kit leaves behind.']),
        ('Still open from the Dec 14 playtests', ['K1 javelin in third person: the arm goes up in front and the point faces back (first person fixed).', "K4/K9 coloured icons - from each item's own art; ElevenLabs sheets only for the Tablet weapons, Dragon Priest weapons and armour.", 'K5 greatblade depth and skull - built, to check.', 'K2, K8 built, to check in game. K13/K14 need his controller.']),
        ('Workshop', ['Rebuild the whole workshop from these notes once the effect pass is in (it has not been rebuilt since Dec 12).'])]
done = [('Dec 13', ["The Summoner became the Necromancer: the scythe and Bonelord's Greatblade built from his pictures and installed; Death Mark, Soul Rip, Soul-fed Blade; Shadow Cleave on the greatblade; the Bonelord (Bone Colossus) with violet fire, one at a time.", 'Cleanup of old assets moved to _to_delete.', 'The road to release set (Necromancer, Tablet and Priest weapons, Alchemist and Battle-mage polish, Spellsword, Necromancer summons, Alduin\'s Bane, Easter eggs, High Hrothgar, then his full playthrough).']),
        ('Dec 14', ["His 45-note playtest worked through (notes/playtest_dec14.md): XP by Skyrim's skills, difficulty (Adept = BO3), debuff times, coloured emblems, sickle swung as a sword, tier ring and pips, kill credits, NPCs ignore the night's dead.", "12 spell Magic-menu models built from his approved ElevenLabs pictures.", 'Second playtest audit in game: palm spell art fixed, test kit cleaned, tablet bar fixed, sickle draw fault found and fixed, javelin first person fixed, two crash causes reduced, old saves deleted.', "Alduin's Bane Picture 1 picked; weapon pictures coming in (the prompts below)."])]
ul = lambda items: '<ul>' + ''.join(f'<li>{E_(i)}</li>' for i in items) + '</ul>'
todoh = ''.join(f'<h3>{E_(h)}</h3>{ul(i)}' for h, i in todo)
doneh = ''.join(f'<h3>{E_(h)}</h3>{ul(i)}' for h, i in done)
page = f'''<title>Catch-up board</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Philosopher:wght@400;700&display=swap">
<style>
:root{{--bg:#f4efe6;--fg:#231d16;--mut:#6d6253;--card:#fffaf1;--line:#ddd2bf;--acc:#9a4a12;--ok:#2f6b3a;--warn:#8a5a00;--bad:#8a2b2b}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#16120e;--fg:#efe6d6;--mut:#a99a84;--card:#211b15;--line:#3a3027;--acc:#e08a45;--ok:#7fc58d;--warn:#e0b350;--bad:#e08080;color-scheme:dark}}}}
:root[data-theme="dark"]{{--bg:#16120e;--fg:#efe6d6;--mut:#a99a84;--card:#211b15;--line:#3a3027;--acc:#e08a45;--ok:#7fc58d;--warn:#e0b350;--bad:#e08080;color-scheme:dark}}
body{{background:var(--bg);color:var(--fg);font:15px/1.55 Philosopher,Georgia,serif;padding-block:20px 60px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}}
main{{max-width:1100px;margin:auto}} h1{{font-size:30px;margin:0 0 4px}} h2{{border-bottom:1px solid var(--line);padding-bottom:6px;margin-top:36px;color:var(--acc)}}
.sub{{color:var(--mut)}} nav{{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}} nav a{{color:var(--acc);border:1px solid var(--line);border-radius:20px;padding:4px 12px;text-decoration:none}}
.pair{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px;margin:12px 0}} .pair h3{{margin:0 0 8px}}
.imgs{{display:flex;flex-wrap:wrap;gap:12px}} figure{{margin:0;flex:1 1 260px;min-width:0}} figure img{{width:100%;max-width:360px;border-radius:6px;background:#777}}
figure.empty div{{height:200px;display:grid;place-items:center;border:1px dashed var(--line);border-radius:6px;color:var(--mut)}} figcaption{{color:var(--mut);font-size:13px}}
.grid{{display:flex;flex-wrap:wrap;gap:10px}} figure.sm{{flex:0 1 150px}}
ol.prompts{{padding-left:0;list-style:none}} ol.prompts li{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 10px;margin:8px 0}} li.gone{{opacity:.55}}
.ph{{display:flex;justify-content:space-between;gap:8px;align-items:center;flex-wrap:wrap}} .ph span{{display:flex;gap:6px;align-items:center;flex-wrap:wrap}}
.pic{{display:block;width:100%;max-width:420px;border-radius:6px;margin-top:8px}}
.tag{{font-size:12px;border-radius:10px;padding:1px 8px;border:1px solid currentColor}} .tag.ok{{color:var(--ok)}} .tag.wait{{color:var(--warn)}} .tag.out{{color:var(--bad)}}
ol.prompts p{{margin:6px 0 0;color:var(--mut);font-size:13.5px;user-select:all}} button{{font:inherit;font-size:13px;border:1px solid var(--line);background:transparent;color:var(--acc);border-radius:6px;padding:2px 10px;cursor:pointer}}
</style>
<main>
<h1>The Curse of Alduin - catch-up board</h1>
<p class="sub">Dec 14, 2026. Everything still to do, the last two days' work, the reference pictures beside our models, and the {total} numbered ElevenLabs prompts - {have} pictures in, {need} still needed. This folds into the workshop as its own tab at the next full workshop build.</p>
<nav><a href="#todo">To do</a><a href="#refs">References vs our models</a><a href="#prompts">Prompts ({have} in, {need} needed)</a><a href="#done">Last 2 days</a></nav>
<h2 id="todo">To do</h2>{todoh}
<h2 id="refs">References vs our models</h2><p class="sub">Each model and its effects must be at least 99% identical to its reference. Empty boxes get an in-game render after the rebuild; blade effects get first-person clips here.</p>{rows}
<h3>The 12 spell pictures (Magic-menu models, approved)</h3><div class="grid">{spells}</div>
<h2 id="prompts">ElevenLabs prompts and his pictures</h2><p class="sub">Numbered in order. Each picture he sends shows on its prompt; I build the weapon identical to it.</p>{pblocks}
<h2 id="done">The last two days</h2>{doneh}
</main>
<script>
document.addEventListener('click',e=>{{const b=e.target.closest('button[data-c]');if(!b)return;const el=document.getElementById(b.dataset.c);
navigator.clipboard.writeText(el.textContent).then(()=>{{b.textContent='Copied';setTimeout(()=>b.textContent='Copy',1200)}}).catch(()=>{{const r=document.createRange();r.selectNodeContents(el);const s=getSelection();s.removeAllRanges();s.addRange(r);}});}});
</script>'''
open(OUT, 'w').write(page)
print(total, have, need, len(page) // 1024, 'KB')
