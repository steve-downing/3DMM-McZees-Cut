"""A whole movie, for the 3D player (scene.html): every scene, one soundtrack, and
the transitions between them.

    python export_movie.py <poses.txt|.zip> <movie.3mm> <out dir> [--video movie.mp4] [--name NAME]

Writes scene1/, scene2/, ... (each what export_scene.py writes, without its sound),
movie.mp3.txt (the soundtrack, cut from --video) and movie.json:

  name, duration (ms)
  scenes   [{dir, t0 (ms from the movie's start), trans}], where trans is how the movie
           gets into the scene: "cut", "black" or "white" (a fade through it), "dissolve"
  trans_ms how long a transition lasts; the capture holds a scene's first frame that long

build_movie_site.py turns the folder into a page.
"""
import sys, os, json, base64, struct, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from export_scene import export, read_poses  # noqa: E402
from bkgd import Bkgd  # noqa: E402

TRANS = ['cut', 'black', 'white', 'dissolve', 'cut']   # inc/socutil.h; the last is straight to black
TRANS_MS = 4000                                        # kdtsTransition in render.cpp


def transitions(movie):
    """how each scene of a .3mm ends (SCENH in scene.cpp: its transition is the one out of it)"""
    b = Bkgd(movie)
    mv = next(c for k, c in b.c.chunks.items() if k[0] == 'MVIE')
    scens = sorted((k for k in mv['kids'] if k[0] == 'SCEN'), key=lambda k: k[2])
    out = []
    for ctg, cno, _ in scens:
        t = struct.unpack('<i', b.get(ctg, cno)[12:16])[0]
        out.append(TRANS[t] if 0 <= t < len(TRANS) else 'cut')
    return out


def main(poses, movie, out, video=None, name=None):
    name = name or os.path.splitext(os.path.basename(movie))[0]
    P = read_poses(poses); frames = P[2]
    ends = transitions(movie)
    nums = sorted({f['scene'] for f in frames})
    T0 = frames[0]['dts']
    scenes, total = [], 0
    for i in nums:
        d = 'scene%d' % (i + 1)
        meta = export(P, i + 1, os.path.join(out, d), name='%s, scene %d' % (name, i + 1))
        t0 = next(f['dts'] for f in frames if f['scene'] == i) - T0
        scenes.append(dict(dir=d, t0=t0, trans=ends[i - 1] if i > 0 and i - 1 in nums else 'cut'))
        total = t0 + meta['duration']
    if video:
        with tempfile.TemporaryDirectory() as tmp:
            mp3 = os.path.join(tmp, 'm.mp3')
            subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', '%.3f' % (T0 / 1000), '-i', video, '-t', '%.3f' % (total / 1000),
                            '-vn', '-ac', '2', '-c:a', 'libmp3lame', '-b:a', '128k', mp3], check=True)
            open(os.path.join(out, 'movie.mp3.txt'), 'w').write(base64.b64encode(open(mp3, 'rb').read()).decode())
    json.dump(dict(name=name, duration=total, trans_ms=TRANS_MS, scenes=scenes), open(os.path.join(out, 'movie.json'), 'w'), indent=1)
    print('%s: %d scenes, %.1f s -> %s' % (name, len(scenes), total / 1000, out))


if __name__ == '__main__':
    a = sys.argv[1:]; opts = {}
    for k in ('--video', '--name'):
        if k in a:
            j = a.index(k); opts[k[2:]] = a[j + 1]; del a[j:j + 2]
    main(a[0], a[1], a[2], **opts)
