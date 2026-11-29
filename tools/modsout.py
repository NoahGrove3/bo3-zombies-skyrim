"""(Noah, Nov 28: the workshop's "Mods: keep or take out" - his ticks) the mods he took out, switched off and moved aside: never
deleted. Run on his PC (python, through the bridge) once the game is closed:

    python modsout.py <Skyrim's Data folder> <plugins.txt> <the ids, comma separated> [--go]

Without --go it only lists what it would do. With it:
  - each of the mod's plugins (.esp/.esm/.esl) is switched off in plugins.txt (its '*' taken away; the line kept, so it can
    come back by putting the '*' back) and moved, with everything of the same name beside it (.bsa archives, .ini), into
    Data\\_to_delete\\<id>\\
  - each of its SKSE plugins (SKSE\\Plugins\\<name>.dll and its .ini / .toml / .json of the same name) likewise into
    Data\\_to_delete\\<id>\\SKSE\\Plugins\\
Loose meshes and animations a mod left are left where they are: with its plugin and DLL gone nothing reads them.
A list of every move is written to Data\\_to_delete\\moved.txt (to put any of them back by hand).
"""
import fnmatch, json, os, pathlib, shutil, sys

HERE = pathlib.Path(__file__).resolve().parent
MODS = json.loads((HERE.parent / 'docs' / 'workshop' / 'v2' / 'mods.json').read_text()) if (HERE.parent / 'docs').exists() else json.loads((HERE / 'mods.json').read_text())

# what each id's "files" means on disk (the workshop's list is for reading: here the exact names and patterns)
FILES = {
    'amr': ['SKSE/Plugins/AnimationMotionRevolution.dll'],
    'black': ['Black Mage Armor SE.bsa', 'Black Mage Armor SE.esp'],
    'charsheet': ['Character Menu SE.esp', 'SKSE/Plugins/CharacterSheet.dll'],
    'cover': ['SKSE/Plugins/CoverAnimation.dll'],
    'craft': ['SKSE/Plugins/CraftingCategories.dll'],
    'dac': ['SKSE/Plugins/loki_DynamicAnimationCasting.dll'],
    'edgesub': ['UntarnishedUI_Subtitle.esp'],
    'faces': ['MikanEyes*.esp', 'KaliliesBrows*.esp', 'LDD_*.esp', 'ChooeyDintEarsEdit*.esp', 'BnP*Eye*.esp', 'Eyes Nouveaux*.esp', 'Brows*.esp',
              "Kala's Elven Eyes*.esp", 'Xing*SMP*Hair*.esp', 'High Poly Head*.esm', 'High Poly Head*.esp', 'Expressive Facegen Morphs*.esp', 'AFB_ScarSliderHP*.esp'],
    'jump': ['SKSE/Plugins/BetterJumpingSE.dll'],
    'misc': ['SKSE/Plugins/SmartTalk.dll', 'SKSE/Plugins/MaxsuDetectionMeter.dll', 'ArteFake.esp', 'Cloaks&Capes.esp', 'Fluffworks.esp', 'SpiderAnim.esl',
             'Giant_New_Anim.esl', 'SKSE/Plugins/po3_LockVariations.dll', 'SKSE/Plugins/PriorityMod.dll', 'SKSE/Plugins/STB_NSLIC.dll',
             'SKSE/Plugins/WidescreenScaleRemoved.dll', '90fps.esp'],
    'morehud': ['AHZmoreHUD.esp', 'SKSE/Plugins/AHZmoreHUDPlugin.dll', 'I4IconAddon.esp', 'RotolsMoreIcons.esp', 'BOOBIES_*.esp', 'ASS_IconsAddon.esp',
                'PENIS_IconsAddon.esp', 'SKSE/Plugins/InventoryInjector.dll'],
    'npcs': ['Sentinel*.esp', 'Modern Combat AI.esp', 'Bandit Lines Expansion.esp', 'Extended Bandit Dialogue.esp'],
    'places': ['CollegeOfWinterholdImmersive.esp', 'OpulentThievesGuild.esp', 'Unique Jarl Throne Sitting Animation.esp'],
    'races': ['Dragon Races of Skyrim.esp'],
    'souls': ['SKSE/Plugins/SkyrimSoulsRE.dll'],
    'tdm': ['TrueDirectionalMovement.esp', 'SKSE/Plugins/TrueDirectionalMovement.dll'],
    'thunder': ['Thunderchild - Epic Shout Package.esp'],
    'tkd': ['TKDodge.esp', 'TKDodgeSE sound.esp', 'SKSE/Plugins/TKDodge*.dll'],
    'tween': ['SKSE/Plugins/TweenMenuOverhaul.dll'],
    'underwear': ['Underwear.esp'],
    'wait': ['ModernWaitMenu.esl', 'SKSE/Plugins/Modern-Wait-Menu.dll'],
}
SIDE = ('.bsa', '.ini', '.toml', '.json', '.pdb')   # (what moves with a plugin or DLL of the same name)


_LIST = {}
def listing(folder):
    """a folder's files, read once (Skyrim's Data holds thousands)"""
    k = str(folder).lower()
    if k not in _LIST:
        try: _LIST[k] = [folder / n for n in os.listdir(folder)]
        except FileNotFoundError: _LIST[k] = []
    return _LIST[k]


def matches(data, pat):
    folder = data / pathlib.Path(pat).parent
    name = pathlib.Path(pat).name.lower()
    return [p for p in listing(folder) if fnmatch.fnmatch(p.name.lower(), name) and p.suffix]


def main():
    if len(sys.argv) < 4: print(__doc__); return
    data, plugins_txt, ids = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), [i.strip() for i in sys.argv[3].split(',') if i.strip()]
    go = '--go' in sys.argv
    bin_ = data / '_to_delete'
    lines = plugins_txt.read_text(encoding='utf-8', errors='replace').splitlines() if plugins_txt.exists() else []
    moves, off = [], set()
    for i in ids:
        for pat in FILES.get(i, []):
            for f in matches(data, pat):
                group = [f] + [s for s in listing(f.parent) if s != f and s.stem.lower() == f.stem.lower() and s.suffix.lower() in SIDE]
                # (an archive named "<plugin> - Textures.bsa" goes with its plugin too)
                if f.suffix.lower() in ('.esp', '.esm', '.esl'):
                    group += [s for s in listing(f.parent) if s.suffix.lower() == '.bsa' and s.stem.lower().startswith(f.stem.lower() + ' - ')]
                    off.add(f.name.lower())
                for g in dict.fromkeys(group):
                    moves.append((i, g, bin_ / i / g.relative_to(data)))
    seen, uniq = set(), []   # (a file matched twice - an archive named and also beside its plugin - moved once)
    for i, src, dst in moves:
        if str(src).lower() in seen: continue
        seen.add(str(src).lower()); uniq.append((i, src, dst))
    moves = uniq
    for i, src, dst in moves: print(('MOVE ' if go else 'would move ') + f'[{i}] {src} -> {dst}')
    new = []
    for l in lines:
        s = l.strip()
        if s.startswith('*') and s[1:].lower() in off:
            print(('OFF  ' if go else 'would switch off ') + s[1:]); new.append(s[1:])
        else: new.append(l)
    if not go:
        print(f'{len(moves)} files, {len(off)} plugins - nothing done (add --go)'); return
    bin_.mkdir(exist_ok=True)
    if lines: shutil.copy2(plugins_txt, bin_ / 'plugins.txt.before')
    with open(bin_ / 'moved.txt', 'a', encoding='utf-8') as log:
        for i, src, dst in moves:
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not src.exists(): continue
            if dst.exists(): dst = dst.with_name(dst.stem + '.again' + dst.suffix)
            shutil.move(str(src), str(dst))
            log.write(f'{src}\t{dst}\n')
    if lines: plugins_txt.write_text('\n'.join(new) + '\n', encoding='utf-8')
    print(f'done: {len(moves)} files moved to {bin_}, {len(off)} plugins switched off (plugins.txt.before kept beside them)')


if __name__ == '__main__':
    main()
