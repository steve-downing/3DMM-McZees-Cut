"""Gather a whole movie in 3D into one folder, ready to publish or serve.

    python build_movie_site.py <movie dir> <site dir>

<movie dir> is export_movie.py's output. Each scene is staged in its background's
rebuilt set, as in build_scene_site.py; scenes in the same set share it. index.html
is the page; serve the folder over http to try it locally.
"""
import sys, os, shutil, base64, json, html

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_scene_site import SETS, BLACK  # noqa: E402


def main(movie_dir, site):
    mv = json.load(open(os.path.join(movie_dir, 'movie.json')))
    os.makedirs(site, exist_ok=True)
    for f in os.listdir(site):       # an earlier build's scenes and sets mustn't linger
        p = os.path.join(site, f)
        if os.path.isdir(p) and (f.startswith('scene') or f == 'sets'): shutil.rmtree(p)
    os.makedirs(os.path.join(site, 'sets'))
    shutil.copy(os.path.join(HERE, 'surface.js'), site)
    page = open(os.path.join(HERE, 'scene.html'), encoding='utf-8').read()
    page = page.replace('<title>A Scene in 3D</title>', '<title>%s, in 3D</title>' % html.escape(mv['name']), 1)
    head = ('<!DOCTYPE html>\n<html lang="en">\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n')
    about = ('<meta name="claude:search" content="A whole 3D Movie Maker movie played in real 3D, scene after scene, with its '
             'soundtrack and transitions. Watch through the movie\'s own cameras, walk around the sets while it plays, or step in with a VR headset.">')
    page = head + page.replace('</title>', '</title>\n' + about, 1)
    open(os.path.join(site, 'index.html'), 'w', encoding='utf-8').write(page)
    mp3 = os.path.join(movie_dir, 'movie.mp3.txt')
    if os.path.exists(mp3): shutil.copy(mp3, site)
    for s in mv['scenes']:
        src = os.path.join(movie_dir, s['dir']); os.makedirs(os.path.join(site, s['dir']))
        for f in ('scene.json', 'scene.glb.txt', 'scene.bin.txt'): shutil.copy(os.path.join(src, f), os.path.join(site, s['dir']))
        meta = json.load(open(os.path.join(src, 'scene.json')))
        if meta['bkgd'] in SETS:
            name = SETS[meta['bkgd']]; s['set'] = 'sets/%s.json' % name
            if os.path.exists(os.path.join(site, s['set'])): continue
            d = os.path.join(HERE, '..', name); glb = os.path.join(d, 'out', 'toon.glb')
            if not os.path.exists(glb): raise SystemExit('build the set first: python %s' % os.path.join(d, 'toon.py'))
            cfg = json.load(open(os.path.join(d, 'viewer.json')))
            cfg['model'] = 'sets/%s.glb.txt' % name
            open(os.path.join(site, cfg['model']), 'w').write(base64.b64encode(open(glb, 'rb').read()).decode())
            json.dump(cfg, open(os.path.join(site, s['set']), 'w'))
        elif meta['bkgd'] != BLACK:
            print('note: %s has no 3D set yet; %s plays on an empty stage' % (meta['bkgd_name'], s['dir']))
    json.dump(mv, open(os.path.join(site, 'movie.json'), 'w'))
    print('site ->', site, '%.1f MB' % (sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(site) for f in fs) / 1e6))


if __name__ == '__main__':
    main(*sys.argv[1:3])
