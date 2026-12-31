#!/usr/bin/env python3
"""Find and fetch open assets, and keep the credits. Only the Python standard library.

  find_assets.py sound   "door creak"         recordings: animals, doors, weather, crowds, vehicles (51,000 curated ones and more, all from Freesound)
  find_assets.py hdri    "winter evening"     photographed skies and rooms, to light the scene
  find_assets.py texture "old wood planks"    photographed surfaces: colour, normal, roughness
  find_assets.py model   "wooden chair"       3D objects (glTF)
  find_assets.py cast    "knight"             low-poly characters and props, many of them animated (KayKit)
  find_assets.py font    "ma shan zheng"      fonts by name, or by script and kind: "chinese simplified handwriting"
  find_assets.py get sound fsd:dev:4918 assets/     fetch by the id in the first column; writes the file(s) and a line in assets/CREDITS.md

Options: --n 10 results, --any also show licences that need care (non-commercial), --res 1k|2k|4k for hdri, texture, model,
--text "every character of the film" makes a font of a few KB instead of 10 MB (for get font; run it again when the words change).
Search in English; try several words for the same thing (engine, motor, car idle, rev), most libraries know only one of them."""
import argparse, json, os, re, signal, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
UA = 'asset-finder/1.0 (open asset search script)'
SOUNDS = 'benjamin-paine/freesound-laion-640k'                      # both are copies of Freesound recordings with their licences, on Hugging Face
FSD = 'https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/main/'
CACHE = os.path.expanduser('~/.cache/find_assets')
CC = {'CC0-1.0': 'https://creativecommons.org/publicdomain/zero/1.0/', 'CC-BY-4.0': 'https://creativecommons.org/licenses/by/4.0/', 'CC-BY-3.0': 'https://creativecommons.org/licenses/by/3.0/'}
KAYKIT = ['KayKit-Character-Pack-Adventures-1.0', 'KayKit-Character-Pack-Skeletons-1.0', 'KayKit-Dungeon-Remastered-1.0', 'KayKit-Medieval-Hexagon-Pack-1.0', 'KayKit-City-Builder-Bits-1.0',
          'KayKit-Space-Base-Bits-1.0', 'KayKit-Furniture-Bits-1.0', 'KayKit-Restaurant-Bits-1.0', 'KayKit-Halloween-Bits-1.0', 'KayKit-Prototype-Bits-1.0', 'KayKit-Block-Bits-1.0', 'KayKit-Platformer-Pack-1.0', 'KayKit-Forest-Nature-Pack-1.0']


def fetch(url, raw=False, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=90) as r:
                b = r.read()
            return b if raw else json.loads(b)
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:      # busy: wait as asked, do not hammer
                if i < tries - 1:
                    time.sleep(min(60, int(e.headers.get('Retry-After') or 0) or 3 * 2 ** i)); continue
            sys.exit(f'{url.split("?")[0]} answered {e.code}. Use another source from references/open-assets.md.')
        except (urllib.error.URLError, TimeoutError) as e:
            if i == tries - 1: sys.exit(f'{url.split("?")[0]} cannot be reached: {e}')
            time.sleep(2 ** i)


q = urllib.parse.quote
words = lambda s: [w for w in re.split(r'[\s_\-]+', s.lower()) if w]


def cached(name, make):                         # big lists are asked for once
    p = f'{CACHE}/{name}'
    if not os.path.exists(p):
        os.makedirs(CACHE, exist_ok=True); d = make(); json.dump(d, open(p + '.part', 'w')); os.replace(p + '.part', p)
    return json.load(open(p))


def licence_name(u):
    m = re.search(r'licenses/([a-z\-+]+)/([\d.]+)', u); return 'CC0-1.0' if 'publicdomain' in u or 'zero' in u else f'CC-{m[1].upper()}-{m[2]}' if m else u


def fsd():                                       # FSD50K: 51,197 short clips, checked by people, licence per clip
    def make():
        print('first time: fetching the list of sounds (27 MB)', file=sys.stderr); d = {}
        for part in ('dev', 'eval'):
            for k, v in fetch(f'{FSD}metadata/{part}_clips_info_FSD50K.json').items(): d[f'fsd:{part}:{k}'] = [v['title'], v['description'][:300], v['tags'], licence_name(v['license']), v['uploader']]
        return d
    return cached('fsd50k.json', make)


def fsd_row(i, v): return dict(id=i, title=v[0], licence=v[3], author=v[4], page=f"https://freesound.org/s/{i.split(':')[2]}/", about=re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', v[1]))[:110], src=f"{FSD}clips/{i.split(':')[1]}/{i.split(':')[2]}.wav")


def big_row(r):
    names = ['CC0-1.0', 'CC-BY-4.0', 'CC-BY-3.0', 'CC-BY-NC-3.0', 'CC-BY-NC-4.0', 'CC-Sampling+']; v = r['row']
    return dict(id=f"fs:{r['row_idx']}", title=v['title'], licence=names[v['license']], author=v['username'], page=f"https://freesound.org/s/{v['freesound_id']}/", about=(v['description'] or '').replace('\n', ' ')[:110], src=v['audio'][0]['src'])


def find_sound(text, o):
    w = words(text); rows = []
    for i, v in fsd().items():
        t, tags, d = v[0].lower(), ' '.join(v[2]).lower(), v[1].lower(); hit = [3 * (x in t) + 2 * (x in tags) + (x in d) for x in w]
        if sum(hit) > 1: rows.append((sum(h > 0 for h in hit), sum(hit), fsd_row(i, v)))
    d = fetch(f'https://datasets-server.huggingface.co/search?dataset={q(SOUNDS, safe="")}&config=default&split=train&query={q(text)}&offset=0&length=20')
    rows += [(sum(x in r['title'].lower() + r['about'].lower() for x in w), 2, r) for r in map(big_row, d['rows'])]
    rows.sort(key=lambda r: (-r[0], -r[1], r[2]['licence'] != 'CC0-1.0')); return [r[2] for r in rows if o.any or r[2]['licence'] in CC]


def get_sound(id_, out, o):
    if id_.startswith('fsd:'): r = fsd_row(id_, fsd()[id_])
    else: r = big_row(fetch(f'https://datasets-server.huggingface.co/rows?dataset={q(SOUNDS, safe="")}&config=default&split=train&offset={int(id_.split(":")[1])}&length=1')['rows'][0])
    p = f"{out}/{slug(r['title'])}.{'wav' if id_.startswith('fsd') else 'flac'}"; open(p, 'wb').write(fetch(r['src'], raw=True)); return [p], r


def ph(kind):
    def find(text, o):
        al = fetch(f'https://api.polyhaven.com/assets?type={kind}'); ids = fetch(f'https://api.polyhaven.com/search?q={q(text)}&t={kind}'); ids = ids if isinstance(ids, list) else ids.get('results', [])
        ids = [i if isinstance(i, str) else i.get('slug') or i.get('id') for i in ids]
        return [dict(id=i, title=al[i]['name'], licence='CC0-1.0', author=', '.join(al[i].get('authors', {})), page=f'https://polyhaven.com/a/{i}', about=', '.join(al[i].get('tags', [])[:9])) for i in ids if i in al]
    return find


def get_ph(kind):
    def get(id_, out, o):
        f = fetch(f'https://api.polyhaven.com/files/{q(id_)}'); i = fetch(f'https://api.polyhaven.com/info/{q(id_)}'); done = []
        def save(name, url):
            p = os.path.normpath(f'{out}/{name}'); assert p.startswith(os.path.normpath(out)); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(fetch(url, raw=True)); done.append(p)
        if kind == 'hdris': save(f'{id_}.hdr', f['hdri'][o.res]['hdr']['url'])
        elif kind == 'models':
            g = f['gltf'][o.res]['gltf']; save(f'{id_}/{id_}.gltf', g['url'])
            for n, x in g['include'].items(): save(f'{id_}/{n}', x['url'])
        else:
            for k, n in (('Diffuse', 'map'), ('nor_gl', 'normalMap'), ('Rough', 'roughnessMap'), ('AO', 'aoMap')):
                if k in f: save(f'{id_}/{n}.jpg', f[k][o.res]['jpg']['url'])
        return done, dict(id=id_, title=i['name'], licence='CC0-1.0', author=', '.join(i.get('authors', {})), page=f'https://polyhaven.com/a/{id_}')
    return get


def kaykit():
    def make():
        al = {}
        for r in KAYKIT:
            with tempfile.TemporaryDirectory() as t:
                if subprocess.run(['git', 'clone', '-q', '--depth', '1', '--filter=blob:none', '--no-checkout', f'https://github.com/KayKit-Game-Assets/{r}', t], capture_output=True).returncode: continue
                al[r] = [p for p in subprocess.run(['git', '-C', t, '-c', 'core.quotepath=off', 'ls-tree', '-r', '--name-only', 'HEAD'], capture_output=True, text=True).stdout.split('\n') if p.endswith(('.glb', '.gltf'))]
        if not al: sys.exit('GitHub cannot be reached with git')
        return al
    return cached('kaykit.json', make)


def find_cast(text, o):
    w, best = words(text), {}
    for r, ps in kaykit().items():
        for p in ps:
            s = sum(3 * (x in os.path.basename(p).lower()) + (x in (r + p).lower()) for x in w)
            if s and (os.path.basename(p) not in best or best[os.path.basename(p)][0] < s): best[os.path.basename(p)] = (s, dict(id=f'{r}/{p}', title=os.path.basename(p), licence='CC0-1.0', author='Kay Lousberg (KayKit)', page=f'https://github.com/KayKit-Game-Assets/{r}', about=r))
    return [d for _, d in sorted(best.values(), key=lambda x: -x[0])]


def get_cast(id_, out, o):
    r, p = id_.split('/', 1); base = f'https://raw.githubusercontent.com/KayKit-Game-Assets/{r}/HEAD/'; b = fetch(base + q(p), raw=True); f = f'{out}/{os.path.basename(p)}'; open(f, 'wb').write(b); done = [f]
    if p.endswith('.gltf'):
        g = json.loads(b)
        for u in {x['uri'] for k in ('buffers', 'images') for x in g.get(k, []) if 'uri' in x and not x['uri'].startswith('data:')}:
            n = os.path.normpath(f'{out}/{urllib.parse.unquote(u)}'); assert n.startswith(os.path.normpath(out)); os.makedirs(os.path.dirname(n), exist_ok=True); open(n, 'wb').write(fetch(base + q(os.path.dirname(p)) + '/' + u, raw=True)); done.append(n)
    return done, dict(id=id_, title=os.path.basename(p), licence='CC0-1.0', author='Kay Lousberg (KayKit)', page=f'https://github.com/KayKit-Game-Assets/{r}')


def font_css(name, text=None):
    try: return urllib.request.urlopen(urllib.request.Request('https://fonts.googleapis.com/css2?family=' + urllib.parse.quote_plus(name) + ('&text=' + q(''.join(sorted(set(text)))) if text else ''), headers={'User-Agent': UA}), timeout=30).read().decode()
    except urllib.error.HTTPError: return ''


def fonts():                                     # name -> scripts it covers, the most used first
    def make():
        b = fetch('https://fonts.google.com/metadata/fonts', raw=True).decode(); return {f['family']: [f['category'], f['subsets'], f.get('popularity', 9999)] for f in json.loads(b[b.index('{'):])['familyMetadataList']}
    return cached('fonts.json', make)


def find_font(text, o):
    al, w, res = fonts(), text.lower().split(), []
    for name, (cat, sub, pop) in al.items():
        hit = sum(x in name.lower().split() for x in w) * 3 + sum(x in name.lower() for x in w) + sum(x in ' '.join([cat, *sub]).lower().replace('-', ' ') for x in w)
        if hit >= len(w): res.append((-hit, pop, dict(id=name, title=name, licence='open (nearly always OFL-1.1; see the page)', author='see the page', page=f'https://fonts.google.com/specimen/{urllib.parse.quote_plus(name)}/license', about=f"{cat}; {', '.join(x for x in sub if x not in ('menu', 'latin-ext'))}")))
    return [d for *_, d in sorted(res, key=lambda x: x[:2])]


def get_font(id_, out, o):
    name = next((n for n in fonts() if n.lower() == id_.lower()), id_); u = re.search(r'url\((https://[^)]+)\)', font_css(name, o.text)) or sys.exit('no such family; use find_assets.py font first')
    f = f'{out}/{slug(name)}.ttf'; open(f, 'wb').write(fetch(u[1], raw=True)); r = find_font(name, o)[0]
    b = fetch(f'https://fonts.google.com/metadata/fonts/{urllib.parse.quote_plus(name)}', raw=True).decode(); d = json.loads(b[b.index('{'):]); lic = {'ofl': 'OFL-1.1', 'apache2': 'Apache-2.0', 'ufl': 'UFL-1.0'}.get(d.get('license'), d.get('license') or r['licence'])
    return [f], {**r, 'licence': lic, 'author': ', '.join(x['name'] for x in d.get('designers', [])) or 'see the page', 'changes': 'cut down to the characters used' if o.text else ''}


slug = lambda s: re.sub(r'[^A-Za-z0-9]+', '-', re.sub(r'\.(wav|mp3|flac|ogg|aiff?)$', '', s, flags=re.I)).strip('-').lower()[:60] or 'sound'
FIND = dict(sound=find_sound, hdri=ph('hdris'), texture=ph('textures'), model=ph('models'), cast=find_cast, font=find_font)
GET = dict(sound=get_sound, hdri=get_ph('hdris'), texture=get_ph('textures'), model=get_ph('models'), cast=get_cast, font=get_font)


def credit(out, files, r):
    p = f'{out}/CREDITS.md'; new = not os.path.exists(p)
    with open(p, 'a') as f:
        if new: f.write('# Credits\n\nWork by others in this film. CC-BY asks for name, title, link and licence, and a word on changes: put these lines where people see the film (description, end card, README).\n\n')
        f.write(f"- [{r['title']}]({r['page']}) by {r['author']}, {'[' + r['licence'] + '](' + CC[r['licence']] + ')' if r['licence'] in CC else r['licence']}. File: `{os.path.basename(files[0])}`. Changes: {r.get('changes', '')}\n")


if __name__ == '__main__':
    if hasattr(signal, 'SIGPIPE'): signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('what', choices=[*FIND, 'get']); a.add_argument('rest', nargs='+'); a.add_argument('--n', type=int, default=10); a.add_argument('--any', action='store_true'); a.add_argument('--res', default='1k'); a.add_argument('--text'); o = a.parse_args()
    if o.what == 'get':
        if len(o.rest) != 3 or o.rest[0] not in GET: sys.exit('find_assets.py get <sound|hdri|texture|model|cast|font> <id> <folder>')
        k, id_, out = o.rest; out = out.rstrip('/'); os.makedirs(out, exist_ok=True); files, r = GET[k](id_, out, o); credit(out, files, r); print('\n'.join(files)); print(r['licence'], '|', r['author'], '|', r['page'])
        if 'NC' in r['licence']: print('CARE: non-commercial licence. Tell the user before using it.')
    else:
        rows = FIND[o.what](' '.join(o.rest), o)
        for r in rows[:o.n]: print(r['id'], '|', r['title'], '|', r['licence'], '|', r['author'], '|', r['page'], '\n     ', r['about'])
        print(f'{len(rows)} found' + ('' if rows else ': try other words'))
