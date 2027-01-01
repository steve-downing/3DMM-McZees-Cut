"""The cartoon jungle hut (AD-Hut Background, number 4) for VR.

    python pictures.py                        -> data/*.png, data/rug.json
    python toon.py [out.glb]                  -> out/toon.glb

One square room of cracked mud walls between log posts, under log rafters and a slatted
roof: a louvered door and four shuttered windows, a glass-fronted bookcase, a round fruit
table with two bamboo armchairs, a desk with a map and a painted board beside it, a long
wall shelf of pots, a side table under a portrait, two easy chairs and a sofa round a
painted drum table on a zebra skin, horns, two carved masks and a ladder to the loft.

Built in the hut's own frame (layout.py) and turned into 3DMM's. Every number is in world
units, off the point clouds of the 14 original views (lib/cloud.py)."""
import sys, os, json, importlib.util
import numpy as np
import trimesh
from shapely.geometry import Polygon, box
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib')); sys.path.insert(0, HERE)
from toonkit import *
from layout import *
_spec = importlib.util.spec_from_file_location('lab_toon', os.path.join(HERE, '..', 'lab', 'toon.py'))
LAB = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(LAB)
lathe, tube, box_on, sphere, place, xform, bar = LAB.lathe, LAB.tube, LAB.box_on, LAB.sphere, LAB.place, LAB.xform, LAB.bar

# ----------------------------------------------------------------- measurements
WALL_H, THICK = 30.3, 4.2                               # the walls stop short of the roof; outer face 4.2 out (the doorway's depth)
POST_R = 1.75
POSTS = [(x, Z0 - 0.3) for x in (-32.9, -18.9, 11.2, 24.9)] + [(x, Z1 + 0.3) for x in (-32.3, -19.6, 11.2, 24.8)] + \
        [(X1 + 0.1, z) for z in (-20.4, 0.5, 20.6)] + [(X0 - 0.1, z) for z in (-20.4, -0.3, 20.6)] + [(x, z) for x in (X0, X1) for z in (Z0, Z1)]
RAFTERS, RAFTER_Y, RAFTER_R = [-42.1 + 9.97 * k for k in range(9)], 31.5, 1.75
SLAT_PITCH, SLAT_Y = 1.42, 33.6
DOOR = dict(x0=-9.3, x1=0.95, top=22.1)
WIN_Y = (6.3, 18.6)
WINDOWS = dict(E=[(-34.8, -24.5), (25.3, 35.9)], W=[(-36.0, -25.2), (24.6, 36.2)])
# shutters: hinge and free end (x, z), standing open into the room
SHUTTERS = [((38.0, -35.2), (33.6, -38.7)), ((38.0, -24.1), (33.0, -20.6)), ((37.9, 25.0), (33.8, 21.6)), ((37.9, 36.3), (33.0, 39.6)),
            ((-44.2, -36.2), (-39.8, -38.7)), ((-44.2, -24.8), (-39.8, -20.9)), ((-44.2, 24.3), (-39.2, 21.6)), ((-44.2, 36.5), (-40.0, 40.0))]
LOFT = (-43.9, -32.0, -39.0, -22.0)                      # the hole over the ladder: x0, x1, z0, z1
CASE = dict(x0=-11.8, x1=3.4, front=-33.75, top=17.2)
SHELF = dict(z0=-18.5, z1=19.6, x0=31.0, y=19.45)
DESK = dict(x0=25.4, x1=36.5, z0=-6.6, z1=14.7)
SIDE = dict(x0=15.0, x1=30.3, z0=33.5, z1=39.3, top=8.0)
ARMCHAIRS = [(14.05, -30.8, 36.5), (27.5, -13.6, 214.4)]                   # by the fruit table (x, z, turned)
EASY = [(-15.97, -8.55, -81.2), (-15.6, 9.2, -96.5)]                       # backs to the zebra skin
FRUIT = (21.32, -22.86); DRUM = (0.65, 2.67); URN = (-18.4, -35.2)

# ----------------------------------------------------------------- colors (cartoon, lit original)
PAL = dict(post=half('#98784e', (114, 86, 54)), frame=half('#c09a62', (154, 116, 70)), louver=half('#c09660', (150, 112, 68)), louver_dk=half('#5a3c22', (56, 36, 20)),
           slat=half('#84694a', (100, 76, 50)), bamboo=half('#dcb060', (158, 116, 62)), node=half('#6a4420', (72, 46, 22)), cushion=half('#d8ccaa', (158, 140, 104)),
           case=half('#c89c60', (156, 116, 70)), case_in=half('#5a3c22', (58, 38, 22)), desk=half('#b08858', (136, 98, 60)), stone=half('#a88860', (122, 92, 62)),
           shelf=half('#c89c60', (150, 110, 66)), drum_top=half('#d08858', (154, 102, 72)), drum_pink=half('#d86a70', (150, 72, 72)), drum_low=half('#dc9a5c', (164, 110, 66)),
           dark=half('#2a1c1c', (36, 24, 24)), pot_black=half('#241c1c', (24, 18, 18)), pot_band=half('#d0a458', (138, 104, 58)), gourd=half('#f0b070', (200, 136, 80)),
           clay=half('#d88a50', (140, 88, 44)), urn=half('#a08078', (110, 84, 76)), urn_red=half('#9a4850', (104, 56, 56)), glassy=half('#54645a', (52, 60, 46)),
           horn=half('#1c1a20', (22, 20, 22)), hide=half('#c09880', (132, 96, 78)), fur=half('#3c2a1e', (44, 30, 20)), wick=hexc('#3a2a1a'), wax=half('#f0ece0', (200, 196, 190)),
           brass=half('#d8a030', (150, 100, 30)), flame=hexc('#ffd27a'), jar_green=half('#3c6850', (48, 74, 54)), jar_red=half('#c04040', (128, 50, 42)), jar_leaf=half('#40a050', (52, 110, 50)),
           bowl=half('#6a3418', (70, 36, 18)), orange=half('#f07820', (196, 88, 30)), pear=half('#68b030', (80, 128, 40)), banana=half('#f0d040', (196, 168, 64)),
           book_red=half('#c02020', (140, 28, 24)), book_green=half('#207040', (28, 84, 48)), book_or=half('#d05828', (150, 66, 34)), magenta=half('#a02858', (110, 34, 60)), paper=hexc('#d8d0b8'),
           leaf=half('#3c9028', (52, 100, 26)), leaf_dk=half('#2c6c20', (36, 76, 20)), jungle=half('#98cc58', (132, 172, 76)), ridge=half('#7c9c90', (100, 128, 116)), dirt=half('#c0a880', (150, 128, 96)),
           mesa=half('#dcc4a4', (186, 164, 138)), wall_plain=half('#c49660', (176, 130, 82)), stick_red=half('#a04030', (110, 50, 36)))


def textured(V, F, uv, name):
    img = Image.open(os.path.join(HERE, 'data', name + '.png')).convert('RGB')
    mat = trimesh.visual.material.PBRMaterial(baseColorTexture=img, roughnessFactor=0.9, metallicFactor=0.0)
    return trimesh.Trimesh(np.asarray(V, float), np.asarray(F), visual=trimesh.visual.TextureVisuals(uv=np.asarray(uv, float), material=mat), process=False)


def panel(o, u, v, name):
    """a flat picture: corner o (bottom left as it's seen), u across, v up"""
    o, u, v = (np.asarray(a, float) for a in (o, u, v)); return textured([o, o + u, o + u + v, o + v], [[0, 1, 2], [0, 2, 3]], [(0, 0), (1, 0), (1, 1), (0, 1)], name)


def grid_mesh(P, name):
    """a picture over a grid of points P (rows top to bottom, columns left to right)"""
    h, w = P.shape[:2]; i, j = np.mgrid[0:h - 1, 0:w - 1]; a = (i * w + j).ravel(); F = np.r_[np.c_[a, a + w, a + 1], np.c_[a + 1, a + w, a + w + 1]]
    vv, uu = np.mgrid[0:h, 0:w]; return textured(P.reshape(-1, 3), F, np.c_[uu.ravel() / (w - 1), 1 - vv.ravel() / (h - 1)], name)


def bamboo(b, p, q, r, gap=2.1, phase=0.5, n=12, ends=True):
    """a bamboo cane from p to q: a dark, slightly swollen node every gap or so"""
    p, q = np.asarray(p, float), np.asarray(q, float); L = np.linalg.norm(q - p); t = (q - p) / L
    b.add_mesh(bar(p, q, r, n), PAL['bamboo'], kind=PLAIN); k = max(1, int(round(L / gap)))
    for i in range(k):
        c = p + t * L * (i + phase) / k; w = min(0.1, r * 0.35); b.add_mesh(bar(c - t * w, c + t * w, r * 1.1, n), PAL['node'])
    if ends:
        for e, s in ((p, -1), (q, 1)): b.add_mesh(bar(e - s * t * 0.02, e + s * t * 0.05, r * 0.96, n), PAL['node'])


def cane(b, pts, r, every=2):
    """a bent cane through pts, noded at every second bend"""
    tube(b, pts, r, PAL['bamboo'], n=12)
    for i in range(1, len(pts) - 1, every):
        p = np.asarray(pts[i], float); t = np.asarray(pts[i + 1], float) - np.asarray(pts[i - 1], float); t /= np.linalg.norm(t); b.add_mesh(bar(p - t * 0.09, p + t * 0.09, r * 1.1, 12), PAL['node'])
    for p in (pts[0], pts[-1]): b.add_mesh(sphere(p, r, 1), PAL['node'])


# ----------------------------------------------------------------- the shell
# each wall: origin, direction along it, inward normal, length, holes (u0, u1, y0, y1)
def walls():
    return dict(N=((X0, Z0), (1, 0), (0, 1), X1 - X0, []), S=((X0, Z1), (1, 0), (0, -1), X1 - X0, [(DOOR['x0'] - X0, DOOR['x1'] - X0, 0, DOOR['top'])]),
                E=((X1, Z0), (0, 1), (-1, 0), Z1 - Z0, [(a - Z0, c - Z0, *WIN_Y) for a, c in WINDOWS['E']]), W=((X0, Z0), (0, 1), (1, 0), Z1 - Z0, [(a - Z0, c - Z0, *WIN_Y) for a, c in WINDOWS['W']]))


def build_walls(b):
    V, F, UV = [], [], []; off = 0
    for o, d, n, L, holes in walls().values():
        at = lambda u, y, k: (o[0] + d[0] * u - n[0] * k, y, o[1] + d[1] * u - n[1] * k)
        poly = box(0, 0, L, WALL_H); ext = box(-THICK, 0, L + THICK, WALL_H)
        for h in holes: hole = box(h[0], h[2] - (1 if h[2] == 0 else 0), h[1], h[3]); poly = poly.difference(hole); ext = ext.difference(hole)
        for face, k in ((poly, 0), (ext, THICK)):
            V2, T = tri_poly(face); base = len(V)
            V += [at(u, y, k) for u, y in V2]; UV += [((u + off) / 20, y / 20) for u, y in V2]; F += [(base + a, base + c, base + e) for a, c, e in T]
        for u0, u1, y0, y1 in holes:                    # the openings are boarded through the wall's thickness
            for a, c in (((u0, y0), (u0, y1)), ((u0, y1), (u1, y1)), ((u1, y1), (u1, y0)), ((u1, y0), (u0, y0))):
                b.add([at(*a, 0), at(*c, 0), at(*c, THICK), at(*a, THICK)], [[0, 1, 2], [0, 2, 3]], PAL['frame'], kind=WOOD)
        b.add([at(0, WALL_H, 0), at(L, WALL_H, 0), at(L, WALL_H, THICK), at(0, WALL_H, THICK)], [[0, 1, 2], [0, 2, 3]], PAL['wall_plain'])
        off += L
    return textured(V, F, UV, 'plaster')


def build_floor():
    V = [(X0, 0, Z0), (X0, 0, Z1), (X1, 0, Z1), (X1, 0, Z0)]; return textured(V, [[0, 1, 2], [0, 2, 3]], [((x - 3.0) / 28, -z / 28) for x, _, z in V], 'floor')


def post(b, x, z, y0, y1, r, seed):
    """a weathered log: fluted, a little uneven"""
    rng = np.random.default_rng(seed); n = 14; a = np.linspace(0, 2 * np.pi, n, endpoint=False); rr = r * (1 + 0.06 * np.where(np.arange(n) % 2, 1, -1) + rng.uniform(-.03, .03, n))
    ring = lambda y: [(x + q * np.cos(t), y, z + q * np.sin(t)) for q, t in zip(rr, a)]; V = ring(y0) + ring(y1) + [(x, y1, z)]
    F = [f for j in range(n) for k in [(j + 1) % n] for f in ((j, n + k, k), (j, n + j, n + k), (n + j, 2 * n, n + k))]; b.add(V, F, PAL['post'] * rng.uniform(0.92, 1.08), kind=WOOD + TURNED)


def build_frame(b):
    for i, (x, z) in enumerate(POSTS): post(b, x, z, 0, 31.0, POST_R, i)
    for i, x in enumerate(RAFTERS):
        m = Builder(); post(m, 0, 0, LOFT[3] + 0.8 if i < 2 else Z0 - 5, Z1 + 5, RAFTER_R, 50 + i); T = np.concatenate(m.g['lit'][0]).reshape(-1, 3)      # a log on its side, along z
        b.add(np.c_[x + T[:, 0], RAFTER_Y - T[:, 2], T[:, 1]], np.arange(len(T)).reshape(-1, 3), m.g['lit'][1][0][0], kind=WOOD)
    b.add_mesh(bar((X0 + 2.5, 31.4, LOFT[3] + 0.8), (RAFTERS[1], 31.4, LOFT[3] + 0.8), 1.5, 10), PAL['post'], kind=WOOD)
    rng = np.random.default_rng(2); x0, x1, z0, z1 = LOFT
    for z in np.arange(Z0 - 5, Z1 + 5, SLAT_PITCH):     # the roof: boards across the rafters, daylight between a few
        for a, c in (((X0 - 5, x0), (x1, X1 + 5)) if z0 < z < z1 else ((X0 - 5, X1 + 5),)):
            w = SLAT_PITCH * (0.86 if rng.random() < 0.12 else 1.02); b.add_mesh(cbox(a, c, SLAT_Y - 0.25 + rng.uniform(-.06, .06), SLAT_Y + 0.2, z - w / 2, z + w / 2, 0.06), PAL['slat'] * rng.uniform(0.85, 1.15), kind=WOOD + TURNED)
    # the loft over the ladder: a low parapet of painted boards under a thatched cap
    for x, z in ((x0, z0), (x0, z1), (x1, z0), (x1, z1)): post(b, x, z, SLAT_Y, 45, 0.9, 90)
    for y, h in ((37.0, 0.9), (41.6, 0.9)):
        for p, q in (((x0, z0), (x1, z0)), ((x0, z0), (x0, z1)), ((x1, z0), (x1, z1)), ((x0, z1), (x1, z1))): b.add_mesh(cbox(min(p[0], q[0]) - .4, max(p[0], q[0]) + .4, y, y + h, min(p[1], q[1]) - .4, max(p[1], q[1]) + .4, .1), PAL['post'], kind=WOOD)
        for p, q in (((x0, z0), (x1, z0)), ((x0, z0), (x0, z1))) if y > 40 else (): b.add_mesh(cbox(min(p[0], q[0]), max(p[0], q[0]), SLAT_Y, 37.9, min(p[1], q[1]) - .1, max(p[1], q[1]) + .1, .05), PAL['slat'], kind=WOOD)
    c = ((x0 + x1) / 2, 53, (z0 + z1) / 2); e = [(x0 - 3, 44.5, z0 - 3), (x1 + 3, 44.5, z0 - 3), (x1 + 3, 44.5, z1 + 3), (x0 - 3, 44.5, z1 + 3)]
    b.add(e + [c], [[0, 4, 1], [1, 4, 2], [2, 4, 3], [3, 4, 0]], half('#c89a58', (150, 110, 60)), kind=THATCH)


def louvers(b, w, y0, y1, n, depth=0.35):
    """slats across 0..w, tilted, both faces showing"""
    h = (y1 - y0) / n
    for k in range(n):
        y = y0 + k * h; b.add_mesh(hull([(x, yy, zz) for x in (0, w) for yy, zz in ((y, -depth), (y + 0.12, -depth), (y + h * 1.12, depth), (y + h * 1.12 - 0.12, depth))]), PAL['louver'], kind=WOOD + TURNED)


def leaf(w, h, panels, thick=0.28, stile=0.9):
    """a framed, louvered leaf in its own frame: x from the hinge, y up. panels: (y0, y1, slats)"""
    b = Builder(); ys = [0] + [v for p in panels for v in p[:2]] + [h]
    for x0, x1 in ((0, stile), (w - stile, w)): b.add_mesh(cbox(x0, x1, 0, h, -thick, thick, 0.06), PAL['frame'], kind=WOOD + TURNED)
    for a, c in zip(ys[::2], ys[1::2]): b.add_mesh(cbox(stile, w - stile, a, c, -thick, thick, 0.05), PAL['frame'] * 0.96, kind=WOOD)
    for a, c, n in panels:
        s = Builder(); louvers(s, w - 2 * stile, a, c, n)
        for T, C, K in zip(*s.g['lit']): b.add(T.reshape(-1, 3) + [stile, 0, 0], np.arange(3 * len(T)).reshape(-1, 3), C[0], kind=K[0])
    return b


def put(b, part, M):
    """a part built in its own frame, moved into the room"""
    for grp, (tris, cols, kinds) in part.g.items():
        for T, C, K in zip(tris, cols, kinds):
            P = T.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; b.add(P, np.arange(len(P)).reshape(-1, 3), C[0], group=grp, kind=K[0])


def hinge(p, q, y):
    """stand a leaf at p, its free edge toward q"""
    d = np.array([q[0] - p[0], 0, q[1] - p[1]], float); d /= np.linalg.norm(d); M = np.eye(4); M[:3, 0] = d; M[:3, 2] = np.cross(d, [0, 1, 0]); M[:3, 3] = [p[0], y, p[1]]; return M


def build_openings(b):
    for side, x, s in (('E', X1, -1), ('W', X0, 1)):    # casings round the windows, standing a little into the room
        for a, c in WINDOWS[side]:
            y0, y1 = WIN_Y; xs = sorted((x, x + s * 0.45))
            for box_ in ((y0 - 0.8, y0, a - 0.9, c + 0.9), (y1, y1 + 0.9, a - 0.9, c + 0.9), (y0, y1, a - 0.9, a), (y0, y1, c, c + 0.9)): b.add_mesh(cbox(*xs, *box_, 0.08), PAL['frame'], kind=WOOD + (TURNED if box_[3] - box_[2] < 2 else 0))
    for p, q in SHUTTERS: w = float(np.hypot(q[0] - p[0], q[1] - p[1])); put(b, leaf(w, WIN_Y[1] - WIN_Y[0], [(0.9, WIN_Y[1] - WIN_Y[0] - 0.9, 13)], 0.2, 0.7), hinge(p, q, WIN_Y[0]))
    d = DOOR; z = Z1
    for x0, x1, y0, y1 in ((d['x0'] - 2.1, d['x0'], 0, d['top']), (d['x1'], d['x1'] + 2.2, 0, d['top']), (d['x0'] - 2.1, d['x1'] + 2.2, d['top'], d['top'] + 1.7)):
        for za, zb in ((z - 0.4, z + 0.1), (z + THICK - 0.1, z + THICK + 0.4)): b.add_mesh(cbox(x0, x1, y0, y1, za, zb, 0.08), PAL['frame'], kind=WOOD + (TURNED if y0 == 0 else 0))
    b.add_mesh(cbox(d['x0'] - 3.3, d['x1'] + 3.6, 23.5, 24.1, z - 1.3, z, 0.08), PAL['frame'] * 1.05, kind=WOOD)
    door = leaf(10.2, 21.3, [(1.9, 8.0, 7), (10.2, 19.6, 15)], 0.35, 1.0); put(b, door, hinge((d['x0'] - 0.1, z - 0.4), (-16.6, 32.2), 0.25)); M = hinge((d['x0'] - 0.1, z - 0.4), (-16.6, 32.2), 0.25)
    for s in (-1, 1): p = (M @ [9.5, 9.1, s * 0.95, 1])[:3]; b.add_mesh(bar((M @ [9.5, 9.1, 0, 1])[:3], p, 0.2, 8), PAL['brass'], kind=METAL); b.add_mesh(sphere(p, 0.55, 2), PAL['brass'], kind=METAL)
    for k in range(6): zz = z + 0.45 + k * 0.68; bamboo(b, (d['x0'], -0.2, zz), (d['x1'], -0.2, zz), 0.3, 1.7)          # the bamboo threshold
    b.add([(d['x0'], -0.45, z), (d['x1'], -0.45, z), (d['x1'], -0.45, z + THICK), (d['x0'], -0.45, z + THICK)], [[0, 2, 1], [0, 3, 2]], PAL['dark'])


# ----------------------------------------------------------------- bamboo furniture (own frames: z forward)
def arm_chair():
    """the two by the fruit table: fat posts, a fan of three thin canes in the back, arms bent over into the front legs"""
    b = Builder(); w, zb, zf = 2.35, -2.3, 2.35
    for s in (-1, 1):
        bamboo(b, (s * w, 0, zb), (s * w, 10.0, zb - 0.15), 0.42, 2.6)
        cane(b, [(s * w, 6.0, zb), (s * (w + .15), 6.35, zb + 1.2), (s * (w + .2), 6.45, zb + 2.6), (s * (w + .15), 6.2, zf - 0.75), (s * w, 5.5, zf - 0.1), (s * w, 4.2, zf), (s * w, 2.2, zf), (s * w, 0, zf)], 0.4)
        bamboo(b, (s * w, 3.75, zb), (s * w, 3.75, zf), 0.3, 1.5)
    for z in (zb, zf): bamboo(b, (-w, 3.75, z), (w, 3.75, z), 0.3, 1.5)
    for y in (6.9, 8.8): bamboo(b, (-w, y, zb), (w, y, zb), 0.27, 1.6)
    for k in (-1, 0, 1): bamboo(b, (k * 0.65, 6.9, zb), (k * 1.35, 8.8, zb), 0.12, 0.7, n=6)
    b.add_mesh(cbox(-w + .1, w - .1, 3.85, 4.35, zb + .15, zf - .05, 0.18), PAL['cushion'], kind=FABRIC); return b


def easy_chair(w=3.35, backs=1, slats=2):
    """the two by the zebra skin, and the sofa (wider, three back cushions): a leaning cushion on slats, straight arms falling to the front"""
    b = Builder(); zb, zf = -2.5, 2.55
    for s in (-1, 1):
        bamboo(b, (s * w, 0, zb), (s * w, 10.1, zb - 0.3), 0.36, 1.9); bamboo(b, (s * w, 0, zf), (s * w, 6.0, zf), 0.36, 1.9)
        bamboo(b, (s * w, 7.0, zb - 0.1), (s * w, 5.95, zf + 0.5), 0.34, 1.5); bamboo(b, (s * w, 3.3, zb), (s * w, 3.3, zf), 0.27, 1.5)
    for z in (zb, zf): bamboo(b, (-w, 3.3, z), (w, 3.3, z), 0.28, 1.8)
    bamboo(b, (-w, 9.2, zb - 0.28), (w, 9.2, zb - 0.28), 0.28, 1.8)
    for x in np.linspace(-w, w, slats + 2)[1:-1]: bamboo(b, (x, 3.3, zb - 0.1), (x, 9.2, zb - 0.28), 0.2, 1.7)
    b.add_mesh(cbox(-w + .35, w - .35, 3.55, 4.3, zb + .2, zf - .1, 0.15), PAL['cushion'], kind=FABRIC); u = (2 * w - .7) / backs
    for k in range(backs):
        x0 = -w + .35 + k * u + .04; x1 = x0 + u - .08; b.add_mesh(hull([(x + dx, y, z) for x, dx in ((x0, .1), (x1, -.1)) for y, z in ((4.3, zb + 1.35), (4.3, zb + .55), (9.45, zb + .5), (9.45, zb - .05))] ), PAL['cushion'], kind=FABRIC)
    return b


def bamboo_table(b, x0, x1, z0, z1, top, rail, r=0.36, open_side=None):
    """legs, an apron and low rails (top: height under the board at x)"""
    for x in (x0, x1):
        for z in (z0, z1): bamboo(b, (x, 0, z), (x, top(x), z), r, 1.9)
    for h in (lambda x: top(x) - 0.3, lambda x: rail):
        for p, q in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))): bamboo(b, (p[0], h(p[0]), p[1]), (q[0], h(q[0]), q[1]), r * 0.8, 1.7)


def candlestick(b, x, y, z, yaw=0.0):
    lathe(b, x, z, [(0.75, 0), (1.15, 0.45), (1.1, 0.5), (0.7, 0.12)], PAL['brass'], METAL, 16, y); lathe(b, x, z, [(0.5, 0.1), (0.5, 1.75), (0.3, 1.8)], PAL['wax'], PLAIN, 14, y)
    h = np.array([np.cos(yaw), 0, np.sin(yaw)]); b.add_mesh(bar(np.array([x, y + .45, z]) + h, np.array([x, y + .9, z]) + h * 2.1, 0.13, 6), PAL['brass'], kind=METAL)
    b.add_mesh(hull([(x + .13 * np.cos(a), y + 2.0, z + .13 * np.sin(a)) for a in np.linspace(0, 6.28, 6)] + [(x, y + 2.65, z), (x, y + 1.8, z)]), PAL['flame'], group='glow')


def banded(b, x, z, y0, prof, color, bands, n=24, kind=PLAIN):
    """a pot (prof: radius, height) with painted bands (y0, y1, color), split along their edges"""
    P = np.array(prof, float); cuts = sorted({v for a, c, _ in bands for v in (a, c) if P[0, 1] < v < P[-1, 1]}); ys = P[:, 1]
    mono = np.all(np.diff(ys) >= 0); assert mono or not bands
    if bands: Y = np.unique(np.r_[ys, cuts]); P = np.c_[np.interp(Y, ys, P[:, 0]), Y]
    for p, q in zip(P[:-1], P[1:]): m = (p[1] + q[1]) / 2; col = next((c for a, d, c in bands if a <= m <= d), color); lathe(b, x, z, [p, q], col, kind, n, y0, cap=False)


# ----------------------------------------------------------------- what's in the room
def build_furniture(b):
    for x, z, deg in ARMCHAIRS: put(b, arm_chair(), place(x, z, np.radians(deg)))
    for x, z, deg in EASY: put(b, easy_chair(), place(x, z, np.radians(deg)))
    put(b, easy_chair(9.6, 3, 5), place(-39.4, -0.4, np.pi / 2))
    # the fruit table: a thick speckled top on one post with three splayed feet
    x, z = FRUIT; lathe(b, x, z, [(5.2, 6.45), (5.5, 6.65), (5.5, 6.95), (5.3, 7.05)], PAL['stone'], HAMMERED, 36)
    b.add_mesh(bar((x, .3, z), (x, 6.5, z), 0.34, 8), PAL['stone'] * .9, kind=WOOD + TURNED)
    for p in ((19.2, -19.6), (18.6, -26.6), (25.9, -22.9)): d = np.array([p[0] - x, p[1] - z]); d /= np.linalg.norm(d); s = np.array([-d[1], d[0]]) * .3; b.add_mesh(hull([(x + k * s[0], y, z + k * s[1]) for k in (-1, 1) for y in (0.05, .75)] + [(p[0] + k * s[0], y, p[1] + k * s[1]) for k in (-1, 1) for y in (0, .2)]), PAL['stone'] * .9, kind=WOOD)
    lathe(b, x, z, [(1.3, 0), (2.2, .45), (2.85, 1.1), (2.7, 1.1), (1.9, .55), (.01, .4)], PAL['bowl'], HAMMERED, 24, 7.05, cap=False)
    for dx, dz in ((1.5, .8), (1.6, -.9), (-.2, 1.7)): b.add_mesh(sphere((x + dx, 8.15, z + dz), .6, 2), PAL['orange'])
    for dx, dz, t in ((-1.5, .9, .3), (-.6, -.2, 0), (.6, .5, -.2), (.4, -1.7, .2)): lathe(b, x + dx, z + dz, [(.01, 0), (.5, .3), (.54, .65), (.26, 1.25), (.01, 1.5)], PAL['pear'], n=12, y0=7.75)
    for k in range(4):
        a = np.linspace(-.9, .9, 7); pts = [(x - .3 + 1.9 * np.sin(t), 9.0 - 1.1 * (1 - np.cos(t)) - .05 * k, z - 1.5 + .38 * k - .3 * np.cos(t)) for t in a]; tube(b, pts, .24, PAL['banana'], n=6)
    # the drum table on the zebra skin
    x, z = DRUM
    banded(b, x, z, 0, [(2.33, 0), (2.33, 5.4)], PAL['drum_low'], [(1.9, 5.0, PAL['drum_pink']), (1.7, 1.9, PAL['dark']), (5.0, 5.2, PAL['dark'])], 28)
    for k in range(10):                                  # the painted leaves round its foot
        t0 = 2 * np.pi * k / 10
        for s in (-1, 1): tube(b, [(x + 2.36 * np.cos(t0 + s * a), y, z + 2.36 * np.sin(t0 + s * a)) for a, y in ((0.02, 2.2), (.2, 2.7), (.25, 3.4), (.14, 3.9), (.06, 3.5), (.14, 4.3), (.28, 4.7))], .07, PAL['dark'], n=4)
    lathe(b, x, z, [(2.5, 5.2), (5.3, 5.55), (5.5, 5.7), (5.5, 6.6)], PAL['drum_pink'], PLAIN, 36, cap=False); lathe(b, x, z, [(5.5, 6.6), (5.62, 6.75), (5.62, 7.95), (5.4, 8.1)], PAL['drum_top'], HAMMERED, 36)
    for k in range(24): t = 2 * np.pi * k / 24; b.add_mesh(sphere((x + 5.5 * np.cos(t), 6.55, z + 5.5 * np.sin(t)), .42, 1, (1, .6, 1)), PAL['drum_top'])      # the scalloped edge
    bl, bd = PAL['pot_black'], PAL['pot_band']
    banded(b, .4, 2.4, 8.1, [(1.1, 0), (1.95, .55), (2.15, 1.0), (1.9, 1.6), (1.2, 2.2), (1.05, 2.5), (1.25, 3.0)], bl, [(.55, .72, bd), (.95, 1.12, bd), (1.35, 1.5, bd)], 28)
    lathe(b, 1.95, 6.1, [(.9, 0), (1.35, .45), (1.3, .95), (.8, 1.6), (.6, 2.2), (.62, 3.0), (.42, 3.1), (.4, 2.4)], PAL['gourd'], n=20, y0=8.1, cap=False)
    # the urn
    ur, rd = PAL['urn'], PAL['urn_red']
    banded(b, *URN, 0, [(1.5, 0), (2.3, .3), (2.7, 3.0), (3.05, 5.5), (3.2, 7.2), (3.1, 7.9), (2.4, 8.9), (1.5, 9.5), (1.45, 9.9), (1.85, 10.5)], ur, [(4.6, 5.9, rd), (6.3, 7.1, rd)], 30)
    for k in range(12):                                  # its painted scrolls and the row of teeth over them
        t0 = 2 * np.pi * k / 12; R = lambda y: np.interp(y, [3.0, 5.5, 7.2], [2.7, 3.05, 3.2]) + .03; at = lambda a, y: (URN[0] + R(y) * np.cos(t0 + a), y, URN[1] + R(y) * np.sin(t0 + a))
        tube(b, [at(a, y) for a, y in ((-.2, 4.75), (-.1, 5.05), (-.14, 5.5), (-.03, 5.65), (.04, 5.25), (.12, 4.85), (.2, 5.0), (.18, 5.6))], .08, PAL['dark'], n=4)
        b.add([at(-.13, 6.4), at(.13, 6.4), at(0, 7.0)], [[0, 1, 2]], PAL['dark'])
    lathe(b, *URN, [(1.85, 10.5), (1.6, 10.55), (1.2, 9.8), (1.2, 7)], ur * .6, n=30, cap=False)
    build_case(b); build_shelf(b); build_desk(b)
    for k, off in enumerate((-3.0, 3.0)):                # the ladder to the loft
        zz = -31.0 + off; bamboo(b, (-29.5, 0, zz), (-42.4, 38, zz), .55, 2.4)
    for y in np.arange(4.9, 36, 4.72): xx = -29.5 - .3395 * y; bamboo(b, (xx, y, -34), (xx, y, -28), .36, 1.9)
    bamboo(b, (30.2, 0, -36.2), (33.6, 17.9, -38.3), .17, 1.1, n=6); b.add_mesh(hull([(33.45, 17, -38.2), (33.3, 17.9, -38.5), (33.9, 17.9, -38.1), (33.75, 19, -38.4)]), PAL['dark'])      # the spear in the corner


def build_case(b):
    c = CASE; x0, x1, f, top = c['x0'], c['x1'], c['front'], c['top']; bk = Z0 + .05; W = PAL['case']
    b.add_mesh(cbox(x0 - .5, x1 + .5, 0, .7, bk, f + .35, .1), W, kind=WOOD + TURNED); b.add_mesh(cbox(x0 - .7, x1 + .7, top, top + .5, bk, f + .6, .12), W, kind=WOOD + TURNED)
    for a, d in ((x0, x0 + .5), (x1 - .5, x1)): b.add_mesh(cbox(a, d, .6, top, bk, f, .05), W, kind=WOOD + TURNED)
    b.add_mesh(cbox(x0, x1, .6, top, bk, bk + .2, .02), PAL['case_in'], kind=WOOD); b.add_mesh(cbox(x0, x1, top - 1.9, top, f - .5, f, .05), W * 1.05, kind=HAMMERED)
    rng = np.random.default_rng(4); cols = [PAL[k] for k in ('book_red', 'book_green', 'book_or', 'magenta', 'paper', 'dark')]
    for y in (1.6, 5.0, 8.1, 11.2):
        b.add_mesh(cbox(x0 + .4, x1 - .4, y - .25, y, bk, f - .6, .03), W * .8, kind=WOOD); x = x0 + 1.2
        while x < x1 - 1.6:
            w = rng.uniform(.3, .6); h = rng.uniform(1.6, 2.5)
            if rng.random() < .72: b.add_mesh(cbox(x, x + w - .04, y, y + h, bk + 1.2, f - 1.4, .03), cols[rng.integers(6)] * .55, kind=PLAIN)
            x += w
    mid = (x0 + x1) / 2
    for a, d, hx in ((x0 + .5, mid - .06, 1), (mid + .06, x1 - .5, -1)):
        y0, y1, s = .8, top - 1.95, 1.05; zf = f + .15
        for p in ((a, a + s, y0, y1), (d - s, d, y0, y1)): b.add_mesh(cbox(*p, f - .2, zf, .05), W, kind=WOOD + TURNED)
        for p in ((a + s, d - s, y0, y0 + 1.5), (a + s, d - s, y1 - 1.3, y1)): b.add_mesh(cbox(*p, f - .2, zf, .05), W, kind=WOOD)
        g0, g1 = y0 + 1.5, y1 - 1.3; m = (a + d) / 2; b.add_mesh(cbox(m - .15, m + .15, g0, g1, f - .12, zf - .05, .04), W, kind=WOOD + TURNED)
        for y in g0 + (g1 - g0) * np.array([.26, .5, .74]): b.add_mesh(cbox(a + s, d - s, y - .15, y + .15, f - .12, zf - .05, .04), W, kind=WOOD)
        b.add([(a + s, g0, f - .1), (d - s, g0, f - .1), (d - s, g1, f - .1), (a + s, g1, f - .1)], [[0, 1, 2], [0, 2, 3]], hexc('#c8dce0'), group='glass')
        for y in (3.2, 12.4): b.add_mesh(cbox(*(sorted((a if hx > 0 else d, (a if hx > 0 else d) + hx * .22))), y, y + 1.1, zf, zf + .08, .02), PAL['brass'], kind=METAL)
    t = top + .5                                         # on top: two glass vessels, books lying and standing
    lathe(b, -9.5, -36.2, [(.9, 0), (.35, 1.6), (.3, 3.2)], PAL['glassy'], n=14, y0=t, group='glass'); lathe(b, -9.5, -36.2, [(.8, .03), (.6, .7)], PAL['book_red'], n=14, y0=t)
    lathe(b, -5.5, -36.2, [(.55, 0), (.55, 1.7)], hexc('#c8dce8'), n=14, y0=t, group='glass'); box_on(b, (-2.4, t + .35, -36.2), (3.6, .7, 2.6), PAL['magenta'], r=.05)
    for x, w, h, k in ((-.1, .7, 3.5, 'book_red'), (.65, .7, 3.2, 'book_green'), (1.4, .6, 2.5, 'book_or'), (2.05, .6, 2.5, 'book_or')): b.add_mesh(cbox(x - w / 2, x + w / 2, t, t + h, -37.6, -35, .05), PAL[k])


def build_shelf(b):
    s = SHELF; b.add_mesh(cbox(s['x0'], X1, s['y'] - .7, s['y'], s['z0'], s['z1'], .1), PAL['shelf'], kind=WOOD)
    for z in (-15.5, 2.4, 17.0): b.add_mesh(hull([(x, y, z + d) for d in (-.5, .5) for x, y in ((X1, s['y'] - .7), (X1 - 5.4, s['y'] - .7), (X1, s['y'] - 2.6), (X1 - 5.4, s['y'] - 1.3))]), PAL['shelf'] * .95, kind=WOOD)
    y = s['y']; lathe(b, 35.2, -16.1, [(.85, 0), (.9, 2.3), (.35, 3.5), (.35, 4.9)], PAL['glassy'], n=14, y0=y)
    lathe(b, 34.8, -10.3, [(1.2, 0), (1.85, .9), (1.75, 1.9), (.9, 3.2), (.55, 3.9), (.5, 4.6)], PAL['clay'], n=20, y0=y)
    banded(b, 35.5, -3.4, y, [(1.3, 0), (2.1, 1.6), (2.15, 2.6), (1.5, 4.2), (.9, 4.8), (.95, 5.7), (1.2, 6.4)], PAL['drum_pink'], [(2.5, 3.1, PAL['pot_black']), (3.1, 3.5, PAL['pot_band']), (3.5, 4.3, PAL['pot_black'])], 24)
    lathe(b, 34.6, 6.6, [(1.2, 0), (2.9, 1.3), (2.75, 1.3), (1.0, .3)], PAL['bowl'], n=24, y0=y); lathe(b, 34.8, 14.3, [(1.3, 0), (2.9, 1.6), (2.7, 2.9), (1.3, 4.5), (1.05, 5.3), (1.5, 6.3), (.9, 6.5)], PAL['clay'], n=24, y0=y)


def build_desk(b):
    d = DESK; x0, x1, z0, z1 = d['x0'], d['x1'], d['z0'], d['z1']
    b.add_mesh(hull([(x, desk_y(x) + e, z) for x in (x0, x1) for z in (z0, z1) for e in (-.45, 0)]), PAL['desk'], kind=WOOD); bamboo_table(b, x0 + .6, x1 - .6, z0 + .6, z1 - .6, lambda x: desk_y(x) - .45, 3.9)
    candlestick(b, 31.5, desk_y(31.5), -3.2, -2.2)
    s = SIDE; b.add_mesh(cbox(s['x0'], s['x1'], s['top'] - .35, s['top'], s['z0'], s['z1'], .08), PAL['desk'], kind=WOOD + TURNED); bamboo_table(b, s['x0'] + .5, s['x1'] - .5, s['z0'] + .5, s['z1'] - .5, lambda x: s['top'] - .35, 3.6, .3)
    candlestick(b, 18.8, s['top'], 36.3, -2.6)
    g, r, l = PAL['jar_green'], PAL['jar_red'], PAL['jar_leaf']; banded(b, 26.5, 36.6, s['top'], [(1.9, 0), (2.35, .7), (2.4, 1.6), (2.0, 2.8), (1.45, 3.8), (1.6, 4.3)], g, [(.15, 1.9, r)], 24)
    rng = np.random.default_rng(8)
    for k in range(34): t, y = rng.uniform(0, 6.28), rng.uniform(.3, 1.8); q = np.interp(y, [0, .7, 1.6, 2.8], [1.9, 2.35, 2.4, 2.0]); b.add_mesh(sphere((26.5 + q * np.cos(t), s['top'] + y, 36.6 + q * np.sin(t)), .22, 0, (1, .8, 1)), l if k % 3 else g)


def horns(b, pts, r0):
    """one ridged, tapering horn through pts"""
    P = np.array(pts, float); t = np.linspace(0, 1, len(P)); u = np.linspace(0, 1, 16); P = np.stack([np.interp(u, t, P[:, i]) for i in range(3)], 1); P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    for i in range(15):
        a, c = P[i], P[i + 1]; ra, rc = (r0 * (1 - .88 * v) * (1 + .07 * (i % 2 == w)) for v, w in ((u[i], 0), (u[i + 1], 1))); d = (c - a) / np.linalg.norm(c - a); m = np.cross(d, [.3, .2, 1]); m /= np.linalg.norm(m); n = np.cross(d, m)
        b.add_mesh(hull([p + q * (np.cos(g) * m + np.sin(g) * n) for p, q in ((a, ra), (c, rc)) for g in np.linspace(0, 2 * np.pi, 8, endpoint=False)]), PAL['horn'])


def build_trophies(b):
    x = X0 + .2                                          # three pairs on the sofa wall (z runs to the left, seen from the room)
    plate = lambda z, y, w, h: b.add_mesh(cbox(x - .1, x + 1.0, y - h / 2, y + h / 2, z - w / 2, z + w / 2, .25), PAL['hide'])
    plate(12.3, 17.2, 4.2, 3.0); [horns(b, [(x + 1.2, 17.2, 12.3 + s * .9), (x + 3.0, 19.5, 12.3 + s * 1.5), (x + 3.6, 22.5, 12.3 + s * 2.0), (x + 2.6, 24.6, 12.3 + s * 3.4), (x + 1.4, 26.2, 12.3 + s * 5.2)], .85) for s in (-1, 1)]
    plate(-.5, 25.8, 4.2, 1.9); [horns(b, [(x + .8, 25.9, -.5 + s * 1.8), (x + 1.3, 25.9, -.5 + s * 4.0), (x + 1.7, 25.0, -.5 + s * 6.5), (x + 1.8, 25.4, -.5 + s * 8.4), (x + 1.4, 28.0, -.5 + s * 9.2), (x + 1.0, 29.6, -.5 + s * 9.6)], .75) for s in (-1, 1)]
    plate(-9.7, 16.6, 4.2, 2.2); [horns(b, [(x + 1.2, 16.8, -9.7 + s * .7), (x + 3.2, 19.3, -9.7 + s * 1.3), (x + 3.4, 21.3, -9.7 + s * 2.8), (x + 2.4, 22.2, -9.7 + s * 5.2), (x + 1.4, 21.0, -9.7 + s * 8.6)], .95) for s in (-1, 1)]
    hx, z = -26.2, Z1                                    # the buffalo's head by the door
    b.add_mesh(hull([(hx + s * w, y, z - d) for s in (-1, 1) for w, y, d in ((1.9, 24.5, 0), (2.2, 21, 0), (1.9, 23.6, 3.4), (1.7, 21.2, 4.0))]), PAL['fur'], kind=CARPET)
    b.add_mesh(hull([(hx + s * w, y, z - d) for s in (-1, 1) for w, y, d in ((1.7, 23.2, 3.0), (1.7, 20.6, 1.6), (1.05, 15.2, 4.6), (1.0, 14.0, 3.3), (1.1, 15.6, 2.0))]), PAL['fur'] * 1.15, kind=CARPET)
    b.add_mesh(sphere((hx, 14.7, z - 4.1), 1.05, 2, (1, .75, .7)), PAL['horn'])
    for s in (-1, 1):
        b.add_mesh(sphere((hx + s * 1.75, 20.8, z - 3.3), .3, 1), PAL['horn']); b.add_mesh(hull([(hx + s * 2, 22, z - 2), (hx + s * 4.3, 20.9, z - 2.4), (hx + s * 3.6, 21.9, z - 2.8), (hx + s * 2.1, 22.8, z - 2.3)]), PAL['fur'], kind=CARPET)
        horns(b, [(hx + s * 1.2, 24.2, z - 2.4), (hx + s * 4.4, 23.0, z - 2.9), (hx + s * 7.4, 23.0, z - 3.0), (hx + s * 9.2, 24.6, z - 2.8), (hx + s * 9.9, 26.9, z - 2.3)], 1.05)


def pictures():
    out = dict(rug_textured=None); r = json.load(open(os.path.join(HERE, 'data', 'rug.json'))); P = Polygon(r['outline']).buffer(0); x0, z0, x1, z1 = r['rect']; V2, T = tri_poly(P)
    out['rug_textured'] = textured(np.c_[V2[:, 0], np.full(len(V2), .1), V2[:, 1]], T, np.c_[(V2[:, 0] - x0) / (x1 - x0), 1 - (V2[:, 1] - z0) / (z1 - z0)], 'rug')
    out['picture_portrait'] = panel((21.2, 15.95, Z1 - .5), (-5.9, 0, 0), (0, 7.4, 0), 'portrait'); out['picture_frieze'] = panel((1.8, 24.2, Z1 - .3), (-10.5, 0, 0), (0, 3.5, 0), 'frieze')
    x0, x1, z0, z1 = LOFT; out['room_textured_attic'] = panel((x0 + .3, 37.9, z1), (0, 0, z0 - z1), (0, 3.7, 0), 'attic'); out['room_textured_attic2'] = panel((x0, 37.9, z0 + .3), (x1 - x0, 0, 0), (0, 3.7, 0), 'attic')
    y, z = np.meshgrid(np.linspace(BOARD['y1'], 0, 14), np.linspace(BOARD['z0'], BOARD['z1'], 12), indexing='ij'); out['board_textured'] = grid_mesh(np.stack([board_x(y, z), y, z], -1), 'board')
    x, z = np.meshgrid([MAP['x1'], MAP['x0']], [MAP['z0'], MAP['z1']], indexing='ij'); out['map_textured'] = grid_mesh(np.stack([x, desk_y(x) + .05, z], -1), 'map')
    for n, m in MASKS.items():                           # the masks: shallow bowls with their pictures laid straight on
        a = np.linspace(0, 2 * np.pi, 33)[:-1]; rr = np.array([.25, .5, .7, .85, .95, 1.0]); s = np.r_[0, np.outer(rr, np.cos(a)).ravel()]; t = np.r_[0, np.outer(rr, np.sin(a)).ravel()]; V = mask_point(m, s, t); K = 32
        F = [(0, 1 + j, 1 + (j + 1) % K) for j in range(K)] + [f for i in range(5) for j in range(K) for p, q in [(1 + i * K + j, 1 + i * K + (j + 1) % K)] for f in ((p, p + K, q + K), (p, q + K, q))]
        out['picture_' + n] = textured(V, F, np.c_[(s * .955 + 1) / 2, (t * .955 + 1) / 2], n)
    return out


def build_portrait_frame(b):
    z = Z1 - .55
    for p in ((21.2, 22.3, 14.9, 24.45), (14.15, 15.3, 14.9, 24.45), (15.3, 21.2, 23.3, 24.45), (15.3, 21.2, 14.9, 16.0)): b.add_mesh(cbox(*p, z - .35, Z1 + .05, .12), half('#8a5038', (104, 62, 46)), kind=WOOD + (TURNED if p[1] - p[0] < 2 else 0))


# ----------------------------------------------------------------- outside
def build_outside(b):
    g = lambda pts, c, y=-.6: b.add([(x, y, z) for x, z in pts], [[0, 1, 2], [0, 2, 3]], c, kind=GROUND)
    g([(X1, -140), (140, -140), (140, 140), (X1, 140)], PAL['jungle']); g([(-140, -140), (X0, -140), (X0, 140), (-140, 140)], PAL['jungle']); g([(X0, -140), (X1, -140), (X1, Z0), (X0, Z0)], PAL['jungle']); g([(X0, Z1), (X1, Z1), (X1, 140), (X0, 140)], PAL['dirt'], -.55)
    rng = np.random.default_rng(6)
    for s in (-1, 1):                                    # jungle rising away from the side windows, blue-green hills behind
        for k in range(230):
            d = 42 + 62 * rng.random() ** .8; x = (X1 if s > 0 else X0) + s * d; z = rng.uniform(-125, 110); r = rng.uniform(4, 8.5); b.add_mesh(sphere((x, max(0, (d - 42) * .17) + r * .15, z), r, 1, (1, .75, 1)), (PAL['jungle'] if rng.random() < .7 else PAL['leaf']) * rng.uniform(.75, 1.15), kind=THATCH)
        zs = np.arange(-150, 151, 15.0); y = 24 + 9 * np.sin(zs / 31 + s) + 6 * np.sin(zs / 12.0); x = s * 139
        V = [(x, -1, z) for z in zs] + [(x + s * 4, h, z) for z, h in zip(zs, y)]; n = len(zs); b.add(V, [f for i in range(n - 1) for f in ((i, i + 1, n + i + 1), (i, n + i + 1, n + i))], PAL['ridge'], kind=GROUND)
    for x, z, r, h in ((14, 118, 15, 30), (30, 124, 14, 22), (2, 122, 12, 17)):                                  # the ruined sandstone towers past the door, and a bare hill
        for k in range(4): lathe(b, x, z, [(r * (1 - .1 * k), h * k / 4), (r * (.97 - .1 * k), h * (k + 1) / 4)], PAL['mesa'] * (1 - .05 * (k % 2)), HAMMERED, 11, -1)
    b.add_mesh(sphere((-34, -4, 125), 30, 2, (1.2, .75, .5)), PAL['dirt'] * .8, kind=GROUND)
    for x, z, h in ((52.5, -32.5, 21), (53.8, -30.9, 19), (54.6, -33.4, 22), (51.8, -30.6, 16), (55.4, -31.4, 18)):    # the bamboo outside the far window
        top = (x + rng.uniform(-1, 1), h, z + rng.uniform(-1.5, 1.5)); b.add_mesh(bar((x, -1, z), top, .3, 6), PAL['leaf'], kind=PLAIN)
        for k in range(9):
            a = rng.uniform(0, 6.28); L = rng.uniform(3, 5.5); p = np.array([x + (top[0] - x) * .9, h * rng.uniform(.82, 1), z + (top[2] - z) * .9]); d = np.array([np.cos(a), 0, np.sin(a)]); s_ = np.array([-d[2], 0, d[0]]) * .45
            b.add([p, p + d * L * .5 + s_ + [0, .7, 0], p + d * L * .5 - s_ + [0, .7, 0], p + d * L + [0, -1.6, 0]], [[0, 1, 2], [1, 3, 2]], PAL['leaf_dk'] if k % 2 else PAL['leaf'])
    for k in range(26):                                  # a fern on the ground there
        a = rng.uniform(0, 6.28); L = rng.uniform(3, 5); d = np.array([np.cos(a), 0, np.sin(a)]); s_ = np.array([-d[2], 0, d[0]]) * .4; p = np.array([51, 3.5, -28.5])
        b.add([p, p + d * L * .55 + s_ + [0, 4, 0], p + d * L * .55 - s_ + [0, 4, 0], p + d * L + [0, 2.6, 0]], [[0, 1, 2], [1, 3, 2]], PAL['leaf_dk'] if k % 3 else PAL['leaf'])


def weld(m):
    """share the corners that are the same in every way (place, normal, color)"""
    key = np.c_[np.round(m.vertices, 3), np.round(m.vertex_normals, 2), m.visual.vertex_colors]; _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    w = trimesh.Trimesh(m.vertices[first], inv.ravel()[m.faces], vertex_normals=m.vertex_normals[first], process=False); w.visual = trimesh.visual.ColorVisuals(w, vertex_colors=m.visual.vertex_colors[first]); return w


def build(out):
    scene = trimesh.Scene(); M = matrix(); total = 0
    def add(name, m): nonlocal total; scene.add_geometry(m, geom_name=name, node_name=name, transform=M); total += len(m.faces)
    parts = {n: Builder() for n in ('room', 'fittings', 'furniture', 'trophies', 'outside')}
    add('room_textured_walls', build_walls(parts['room'])); add('room_textured_floor', build_floor()); build_frame(parts['room']); build_openings(parts['fittings'])
    build_furniture(parts['furniture']); build_trophies(parts['trophies']); build_portrait_frame(parts['trophies']); build_outside(parts['outside'])
    for n, b in parts.items():
        for k, m in b.meshes().items(): add(n if k == 'lit' else n + '_' + k, weld(m)); print('%-16s %6d triangles' % (n + ' ' + k, len(m.faces)))
    for n, m in pictures().items(): add(n, m)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); scene.export(out); print('wrote', out, '%.2f MB' % (os.path.getsize(out) / 1e6), 'triangles', total)


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'out', 'toon.glb'))
