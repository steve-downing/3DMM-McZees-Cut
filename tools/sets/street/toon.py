"""The city street (MY-Street, background 0), rebuilt in 3D: the cobbled street from the arch and
its ticket booth to the plaza with the clock, the shops and houses on both sides, the alley, and the
city's skyline at both ends.

    python street/toon.py            -> street/out/toon.glb

World units are 3DMM's (the movie's cameras and actors drop straight in). x runs along the street,
the arch at 314 and the clock at -306; the south side (the bookshop, the bank, the alley, the
Mexican restaurant) is +z. Every position was read off the 32 cameras' depth buffers; signs and
posters are the 1995 pictures, straightened (pictures.py)."""
import sys, os
import numpy as np
import trimesh
from PIL import Image
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
from toonkit import *  # noqa: E402,F403

rng = np.random.default_rng(7)
PAL = dict(
    road=half('#8c7c68', (92, 82, 74)), walk=half('#c8bcb0', (142, 132, 126)), curb=half('#e0d4c4', (176, 164, 152)), grass=half('#68a848', (76, 112, 56)), alley=half('#a09c98', (112, 106, 104)),
    green=half('#209868', (24, 104, 68)), greendk=half('#106040', (20, 70, 48)), white=half('#fffaf0', (226, 220, 210)), iron=(38, 38, 42), glass=(44, 54, 74), glasslt=(92, 112, 150), dark=(24, 22, 24),
    stone=half('#e0d0a8', (182, 164, 130)), stonedk=half('#b09c78', (136, 118, 88)), terra=half('#e07858', (176, 92, 72)), brick=half('#c88060', (160, 106, 84)), brickdk=half('#806050', (96, 76, 66)),
    brown=half('#807468', (92, 86, 80)), n4=half('#a0a08c', (112, 112, 98)), n4tr=half('#d0d0b0', (150, 148, 126)), s3=half('#a8a098', (122, 116, 112)), s3br=half('#a06850', (120, 82, 70)), trim=half('#d8d4cc', (160, 156, 152)),
    lib=half('#807058', (100, 90, 74)), libtr=half('#d0b060', (152, 130, 72)), lib2=half('#605c58', (78, 74, 76)), curve=half('#98988c', (100, 104, 106)), bank=half('#a8a4a4', (118, 114, 116)), banktr=half('#d8d4d0', (156, 152, 150)),
    yel=half('#d8b860', (168, 142, 84)), yeldk=half('#a88848', (122, 96, 52)), yelfr=half('#f0d878', (206, 180, 96)), stuc=half('#d8b080', (172, 138, 104)), stucdk=half('#8c8c80', (100, 98, 92)), olive=half('#a09060', (122, 110, 80)),
    pink=half('#f0a898', (198, 142, 130)), bluetile=half('#98a8c0', (126, 134, 158)), teal=half('#58a8a8', (86, 128, 128)), tealdk=half('#387878', (52, 84, 86)), tealtr=half('#78c0a8', (104, 148, 128)), awn=half('#d0e8c8', (172, 190, 160)), red=half('#e84838', (200, 62, 50)),
    gold=half('#f0c050', (196, 150, 74)), golddk=half('#a88040', (126, 98, 54)), silver=half('#c8c8c8', (150, 148, 144)), wood=half('#c08050', (168, 106, 66)), wooddk=half('#604838', (74, 56, 46)), tan=half('#f0d8a0', (200, 176, 132)),
    cafe=half('#c8d098', (150, 160, 116)), cafetr=half('#e0e8b8', (176, 184, 142)), plum=half('#c04080', (150, 46, 92)), market=half('#a0a098', (108, 108, 102)), awngr=half('#209850', (28, 128, 62)), awnwh=half('#f8f4ec', (214, 208, 200)),
    pot=half('#70706c', (82, 86, 80)), canvas=half('#907858', (110, 92, 70)), canvas2=half('#504438', (60, 50, 42)), fence=half('#b09c90', (132, 118, 108)), fence2=half('#a8d8c0', (150, 190, 172)), lacquer=(30, 26, 26), paper=half('#f0e8d8', (190, 184, 170)),
    bamboo=half('#f0a850', (206, 140, 66)), crimson=half('#c02030', (150, 24, 36)), dumpster=half('#308858', (36, 96, 56)), zinc=half('#a8b0b0', (128, 132, 132)), mauve=half('#a06088', (126, 84, 108)), cone=half('#f08060', (206, 104, 82)),
    marble=half('#f0c8b8', (200, 160, 148)), leaf=(66, 82, 50), bark=(60, 50, 48), card=half('#c89868', (150, 112, 78)), sky1=(128, 146, 200), sky2=(108, 128, 184), sky3=(150, 162, 206), sky4=(84, 104, 160))
R, W_ = -0.55, 0.1                    # the road's and the sidewalks' height


# ------------------------------------------------------------------ helpers
def quad(b, p, color, kind=PLAIN, group='lit'): b.add(p, [(0, 1, 2), (0, 2, 3)], color, group, kind)


def bx(b, x0, x1, y0, y1, z0, z1, color, kind=PLAIN, r=0.0, group='lit'):
    """a box, its edges chamfered by r"""
    x0, x1 = sorted((x0, x1)); z0, z1 = sorted((z0, z1))
    if r: m = cbox(x0, x1, y0, y1, z0, z1, r); b.add(m.vertices, m.faces, color, group, kind); return
    V = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    F = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    b.add(V, F, color, group, kind)


def obox(b, c, size, color, yaw=0.0, kind=PLAIN, r=0.15):
    """a chamfered box turned by yaw; c is the middle of its base"""
    m = cbox(-size[0] / 2, size[0] / 2, 0, size[1], -size[2] / 2, size[2] / 2, min(r, min(size) * .3)); V = m.vertices; s, k = np.sin(yaw), np.cos(yaw)
    b.add(np.c_[V[:, 0] * k + V[:, 2] * s, V[:, 1], -V[:, 0] * s + V[:, 2] * k] + np.asarray(c, float), m.faces, color, kind=kind)


def tube(b, pts, rads, color, n=7, kind=PLAIN, group='lit', cap=True):
    """a round bar through pts, as thick as rads at each"""
    P = np.asarray(pts, float); rads = np.broadcast_to(rads, len(P)); T = np.gradient(P, axis=0); a = np.linspace(0, 2 * np.pi, n, endpoint=False); V, F = [], []
    u = np.cross(T[0], [0, 1, 0] if abs(T[0][1]) < .9 * np.linalg.norm(T[0]) else [1, 0, 0]); u /= np.linalg.norm(u)
    for p, t, r in zip(P, T, rads):
        t = t / np.linalg.norm(t); u = u - t * (u @ t); u /= np.linalg.norm(u); v = np.cross(t, u); V += [p + r * (np.cos(k) * u + np.sin(k) * v) for k in a]
    for i in range(len(P) - 1):
        for k in range(n):
            q = (k + 1) % n; A, B, C, D = i * n + k, i * n + q, (i + 1) * n + k, (i + 1) * n + q; F += [(A, B, D), (A, D, C)]
    if cap:
        for i in (0, len(P) - 1): V.append(P[i]); F += [(len(V) - 1, i * n + k, i * n + (k + 1) % n) for k in range(n)]
    b.add(V, F, color, group, kind)


def lathe(b, c, prof, color, n=16, kind=PLAIN, group='lit'):
    """a profile of (radius, height) turned about the upright through c; color may be one per step"""
    A = np.linspace(0, 2 * np.pi, n + 1); V = []; cols = color if isinstance(color, list) else [color] * (len(prof) - 1)
    for r, y in prof: V += [(c[0] + r * np.cos(a), c[1] + y, c[2] + r * np.sin(a)) for a in A]
    for i, col in enumerate(cols):
        F = []
        for k in range(n): p, q = i * (n + 1) + k, (i + 1) * (n + 1) + k; F += [(p, q, q + 1), (p, q + 1, p + 1)]
        b.add(V, F, col, group, kind)


def ball(b, c, r, color, n=12, m=7, group='lit', kind=PLAIN, sy=1.0):
    lathe(b, c, [(max(r * np.cos(t), .001), r * sy * np.sin(t)) for t in np.linspace(-np.pi / 2, np.pi / 2, m + 1)], color, n, kind, group)


class Wall:
    """a flat wall to put things on: a runs along it, y up, d out from it toward the street.
    axis 'z' is a wall at z = c (a is x); axis 'x' at x = c (a is z); out is which way it faces"""
    def __init__(s, b, axis, c, out): s.b, s.axis, s.c, s.out = b, axis, c, out
    def at(s, a, y, d=0.0):
        a, y, d = np.broadcast_arrays(np.asarray(a, float), y, d); k = s.c + s.out * d
        return np.stack([a, y, k] if s.axis == 'z' else [k, y, a], -1)
    def box(s, a0, a1, y0, y1, d0, d1, color, kind=PLAIN, r=0.0):
        p, q = s.at(a0, y0, d0), s.at(a1, y1, d1); bx(s.b, p[0], q[0], y0, y1, p[2], q[2], color, kind, r)
    def poly(s, P, color, d=0.0, kind=PLAIN, group='lit'):
        for g in getattr(P, 'geoms', [P]):
            if g.area > 1e-6: v, f = tri_poly(g); s.b.add(s.at(v[:, 0], v[:, 1], d), f, color, group, kind)
    def rim(s, ring, d0, d1, color):
        P = np.asarray(ring); n = len(P); V = np.r_[s.at(P[:, 0], P[:, 1], d0), s.at(P[:, 0], P[:, 1], d1)]
        s.b.add(V, [f for i in range(n) for f in ((i, (i + 1) % n, n + (i + 1) % n), (i, n + (i + 1) % n, n + i))], color)
    def outline(s, w):
        a, y, W, H = w['a'], w['y'], w['w'], w['h']
        if not w.get('arch'): return [(a - W / 2, y), (a + W / 2, y), (a + W / 2, y + H), (a - W / 2, y + H)]
        rise = W / 2 * w['arch']; t = np.linspace(0, np.pi, 11)
        return [(a - W / 2, y), (a + W / 2, y)] + [(a + W / 2 * np.cos(k), y + H - rise + rise * np.sin(k)) for k in t]
    def face(s, a0, a1, y0, y1, color, kind, wins=(), cut=None):
        """the wall itself, with real openings where its windows and doors are"""
        P = sbox(min(a0, a1), y0, max(a0, a1), y1) if cut is None else cut
        if wins: P = P.difference(unary_union([Polygon(s.outline(w)) for w in wins]))
        s.poly(P, color, 0, kind)
        for w in wins: s.window(w)
    def window(s, w):
        a, y, W, H = w['a'], w['y'], w['w'], w['h']; o = s.outline(w); dp = w.get('deep', 1.3); fr = w.get('frame', PAL['white']); tr = w.get('trim'); bar = w.get('bar', .32)
        s.rim(o, -dp, 0, w.get('reveal', PAL['dark'] if tr is None else tr))
        s.poly(Polygon(o), w.get('glass', PAL['glass']), -dp, w.get('gkind', PLAIN))
        if fr is not None:
            ring = Polygon(o).difference(Polygon(o).buffer(-bar * 1.4)); s.poly(ring, fr, -dp + .35)
            nx, ny = w.get('panes', (2, 3)); clip = Polygon(o)
            bars = [sbox(a - W / 2 + W * i / nx - bar / 2, y, a - W / 2 + W * i / nx + bar / 2, y + H) for i in range(1, nx)] + [sbox(a - W / 2, y + H * i / ny - bar / 2, a + W / 2, y + H * i / ny + bar / 2) for i in range(1, ny)]
            if bars: s.poly(unary_union(bars).intersection(clip), fr, -dp + .3)
        if tr is not None:
            k = w.get('tw', .9); big = Polygon(o).buffer(k, join_style=2); lo = sbox(a - W, y, a + W, y + H + 3 * k); ring = big.difference(Polygon(o)).intersection(lo)
            s.poly(ring, tr, .35)
            s.rim(np.asarray(big.intersection(lo).exterior.coords)[:-1], 0, .35, tr)
            if w.get('sill', True): s.box(a - W / 2 - k - .4, a + W / 2 + k + .4, y - 1, y, 0, 1.3, tr)
            if w.get('cap'): s.box(a - W / 2 - k - .8, a + W / 2 + k + .8, y + H + k, y + H + k + 1.2, 0, 1.6, tr)
        if w.get('flowers'):
            s.box(a - W / 2 - .3, a + W / 2 + .3, y - .9, y + .9, .1, 2.3, w.get('planter', PAL['brickdk']))
            for i in range(9):
                p = s.at(a + rng.uniform(-.5, .5) * W, y + rng.uniform(.9, 2.3), rng.uniform(.5, 2.3)); q = rng.uniform(.5, .95); ball(s.b, p, q, w['flowers'] if i % 3 == 0 else PAL['grass'], 5, 3)
    def band(s, a0, a1, y, h, d, color, kind=PLAIN): s.box(a0, a1, y, y + h, 0, d, color, kind)


def cols(xs, rows, **k):
    """the same window at every x, for each row of (y, h[, more])"""
    return [dict(k, a=x, y=r[0], h=r[1], **(r[2] if len(r) > 2 else {})) for r in rows for x in xs]


PICS = {}
def picture(name, corners, n='textured', uv=((0, 0), (1, 0), (1, 1), (0, 1)), F=((0, 1, 2), (0, 2, 3)), img=None):
    """a picture on a surface: corners from its bottom left, around"""
    img = img or Image.open(os.path.join(HERE, 'data', name + '.png')); m = trimesh.visual.material.PBRMaterial(baseColorTexture=img, roughnessFactor=.9, metallicFactor=0.0)
    PICS['%s_%s_%d' % (n, name, len(PICS))] = trimesh.Trimesh(np.asarray(corners, float), np.asarray(F), visual=trimesh.visual.TextureVisuals(uv=np.asarray(uv, float), material=m), process=False)


def lettering(text, size, color, back, upright=False, font='LiberationSerif-Bold.ttf'):
    """a plain painted sign"""
    from PIL import ImageDraw, ImageFont
    im = Image.new('RGB', size, tuple(int(c) for c in back)); d = ImageDraw.Draw(im); rows = list(text) if upright else [text]; h = size[1] / len(rows)
    path = '/usr/share/fonts/truetype/liberation/' + font
    for i, t in enumerate(rows):
        f = ImageFont.truetype(path, int(h * .92)) if os.path.exists(path) else ImageFont.load_default(int(h * .8)); x0, y0, x1, y1 = d.textbbox((0, 0), t, font=f)
        d.text(((size[0] - x1 - x0) / 2, h * i + (h - y1 - y0) / 2), t, fill=tuple(int(c) for c in color), font=f)
    return im


# ------------------------------------------------------------------ the ground
def build_ground(b):
    """the cobbles, and the sidewalks' hexagons a curb's height above them"""
    quad(b, [(-345, R, -420), (620, R, -420), (620, R, 420), (-345, R, 420)], PAL['road'], COBBLE)
    def rnd(x0, x1, z0, z1, corners, r=14):
        """a sidewalk block, its named corners rounded"""
        P = sbox(x0, z0, x1, z1)
        for cx, cz in corners:
            sx = 1 if cx == x0 else -1; sz = 1 if cz == z0 else -1; c = (cx + sx * r, cz + sz * r)
            sq = sbox(min(cx, c[0]), min(cz, c[1]), max(cx, c[0]), max(cz, c[1])); P = P.difference(sq.difference(Polygon(circle(*c, r, 40))))
        return P
    N, S = -19.5, 24.0
    blocks = [rnd(-258, 45, -140, N, [(-258, N), (45, N)]), rnd(73.5, 420, -140, N, [(73.5, N)]), rnd(-258, -51, S, 70, [(-258, S)]), sbox(-51, S, -17, 52), rnd(-17, 45, S, 70, [(45, S)]), rnd(73.5, 420, S, 140, [(73.5, S)])]
    walk = unary_union(blocks + [sbox(246, N - 1, 340, S + 1)])
    # west of the plaza: the walk that curves past the clock, then the lawn
    ring = lambda r: Polygon(circle(-246, 0, r, 120)); far = sbox(-470, -260, -258, 260)
    walk_w = ring(118).difference(ring(91)).intersection(far); lawn = far.difference(ring(118))
    for P, y, c, k in ((walk, W_, PAL['walk'], HEXPAVE), (walk_w, W_, PAL['walk'], HEXPAVE), (lawn, .2, PAL['grass'], GROUND)):
        for g in getattr(P, 'geoms', [P]):
            v, f = tri_poly(g); b.add(np.c_[v[:, 0], np.full(len(v), y), v[:, 1]], f, c, kind=k)
            for ring_ in [g.exterior] + list(g.interiors):
                e = np.asarray(ring_.coords); n = len(e)
                b.add(np.r_[np.c_[e[:, 0], np.full(n, R - .1), e[:, 1]], np.c_[e[:, 0], np.full(n, y), e[:, 1]]], [t for i in range(n - 1) for t in ((i, i + 1, n + i + 1), (i, n + i + 1, n + i))], PAL['curb'])
            if k == HEXPAVE:                                    # the pale curbstones along the edge
                e = g.difference(g.buffer(-.9)).intersection(sbox(-400, -60, 400, 60)); [(lambda vf: b.add(np.c_[vf[0][:, 0], np.full(len(vf[0]), y + .03), vf[0][:, 1]], vf[1], PAL['curb']))(tri_poly(q)) for q in getattr(e, 'geoms', [e]) if q.geom_type == 'Polygon' and q.area > .01]
    quad(b, [(-51, .14, 52), (-17, .14, 52), (-17, .14, 143), (-51, .14, 143)], PAL['alley'], STUCCO)


# ------------------------------------------------------------------ street furniture
def globe_lamp(b, x, z, y0=W_):
    g = PAL['green']
    lathe(b, (x, y0, z), [(2.6, 0), (2.6, .7), (1.9, 1.2), (1.7, 5.5), (1.9, 6), (1.3, 7), (1.15, 13), (1.35, 13.5), (.9, 14.2), (.75, 28), (1.1, 28.6), (.7, 29.4), (.55, 34)], g, 14, METAL)
    for k in range(4):
        a = k * np.pi / 2 + .5; d = np.array([np.cos(a), 0, np.sin(a)]); p = lambda r, y: np.array([x, y0 + y, z]) + d * r
        tube(b, [p(.4, 29.5), p(2.2, 28.8), p(4.2, 30), p(4.6, 32.6)], [.38, .34, .3, .3], g, 6); lathe(b, p(4.6, 32.4), [(.1, 0), (1.1, .5), (1.2, .9)], g, 9); ball(b, p(4.6, 34.9), 2.1, PAL['white'], 14, 8)
    ball(b, (x, y0 + 37, z), 2.1, PAL['white'], 14, 8)


def lantern_lamp(b, x, z):
    g = PAL['green']; lathe(b, (x, W_, z), [(3, 0), (3, 1), (2, 1.6), (1.7, 5), (.95, 6), (.8, 31), (1.3, 31.6), (.9, 32.6)], g, 12, METAL)
    lathe(b, (x, W_ + 32.6, z), [(1.1, 0), (1.9, 4.6)], PAL['white'], 6); lathe(b, (x, W_ + 37.2, z), [(2.3, 0), (1.6, 1.3), (.3, 2.6), (.4, 3.2), (.01, 3.8)], g, 6)
    for k in range(6): a = k * np.pi / 3; tube(b, [(x + 1.15 * np.cos(a), W_ + 32.6, z + 1.15 * np.sin(a)), (x + 1.95 * np.cos(a), W_ + 37.3, z + 1.95 * np.sin(a))], .15, g, 4)


def bench(b, x, z, yaw, L=23.0, y0=W_):
    """slats along its own x, its back toward -z, turned by yaw"""
    s, k = np.sin(yaw), np.cos(yaw); at = lambda u, y, w: np.array([x + u * k + w * s, y0 + y, z - u * s + w * k]); g, gd = PAL['green'], PAL['greendk']
    for w in np.linspace(-1.8, 2.8, 5): c = at(0, 4.9, w); obox(b, c, (L, .45, .95), gd, yaw, WOOD, .1)
    for i, y in enumerate((6.6, 8.6, 10.6)): c = at(0, y, -2.7 - .35 * i); obox(b, c, (L, 1.45, .45), gd, yaw, WOOD, .1)
    for u in (-L / 2 + .3, L / 2 - .3):
        for P in ([(-3.8, 0), (-2.9, 2.6), (-2.6, 5), (-3.2, 8.6), (-3.9, 12.3)], [(3.7, 0), (3, 2.4), (3.2, 4.9)], [(-2.9, 5), (3.2, 4.8)], [(-3.1, 8.5), (1.2, 8.3), (3.3, 7.6), (3.2, 4.9)]): tube(b, [at(u, y, w) for w, y in P], .5, g, 6)


def chair(b, x, z, yaw, seat, y0=W_, wire=None):
    wire = PAL['white'] if wire is None else wire; s, k = np.sin(yaw), np.cos(yaw); at = lambda u, y, w: np.array([x + u * k + w * s, y0 + y, z - u * s + w * k])
    lathe(b, at(0, 4.6, 0), [(.01, 0), (2, 0), (2.1, .35), (1.7, .75), (.01, .85)], seat, 14)
    for a in (.8, 2.35, 3.95, 5.5): u, w = np.cos(a), np.sin(a); tube(b, [at(1.7 * u, 4.6, 1.7 * w), at(2.3 * u, 2.6, 2.3 * w), at(1.6 * u, 1, 1.6 * w), at(2.3 * u, 0, 2.3 * w)], .15, wire, 5)
    t = np.linspace(0, np.pi, 11); tube(b, [at(-1.8, 4.6, -1.3)] + [at(-2.1 * np.cos(q), 8.6 + 2.4 * np.sin(q), -1.9) for q in t] + [at(1.8, 4.6, -1.3)], .17, wire, 5)
    for m in (-1, 1): tube(b, [at(0, 5, -1.5)] + [at(m * (1.05 - .95 * np.cos(q)), 7.3 + 1.3 * np.sin(q) + q * .25, -1.8) for q in np.linspace(.3, 3.6, 8)], .13, wire, 4)


def cafe_table(b, x, z):
    lathe(b, (x, W_, z), [(1.9, 0), (1.8, .3), (.4, .7), (.35, 6.6)], PAL['zinc'], 12, METAL); n = 32; A = np.linspace(0, 2 * np.pi, n + 1); V = []
    for r, y, w in ((.01, 7.05, 0), (3.5, 7.05, 0), (3.75, 6.7, .05), (4.0, 3.4, .45)): V += [(x + (r + w * np.cos(8 * a)) * np.cos(a), W_ + y, z + (r + w * np.cos(8 * a)) * np.sin(a)) for a in A]
    b.add(V, [f for i in range(3) for k in range(n) for f in ((i * (n + 1) + k, (i + 1) * (n + 1) + k, (i + 1) * (n + 1) + k + 1), (i * (n + 1) + k, (i + 1) * (n + 1) + k + 1, i * (n + 1) + k + 1))], PAL['plum'], kind=FABRIC)


def table(b, x0, x1, z0, z1, h, color, leg=.55, y0=W_):
    bx(b, x0, x1, y0 + h - .7, y0 + h, z0, z1, color, WOOD, .12)
    for x in (x0 + leg, x1 - leg):
        for z in (z0 + leg, z1 - leg): bx(b, x - leg, x + leg, y0, y0 + h - .6, z - leg, z + leg, color, WOOD + TURNED, .1)
    for z in (z0 + leg, z1 - leg): bx(b, x0 + leg, x1 - leg, y0 + h * .3, y0 + h * .3 + .6, z - .3, z + .3, color, WOOD)


def vase(b, x, z, h, r, color, y0=W_, neck=.45, band=None):
    c2 = band if band is not None else color
    lathe(b, (x, y0, z), [(.01, 0), (r * .55, 0), (r * .8, h * .18), (r, h * .5), (r * .9, h * .7), (r * neck, h * .86), (r * neck * .9, h * .93), (r * neck * 1.25, h), (r * neck * .8, h)], [color, color, c2, color, c2, color, color, color], 14)


def garbage_can(b, x, z, y0=W_, r=2.6, h=8.5):
    lathe(b, (x, y0, z), [(r * .85, 0), (r, h * .9), (r * 1.08, h * .9), (r * 1.08, h * .97)], PAL['zinc'], 18, FLUTED); lathe(b, (x, y0 + h * .97, z), [(r * 1.12, 0), (r * .8, .7), (.01, 1)], PAL['zinc'], 18, HAMMERED)


def striped(b, pts0, pts1, edges, c0, c1, kind=FABRIC):
    """cloth between two edges: pts0 and pts1 are the same profile at either end; its stripes change
    color at each of edges (0 to 1 along)"""
    P0, P1 = np.asarray(pts0, float), np.asarray(pts1, float); e = [0.0] + [q for q in edges if 0 < q < 1] + [1.0]
    for i, (p, q) in enumerate(zip(e[:-1], e[1:])):
        A, B = P0 + (P1 - P0) * p, P0 + (P1 - P0) * q; n = len(A); b.add(np.r_[A, B], [f for k in range(n - 1) for f in ((k, k + 1, n + k + 1), (k, n + k + 1, n + k))], c0 if i % 2 == 0 else c1, kind=kind)


# ------------------------------------------------------------------ the arch end
def build_arch(b):
    st, x0, x1 = PAL['stone'], 310.5, 318.0
    for s in (-1, 1):
        z0, z1 = (27, 36.8) if s > 0 else (-36.8, -27); bx(b, x0 - 1, x1 + 1, W_, W_ + 1.6, z0 - 1, z1 + 1, PAL['terra'], BRICK, .2)
        m = hull([(x, y, z) for y, g in ((1.6, .0), (25, .9)) for x in (x0 + g, x1 - g) for z in (z0 + g, z1 - g)]); b.add_mesh(m, st, kind=STUCCO)
        bx(b, x0 - .3, x1 + .3, 25, 26.3, z0 - .3, z1 + .3, PAL['terra'], PLAIN, .2); bx(b, x0 - 1.1, x1 + 1.1, 26.3, 28.2, z0 - 1.1, z1 + 1.1, PAL['terra'], PLAIN, .2)
    # the span: a flat-topped curve, its faces carved, a rounded rim along both edges
    t = np.linspace(0, np.pi, 33); inn = np.c_[28.2 * np.cos(t), 28.2 + 15.0 * np.sin(t)]; out = np.c_[35.6 * np.cos(t), 28.2 + 20.5 * np.sin(t)]; V, F = [], []
    for x in (x0 + .8, x1 - .8):
        V += [(x, y, z) for z, y in inn] + [(x, y, z) for z, y in out]
    n = len(t)
    for i in range(n - 1):
        F += [(i, i + 1, n + i + 1), (i, n + i + 1, n + i), (2 * n + i, 2 * n + i + 1, 3 * n + i + 1), (2 * n + i, 3 * n + i + 1, 3 * n + i), (i, i + 1, 2 * n + i + 1), (i, 2 * n + i + 1, 2 * n + i), (n + i, n + i + 1, 3 * n + i + 1), (n + i, 3 * n + i + 1, 3 * n + i)]
    b.add(V, F, PAL['stonedk'], kind=HAMMERED)
    for x in (x0 + .6, x1 - .6):
        for C in (inn, out): tube(b, [(x, y, z) for z, y in C], .75, st, 6)
        for k in np.linspace(.18, np.pi - .18, 26):                    # the leaves carved along it
            z, y = 31.8 * np.cos(k), 28.2 + 17.7 * np.sin(k); sg = np.sign(np.cos(k)) or 1; tube(b, [(x, y - 1.6, z + sg * 1.1), (x, y + .2, z + .3 * sg), (x, y + 1.7, z - sg * 1.3)], [.3, .75, .2], st, 5)
    # the keystone and its globe
    b.add_mesh(hull([(x, y, z * s) for s in (-1, 1) for x in (x0 - 1, x1 + 1) for z, y in ((3.9, 40.5), (5.6, 52))]), st, kind=STUCCO); bx(b, x0 - 1.8, x1 + 1.8, 52, 54, -6.6, 6.6, st, PLAIN, .3)
    for x, s in ((x0 - 1, -1), (x1 + 1, 1)):
        b.add_mesh(hull([(x + s * .25, y, z * q) for q in (-1, 1) for z, y in ((3.0, 41.8), (4.5, 51))]), PAL['stonedk'])
        ball(b, (x + s * .3, 46.6, 0), 3.5, half('#6080c8', (96, 112, 168)), 18, 10)
        for k in range(9):
            d = rng.normal(0, 1, 3); d[0] = abs(d[0]) * s + .4 * s; d /= np.linalg.norm(d); V_, F_ = disk(np.array([x + s * .3, 46.6, 0]) + d * 3.42, d, rng.uniform(.6, 1.3), 7, .12); b.add(V_, F_, half('#d0b070', (176, 150, 98)))


def build_booth(b):
    x, z, s = 315.0, 0.0, 4.6
    bx(b, x - 5.6, x + 5.6, W_, W_ + 1.3, z - 5.6, z + 5.6, PAL['terra'], BRICK, .2); bx(b, x - s, x + s, 1.3, 19, z - s, z + s, PAL['stone'], STUCCO, .15); bx(b, x - s - .5, x + s + .5, 18, 20, z - s - .5, z + s + .5, PAL['stonedk'], PLAIN, .2)
    for y0, y1, r in ((8, 9, 3.6), (16.5, 17.5, 3.6)): bx(b, x + s, x + s + .8, y0, y1, z - r, z + r, PAL['red'], PLAIN, .1)
    for q in (-3.1, 3.1): bx(b, x + s, x + s + .8, 8, 17.5, z + q - .5, z + q + .5, PAL['red'], PLAIN, .1)
    bx(b, x + s, x + s + .15, 9, 16.6, z - 2.7, z + 2.7, PAL['dark'])
    # the pagoda roof, sweeping up to a point, its corners gilded
    prof = [(7.6, 19.6), (7.2, 20.6), (5.0, 24), (3.2, 28.5), (1.7, 32.5), (.3, 35.5)]; V = [(x + r * u, y, z + r * w) for r, y in prof for u, w in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    b.add(V, [f for i in range(5) for k in range(4) for f in ((4 * i + k, 4 * i + 4 + k, 4 * i + 4 + (k + 1) % 4), (4 * i + k, 4 * i + 4 + (k + 1) % 4, 4 * i + (k + 1) % 4))], half('#30b860', (38, 150, 78)), kind=TILES)
    quad(b, V[:4], PAL['greendk'])
    for u, w in ((1, 1), (-1, 1), (-1, -1), (1, -1)): tube(b, [(x + r * u, y, z + r * w) for r, y in prof], .28, PAL['gold'], 5); ball(b, (x + 7.8 * u, 20, z + 7.8 * w), .65, PAL['gold'], 8, 5)
    ball(b, (x, 36.2, z), .9, PAL['gold'], 9, 6); tube(b, [(x, 36.5, z), (x, 39, z)], [.35, .05], PAL['gold'], 5)


def build_east(b):
    for s in (-1, 1):                                            # the board fence either side of the arch, with its posters
        z0, z1 = (37, 130) if s > 0 else (-130, -37); bx(b, 309.8, 310.6, W_, 21.5, z0, z1, PAL['fence'], PLANKS); bx(b, 309.5, 311.1, 20.6, 21.9, z0, z1, PAL['fence'], WOOD); bx(b, 310.6, 311.3, W_, 1.8, z0, z1, PAL['fence'], WOOD)
    for n, y, h, z, w in (('poster1', 4.5, 13, 92.8, 5.3), ('poster2', 14, 6.2, 75.4, 4.7), ('poster3', 9.8, 8.2, 71, 4.8), ('poster4', 11.3, 5.8, 52, 6), ('poster5', 11.5, 8.5, 45.8, 5.3)):
        picture(n, [(310.75, y, z), (310.75, y, z - w), (310.75, y + h, z - w), (310.75, y + h, z)])
    picture('ad', [(307.75, 22, 97), (307.75, 22, 75), (307.75, 55, 75), (307.75, 55, 97)])
    picture('fleur', [(271.9, 27.6, 63.6), (271.9, 27.6, 56.4), (271.9, 37.4, 56.4), (271.9, 37.4, 63.6)]); tube(b, [(271.9, 38, 65), (271.9, 38, 56)], .25, PAL['iron'], 5)
    bench(b, 314.5, 52.5, np.pi / 2, 21.5); globe_lamp(b, 328, 71); build_arch(b); build_booth(b)
    # across the way: the low wall at the water, far off
    bx(b, 470, 474, -2, 20, -260, 260, PAL['sky4']); [bx(b, 468, 476, 0, 23, z - 3, z + 3, PAL['sky4']) for z in range(-240, 260, 40)]


# ------------------------------------------------------------------ the north side, from the arch west
def build_north(b):
    dk = dict(glass=PAL['glass'])
    # the olive townhouse: arched windows with flower boxes, a round green hood over its door
    w = Wall(b, 'z', -53, 1); X = (266.5, 280.5, 294.5); red, pk = (190, 50, 44), (200, 80, 110)
    wins = cols((266.5, 294.5), [(8, 18)], w=6, arch=1, trim=PAL['n4tr'], panes=(2, 3), frame=PAL['n4tr']) + cols(X, [(36.5, 17, dict(arch=1, flowers=red)), (66.5, 16, dict(arch=.5, flowers=red)), (97, 16, {})], w=6, trim=PAL['n4tr'], frame=PAL['n4tr'])
    w.face(257, 306, -1, 128, PAL['n4'], TILES, wins + [dict(a=280.5, y=1, w=8, h=20, frame=None, glass=PAL['dark'], trim=PAL['n4tr'], sill=False, deep=2)])
    for y in (29.5, 59.5, 90, 125): w.band(256.5, 306.5, y, 1.8, 1.6, PAL['n4tr'])
    bx(b, 274, 287, W_, 1.4, -53, -47, PAL['walk'], STUCCO, .15); t = np.linspace(0, np.pi, 11); lathe_arc = [(280.5 + 6.5 * np.cos(q), 21 + 6.5 * np.sin(q)) for q in t]
    striped(b, [(x, y, -53) for x, y in lathe_arc], [(x, y, -46.5) for x, y in lathe_arc], [], PAL['tealtr'], PAL['tealtr']); b.add([(280.5, 21, -46.5)] + [(x, y, -46.5) for x, y in lathe_arc], [(0, i, i + 1) for i in range(1, 11)], PAL['tealtr'])
    e = Wall(b, 'x', 306, 1); e.face(-53, -150, -1, 128, PAL['n4'], TILES, cols((-64, -78), [(36.5, 17), (66.5, 16), (97, 16)], w=6, arch=.5, trim=PAL['n4tr'], frame=PAL['n4tr']))
    Wall(b, 'x', 257, -1).face(-53, -47, -1, 145, PAL['brown'], BRICK); Wall(b, 'x', 257, 1).face(-53, -47, 0, 145, PAL['brown'], BRICK)
    # the brownstone and its white stairs
    w = Wall(b, 'z', -47, 1); X = (212.8, 246.3); wh = PAL['trim']
    wins = cols(X, [(18, 28)], w=7.6, panes=(2, 3), bar=.45, trim=PAL['brown'] * 1.15, cap=True, frame=PAL['trim']) + cols((212.8, 229.5, 246.3), [(62, 20, dict(flowers=pk)), (94, 20, {}), (121, 15, {})], w=7, panes=(2, 3), trim=PAL['brown'] * 1.15, frame=PAL['trim'])
    w.face(197, 257, -1, 145, PAL['brown'], BRICK, wins + [dict(a=230.5, y=9.5, w=7, h=36, frame=None, glass=half('#904038', (104, 50, 46)), gkind=WOOD + TURNED, sill=False, trim=half('#606870', (72, 78, 88)), tw=2, deep=2)])
    for y in (16.5, 28, 38): w.box(227.4, 233.6, y, y + .5, -2, -1.6, PAL['brickdk'])
    w.box(222, 239, 47.5, 49.5, 0, 3, half('#606870', (72, 78, 88))); w.band(197, 257, 142, 3, 2, PAL['trim']); bx(b, 212, 241, W_, 9.5, -47, -38.5, PAL['brickdk'], BRICK, .1)
    for i in range(5): bx(b, 218.5, 235, W_, 9.5 - 1.75 * (i + 1), -38.5 + 2.6 * i, -36 + 2.6 * i, PAL['trim'], STUCCO, .1)
    def rail(p, q, n):
        p, q = np.array(p, float), np.array(q, float); up = np.array([0, 1, 0])
        for h, r in ((1, .35), (6.2, .5)): tube(b, [p + up * h, q + up * h], r, PAL['white'], 5)
        for k in range(1, n): c = p + (q - p) * k / n; bx(b, c[0] - .35, c[0] + .35, c[1] + 1, c[1] + 6.2, c[2] - .35, c[2] + .35, PAL['white'])
        for c in (p, q): bx(b, c[0] - .7, c[0] + .7, c[1] - .3, c[1] + 7.4, c[2] - .7, c[2] + .7, PAL['white'], PLAIN, .12)
    for x in (218.6, 235.4): rail((x, 9.5, -39), (x, .4, -25.6), 6)
    rail((212.6, 9.5, -39), (218.6, 9.5, -39), 3); rail((235.4, 9.5, -39), (240.4, 9.5, -39), 3); rail((212.6, 9.5, -46.5), (212.6, 9.5, -39), 4); rail((240.4, 9.5, -46.5), (240.4, 9.5, -39), 4)
    # the market: striped awning, posters in the windows, fruit on the table
    w = Wall(b, 'z', -46, 1); m = PAL['market']
    wins = [dict(a=132.3, y=9.2, w=17, h=17.2, frame=None, trim=m * .8, deep=.6, tw=.7), dict(a=188.5, y=9.2, w=13, h=17.2, panes=(1, 2), trim=m * .8, deep=.8, tw=.7), dict(a=167.5, y=9.2, w=18, h=17.2, panes=(2, 1), trim=m * .8, deep=.8, tw=.7), dict(a=151, y=.3, w=9, h=26, panes=(1, 3), frame=half('#788890', (92, 104, 112)), sill=False, trim=m * .8, tw=.6)]
    w.face(121, 197, -1, 52, m, TILES, wins); picture('marketwin', [(123.8, 9.2, -46.5), (140.8, 9.2, -46.5), (140.8, 26.4, -46.5), (123.8, 26.4, -46.5)])
    picture('marketwin', [(182, 9.2, -46.7), (195, 9.2, -46.7), (195, 26.4, -46.7), (182, 26.4, -46.7)])
    up = [dict(a=x, y=54, w=W, h=10, panes=(1, 1), trim=PAL['trim'], tw=.7, glass=half('#808878', (84, 92, 80))) for x, W in ((129, 11), (143.5, 13), (168, 12), (183.5, 14))]
    w.face(121, 197, 52, 72, m * .92, PLAIN, up); w.band(121, 197, 51.4, 1.8, 2, PAL['trim'])
    w.band(121, 197, 70.5, 2, 2, PAL['trim']); Wall(b, 'z', -48, 1).face(121, 197, 72, 117, PAL['brick'], BRICK, cols((132, 146, 160, 174, 188), [(77, 14), (98, 13)], w=6.5, trim=PAL['trim']))
    w.band(121, 197, 115.5, 2, 1, PAL['trim']); Wall(b, 'x', 121, -1).face(-46, -130, 0, 117, PAL['brick'], BRICK, cols((-62, -78, -94), [(77, 14), (98, 13)], w=6, trim=PAL['trim'])); Wall(b, 'x', 197, 1).face(-50, -47, 72, 117, PAL['brick'], BRICK)
    E = [(x - 123.5) / 73.3 for x in (126.8, 129.8, 132.8, 135.6, 138.6, 141.9, 144.8, 147.9, 150.9, 154.0, 157.3, 160.1, 163.1, 166.2, 169.1, 172.3, 175.3, 178.4, 181.3, 184.4, 187.4, 190.5, 193.6)]
    pr = [(51.5, -46.4), (42.7, -40.5), (33.4, -33), (31.2, -31.2), (26.6, -29)]; striped(b, [(123.5, y, z) for y, z in pr], [(196.8, y, z) for y, z in pr], E, PAL['awnwh'], PAL['awngr'])
    for x in (123.5, 196.8):                                     # its sides, striped up and down
        zz = np.linspace(-46, -29.4, 7); top = np.interp(zz, [-46.4, -31.2, -29], [51.5, 31.2, 29])
        for i in range(6): quad(b, [(x, 26.6, zz[i]), (x, 26.6, zz[i + 1]), (x, top[i + 1], zz[i + 1]), (x, top[i], zz[i])], PAL['awnwh'] if i % 2 else PAL['awngr'], FABRIC)
    sg = lettering('MARKET', (80, 440), PAL['awngr'], PAL['awnwh'], True)
    for d in (-.35, .35): z0, z1 = (-38, -42.2) if d > 0 else (-42.2, -38); picture('market', [(163.6 + d, 50.5, z0), (163.6 + d, 50.5, z1), (163.6 + d, 74, z1), (163.6 + d, 74, z0)], img=sg)
    bx(b, 163.3, 163.9, 50.2, 74.3, -42.5, -37.7, PAL['trim'])
    table(b, 173, 194, -43, -33.5, 7.6, PAL['wood'])
    for i in range(70):
        x = rng.uniform(174, 193); c = (222, 92, 40) if x < 183 else (170, 40, 34) if x < 188 else (196, 190, 60); ball(b, (x, 8.5 + rng.uniform(0, 1.1), rng.uniform(-42, -34.6)), .85, c, 7, 4)
    for i in range(16): a = i * 1.3; p = np.array([192.5 + .8 * np.cos(a), 24 - i * .55, -31.8 + .8 * np.sin(a)]); tube(b, [p, p + [.9 * np.cos(a), -.8, .9 * np.sin(a)], p + [1.1 * np.cos(a), -2.3, 1.1 * np.sin(a)]], [.15, .42, .1], (226, 196, 60), 5)
    tube(b, [(192.5, 27, -31.8), (192.5, 15, -31.8)], .12, PAL['bark'], 4)
    table(b, 122.5, 142, -42, -33, 8.2, PAL['wooddk'])
    for i in range(46): x = rng.uniform(123.5, 141); ball(b, (x, 8.9 + rng.uniform(0, .6), rng.uniform(-41, -34)), .75, [(190, 120, 50), (120, 130, 50), (214, 190, 80)][int(x / 6) % 3], 6, 4)
    for i in range(7): bx(b, 123.4 + i * 2.7, 125.6 + i * 2.7, 8.2, 9.6, -41.3, -37.6, PAL['bamboo'], WOOD, .1)
    # the pottery shop: a carved door and masks behind a patched canvas, the stone rosette above
    bx(b, 80.9, 82.3, W_, 69, -56, -54.2, PAL['pot'], TILES); picture('pottery', [(82, .3, -54.9), (120.3, .3, -54.9), (120.3, 33.3, -54.9), (82, 33.3, -54.9)])
    w = Wall(b, 'z', -55, 1); w.face(81, 121, 33.3, 69, PAL['pot'], STUCCO, [dict(a=90, y=40.5, w=10.5, h=24, arch=1, panes=(2, 1), frame=PAL['dark'], trim=PAL['pot'] * 1.3)]); w.band(81, 121, 67.5, 2, 2, PAL['trim'])
    q = w.at(108.3, 52.5, 0); t = np.linspace(0, 2 * np.pi, 41)
    for r0, r1, d0, c in ((0, 7.6, .7, PAL['pot'] * 1.25), (2.4, 2.9, 1.2, PAL['trim']), (7.3, 7.9, 1.2, PAL['trim'])): w.poly(Polygon(circle(108.3, 52.5, r1, 40)).difference(Polygon(circle(108.3, 52.5, r0, 40))) if r0 else Polygon(circle(108.3, 52.5, r1, 40)), c, d0); w.rim(circle(108.3, 52.5, r1, 40), 0, d0, c)
    for k in range(13): a = .5 if k == 12 else k * np.pi / 6; r = 0 if k == 12 else 5.1; w.poly(Polygon(circle(108.3 + r * np.cos(a), 52.5 + r * np.sin(a), 2.3 if k == 12 else .95, 14)), PAL['dark'], .85)
    Wall(b, 'x', 81, -1).face(-55, -140, -1, 117, PAL['brick'] * .9, BRICK, cols((-66, -82, -98), [(42, 14), (70, 14)], w=6, trim=PAL['trim'])); Wall(b, 'z', -75, 1).face(81, 121, 69, 117, PAL['brick'], BRICK, cols((91, 110), [(77, 14), (98, 13)], w=6.5, trim=PAL['trim'])); bx(b, 81, 121, 68, 69, -75, -55, PAL['stucdk']); Wall(b, 'x', 121, -1).face(-46, -56, 0, 52, m, TILES)
    pr = lambda x: [(40, -54.6), (33.9, -51.5), (30.8, -47), (28.4, -43), (26.9, -38), (26.5 + .5 * np.sin(x), -32.5), (24.2 + .7 * np.sin(x * 2.1), -32)]
    for i, x in enumerate(np.arange(81.5, 121, 2.2)): striped(b, [(x, y, z) for y, z in pr(x)], [(x + 2.2, y, z) for y, z in pr(x + 2.2)], [], PAL['canvas'] if i % 2 else PAL['canvas2'], PAL['canvas'])
    for x in (83.5, 118.5): tube(b, [(x, 27, -34), (x, 30, -53)], .35, PAL['wooddk'], 5)
    for x, y in ((83.5, 22), (88, 22.5), (93, 22), (98, 22.3)): bx(b, x - 1.1, x + 1.1, y - 1.6, y + 1, -34.2, -32, PAL['wood'], WOOD, .15); b.add_mesh(hull([(x + u, y + h, -33.1 + v) for u, h, v in ((-1.6, 1, -1.5), (1.6, 1, -1.5), (-1.6, 1, 1.5), (1.6, 1, 1.5), (0, 2.6, -1.5), (0, 2.6, 1.5))]), PAL['wooddk']); tube(b, [(x, y + 2.5, -33), (x, 27, -33)], .07, PAL['iron'], 3)
    bx(b, 99, 118, W_, .3, -45, -34.5, half('#a04838', (116, 62, 50)), CARPET); dkc = half('#402820', (52, 36, 32)); cl = half('#e0a078', (176, 120, 90)); rs = half('#a84858', (134, 66, 78))
    for x, z, h, r, c in ((84, -43, 7, 2.5, cl), (101, -41, 7, 1.9, rs), (105, -37.2, 5, 2.2, dkc), (110, -36.5, 5.4, 2.4, dkc), (113, -41, 7.5, 2, rs), (115.5, -37, 7.6, 2.7, cl), (107, -42.5, 8.5, 2, dkc)): vase(b, x, z, h, r, c, .3)
    table(b, 103.5, 119, -53.5, -48.5, 9.8, PAL['wood'])
    for x in (106, 109.5, 113, 116.5): lathe(b, (x, 9.9, -51), [(.9, 0), (1.1, 1.5), (.6, 4.5), (.05, 6.5)], PAL['gold'], 9)
    lathe(b, (83.3, W_, -49.5), [(1.5, 0), (1.5, 5), (1.9, 5.4), (1.5, 6), (1.5, 11), (1.8, 12), (1.2, 15), (.01, 16)], [PAL['crimson'], PAL['gold'], PAL['lacquer'], PAL['crimson'], PAL['gold'], PAL['lacquer'], PAL['crimson']], 10)


def build_lantern_corner(b):
    """the lantern shop on the corner, under its green canopy, and the tall buildings over it"""
    br = PAL['brick']; gr = PAL['n4tr']
    sh = lambda w, zs, ys: [[w.box(z + s * 5.2 - 1.9, z + s * 5.2 + 1.9, y, y + 13, .1, .6, PAL['green'], PLANKS) for s in (-1, 1)] for z in zs for y in ys]
    w = Wall(b, 'x', 9, 1); up = cols((-50, -64), [(39, 15), (62, 15), (85, 15), (108, 15), (131, 15)], w=6, arch=1, trim=gr); w.face(-38, -71, -1, 31, br, BRICK); w.face(-38, -71, 31, 160, PAL['stucdk'], STUCCO, up)
    for z in (-50, -64): w.box(z - 5.5, z + 5.5, 37, 38, 0, 3, PAL['iron'])
    sh(w, (-50,), (39, 62, 85)); w = Wall(b, 'z', -71, 1); w.face(9, 41, -1, 31, br, BRICK); w.face(9, 41, 31, 160, PAL['stucdk'], STUCCO, cols((18, 32), [(39, 15), (62, 15), (85, 15), (108, 15), (131, 15)], w=6, arch=1, trim=gr))
    for y in (33, 57, 80, 103, 126, 157): w.band(9, 41, y, 1.5, 1.4, PAL['trim'])
    Wall(b, 'x', 41, 1).face(-71, -160, -1, 160, br, BRICK, cols((-82, -98, -114), [(14, 15), (39, 15), (62, 15), (85, 15), (108, 15), (131, 15)], w=6, trim=gr))
    w = Wall(b, 'z', -38, 1); w.face(-9, 9, -1, 160, PAL['brickdk'], BRICK, cols((0,), [(112, 14), (134, 14)], w=6, trim=gr)); Wall(b, 'x', -9, -1).face(-38, -61, -1, 160, PAL['brickdk'], BRICK)
    for d in (-.5, .5): z0, z1 = (-26.8, -32.4) if d > 0 else (-32.4, -26.8); picture('chinese', [(1.9 + d, 49, z0), (1.9 + d, 49, z1), (1.9 + d, 99.6, z1), (1.9 + d, 99.6, z0)])
    bx(b, 1.5, 2.3, 48.7, 99.9, -32.7, -26.5, PAL['white']); [tube(b, [(1.9, y, -38), (1.9, y, -32)], .35, PAL['iron'], 5) for y in (56, 92)]
    picture('lanternshop', [(9.3, 11.5, -39.8), (9.3, 11.5, -54.2), (9.3, 20.5, -54.2), (9.3, 20.5, -39.8)])
    picture('strip', [(9.4, 11.5, -59), (9.4, 11.5, -64.6), (9.4, 31.1, -64.6), (9.4, 31.1, -59)])
    # the curtained door with its gold cloths, the screen, the red lantern
    bx(b, 12.3, 27.5, W_, 29, -70.9, -69.5, PAL['crimson'], FLUTED); bx(b, 15.5, 24.5, W_, 22, -69.5, -69, PAL['dark'])
    for x in (13.6, 26): bx(b, x - 1.5, x + 1.5, 20, 30, -69.4, -68.2, PAL['gold'], HAMMERED, .2); bx(b, x - 1.6, x + 1.6, 22.5, 24, -69.3, -68, PAL['crimson'], PLAIN); bx(b, x - 1.6, x + 1.6, 26.5, 28, -69.3, -68, PAL['green'])
    b.add_mesh(hull([(x, y, z) for x, y, z in ((11, 31, -71), (29, 31, -71), (11.5, 34.5, -71), (28.5, 34.5, -71), (10.5, 29.5, -65.8), (29.5, 29.5, -65.8))]), PAL['green'], kind=TILES)
    for (x0, z0), (x1, z1) in (((27, -63.8), (33, -66.5)), ((33, -66.5), (38.5, -61.5))):
        d = np.array([x1 - x0, 0, z1 - z0]); L = np.linalg.norm(d); yaw = np.arctan2(-d[2], d[0]); c = np.array([(x0 + x1) / 2, W_, (z0 + z1) / 2]); obox(b, c, (L, 18, .45), PAL['paper'], yaw)
        for h in np.linspace(0, 17.3, 6): obox(b, c + [0, h, 0], (L, .75, .8), PAL['lacquer'], yaw)
        for t in (0, .5, 1): p = np.array([x0, W_, z0]) + d * t; obox(b, p, (.75, 18, .8), PAL['lacquer'], yaw)
    lathe(b, (37, 18, -68.4), [(1.3, 0), (1.5, .5), (1.5, 6.5), (2.6, 7), (.4, 9.6), (.01, 11)], [PAL['crimson'], PAL['paper'], PAL['crimson'], PAL['crimson'], PAL['crimson']], 6)
    table(b, 10.8, 18, -57.5, -38, 9.2, PAL['lacquer'], .6); table(b, 30, 38.5, -62, -54.5, 7, PAL['lacquer'], .5)
    G, Bl = half('#30b030', (40, 140, 44)), half('#5080c0', (72, 108, 160)); gd = PAL['gold']
    for x, z, h, r, c, y, bd in ((20.5, -36, 9, 2.1, PAL['cone'], W_, gd), (25.5, -58.5, 13, 3, PAL['trim'], W_, PAL['silver']), (31.3, -59.5, 4.6, 1.5, gd, 7.1, PAL['cone']), (34.4, -59.8, 5, 1.6, Bl, 7.1, PAL['white']), (37, -57.5, 5, 1.7, G, 7.1, G), (35.5, -53, 8, 1.8, PAL['crimson'], W_, gd), (39.8, -55.5, 10.5, 2.8, PAL['cone'], W_, gd)): vase(b, x, z, h, r, c, y, band=bd)
    # the canopy: sagging green cloth over four bamboo poles, paper lanterns under its edge
    XS, ZS = np.linspace(9.5, 41, 9), np.linspace(-65, -26, 9); H = lambda x, z: 30.5 - 2.6 * np.sin(np.pi * (x - 9.5) / 31.5) - 1.8 * np.sin(np.pi * (z + 65) / 39) + (.6 if x > 40 or x < 10 else 0)
    V = [(x, H(x, z), z) for x in XS for z in ZS]; b.add(V, [f for i in range(8) for j in range(8) for f in ((9 * i + j, 9 * i + j + 1, 9 * i + j + 10), (9 * i + j, 9 * i + j + 10, 9 * i + j + 9))], PAL['green'], kind=FABRIC)
    for (p, q) in (((9.5, -26), (41, -26)), ((41, -26), (41, -65))):
        t = np.linspace(0, 1, 15); P = [np.array([p[0] + (q[0] - p[0]) * k, 0, p[1] + (q[1] - p[1]) * k]) for k in t]; up_ = [c + [0, H(c[0], c[2]), 0] for c in P]; lo = [u - [0, 1.7 + .8 * (i % 2), 0] for i, u in enumerate(up_)]
        b.add(up_ + lo, [f for i in range(14) for f in ((i, i + 1, 16 + i), (i, 16 + i, 15 + i))], PAL['green'], kind=FABRIC)
    for x, z in ((40, -27), (11.5, -26.5), (40.2, -64)):
        lathe(b, (x, W_, z), [(2.5, 0), (2.4, .6), (1.0, .9), (.6, 1)], PAL['bamboo'], 16, WOOD); tube(b, [(x, W_, z), (x - .6, 31, z + .3)], [.62, .5], PAL['bamboo'], 8, WOOD)
    for x, y, z, r, c in ((15.6, 24.9, -32.5, 2.6, PAL['green']), (18.6, 21.8, -40.3, 2.9, half('#e05060', (186, 74, 78))), (19.2, 24.9, -48.6, 3.5, PAL['trim']), (14.5, 16.7, -33.1, 1.6, PAL['gold']), (13.8, 12.3, -33.0, 1.1, PAL['bamboo'])): ball(b, (x, y, z), r, c, 16, 12, kind=CARPET); tube(b, [(x, y + r, z), (x, 29, z)], .08, PAL['iron'], 3)


def build_cafe(b):
    w = Wall(b, 'z', -60, 1); c, t = PAL['cafe'], PAL['cafetr']; X = (-47.3, -33, -19.2)
    # the ground floor: two arched windows and an open door, a room behind it
    wins = [dict(a=x, y=3.2, w=6.4, h=14.6, arch=1, trim=t, tw=1.1, panes=(2, 3), glass=half('#507058', (60, 84, 66)), frame=t, bar=.4) for x in (X[0], X[2])]; door = dict(a=-34.2, y=.2, w=6.6, h=18.6, arch=1)
    P = sbox(-58, -1, -8, 31).difference(Polygon(w.outline(door))); w.face(-58, -8, -1, 31, c, STUCCO, wins, cut=P); w.rim(w.outline(door), -1.5, 1, t)
    for s in (-1, 1): w.box(-34.2 + s * 4.9 - .8, -34.2 + s * 4.9 + .8, 17, 20.3, 0, 1.3, t, HAMMERED, .3)
    for y in np.arange(4.6, 20, 2.55):                       # the grooves between its courses of stone
        for a0, a1 in ((-58, -51.8), (-42.8, -39), (-29.4, -23.7), (-14.7, -8)): w.box(a0, a1, y, y + .22, 0, .06, c * .62)
    w.band(-58, -8, 20.3, 1.5, 1.6, t); w.band(-58, -8, 0, 2.4, .8, t)
    obox(b, (-36.5, .2, -63.9), (.5, 16.4, 5.4), PAL['plum'], .32, WOOD + TURNED); obox(b, (-35.5, 8, -65.2), (.4, 2.4, .5), PAL['gold'], .32)
    for i in range(5):
        for j in range(5): x, z = -41 + i * 3, -61 - j * 3; quad(b, [(x, .2, z), (x + 3, .2, z), (x + 3, .2, z - 3), (x, .2, z - 3)], PAL['white'] if (i + j) % 2 else PAL['dark'])
    for p in ([(-41, 0, -76), (-26, 0, -76), (-26, 20, -76), (-41, 20, -76)], [(-41, 0, -61), (-41, 0, -76), (-41, 20, -76), (-41, 20, -61)], [(-26, 0, -61), (-26, 0, -76), (-26, 20, -76), (-26, 20, -61)], [(-41, 20, -61), (-26, 20, -61), (-26, 20, -76), (-41, 20, -76)]): quad(b, p, half('#507050', (70, 88, 66)))
    bx(b, -36, -31, .2, 8, -74, -70, PAL['wooddk'], WOOD, .2); lathe(b, (-33.5, 8, -72), [(.5, 0), (.3, 2), (1.5, 2.1), (.8, 4)], PAL['yelfr'], 10)
    rd = (176, 58, 66); w.face(-58, -8, 31, 94, c, STUCCO, cols(X, [(31.8, 10, dict(arch=1)), (48, 17, dict(flowers=rd, cap=True)), (74, 12, dict(flowers=rd))], w=5.6, trim=t, frame=t, tw=.8))
    for y, d in ((44.2, 2), (69.5, 1.6), (91, 3)): w.band(-58, -8, y, 2, d, t)
    for x in (-57, -40, -26.3, -9): w.box(x - 1, x + 1, 46, 91, 0, .7, t)
    bx(b, -58, -8, 93.5, 94, -110, -60, PAL['stucdk'])
    # the awning: its front is the original's (the lettering), its curved top carries the stripes on
    pr = [(22.1, -46.8), (28.4, -50.1), (29.2, -52), (30, -55), (31.5, -60)]; vs = [0, .96, .97, .98, 1.0]; X0, X1 = -57.6, -11.6
    picture('cafe', [(x, y, z) for x in (X0, X1) for y, z in pr], uv=[(u, v) for u in (0, 1) for v in vs], F=[f for k in range(4) for f in ((k, 5 + k, 6 + k), (k, 6 + k, k + 1))])
    for x in (X0, X1): V = [(x, y, z) for y, z in pr] + [(x, 22.1, -60)]; b.add(V, [(5, k, k + 1) for k in range(4)], PAL['plum'] * .85, kind=FABRIC)
    tube(b, [(X0, 22.1, -46.8), (X1, 22.1, -46.8)], .2, PAL['iron'], 5)
    for x, z in ((-48.3, -51), (-19, -51)):
        cafe_table(b, x, z)
        for s in (-1, 1): chair(b, x + s * 5.9, z - 1.5, -s * 1.1, PAL['plum'])


def build_deco(b):
    """the shop windows, the picture palace with its round window, and the toy shop on the corner"""
    gd, wd, tl, sv = PAL['gold'], PAL['wood'], PAL['teal'], PAL['silver']
    def shop(x0, x1, z=-41.5, side=None):
        """a wooden shop window with glass all round"""
        bx(b, x0, x1, W_, 7.2, -56, z, wd, WOOD, .2); bx(b, x0 - .4, x1 + .4, 22.5, 28.5, -56, z + .4, wd, WOOD, .2); bx(b, x0, x1, 7.2, 22.5, -52.5, -52, half('#584838', (70, 62, 56)), WOOD)
        quad(b, [(x0, 7.2, z + .05), (x1, 7.2, z + .05), (x1, 22.5, z + .05), (x0, 22.5, z + .05)], (150, 170, 200), group='glass')
        for x in (x0 + .5, x1 - .5): bx(b, x - .5, x + .5, 7.2, 22.5, z - 1, z, wd, WOOD + TURNED)
    def barrel(x0, x1):
        """the gilded half-round hood between two windows, on its pillars"""
        t = np.linspace(0, np.pi / 2, 8); P = [(-35 - 8 * (1 - np.sin(q)), 21 + 9.5 * (1 - np.cos(q)) + 0) for q in t]; P = [(-44 + 9 * np.cos(q), 22 + 9 * np.sin(q)) for q in t]
        striped(b, [(x0, y, z) for z, y in P], [(x1, y, z) for z, y in P], [], gd, gd, METAL)
        for x in (x0, x1): b.add([(x, 22, -44)] + [(x, y, z) for z, y in P], [(0, k, k + 1) for k in range(1, 8)], PAL['golddk'])
        lathe_c = [(x1 + .2, 25.6, -40.3)]; V, F = disk(lathe_c[0], (1, 0, 0), 2, 14, .1); b.add(V, F, PAL['golddk'])
        bx(b, x0 + .5, x1 - .5, 20.5, 22.4, -44, -35.2, gd, METAL, .2)
        for x in (x0 + 1, x1 - 1): bx(b, x - 1, x + 1, W_, 20.5, -44, -42, gd, METAL, .15)
        bx(b, x0 + 1.5, x1 - 1.5, W_, 20.5, -52, -51.5, PAL['wooddk'], WOOD); bx(b, x0, x1, W_, 1, -44, -36, PAL['walk'], STUCCO)
    def pillars(xs, y0=28.5, y1=178):
        for x, W, c, k, z in xs: bx(b, x - W / 2, x + W / 2, y0, y1, -60, z, c, k)
    shop(-73, -58.3); barrel(-88.5, -73.5); shop(-106, -89); picture('puppets', [(-104.5, 7.8, -50), (-91, 7.8, -50), (-91, 21.3, -50), (-104.5, 21.3, -50)])
    pillars([(-61, 6, tl, TILES, -43), (-67, 6, PAL['golddk'], FLUTED, -44.5), (-73.5, 6, PAL['gold'], PLAIN, -43.5), (-81, 9, PAL['golddk'], HAMMERED, -47), (-88.5, 6, PAL['gold'], PLAIN, -43.5), (-95, 7, tl, TILES, -44.3), (-102, 7, PAL['brickdk'], FLUTED, -46)])
    # the palace: fluted silver around a wall of gold reliefs, a great round window, the tiled porch
    w = Wall(b, 'z', -49, 1); cy, cr, cx = 83, 28, -154
    frame = sbox(-189, 24, -118, 178).difference(Polygon(circle(cx, cy, cr, 48))).difference(sbox(-181.5, 24, -126.5, 62)); w.poly(frame, sv, 0, FLUTED)
    rel = sbox(-181.5, 23, -126.5, 70).difference(Polygon(circle(cx, cy, cr, 48))); w.poly(rel, PAL['golddk'], -1.5, HAMMERED)
    for x in np.linspace(-181, -127, 7): w.box(x - .45, x + .45, 23, cy - np.sqrt(max(cr ** 2 - (x - cx) ** 2, 0)) - .3, -1.5, -.6, gd, METAL)
    for i, x in enumerate(np.linspace(-176.5, -131.5, 6)):                     # the scrolls pressed into each panel
        for y in np.arange(28, cy - np.sqrt(max(cr ** 2 - (abs(x - cx) + 3) ** 2, 0)) - 4, 7.5):
            for s in (-1, 1): tube(b, [w.at(x + s * (.3 + 2.6 * np.sin(q)), y + 2.6 - 2.6 * np.cos(q), -1.2) for q in np.linspace(0, 2.6, 6)], .35, PAL['golddk'] * 1.25, 4)
    w.rim(circle(cx, cy, cr, 48), -3, .6, PAL['iron']); pane = Polygon(circle(cx, cy, cr, 48)); w.poly(pane, PAL['glasslt'], -3)
    w.poly(pane.difference(Polygon(circle(cx, cy, cr - 1, 48))), PAL['iron'], .3)
    bars = [sbox(cx + k * 7.4 - .35, cy - 30, cx + k * 7.4 + .35, cy + 30) for k in range(-3, 4)] + [sbox(cx - 30, cy + k * 7.4 - .35, cx + 30, cy + k * 7.4 + .35) for k in range(-3, 4)]; w.poly(unary_union(bars).intersection(pane), PAL['iron'], -2.6)
    for x0, x1 in ((-181, -172.6), (-136.8, -126.5)): bx(b, x0, x1, W_, 24, -49, -43, sv, FLUTED)
    bx(b, -189, -118, W_, 24, -55, -49, sv, FLUTED); picture('decodoor', [(-172.6, .2, -41.3), (-136.8, .2, -41.3), (-136.8, 23.2, -41.3), (-172.6, 23.2, -41.3)])
    bx(b, -173, -136.4, 23, 26, -49, -41, PAL['golddk'], HAMMERED); bx(b, -189, -121, 24.6, 28.8, -49, -27, PAL['tealdk'], TILES, .2)
    for x0, x1 in ((-189, -181.3), (-129, -121)): bx(b, x0, x1, W_, 24.6, -39, -31, tl, TILES, .2)
    bx(b, -118, -106, W_, 178, -60, -49.5, PAL['stucdk'], STUCCO); pillars([(-114.5, 6, sv, FLUTED, -48.5), (-108.8, 5.5, tl, TILES, -46.5), (-192, 6, sv, FLUTED, -48.5), (-199.5, 9, tl, TILES, -47.5)], W_)
    # the toy shop
    shop(-222.5, -204.2); barrel(-237.3, -222.7); shop(-254, -237.5)
    for x, z in ((-216, -46), (-209.5, -46.5)):                                # the robots in its window
        bx(b, x - 1.3, x + 1.3, 11.5, 16, z - 1, z + 1, half('#e08040', (206, 120, 64)), PLAIN, .2); bx(b, x - 1, x + 1, 16.4, 18.8, z - .9, z + .9, PAL['silver'], PLAIN, .2)
        for s in (-1, 1): bx(b, x + s * .7 - .5, x + s * .7 + .5, 7.2, 11.5, z - .6, z + .6, PAL['silver'], FLUTED); tube(b, [(x + s * 1.5, 15.3, z), (x + s * 2.3, 13, z + .5), (x + s * 1.9, 11, z + 1)], .4, PAL['silver'], 6)
    pillars([(-207, 5.5, tl, TILES, -43), (-213, 6, PAL['golddk'], FLUTED, -44.5), (-220, 6, gd, PLAIN, -43), (-230, 12, PAL['tan'], STUCCO, -46), (-240, 6, gd, PLAIN, -43), (-246.5, 6, tl, TILES, -43.5)])
    bx(b, -251.5, -204, 28.5, 178, -140, -48, PAL['stuc'], STUCCO); e = Wall(b, 'x', -253.5, -1); bx(b, -253.5, -251, W_, 178, -140, -55, PAL['stuc'], STUCCO); e.box(-140, -55, 4, 23, -.5, .6, PAL['trim'], FLUTED); e.box(-140, -41.5, 23, 28.5, -.5, 1, wd, WOOD); e.box(-140, -41.5, .1, 4, -.5, 1, wd, WOOD)
    bx(b, -253.6, -247, 28.5, 178, -66, -55, tl, TILES)


# ------------------------------------------------------------------ the south side, from the arch west
def build_south(b):
    # the corner house with the painted advertisement, then the grey stone one
    Wall(b, 'x', 307.5, 1).face(65, 160, -1, 130, PAL['stone'], BRICK); w = Wall(b, 'z', 65, -1); tr = PAL['trim']; X = (301, 289, 276, 262, 248)
    w.face(237, 307.5, -1, 130, PAL['s3'], TILES, cols(X, [(6, 17, dict(w=7)), (37, 18, dict(cap=True)), (66, 12, {}), (90, 14, {}), (111, 12, {})], **dict(trim=tr, frame=tr)) if False else [dict(a=x, y=y, w=6.4, h=h, trim=tr, frame=tr, cap=cap) for y, h, cap in ((6, 17, False), (37, 18, True), (66, 12, False), (90, 14, False), (111, 12, False)) for x in X])
    for y, h in ((27, 2), (32.5, 1.6), (59, 2.2), (84, 1.6), (127, 3)): w.band(237, 308, y, h, 1.7, tr)
    for x in (295, 282.5, 269, 255): w.box(x - 2, x + 2, 35, 58, 0, .25, PAL['s3br'], BRICK)
    Wall(b, 'x', 237, 1).face(46, 65, -1, 111, PAL['brick'], BRICK, [dict(a=55.5, y=y, w=5, h=13, trim=tr) for y in (38, 62, 86)])
    # the dark brick house with its window boxes
    w = Wall(b, 'z', 46, -1); w.face(205, 237, -1, 111, PAL['lib2'], BRICK, [dict(a=214.5, y=.3, w=7.5, h=40, panes=(2, 4), frame=PAL['wooddk'], trim=PAL['wooddk'], sill=False)] + [dict(a=x, y=y, w=6, h=14, trim=PAL['libtr'] * .8, flowers=(190, 60, 54), planter=PAL['green']) for x in (212, 221.5, 231) for y in (54, 82)] + [dict(a=229, y=10, w=7, h=22, trim=PAL['libtr'] * .8)]); w.band(205, 237, 108, 3, 2, PAL['stucdk'])
    # the bookshop: a wooden porch roof on turned posts, its sign, chairs
    w = Wall(b, 'z', 48, -1); lt = PAL['libtr']
    w.face(124, 205, -1, 111, PAL['lib'], STUCCO, [dict(a=x, y=6 if x != 155.5 else .3, w=5.6, h=25 if x != 155.5 else 30.7, trim=lt * .75, frame=lt, sill=x != 155.5) for x in (194.5, 183.5, 169.5, 155.5, 142.5, 131.5)] + [dict(a=x, y=y, w=5.6, h=17, trim=lt * .75, frame=lt) for x in (194.5, 181.5, 169, 156.5, 144, 131.5) for y in (51, 80)])
    for y in (43, 75, 108): w.band(124, 205, y, 2, 2, PAL['lib'] * 1.2)
    bx(b, 124.5, 205.3, 33.3, 34.6, 28.5, 48, PAL['wooddk'], WOOD, .15); b.add([(124.5, 34.6, 28.5), (205.3, 34.6, 28.5), (205.3, 38.5, 48), (124.5, 38.5, 48)], [(0, 1, 2), (0, 2, 3)], PAL['lib'], kind=PLANKS); bx(b, 124.3, 205.5, 32.2, 34.9, 28.1, 28.9, PAL['wood'], WOOD, .15)
    for x in (204, 126.5): lathe(b, (x, W_, 32), [(1.9, 0), (1.9, 2), (1.3, 2.4), (1.1, 11), (1.5, 11.8), (1.1, 12.6), (.95, 27), (1.5, 27.6), (1.2, 28.6), (1.7, 33)], PAL['stone'], 12)
    for d in (-.35, .35): z0, z1 = (43.6, 30.2) if d > 0 else (30.2, 43.6); picture('libreria', [(166.1 + d, 40.6, z0), (166.1 + d, 40.6, z1), (166.1 + d, 46.9, z1), (166.1 + d, 46.9, z0)])
    bx(b, 165.8, 166.4, 40.4, 46, 30, 43.8, PAL['wood'], WOOD); tube(b, [(166.1, 47.6, 48), (166.1, 47.6, 29.5)], .3, PAL['gold'], 6); ball(b, (166.1, 47.6, 29.2), .6, PAL['gold'], 8, 5)
    for x, z, a in ((194, 42, .4), (186.5, 41.5, -.5), (143.5, 41.5, .3), (131, 41.5, -.4)): chair(b, x, z, np.pi + a, PAL['iron'], wire=PAL['white'])
    Wall(b, 'x', 124, -1).face(48, 150, -1, 111, PAL['lib'], STUCCO, [dict(a=z, y=y, w=5.6, h=17, trim=lt * .75, frame=lt) for z in (62, 78, 94) for y in (10, 51, 80)])
    # the hotel on the corner: a round front of pale stone, its red awning and its sign
    cx, cz, r = 98.2, 63.6, 22.6; A = np.linspace(np.pi, 2.06 * np.pi, 15); c, t = PAL['curve'], PAL['trim']
    P = [(cx - r, 160), (cx - r, cz)] + [(cx + r * np.cos(a), cz + r * np.sin(a)) for a in A[1:]]; P += [(124, P[-1][1] + 6)]
    rows = [(5, 15), (31, 15), (55, 15), (79, 14), (99, 11)]
    for (x0, z0), (x1, z1) in zip(P[:-1], P[1:]):
        d = np.array([x1 - x0, 0, z1 - z0]); L = np.linalg.norm(d); u = d / L; n = np.array([u[2], 0, -u[0]])
        class Bent(Wall):
            def at(s, a, y, e=0.0, p=np.array([x0, 0, z0]), u=u, n=n): a, y, e = np.broadcast_arrays(np.asarray(a, float), y, e); return p + a[..., None] * u + e[..., None] * n + y[..., None] * np.array([0, 1, 0])
            def box(s, a0, a1, y0, y1, d0, d1, color, kind=PLAIN, r=0.0): s.b.add([s.at(a, y, e) for a in (a0, a1) for y in (y0, y1) for e in (d0, d1)], [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)], color, kind=kind)
        q = Bent(b, 'z', 0, 1); i = P.index((x0, z0)); wins = [dict(a=L / 2, y=y, w=3.6, h=h, arch=1 if y < 50 else 0, trim=t, frame=t, tw=.4, sill=False, panes=(2, 3)) for y, h in rows] if 0 < i < len(P) - 2 and i % 2 else [dict(a=a, y=y, w=6, h=h, trim=t, frame=t) for a in (20, 45, 70) for y, h in rows] if i == 0 else []
        q.face(0, L, -1, 116, c, TILES, wins); [q.band(-.1, L + .1, y, 1.8, 1.4, t) for y in (24, 49.5, 75, 113)]
    pk = half('#f08098', (214, 100, 122)); t_ = np.linspace(0, np.pi, 9); pr = [(97.5 - 7.3 * np.cos(q), 23.3 + 4.6 * np.sin(q)) for q in t_]; striped(b, [(x, y, 28.5) for x, y in pr], [(x, y, 42) for x, y in pr], [], pk, pk)
    b.add([(97.5, 23.3, 28.5)] + [(x, y, 28.5) for x, y in pr], [(0, k, k + 1) for k in range(1, 9)], pk, kind=FABRIC); [tube(b, [(x, W_, 29), (x, 23.3, 29)], .35, PAL['iron'], 6) for x in (91, 104)]
    sg = lettering('HOTEL', (70, 360), (190, 40, 50), PAL['white'], True)
    for d in (-.35, .35): z0, z1 = (40.7, 36.6) if d > 0 else (36.6, 40.7); picture('hotel', [(99 + d, 46, z0), (99 + d, 46, z1), (99 + d, 67.5, z1), (99 + d, 67.5, z0)], img=sg)
    bx(b, 98.7, 99.3, 45.7, 67.8, 36.3, 41, PAL['white'])
    # the grey bank
    w = Wall(b, 'z', 51, -1); c, t, ir = PAL['bank'], PAL['banktr'], PAL['dark']
    w.face(-17, 45, -1, 46, c, PLAIN, [dict(a=x, y=11, w=7, h=24, glass=ir, frame=PAL['iron'], panes=(4, 2), bar=.25, trim=c * 1.1, tw=.8, deep=2) for x in (34.6, -6.5)] + [dict(a=14, y=.3, w=16, h=24, frame=None, glass=ir, gkind=WOOD + TURNED, sill=False, deep=2)])
    for y in np.arange(4, 41, 4.1):                                                 # the long courses of its stone
        for a0, a1 in ((45, 40), (29.5, 23.5), (4.5, -2), (-11, -17)): w.box(a0, a1, y, y + .55, 0, .45, t, PLAIN)
    w.box(5, 23, 24.5, 33, -.3, .3, PAL['stucdk']); w.box(3.5, 24.5, 24, 25.4, 0, 1.6, t); w.box(3.5, 24.5, 33, 34.6, 0, 1.6, t); w.box(1.5, 26.5, 38.8, 41.2, 0, 3.4, t); w.box(4, 24, 34.6, 38.8, 0, 1.6, c)
    for s in (0, 1):
        for k in np.linspace(.15, np.pi - .15, 8): p = (9.6 + 8.8 * s, 26); tube(b, [w.at(p[0], p[1], .5), w.at(p[0] + 4 * np.cos(k), p[1] + 6 * np.sin(k), .9)], [.25, .7], t, 5)
    for x in (5, 23): w.box(x - 1, x + 1, 33.5, 39, 0, 2.6, t, PLAIN, .2)
    w.box(-1.1, 2.6, 21.5, 28, 0, 1, PAL['iron'], METAL, .3); w.band(-17.3, 45.3, 42.5, 3.6, 2.6, t); w.band(-17, 45, 0, 3.6, .9, c * .95)
    w.face(-17, 45, 46, 148, c, TILES, [dict(a=x, y=y, w=6.6, h=14, trim=t, frame=t) for x in (35, 21, 7, -7) for y in (52, 76, 100, 124)])
    for x in (28, 14, 0): w.box(x - 2.4, x + 2.4, 47.5, 145, 0, .25, PAL['s3br'], BRICK)
    for y in (70, 94, 118, 145): w.band(-17, 45, y, 2, 1.8, t)
    Wall(b, 'x', 45, 1).face(51, 160, -1, 148, c, TILES, [dict(a=z, y=y, w=6.6, h=14, trim=t, frame=t) for z in (64, 80, 96) for y in (10, 52, 76, 100, 124)])


def build_alley(b):
    st, dk, mv = PAL['stuc'], PAL['stucdk'], PAL['mauve']
    e = Wall(b, 'x', -17, -1); e.face(51, 143, -1, 148, dk, STUCCO, [dict(a=90.6, y=12.6, w=9.4, h=16, arch=1, trim=mv, frame=mv, panes=(2, 3), sill=False)]); e.box(51, 143, 0, 2, 0, .5, PAL['yeldk'])
    f = Wall(b, 'x', -51, 1); f.face(60, 143, -1, 120, st, STUCCO, [dict(a=87, y=.2, w=10.2, h=8.7, arch=1, trim=mv, frame=mv, panes=(2, 3), sill=False, deep=.7)]); f.box(60, 143, 0, 1.5, 0, .5, dk)
    w = Wall(b, 'z', 142.7, -1); w.face(-51, -17, -1, 120, dk, STUCCO, [dict(a=-35.2, y=21.8, w=8.4, h=14, arch=1, trim=mv, frame=mv, glass=PAL['glasslt'], panes=(2, 2), sill=False)])
    tube(b, [(-50, 0, 103.1), (-50, 118, 103.1)], 1.1, PAL['iron'], 7, METAL); [bx(b, -51, -48.6, y, y + 1.2, 101.5, 104.7, PAL['iron'], METAL) for y in (8, 20.5, 45)]
    bx(b, -51, -50.85, 8.5, 19.7, 66.8, 74, half('#a0b0b8', (136, 144, 146)), STUCCO)                                            # the faded bill by the corner
    # the balcony, its rail and its ladder
    bx(b, -21.7, -17, 11.9, 12.4, 86.8, 97.7, PAL['iron'], METAL); ring = [(-17, 87), (-21.5, 87), (-21.5, 97.5), (-17, 97.5)]
    for (x0, z0), (x1, z1) in zip(ring[:-1], ring[1:]):
        tube(b, [(x0, 18, z0), (x1, 18, z1)], .25, PAL['iron'], 5); n = int(np.hypot(x1 - x0, z1 - z0) / 1.5)
        for k in range(n + 1): t = k / n; x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t; bx(b, x - .16, x + .16, 12.3, 18, z - .16, z + .16, PAL['iron'])
    for z in (88.5, 96): tube(b, [(-21.3, 11.9, z), (-17, 8.9, z)], .25, PAL['iron'], 5)
    for x in (-22, -17.8): tube(b, [(x, 12, 97.9), (x, 5.6, 97.9)], .25, PAL['zinc'], 5)
    for y in (6, 7.8, 9.6, 11.4): tube(b, [(-22, y, 97.9), (-17.8, y, 97.9)], .25, PAL['zinc'], 5)
    # the cans, one on its side with its rubbish; the green dumpster; a box
    for x, z in ((-21.2, 101.8), (-22.2, 108.7)): garbage_can(b, x, z, r=2.4, h=7.1)
    tube(b, [(-17.9, 2.3, 88.2), (-21, 2.3, 87.5), (-25.2, 2.4, 86.6), (-25.7, 2.4, 86.5)], [1.9, 2.05, 2.25, 2.45], PAL['zinc'], 18, HAMMERED, cap=False); V, F = disk((-23.5, 2.35, 86.95), (-.97, 0, -.2), 2.1, 18); b.add(V, F, PAL['dark'])
    for i in range(12): obox(b, (rng.uniform(-30.5, -25.5), .15, rng.uniform(83, 89)), (rng.uniform(.6, 2), rng.uniform(.2, .8), rng.uniform(.6, 1.6)), [PAL['brick'], PAL['leaf'], PAL['paper']][i % 3], rng.uniform(0, 3))
    for x, z in ((-35, 112), (-30, 108), (-38, 120), (-27, 124)): obox(b, (x, .16, z), (1.8, .05, 1.3), PAL['paper'], rng.uniform(0, 3))
    g = PAL['dumpster']; yaw = np.arctan2(-7.5, 17.5); m = lambda u, y, v: np.array([-37.5 + u * np.cos(yaw) + v * np.sin(yaw), y, 133.5 - u * np.sin(yaw) + v * np.cos(yaw)]); yaw = -.38
    obox(b, m(0, .6, 0), (19, 10, 9.5), g, yaw, HAMMERED, .3); obox(b, m(0, 9.4, -.1), (19.5, 1.2, 9.9), g * .9, yaw, PLAIN); obox(b, m(4.7, 10.6, 0), (9.4, .5, 9.8), g, yaw, HAMMERED); obox(b, m(-4.7, 10.6, 4.9), (9.4, 9, .5), g, yaw, HAMMERED)
    s = lettering('DO NOT BLOCK', (420, 48), (226, 226, 220), g, font='LiberationSans-Bold.ttf') ; picture('block', [m(7, 3, -5.25), m(-3.4, 3, -5.25), m(-3.4, 4.4, -5.25), m(7, 4.4, -5.25)], img=s)
    obox(b, (-48.7, .2, 75), (3, 2.7, 4.4), PAL['card'], .3); [obox(b, (-48.7 + u, 2.8, 75 + v), s_, PAL['card'], .3) for u, v, s_ in ((2, -.5, (1.3, .12, 4)), (-.3, 2.8, (2.8, .12, 1.4)))]
    lathe(b, (-24.5, 24, 139.8), [(.2, 0), (1.5, 1), (1.7, 5), (2.1, 5.4), (.3, 7.4)], PAL['iron'], 6); tube(b, [(-24.5, 31.2, 139.8), (-24.5, 32.2, 141), (-24.5, 29, 142.6)], .25, PAL['iron'], 5); lathe(b, (-24.5, 25.1, 139.8), [(1.3, 0), (1.5, 3.8)], PAL['yelfr'], 6, group='glow')


def build_yellow(b):
    """the yellow house with its steps and stone balls"""
    w = Wall(b, 'z', 60, -1); c, t, f = PAL['yel'], PAL['yeldk'], PAL['yelfr']; X = (-57, -69, -82.5)
    w.face(-96.5, -51, -1, 120, c, STUCCO, [dict(a=x, y=6, w=5.4, h=20.5, trim=t, frame=f, bar=.5, panes=(2, 4), tw=1.1) for x in X] + [dict(a=x, y=41, w=5.2, h=15.5, trim=t, frame=f, bar=.45, panes=(2, 3), tw=1) for x in X] + [dict(a=x, y=70, w=5.2, h=12, trim=t, frame=f, bar=.45, panes=(2, 2), tw=.9) for x in X] + [dict(a=x, y=94, w=5.2, h=12, trim=t, frame=f, bar=.45, panes=(2, 2), tw=.9) for x in X])
    for y, h, d in ((32.5, 3, 2.2), (62.5, 2, 1.6), (88, 2, 1.6), (116, 4, 3)): w.band(-97, -50.6, y, h, d, t if y == 32.5 else c * 1.05)
    w.band(-97, -50.6, 0, 3.5, .8, t); w.poly(Polygon([(-75, 59.5), (-63, 59.5), (-69, 65.5)]), t, 1.3); w.rim([(-75, 59.5), (-63, 59.5), (-69, 65.5)], 0, 1.3, t); w.box(-76, -62, 35.5, 36.7, 0, 3.2, t)
    for x in np.linspace(-75.3, -62.7, 9): lathe(b, w.at(x, 36.7, 2.6), [(.35, 0), (.55, 1), (.3, 2), (.45, 3)], t, 6)
    w.box(-76, -62, 39.7, 40.5, 2, 3.2, t)
    for s in (-1, 1):
        x = -71 + s * 7.7; bx(b, x - 2, x + 2, W_, 10.4, 54.6, 60, c, HAMMERED, .2); bx(b, x - 2.8, x + 2.8, 10.4, 11.8, 54, 60.5, PAL['white'], STUCCO, .2); bx(b, x - 1.9, x + 1.9, W_, 6.2, 43, 54.6, c, HAMMERED, .2); bx(b, x - 2.6, x + 2.6, 6.2, 7.6, 42.3, 50, PAL['white'], STUCCO, .2); ball(b, (x, 9.6, 45.6), 2.3, PAL['white'], 14, 9)
    for i in range(4): bx(b, -77, -65, W_, 1.5 * (4 - i), 60, 53.5 - 2.4 * i, PAL['white'], STUCCO, .1)
    garbage_can(b, -53.8, 56.5, r=2.1, h=9)


def build_restaurant(b):
    """the Mexican restaurant: pink walls, blue tiles, the long pale green awning, the boot"""
    p, bt, aw, tt = PAL['pink'], PAL['bluetile'], PAL['awn'], PAL['tealtr']
    w = Wall(b, 'z', 60, -1); X = (-106.5, -122.5, -196, -213)
    w.face(-224, -96.5, -1, 46, p, STUCCO, [dict(a=x, y=7.3, w=11.5, h=14.4, arch=1, glass=half('#486078', (58, 76, 98)), frame=PAL['iron'], panes=(3, 3), bar=.3, trim=p * 1.05, tw=.5, sill=False, deep=2) for x in X])
    Wall(b, 'z', 62.5, -1).face(-224, -96.5, 40, 150, PAL['olive'], STUCCO)
    for s, c, far in ((1, -139, -96.5), (-1, -180, -224)):                                 # the raked parapets, each with its arch
        up = [(c, 44), (c, 73 if s > 0 else 65), (far, 61 if s > 0 else 62), (far, 44)]; t = np.linspace(0, np.pi, 25); cut = Polygon([(c + s * 2 + (33 if s > 0 else 29) * np.cos(q), 32 + (31 if s > 0 else 30) * np.sin(q)) for q in t] + [(c - 35, 20), (c + 35, 20)]); w.poly(Polygon(up).difference(cut), p, 1.5, STUCCO)
        bx(b, min(c, far), max(c, far), 61, 62, 60, 62, p) if False else tube(b, [(c, up[1][1], 59.5), (far, up[2][1], 59.5)], 1, p, 6)
    for x0, x1, y1 in ((-139.5, -134, 75), (-185, -178.5, 65)): bx(b, x0, x1, W_, y1, 48.2, 62, bt, TILES, .2)                 # flush with the pink, as in 1995: movies hang signs here
    bx(b, -178.5, -139.5, 25, 70, 48, 62, p, STUCCO, .2); bx(b, -178.5, -172.5, W_, 25, 48, 62, p, STUCCO); bx(b, -149, -139.5, W_, 25, 48, 62, p, STUCCO)
    bx(b, -158, -144, 70, 150, 47.8, 64, PAL['tan'], STUCCO); bx(b, -166, -158, 70, 150, 50, 64, PAL['stonedk'], STUCCO); bx(b, -144, -139.5, 70, 150, 50, 64, half('#f0d070', (196, 164, 92)), PLAIN)
    # the glass doors, a boot on each, with their big brass handles
    bx(b, -173, -148.3, W_, 26.5, 44.75, 48, PAL['iron'], METAL, .15)
    for s, x in ((1, -166.4), (-1, -155)):
        bx(b, x - 4.6, x + 4.6, 2.5, 24, 44.6, 45, half('#687078', (78, 88, 100))); bx(b, x - 5.2, x + 5.2, .2, 2.5, 44.5, 45, PAL['iron']); k = x + s * 3.5
        for j in range(2): y = 11; tube(b, [(k - 1.2, y, 43.8), (k - 1.8, y, 42.6), (k - 1.2, y + 1.6, 42.3), (k + 1.2, y + 1.6, 42.3), (k + 1.8, y, 42.6), (k + 1.2, y, 43.8)], .45, PAL['gold'], 6, METAL)
        w.poly(Polygon([(x + s * u, y) for u, y in ((-1.1, 21.5), (1, 21.2), (.6, 18), (.9, 17), (2.3, 16.4), (2.6, 15.5), (.5, 15.5), (-.2, 16), (-.3, 15.4), (-1, 15.4), (-.9, 18))]), PAL['gold'], 15.45, METAL)
    for x0, x1 in ((-134, -97), (-223.5, -185)):                                          # planters with cactus
        bx(b, x0, x1, W_, 7, 52, 60, tt * .8, TILES, .2); bx(b, x0, x1, 6.6, 7.5, 51.6, 60, tt, PLAIN, .15)
        for x in np.arange(x0 + 4, x1 - 2, 6.5):
            h = rng.uniform(5, 9.5); z = rng.uniform(54, 57); gc = half('#508850', (62, 92, 62)); lathe(b, (x, 7.3, z), [(.9, 0), (1.1, h * .5), (1, h * .9), (.01, h)], gc, 8, FLUTED)
            s = rng.choice([-1, 1]); tube(b, [(x, 7.3 + h * .4, z), (x + s * 2, 7.3 + h * .45, z), (x + s * 2.1, 7.3 + h * .8, z)], [.5, .6, .4], gc, 6)
    # the awning, swept round both corners and down the west side; its cream and red hem
    def path():
        P = [(-97.5, 60.5, (0, -1))]; c = (-119, 60.5)
        P = [((c[0] + 22 * np.cos(a), c[1] - 22 * np.sin(a)), (np.cos(a), -np.sin(a))) for a in np.linspace(0, np.pi / 2, 10)]
        P += [((x, 38.5), (0, -1)) for x in np.linspace(-124, -208, 20)]; c = (-214, 60.5)
        P += [((c[0] - 22 * np.sin(a), c[1] - 22 * np.cos(a)), (-np.sin(a), -np.cos(a))) for a in np.linspace(.15, np.pi / 2, 9)]
        return P + [((-236, z), (-1, 0)) for z in np.linspace(66, 150, 20)]
    P = path(); prof = [(1.2, 26.8), (0, 27.4), (0, 28.6), (0, 30.2), (.3, 31.6), (1.6, 35.4), (3.4, 38.2), (6, 40.4), (9.5, 42), (13.5, 42.9), (21.5, 43.6)]; cs = [aw, aw, PAL['red'], aw * 1.05, aw, aw, aw, aw, aw, aw]
    lim = lambda q, d: q if d else q
    V = np.array([[(o[0] - n[0] * d, y, o[1] - n[1] * d) for d, y in prof] for o, n in P])
    for j, col in enumerate(cs):
        k = len(P); vv = np.r_[V[:, j], V[:, j + 1]]; b.add(vv, [f for i in range(k - 1) for f in ((i, i + 1, k + i + 1), (i, k + i + 1, k + i))], col, kind=PLAIN)
    for i in range(1, len(P) - 1): tube(b, V[i, 4:] + [0, .12, 0], .28, aw * .8, 4, cap=False)        # its ribs
    # the horseshoe, the boot out on its round sign
    V_, F_ = disk((-158.6, 56, 47.9), (0, 0, -1), 6.8, 28, .9); b.add(V_, F_, tt, kind=HAMMERED); tube(b, [(-158.6 + 6.6 * np.cos(a), 56 + 6.6 * np.sin(a), 47) for a in np.linspace(0, 2 * np.pi, 29)], .5, tt * .85, 6)
    tube(b, [(-158.6 + s, 56 + y, 46.3) for s, y in ((-2, -2.8), (-3.3, 0), (-3, 3), (0, 4.6), (3, 3), (3.3, 0), (2, -2.8))], [.7, .9, 1, 1, 1, .9, .7], PAL['gold'], 7, METAL)
    lathe(b, (-158.5, 76, 41), [(.01, -11), (4, -10), (7, -5), (7.8, 0), (7, 5), (4, 10), (.01, 11)], tt, 20, HAMMERED); tube(b, [(-158.5, 80, 48), (-158.5, 80, 30)], .5, PAL['iron'], 6)
    gold = half('#f8d878', (222, 186, 104)); z0 = 29; S = [(z0 + a * 1.12, 78 + (y - 83) * 1.12) for a, y in ((4.5, 92), (-.5, 91), (1, 84), (.5, 79.5), (-7.5, 77.2), (-8.5, 75), (-1, 74.6), (1.2, 76), (2, 74), (4.2, 74), (5.2, 79))]
    q = Wall(b, 'x', -158.5, 1); [q.poly(Polygon(S), gold, d, HAMMERED) for d in (-1.1, 1.1)]; q.rim(S, -1.1, 1.1, gold)
    # the tall pink side, toward the plaza
    e = Wall(b, 'x', -224, -1); e.face(60, 200, -1, 150, p, STUCCO); Wall(b, 'x', -96.5, 1).face(60, 64, 30, 150, PAL['olive'], STUCCO)
    Wall(b, 'z', 60.2, -1).face(-224, -180, 61, 150, p, STUCCO)


# ------------------------------------------------------------------ the plaza
def build_plaza(b):
    m = PAL['marble']; cx, cz = -306.0, -1.5
    lathe(b, (cx, R, cz), [(14, 0), (14, 1.1), (13.6, 1.4), (10.5, 1.4), (10.3, 2.6), (.01, 2.6)], m, 40, STUCCO)
    def sq(y0, r0, y1, r1, c, k=STUCCO): b.add_mesh(hull([(cx + sx * r, y, cz + sz * r) for y, r in ((y0, r0), (y1, r1)) for sx in (-1, 1) for sz in (-1, 1)]), c, kind=k)
    sq(1.9, 6.3, 12.8, 4.9, m); sq(12.8, 5.3, 13.8, 5.3, m); sq(13.8, 4.1, 23, 2.9, m); sq(22.6, 4.6, 23.6, 4.6, PAL['green'], PLAIN); sq(23.6, 4.4, 30.8, 4.4, PAL['green'], PLAIN); sq(30.7, 5, 31.6, 5, PAL['green'], PLAIN); sq(31.6, 4.8, 38.5, .5, PAL['green'], TILES)
    lathe(b, (cx, 38, cz), [(.8, 0), (.5, .8), (1.2, 2), (.8, 3.2), (.01, 3.6)], PAL['green'], 10)
    for s in (-1, 1):
        x, z = cx + s * 4.5, cz + s * 4.5; h = 3.6; y = 27.15
        picture('clock', [(x, y - h, cz - s * h * -1), (x, y - h, cz + s * h * -1), (x, y + h, cz + s * h * -1), (x, y + h, cz - s * h * -1)]); picture('clock', [(cx - s * h, y - h, z), (cx + s * h, y - h, z), (cx + s * h, y + h, z), (cx - s * h, y + h, z)])
        bx(b, cx + s * 5.9, cx + s * 5.5, 5, 10, cz - 2, cz + 2, PAL['tealtr'] * .8, HAMMERED); bx(b, cx - 2, cx + 2, 5, 10, cz + s * 5.5, cz + s * 5.9, PAL['tealtr'] * .8, HAMMERED)
    bench(b, -302, -34, 0, 21, R); bench(b, -302, 34, np.pi, 21, R); bench(b, -333.5, -2.5, np.pi / 2, 21, R); bench(b, -388, -32, np.pi / 2, 21)
    for x, z in ((-280.5, 49), (-306.5, 48.5), (-280.5, -52.5), (-302, -53)): lathe(b, (x, R, z), [(1.9, 0), (1.9, .4), (1.4, .5), (.7, 5), (.8, 5.2), (.5, 5.6)], PAL['cone'], 12); ball(b, (x, R + 6.3, z), .95, PAL['trim'], 9, 6)
    for z in (-26, 30.5): lantern_lamp(b, -250, z)
    lathe(b, (-385, 0, -40), [(4.6, 0), (4.6, 1.5), (3.4, 2), (2.4, 15), (3, 15.8), (.01, 15.8)], m, 4, STUCCO); ball(b, (-385, 18.4, -40), 3, PAL['trim'], 14, 9)
    # the popcorn cart: its painted side is the original's; balloons tied at both ends
    o = np.array([-340.3, 0, 34.8]); u = np.array([-9.6, 0, -23.1]) / 25.0; v = np.array([-u[2], 0, u[0]]); red = PAL['red']; at = lambda a, y, d: o + u * a + v * d + np.array([0, y, 0]); L, D = 25.0, 11.5
    yaw = np.arctan2(-u[2], u[0]); cb = lambda a0, a1, y0, y1, d0, d1, c, k=PLAIN: obox(b, at((a0 + a1) / 2, y0, (d0 + d1) / 2), (a1 - a0, y1 - y0, abs(d1 - d0)), c, yaw, k, .12)
    picture('cart', [at(0, 4.8, .15), at(L, 4.8, .15), at(L, 21.4, .15), at(0, 21.4, .15)])
    picture('cart', [at(0, 4.8, -D - .95), at(L, 4.8, -D - .95), at(L, 21.4, -D - .95), at(0, 21.4, -D - .95)])
    cb(1.5, L - .5, 5, 11.3, -D, 0, red); cb(0, L, 11, 11.8, -D - .8, -.1, PAL['white']); cb(15, L - .5, 11.5, 20.5, -D, -.2, half('#a06050', (120, 70, 60)), PLAIN)
    for a in (1.6, 15, L - .8):
        for d in (-.4, -D + .4): cb(a - .5, a + .5, 11, 21, d - .4, d + .4, red)
    cb(1.5, L - .5, 11.5, 13.5, -D + 1, -1, PAL['yelfr']); cb(1, L, 20.6, 22, -D - .4, -.2, PAL['white'])
    ew = (np.arange(1, 13) / 13.0); pr = [(1.8, 21.6), (-D * .5, 24.8), (-D - 1.8, 21.6)]; striped(b, [at(0, y, d) for d, y in pr], [at(L + 1, y, d) for d, y in pr], ew, red, PAL['white'])
    for a in (0, L + 1): b.add([at(a, y, d) for d, y in pr], [(0, 1, 2)], red)
    for d in (.9, -D - .9):
        for a, r in ((6, 5.3), (L - 5.5, 4)):
            c = at(a, r + .1, d); tube(b, [c + u * r * np.cos(q) + np.array([0, r * np.sin(q), 0]) for q in np.linspace(0, 2 * np.pi, 25)], .38, PAL['white'], 6); ball(b, c, .8, red, 8, 5)
            for q in np.arange(0, 2 * np.pi, np.pi / 6): tube(b, [c, c + u * r * np.cos(q) + np.array([0, r * np.sin(q), 0])], .15, PAL['white'], 3, cap=False)
    bc = [(224, 60, 48), (236, 130, 48), (238, 206, 64), (60, 160, 70)]
    for i in range(20):
        g = i < 14; a = (-1.5 if g else L + 1) + rng.normal(0, 1.7); y = (21 if g else 24.5) + rng.normal(0, 2.6); p = at(a, y, rng.normal(-3 if g else -4, 1.8)); ball(b, p, 1.6, bc[i % 4], 11, 8, sy=1.15); tube(b, [p - [0, 1.8, 0], at(1 if g else L - 1, 12, -3)], .05, PAL['paper'], 3, cap=False)
    # the green fence along the park, and the bare trees
    bx(b, -454, -453, 0, 16, -260, 260, PAL['fence2'], PLANKS); bx(b, -452.9, -452.3, 3, 4.5, -260, 260, PAL['fence2']); bx(b, -452.9, -452.3, 12, 13.5, -260, 260, PAL['fence2'])
    def tree(x, z, h, n, leaves):
        def grow(p, d, L, r, k):
            q = p + d * L; mid = (p + q) / 2 + rng.normal(0, L * .05, 3); tube(b, [p, mid, q], [r, r * .85, r * .68], PAL['bark'], 6 if k > 2 else 3, cap=False)
            if k == 0 or (k < 3 and leaves > 1):
                for _ in range(4 if leaves > 1 else 2):
                    c = q + rng.normal(0, 1.3, 3); a = rng.normal(0, 1, 3); a /= np.linalg.norm(a); s = np.cross(a, rng.normal(0, 1, 3)); s /= np.linalg.norm(s); b.add([c, c + a * .7 + s * .42, c + a * 1.6, c + a * .7 - s * .42], [(0, 1, 2), (0, 2, 3)], PAL['leaf'])
            if k: [grow(q, (lambda e: e / np.linalg.norm(e))(d + rng.normal(0, .48, 3) + [0, .12, 0]), L * rng.uniform(.64, .84), r * .62, k - 1) for _ in range(3 if k > 1 else 2)]
        grow(np.array([x, -.3, z]), np.array([0, 1, 0]) + rng.normal(0, .05, 3), h, 1.3, n)
    tree(-385, 72, 12, 5, 1); tree(-394, -84, 13, 5, 2); tree(-420, -125, 12, 4, 1); tree(-425, 140, 12, 4, 1)


# the skyline: (from, to, height, color), read off the two painted backdrops
WEST = [(165, 151, 88, 2), (160, 149, 70, 4), (151, 126, 46, 3), (126, 86, 51, 3), (116, 92, 112, 4), (90, 65, 92, 1), (65, 52, 52, 1), (48, 22, 112, 3), (40, 31, 120, 3), (22, 17, 72, 1), (16, 8, 42, 2), (7, -22, 77, 2), (-22, -33, 42, 3), (-32, -47, 76, 1), (-46, -65, 81, 3), (-53, -79, 99, 4), (-79, -88, 62, 3), (-85, -100, 69, 1), (-100, -128, 92, 2), (-102, -127, 66, 3), (-128, -155, 92, 1), (-155, -168, 56, 1), (-172, -186, 84, 4), (-183, -222, 117, 4), (-190, -212, 47, 1), (-222, -260, 60, 1), (165, 200, 60, 1), (200, 240, 80, 2), (-260, -300, 84, 2)]
EAST = [(-180, -134, 104, 1), (-170, -148, 68, 2), (-122, -98, 140, 1), (-98, -52, 104, 3), (-52, -42, 106, 2), (-125, -30, 62, 3), (-28, 20, 180, 2), (20, 48, 194, 3), (48, 102, 152, 1), (50, 74, 112, 3), (74, 130, 48, 3), (128, 154, 102, 2), (154, 200, 80, 1), (-230, -180, 86, 2)]


def build_skyline(b):
    for rows, x, s in ((WEST, -480, -1), (EAST, 520, 1)):
        for i, (z0, z1, h, c) in enumerate(rows): d = 1.5 * (i % 5) + (0 if h < 70 else 9); bx(b, x + s * d, x + s * (d + 26), -3, h, min(z0, z1), max(z0, z1), PAL['sky%d' % c], TOWER)
    bx(b, -520, -480, -3, 17, -330, 330, PAL['sky1']); bx(b, 520, 560, -3, 24, -330, 330, PAL['sky4'])
    for sx in (-1, 1):                                          # and round the sides, seen down the cross streets
        for z in (-330, 330):
            for k in range(9): x = -440 + k * 110 + rng.uniform(-20, 20); bx(b, x - 40, x + 40, -3, rng.uniform(60, 150), z, z + np.sign(z) * 30, PAL['sky%d' % rng.integers(1, 5)], TOWER)
        break


def weld(m):
    """share the corners that are the same in every way (place, normal, color): half the file"""
    N = np.round(m.vertex_normals, 2); key = np.c_[np.round(m.vertices, 3), N, m.visual.vertex_colors]
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    w = trimesh.Trimesh(m.vertices[first], inv.ravel()[m.faces], vertex_normals=m.vertex_normals[first], process=False)
    w.visual = trimesh.visual.ColorVisuals(w, vertex_colors=m.visual.vertex_colors[first]); return w


def build(out):
    parts = {n: Builder() for n in ('room_ground', 'east', 'north', 'lanterns', 'cafe', 'deco', 'south', 'alley', 'yellow', 'restaurant', 'plaza', 'lamps', 'outside')}; total = 0; scene = trimesh.Scene()
    for n, f in dict(room_ground=build_ground, east=build_east, north=build_north, lanterns=build_lantern_corner, cafe=build_cafe, deco=build_deco, south=build_south, alley=build_alley, yellow=build_yellow, restaurant=build_restaurant, plaza=build_plaza, outside=build_skyline).items(): f(parts[n])
    for x, z in ((-68.5, -25), (80, -28), (36, 30), (234, 31.5)): globe_lamp(parts['lamps'], x, z)
    for n, b in parts.items():
        for k, m in b.meshes().items(): nm = n if k == 'lit' else n + '_' + k; scene.add_geometry(weld(m), geom_name=nm, node_name=nm); total += len(m.faces); print('%-14s %6d triangles' % (nm, len(m.faces)))
    for n, m in PICS.items(): scene.add_geometry(m, geom_name=n, node_name=n); total += len(m.faces)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); scene.export(out); print('wrote', out, '%.2f MB' % (os.path.getsize(out) / 1e6), 'triangles', total)


if __name__ == '__main__': build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'out', 'toon.glb'))
