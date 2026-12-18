"""(Noah, Dec 18: "Obsidian" = the Obsidian notes app - his pick "Make a vault folder": a linked index, a page per weapon, to-do
checklists) The project's notes as an Obsidian vault, rebuilt from the notes themselves so it never drifts from them.

    python3 tools/vault.py            -> vault/The Curse of Alduin/ (open that folder as a vault in Obsidian)
Pages: Home (links to all), To-Do (every open item from every playtest list, as checkboxes), one page per weapon (his pick, its
picture, its model, its status), the playtest lists, sounds still needed, requirements, and the rules and picks (CLAUDE.md)."""
import pathlib, re, shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
V = ROOT / 'vault' / 'The Curse of Alduin'
NOTES = ROOT / 'notes'

DONE = re.compile(r'^(done|approved|installed|-)\b', re.I)


def table_rows(text):
    for ln in text.splitlines():
        if ln.startswith('|') and not re.match(r'^\|[\s\-|]+\|$', ln) and not ln.startswith('| #') and not ln.startswith('| Piece'):
            cells = [c.strip() for c in ln.strip('|').split('|')]
            if len(cells) >= 3: yield cells


def slug(s):
    return re.sub(r'[^A-Za-z0-9 \-]', '', s).strip()


def main():
    if V.exists(): shutil.rmtree(V)
    (V / 'Weapons').mkdir(parents=True); (V / 'Playtests').mkdir(); (V / 'Pictures').mkdir()
    import sys; sys.path.insert(0, str(ROOT / 'tools'))
    import weaponvfx as WV
    # weapons: his pick for each (notes/vfx_remake_dec18.md), its picture and model
    vfx = (NOTES / 'vfx_remake_dec18.md').read_text()
    picks = {c[1]: (c[0], c[2], c[3]) for c in table_rows(vfx)}
    by_label = {lab: (k, m, p) for k, (m, p, lab) in WV.WEAP.items()}
    wl = []
    for name, (num, pick, status) in picks.items():
        k, m, p = next(((k_, m_, p_) for lab, (k_, m_, p_) in by_label.items() if lab.lower() in name.lower() or name.lower() in lab.lower()),
                       (None, None, None))
        pic = p or (WV.PICFILL.get(k) if k else None)
        emb = ''
        if pic and (ROOT / pic).exists():
            dst = V / 'Pictures' / f'{slug(name)}.png'; shutil.copyfile(ROOT / pic, dst); emb = f'![[{dst.name}|300]]\n\n'
        page = (f'# {name}\n\n{emb}**His effect pick (Dec 18):** {pick}\n\n**Status:** {status}\n\n'
                + (f'**Game model:** `Meshes/CurseOfAlduin/{m}`\n\n' if m else '')
                + '- [ ] Model approved from the Blender turntable\n- [ ] Effect approved from the reel\n- [ ] Tested in game\n\n'
                + 'Back to [[Home]] · [[Weapons]]\n')
        (V / 'Weapons' / f'{slug(name)}.md').write_text(page)
        wl.append((num, name))
    (V / 'Weapons.md').write_text('# Weapons\n\n' + '\n'.join(f'- {n}. [[{slug(nm)}]]' for n, nm in wl) + '\n\nBack to [[Home]]\n')
    # playtests and the open items from them
    todo, check = [], []
    for f in sorted(NOTES.glob('playtest_*.md')):
        txt = f.read_text()
        (V / 'Playtests' / f.name).write_text(txt + '\n\nBack to [[Home]] · [[To-Do]]\n')
        for c in table_rows(txt):
            num, note, st = c[0], c[1], c[-1]
            if st.strip() == '-' or note.startswith('(praise)'): continue
            line = f'- [ ] {note} - *{st}* ([[{f.stem}]] #{num})'
            if st.lower().startswith('found') or 'to check' in st.lower(): check.append(line)
            elif not DONE.match(st): todo.append(line)
    for f in ('eggs_batchB_round1.md',):
        if (NOTES / f).exists(): shutil.copyfile(NOTES / f, V / 'Playtests' / f)
    (V / 'To-Do.md').write_text('# To-Do\n\nEvery item from your playtest lists that is not done yet (rebuilt from the notes).\n\n'
                                + '\n'.join(todo) + '\n\n## Fixed - to check in game\n\n' + '\n'.join(check) + '\n\nBack to [[Home]]\n')
    for f, t in (('sfx_needed.md', 'Sounds needed'), ('requirements.md', 'Requirements')):
        if (NOTES / f).exists(): (V / f'{t}.md').write_text((NOTES / f).read_text() + '\n\nBack to [[Home]]\n')
    (V / 'Rules and picks.md').write_text((ROOT / 'CLAUDE.md').read_text() + '\n\nBack to [[Home]]\n')
    (V / 'Effects remake Dec 18.md').write_text(vfx + '\n\nBack to [[Home]]\n')
    (V / 'Home.md').write_text(
        '# The Curse of Alduin\n\nA BO3 Zombies-style night mode for Skyrim SE.\n\n'
        '## Now\n- [[To-Do]] - everything still open from your playtests\n- [[Weapons]] - every weapon, its picture, its effect pick, its status\n'
        '- [[Effects remake Dec 18]] - your 30 effect picks\n\n'
        '## Lists\n- Playtests: ' + ', '.join(f'[[{f.stem}]]' for f in sorted(NOTES.glob('playtest_*.md'))) + '\n'
        '- [[Sounds needed]]\n- [[Requirements]]\n- [[Rules and picks]] - the build rules and every pick you have made\n')
    print('vault:', V, len(wl), 'weapons,', len(todo), 'open items')


if __name__ == '__main__':
    main()
