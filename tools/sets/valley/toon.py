"""The valley (AD-Landscape, background 3), rebuilt in 3D: the village with its longhouse,
huts and tusk gate, the clearing with its thatched tables, the bamboo, the ground, and, more
simply, the cantina and the ruins on either side and the mountains all around.

    python valley/toon.py            -> valley/out/toon.glb

World units are 3DMM's (the movie's cameras and actors drop straight in). Where things stand is
in layout.py, the ground in data/ground.npz (terrain.py), painted parts in data/*.png (pictures.py)."""
import sys, os
import numpy as np
import trimesh
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib')); sys.path.insert(0, HERE)
from toonkit import *  # noqa: E402,F403
from layout import *  # noqa: E402,F403

rng = np.random.default_rng(3)
PAL = dict(
    dirt=half('#a89a6a', (108, 108, 80)), dirt2=half('#8f8458', (88, 88, 64)), grass=half('#8fa848', (110, 120, 58)), grass2=half('#6f8a38', (78, 88, 42)),
    clay=half('#f0cc80', (214, 180, 106)), claydark=half('#8a6a3c', (92, 72, 40)), thatch=half('#d0a868', (160, 126, 78)), thatch2=half('#a88858', (138, 108, 66)),
    wood=half('#7a5a38', (96, 74, 48)), woodlt=half('#9a7448', (124, 96, 60)), dark=(26, 20, 16), cane=half('#c8a050', (170, 134, 62)),
    bamboo=half('#78c048', (74, 130, 48)), node=half('#4a8030', (58, 104, 38)), leaf=half('#38a030', (30, 84, 28)), leaf2=half('#50b840', (46, 112, 38)),
    tusk=half('#fff6d0', (222, 206, 148)), pot=half('#f0a060', (226, 146, 84)), basket=half('#8a4018', (104, 48, 16)),
    gate=half('#403428', (44, 36, 28)), stump=half('#7a6040', (98, 78, 50)), stumptop=half('#a08858', (126, 106, 70)),
    stone=half('#a8a494', (122, 118, 104)), stone2=half('#908c7c', (100, 97, 86)), rubble=half('#c0c4b8', (150, 154, 142)), statue=half('#a8a878', (118, 118, 82)),
    pink=half('#e09090', (186, 118, 108)), pinkdk=half('#a06060', (124, 78, 72)), tile=half('#b08070', (140, 104, 88)), green=half('#98c0a0', (130, 158, 134)),
    column=half('#c8d0c8', (160, 168, 162)), floor=half('#e8d0a0', (196, 172, 126)), dome=half('#d06848', (166, 84, 60)), fence=half('#b08850', (140, 106, 62)), glass=(40, 46, 52),
    hill=(58, 62, 80), hill2=(74, 76, 84), cliff=half('#8a7458', (96, 82, 64)), tan=half('#a89868', (112, 104, 70)), purple=(70, 64, 98), ridge=(50, 62, 56))

G = np.load(os.path.join(HERE, 'data', 'ground.npz')); GX0, GZ0, GS = float(G['x0']), float(G['z0']), float(G['step']); GH, GG = G['H'], G['G']


def ground(x, z):
    """the ground's height at x, z"""
    i = np.clip((x - GX0) / GS, 0, GH.shape[0] - 1.001); j = np.clip((z - GZ0) / GS, 0, GH.shape[1] - 1.001)
    a, b = int(i), int(j); s, t = i - a, j - b
    return float(GH[a, b] * (1 - s) * (1 - t) + GH[a + 1, b] * s * (1 - t) + GH[a, b + 1] * (1 - s) * t + GH[a + 1, b + 1] * s * t)


def linear(c):
    c = np.asarray(c, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def frame(d):
    """two directions square to d"""
    d = np.asarray(d, float) / np.linalg.norm(d)
    u = np.cross(d, [0, 1, 0] if abs(d[1]) < 0.9 else [1, 0, 0]); u /= np.linalg.norm(u)
    return u, np.cross(d, u)


def tube(b, pts, rads, color, n=7, kind=PLAIN, group='lit', cap=True):
    """a round bar through pts, as thick as rads at each"""
    P = np.asarray(pts, float); T = np.gradient(P, axis=0); u, v = frame(T[0]); V = []; F = []
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    for p, t, r in zip(P, T, rads):
        t = t / np.linalg.norm(t); u = u - t * (u @ t); u /= np.linalg.norm(u); v = np.cross(t, u)
        V += [p + r * (np.cos(k) * u + np.sin(k) * v) for k in a]
    for i in range(len(P) - 1):
        for k in range(n):
            q = (k + 1) % n; A, B, C, D = i * n + k, i * n + q, (i + 1) * n + k, (i + 1) * n + q
            F += [(A, B, D), (A, D, C)]
    if cap:
        for i, s in ((0, -1), (len(P) - 1, 1)):
            V.append(P[i]); c = len(V) - 1
            F += [(c, i * n + k, i * n + (k + 1) % n)[::s] for k in range(n)]
    b.add(V, F, color, group, kind)


def block(b, c, size, color, yaw=0.0, r=0.3, kind=PLAIN, jitter=0.0):
    """a chamfered box, c the middle of its base; jitter knocks its corners about"""
    m = cbox(-size[0] / 2, size[0] / 2, 0, size[1], -size[2] / 2, size[2] / 2, r); V = m.vertices.copy()
    if jitter: V = hull(V + rng.normal(0, jitter, V.shape)); F = V.faces; V = V.vertices.copy()
    else: F = m.faces
    s, k = np.sin(yaw), np.cos(yaw)
    b.add(np.c_[V[:, 0] * k + V[:, 2] * s, V[:, 1], -V[:, 0] * s + V[:, 2] * k] + np.asarray(c, float), F, color, kind=kind)


def lathe(b, c, prof, color, n=20, kind=PLAIN, a0=0.0, a1=2 * np.pi, group='lit'):
    """a profile of (radius, height) turned about the upright through c"""
    A = np.linspace(a0, a1, n + 1); V = []; F = []
    for r, y in prof: V += [(c[0] + r * np.cos(a), c[1] + y, c[2] + r * np.sin(a)) for a in A]
    for i in range(len(prof) - 1):
        for k in range(n):
            p, q = i * (n + 1) + k, (i + 1) * (n + 1) + k
            F += [(p, q, q + 1), (p, q + 1, p + 1)]
    cols = color if isinstance(color, list) else [color] * (len(prof) - 1)
    for i, col in enumerate(cols): b.add(V, F[i * 2 * n:(i + 1) * 2 * n], col, group, kind)


def quad(b, p, color, kind=PLAIN, group='lit'): b.add(p, [(0, 1, 2), (0, 2, 3)], color, group, kind)


def textured(V, F, uv, name):
    img = Image.open(os.path.join(HERE, 'data', name + '.png'))
    mat = trimesh.visual.material.PBRMaterial(baseColorTexture=img, roughnessFactor=0.9, metallicFactor=0.0)
    return trimesh.Trimesh(np.asarray(V, float), np.asarray(F), visual=trimesh.visual.TextureVisuals(uv=np.asarray(uv, float), material=mat), process=False)


# ------------------------------------------------------------------ the ground
def build_ground():
    nx, nz = GH.shape; H = GH.copy()
    for i, x in enumerate(GX0 + np.arange(nx) * GS):     # the cantina's floor is laid flat
        for j, z in enumerate(GZ0 + np.arange(nz) * GS):
            if -62 < x < 58 and -95 < z < 74: H[i, j] = min(H[i, j], -0.3)
    X, Z = np.meshgrid(GX0 + np.arange(nx) * GS, GZ0 + np.arange(nz) * GS, indexing='ij')
    # the edges run out flat to the foot of the mountains
    V = np.stack([X, H, Z], -1).reshape(-1, 3); g = np.clip(GG, 0, 1).reshape(-1)
    idx = np.arange(nx * nz).reshape(nx, nz)
    a, b_, c, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel()
    # split each square along the diagonal that bends less, so ridges stay ridges
    flip = (np.abs(V[a, 1] - V[d, 1]) > np.abs(V[b_, 1] - V[c, 1]))[:, None]
    F = np.concatenate([np.where(flip, np.c_[a, c, b_], np.c_[a, c, d]), np.where(flip, np.c_[b_, c, d], np.c_[a, d, b_])])
    big = ndi_noise(V[:, 0], V[:, 2], 23.0); fine = ndi_noise(V[:, 0] + 90, V[:, 2], 9.0)
    grass = PAL['grass'] + (PAL['grass2'] - PAL['grass']) * np.clip(0.5 + 0.9 * (big - .5) + .7 * (fine - .5), 0, 1)[:, None]
    dirt = PAL['dirt'] + (PAL['dirt2'] - PAL['dirt']) * np.clip(0.4 + 1.0 * (big - .5) + .6 * (fine - .5), 0, 1)[:, None]
    s = np.clip((g - 0.5) * 2.2 + 0.5, 0, 1)[:, None]; C = dirt + (grass - dirt) * s
    # the skirt, out past the edge
    rim = [idx[i, 0] for i in range(nx)] + [idx[-1, j] for j in range(1, nz)] + [idx[i, -1] for i in range(nx - 2, -1, -1)] + [idx[0, j] for j in range(nz - 2, 0, -1)]
    ctr = np.array([170.0, 0, -60.0]); R = V[rim] - ctr; R[:, 1] = 0; R = ctr + R / np.linalg.norm(R, axis=1)[:, None] * 1000; R[:, 1] = 2
    n0 = len(V); V = np.r_[V, R]; C = np.r_[C, np.repeat(PAL['grass2'][None], len(R), 0)]; m = len(rim)
    F = np.r_[F, [(rim[k], rim[(k + 1) % m], n0 + k) for k in range(m)], [(rim[(k + 1) % m], n0 + (k + 1) % m, n0 + k) for k in range(m)]]
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); down = n[:, 1] < 0; F[down] = F[down][:, ::-1]
    col = np.c_[np.round(linear(C) * 255), np.full(len(C), 8)].astype(np.uint8)
    mesh = trimesh.Trimesh(V, F, process=False); mesh.visual = trimesh.visual.ColorVisuals(mesh, vertex_colors=col); mesh.vertex_normals
    return mesh


def ndi_noise(x, z, s):
    """smooth noise, 0 to 1"""
    def h(i, j): return np.modf(np.abs(np.sin(i * 127.1 + j * 311.7) * 43758.5453))[0]
    x, z = x / s, z / s; i, j = np.floor(x), np.floor(z); u, v = x - i, z - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v)
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v


# ------------------------------------------------------------------ mountains
# the skyline around (170, -60), read off the pictures: compass angle (0 = +z, 90 = +x), height
# angle, distance, color
SKYLINE = [(0, 24, 700, 'hill'), (4, 21.5, 700, 'hill'), (10, 12.5, 720, 'hill'), (16, 6, 760, 'hill'), (25, 9, 860, 'hill'), (33, 4, 860, 'hill'), (45, 2.5, 860, 'hill'),
           (55, 3, 800, 'hill'), (65, 8.8, 800, 'cliff'), (71, 13, 790, 'cliff'), (75, 18, 780, 'hill2'), (78, 15.5, 780, 'cliff'), (82, 19, 780, 'hill2'), (87, 15, 780, 'cliff'), (92, 8, 800, 'cliff'), (98, 4, 860, 'ridge'),
           (110, 3.5, 860, 'ridge'), (125, 4, 860, 'ridge'), (140, 5.5, 860, 'ridge'), (155, 6, 860, 'ridge'), (165, 8, 860, 'hill'), (178, 7, 860, 'hill'), (190, 7, 900, 'hill'), (195, 9.5, 900, 'hill'), (198, 16, 900, 'hill'),
           (201, 17.8, 900, 'hill'), (208, 17, 900, 'hill'), (210.5, 13, 900, 'hill'), (218, 8, 900, 'hill'), (235, 6, 860, 'ridge'), (250, 9.2, 700, 'tan'), (262, 7.2, 700, 'tan'), (277, 8.8, 700, 'tan'), (288, 11.5, 700, 'tan'),
           (300, 8, 760, 'tan'), (312, 11, 900, 'purple'), (320, 16.5, 900, 'purple'), (328, 12, 900, 'purple'), (336, 9, 900, 'purple'), (342, 11, 760, 'hill'), (350, 19, 720, 'hill'), (355, 23, 700, 'hill')]


def build_mountains(b):
    S = [(a - 360, *r) for a, *r in SKYLINE[-2:]] + SKYLINE + [(a + 360, *r) for a, *r in SKYLINE[:2]]
    A = np.array([s[0] for s in S], float); az = np.arange(0, 360, 2.5); rows = 6
    el = np.interp(az, A, [s[1] for s in S]); D = np.interp(az, A, [s[2] for s in S]); cols = np.array([PAL[s[3]] for s in S], float)
    col = np.stack([np.interp(az, A, cols[:, k]) for k in range(3)], -1); n = len(az)
    el = el + rng.normal(0, 0.45, n) * (el > 5); V = np.zeros((rows + 1, n, 3))
    for r in range(rows + 1):
        t = r / rows; d = D * (0.72 + 0.28 * t ** 0.8); h = np.tan(np.radians(el)) * D * t ** 1.35 + 15 * t
        wob = rng.normal(0, 1, n) * (0 if r in (0, rows) else 1)
        d = d + wob * 11; aa = np.radians(az + (rng.normal(0, 0.5, n) if 0 < r < rows else 0))
        V[r] = np.c_[170 + d * np.sin(aa), h - (25 if r == 0 else 0), -60 + d * np.cos(aa)]
    for r in range(rows):
        for k in range(n):
            q = (k + 1) % n; sh = 0.8 + 0.10 * r / rows
            for tri in ((V[r, k], V[r, q], V[r + 1, q]), (V[r, k], V[r + 1, q], V[r + 1, k])):
                c = (col[k] if rng.random() < .5 else col[q]) * (sh + rng.uniform(0, 0.17))
                b.add(tri, [(0, 1, 2)], c, 'far', GROUND)


# ------------------------------------------------------------------ bamboo
POLES = [  # (foot), (at 42 up), radius: the cameras' slices through them at 7, 21 and 42
    ((140.9, 3.7), (133.5, 3.9), 1.45), ((107.6, 5.4), (112.5, 4.1), 1.1), ((105.5, -5.2), (101.4, -4.8), 1.1), ((114.0, -4.0), (108.7, -4.9), 1.0),
    ((98.6, -19.7), (92.9, -19.8), 1.2), ((116.2, -14.6), (111.4, -15.4), 1.0), ((120.0, -4.5), (118.5, -4.9), 0.9),
    ((133.6, -224.5), (128.5, -227.2), 1.15), ((146.0, -203.3), (142.2, -203.7), 1.15), ((150.0, -198.1), (154.7, -198.5), 1.25),
    ((214.0, -177.2), (207.1, -180.6), 1.35), ((221.5, -194.5), (213.0, -196.5), 1.2), ((207.5, -176.0), (201.5, -182.0), 1.2),
    ((261.7, -107.0), (262.8, -112.0), 1.3), ((264.8, -121.5), (260.8, -124.2), 1.3), ((190.7, -71.2), (194.6, -69.3), 1.4), ((272.4, -112.6), (270.0, -111.0), 1.1)]
PLANTS = [(127.0, 1.0, 1.0), (197.5, -75.5, 1.1), (205.5, -190.0, 1.1), (271.0, -101.5, 1.0), (67.0, -377.5, 1.45), (305.0, 92.0, 1.1), (370.0, -95.0, 1.15)]


def pole(b, foot, top, r):
    y0 = ground(*foot) - 1.5; f = np.array([foot[0], y0, foot[1]]); d = np.array([top[0] - foot[0], 42.0 - 0.0, top[1] - foot[1]])
    L = 118.0 / 42; seg = 8.2; n = int(118 / seg); pts, rad = [], []
    for k in range(n + 1):
        t = k / n; p = f + d * L * t; q = r * (1.08 - 0.5 * t)
        pts += [p - d / 42 * 0.28, p, p + d / 42 * 0.28]; rad += [q, q * 1.16, q]
    tube(b, pts, rad, PAL['bamboo'], 9, METAL)


def blade(b, p, d, L, w, color):
    """a leaf from p along d: a long diamond, folded a little down its middle"""
    d = np.asarray(d, float) / np.linalg.norm(d); s = np.cross(d, [0, 1, 0]); s /= np.linalg.norm(s) + 1e-9
    mid = p + d * L * 0.4 + np.array([0, 0.06 * L, 0]); tip = p + d * L - np.array([0, 0.18 * L, 0])
    b.add([p, mid + s * w, tip, mid - s * w, mid + np.array([0, -0.25 * w, 0])], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], color)


def plant(b, x, z, s):
    """the leafy bamboo: thin canes, each with arching twigs of long narrow leaves"""
    y0 = ground(x, z) - 0.6
    for c in range(9):
        a = rng.uniform(0, 2 * np.pi); R = rng.uniform(0.3, 2.6) * s; H = rng.uniform(19, 36) * s if c < 7 else rng.uniform(7, 12) * s
        foot = np.array([x + R * np.cos(a), y0, z + R * np.sin(a)]); lean = np.array([np.cos(a), 0, np.sin(a)]) * rng.uniform(1.0, 4.5) * s
        at = lambda t: foot + np.array([0, H * t, 0]) + lean * t ** 2
        tube(b, [at(t) for t in np.linspace(0, 1, 5)], np.linspace(0.34, 0.12, 5) * s, PAL['bamboo'], 5, cap=False)
        for t in np.arange(0.28 if c < 7 else 0.1, 1.01, 0.09 if c < 7 else 0.16):
            a2 = rng.uniform(0, 2 * np.pi); o = np.array([np.cos(a2), 0.55, np.sin(a2)]); L = rng.uniform(5.0, 8.6) * s * (1.1 - 0.45 * t)
            p0 = at(t); p1 = p0 + o * L * 0.5; p2 = p0 + o * L + np.array([0, -0.32 * L, 0])
            tube(b, [p0, p1, p2], [0.13 * s, 0.09 * s, 0.04 * s], PAL['leaf'], 3, cap=False)
            for q in np.linspace(0.3, 1, 6):
                p = (1 - q) ** 2 * p0 + 2 * q * (1 - q) * p1 + q * q * p2; side = 1 if int(q * 20) % 2 else -1
                d = o * 0.8 + side * np.cross(o, [0, 1, 0]) * 0.75 + np.array([0, -0.75, 0])
                blade(b, p, d, rng.uniform(3.4, 5.4) * s, 0.36 * s, PAL['leaf'] if rng.random() < .55 else PAL['leaf2'])


# ------------------------------------------------------------------ the village
def thatch_cone(b, c, y0, y1, r, tiers=5, n=40):
    """a round thatched roof in overlapping tiers, each with a ragged edge"""
    for k in range(tiers):
        t0, t1 = k / tiers, (k + 1) / tiers; rr = lambda t: r * (1 - t) ** 0.96 + 0.5
        A = np.linspace(0, 2 * np.pi, n, endpoint=False); V = []; F = []
        rag = rng.uniform(-0.035, 0.03, n) * r * (1 if k == 0 else 0.55)
        for ring in range(3):
            for i, a in enumerate(A):
                if ring == 0: R, y = rr(t0) + 0.35 + rag[i], y0 + (y1 - y0) * t0 - 0.35 - rag[i] * 0.9
                elif ring == 1: R, y = rr(t0 + 0.02) + 0.25, y0 + (y1 - y0) * (t0 + 0.02) + 0.75
                else: R, y = (rr(min(1, t1 + 0.01)) if k < tiers - 1 else 0.02), y0 + (y1 - y0) * min(1, t1 + 0.01) + (0.2 if k < tiers - 1 else 0.6)
                V.append((c[0] + R * np.cos(a), y, c[1] + R * np.sin(a)))
        lo, up = [], []
        for ring in range(2):
            for i in range(n):
                q = (i + 1) % n; A_, B_, C_, D_ = ring * n + i, ring * n + q, (ring + 1) * n + i, (ring + 1) * n + q
                (lo if ring == 0 else up).extend([(A_, C_, D_), (A_, D_, B_)])
        b.add(V, lo, PAL['thatch2'], kind=THATCH); b.add(V, up, PAL['thatch'], kind=THATCH)
    lathe(b, (c[0], y0 + 0.4, c[1]), [(r, 0), (r * 0.5, (y1 - y0) * 0.45), (0.05, (y1 - y0) * 0.85)], PAL['thatch2'], n, THATCH)   # underside


def post(b, x, z, y0, y1, r, color, kind=WOOD):
    """a rough round post, a little crooked"""
    ys = np.linspace(y0, y1, 6); j = rng.normal(0, r * 0.12, (6, 2)); tube(b, [(x + a, y, z + c) for y, (a, c) in zip(ys, j)], r * rng.uniform(0.9, 1.1, 6), color, 8, kind + TURNED if kind == WOOD else kind)


def build_hut(b, h):
    (x, z), r = h['c'], h['r']; d0, d1 = np.radians(h['door']); y0 = min(ground(x + r * np.cos(a), z + r * np.sin(a)) for a in np.linspace(0, 6, 12)) - 1
    y0 = min(y0, 0.0) - 0.5
    lathe(b, (x, 0, z), [(r + 0.7, y0), (r + 0.4, 2), (r, 8), (r - 0.2, 16), (r, 25)], PAL['clay'], 44, PLAIN, d1, d0 + 2 * np.pi)
    lathe(b, (x, 0, z), [(r - 2.0, y0), (r - 2.0, 25)], PAL['claydark'], 40, PLAIN, d1, d0 + 2 * np.pi)
    lathe(b, (x, 0, z), [(0.01, 0.15), (r - 1.5, 0.15)], PAL['claydark'], 24)
    for a in (d0, d1):                                   # the cut ends of the wall, and a post by each
        o = np.array([np.cos(a), np.sin(a)]); q = [(x + o[0] * k, y, z + o[1] * k) for k, y in ((r - 2, y0), (r + .5, y0), (r + .1, 25), (r - 2, 25))]
        quad(b, q, PAL['clay'])
        post(b, x + o[0] * (r + 0.2), z + o[1] * (r + 0.2), ground(x + o[0] * r, z + o[1] * r) - 1, 24.5, 1.7, PAL['clay'], PLAIN)
    thatch_cone(b, (x, z), 21.0, 42.3, 30.6)


def build_longhouse(b, pics):
    H, D = LH['half'], LH['depth']; U = lh(1, 0, 0) - lh(0, 0, 0); W = lh(0, 0, 1) - lh(0, 0, 0); yaw = np.arctan2(-U[2], U[0])
    box = lambda u0, u1, y0, y1, w0, w1, color, kind=PLAIN, r=0.3: block(b, (lh((u0 + u1) / 2, y0, (w0 + w1) / 2)), (abs(u1 - u0), y1 - y0, abs(w1 - w0)), color, yaw, r, kind)
    clay, wood = PAL['clay'], PAL['wood']
    # the clay ground floor, a doorway in the front and a small door in the left side
    dl, dr, dh = -6.7, 6.7, 24.0
    for u0, u1, y0, y1 in ((-H, dl, -2, 26), (dr, H, -2, 26), (dl, dr, dh, 26)): box(u0, u1, y0, y1, 0, 3, clay)
    for s in (-1, 1): box(s * H - s * 3, s * H, -2, 26, 3, D, clay) if s > 0 else [box(-H, -H + 3, *q, clay) for q in ((-2, 26, 3, 12), (17, 26, 12, 21), (-2, 26, 21, D))]
    box(-H, H, -2, 26, D - 3, D, clay); box(-H + 3, H - 3, 0.1, 0.4, 3, D - 3, PAL['claydark'])
    box(-H + 3, H - 3, 0, 25, 30, 31, PAL['dark'])
    for u in (dl, dr): box(u - 1.1, u + 1.1, 0, dh + 1, -0.8, 1, PAL['woodlt'], WOOD + TURNED)
    box(dl - 2, dr + 2, dh, dh + 1.8, -0.9, 1, PAL['woodlt'], WOOD)
    # the balcony floor on log ends, its rail and painted panels
    box(-H - 1.5, H + 1.5, 26, 27.6, -3.5, D + 2, wood, WOOD)
    for u in np.linspace(-H + 2, H - 2, 9): tube(b, [lh(u, 25.4, -5.2), lh(u, 25.4, 6)], [1.1, 1.1], PAL['woodlt'], 9)
    for w in np.linspace(3, D - 3, 9):
        for s in (-1, 1): tube(b, [lh(s * (H + 4), 25.4, w), lh(s * (H - 4), 25.4, w)], [1.1, 1.1], PAL['woodlt'], 9)
    fr = np.linspace(-H, H, 7); sd = np.linspace(0, D, 7); PV, PF, PUV = [], [], []
    def panel(p0, p1):
        k = len(PV); PV.extend([p0 + [0, 28.6, 0], p1 + [0, 28.6, 0], p1 + [0, 36.0, 0], p0 + [0, 36.0, 0]]); PUV.extend([(0, 0), (1, 0), (1, 1), (0, 1)]); PF.extend([(k, k + 1, k + 2), (k, k + 2, k + 3)])
    for u in fr: post(b, *lh(u, 0, -1.5)[[0, 2]], 26, 53, 1.45, wood)
    for w in sd[1:]:
        for s in (-1, 1): post(b, *lh(s * (H + .5), 0, w)[[0, 2]], 26, 48, 1.45, wood)
    for a, c in zip(fr[:-1], fr[1:]): panel(lh(a, 0, -0.9), lh(c, 0, -0.9))
    for a, c in zip(sd[:-1], sd[1:]):
        panel(lh(-H - .2, 0, c), lh(-H - .2, 0, a)); panel(lh(H + .2, 0, a), lh(H + .2, 0, c))
    for y in (27.9, 36.8):
        tube(b, [lh(-H - 4, y, -1.7), lh(H + 4, y, -1.7)], [.75, .75], PAL['woodlt'], 7)
        for s in (-1, 1): tube(b, [lh(s * (H + .7), y, -4), lh(s * (H + .7), y, D + 3)], [.75, .75], PAL['woodlt'], 7)
    pics['textured_panels'] = textured(PV, PF, PUV, 'panel')
    # upstairs: a painted wall set back from the rail, dark along the sides
    for s in (-1, 1): box(s * (H - 9), s * (H - 9.6), 27.6, 52, 13, D - 6, PAL['claydark'])
    k = 30.0; uv0, uv1 = 0.17, 0.83
    pics['textured_backwall'] = textured([lh(-H + 9, 27.6, 13), lh(H - 9, 27.6, 13), lh(H - 9, 55, 13), lh(-H + 9, 55, 13)], [(0, 1, 2), (0, 2, 3)], [(uv0, .05), (uv1, .05), (uv1 - .12, .42), (uv0 + .12, .42)], 'gable')
    # the roof: two long slopes sagging a little along the ridge, ragged at the eaves
    E, EY, AY = 50.0, 47.0, 104.5; nw = 15; ws = np.linspace(-4.5, D + 5, nw); ns = 7
    sag = lambda w: -7.0 * np.sin(np.pi * np.clip((w + 4.5) / (D + 9.5), 0, 1))
    for s in (-1, 1):
        for lift, col in ((0.0, PAL['thatch2']), (1.9, PAL['thatch'])):
            V, F = [], []
            for i, t in enumerate(np.linspace(0, 1, ns)):
                for w in ws:
                    rag = rng.uniform(-1.3, 1.3) if i == 0 else 0
                    V.append(lh(s * (E * (1 - t) + 0.2 * t + 2.0 * np.sin(np.pi * t) * -1 + (rag + lift * .4) * (i == 0)), EY + (AY - EY) * t + sag(w) * t + lift - (1.2 + rag if i == 0 and lift else 0), w))
            for i in range(ns - 1):
                for j in range(nw - 1):
                    A, B, C_, D_ = i * nw + j, i * nw + j + 1, (i + 1) * nw + j, (i + 1) * nw + j + 1; F += [(A, B, D_), (A, D_, C_)]
            b.add(V, F, col, kind=THATCH)
        for w in (ws[0], ws[-1]):                     # the thick edge at each end
            for t0, t1 in zip(np.linspace(0, 1, 9)[:-1], np.linspace(0, 1, 9)[1:]):
                e = lambda t, l: lh(s * (E * (1 - t) + 0.2 * t - 2.0 * np.sin(np.pi * t)), EY + (AY - EY) * t + l, w)
                quad(b, [e(t0, -.3), e(t1, -.3), e(t1, 2.0), e(t0, 2.0)], PAL['thatch'], CARPET)
                tube(b, [e(t0, .8), e(t1, .8)], [1.1, 1.1], PAL['thatch'], 6, THATCH, cap=False)
    tube(b, [lh(0, AY + .5 + sag(w), w) for w in ws], [1.6] * nw, PAL['thatch2'], 7, THATCH)
    for w, d in ((ws[0], -4), (ws[-1], 4)):            # the ridge pole's horns
        tube(b, [lh(0, AY, w), lh(-.6, AY + 3, w + d * .5), lh(-1.5, AY + 7, w + d)], [1.2, .8, .25], PAL['thatch'], 6)
    # the gable: painted boards, a thatch cap above them and a skirt below
    g0, g1, gy0, gy1, gw = LH['gable']; top = 1.0
    px = lambda y: 44.0 * (AY - y) / (AY - 52.0)
    V = [lh(-px(54), 54, gw), lh(px(54), 54, gw), lh(px(101.5), 101.5, gw), lh(-px(101.5), 101.5, gw)]
    uv = [((u - g0) / (g1 - g0), (y - gy0) / (gy1 - gy0)) for u, y in ((-px(54) * .93, 54.5), (px(54) * .93, 54.5), (px(101.5), 101.5), (-px(101.5), 101.5))]
    # (cut into rows, so the picture isn't skewed across the two triangles)
    TV, TF, TU = [], [], []
    for y in np.linspace(54, 103, 13):
        for s in (-1, 1): TV.append(lh(s * px(y), y, gw)); TU.append(((s * px(y) * .93 - g0) / (g1 - g0), (y - gy0) / (gy1 - gy0)))
    for i in range(12): k = 2 * i; TF += [(k, k + 1, k + 3), (k, k + 3, k + 2)]
    pics['textured_gable'] = textured(TV, TF, TU, 'gable')
    quad(b, [lh(-px(54), 50, D + 2), lh(px(54), 50, D + 2), lh(0, AY, D + 2), lh(0, AY, D + 2)], PAL['claydark'])
    n = 30; us = np.linspace(-46, 46, n); V = [lh(u * .96, 55.2, gw - .6) for u in us] + [lh(u, 48.6 + rng.uniform(-.8, .8), gw - 6.5) for u in us]; F = []
    for i in range(n - 1): F += [(i, i + n, i + n + 1), (i, i + n + 1, i + 1)]
    b.add(V, F, PAL['thatch'], kind=THATCH)
    # the little porch roof over the door, on two long posts
    n = 14; us = np.linspace(-15, 15, n); V = [lh(u * .9, 50, -3) for u in us] + [lh(u, 43.5 + rng.uniform(-.7, .7), -15) for u in us]; F = []
    for i in range(n - 1): F += [(i, i + n, i + n + 1), (i, i + n + 1, i + 1)]
    b.add(V, F, PAL['thatch'], kind=THATCH); b.add(np.array(V) - [0, .8, 0], F, PAL['thatch2'], kind=THATCH)
    for u in (-9, 9): post(b, *lh(u, 0, -13)[[0, 2]], -1, 45, 1.1, wood)
    tube(b, [lh(-15, 43.2, -13), lh(15, 43.2, -13)], [.9, .9], wood, 7)


def build_village(b, pics):
    for h in HUTS: build_hut(b, h)
    build_longhouse(b, pics)
    for w in WALLS:                                    # the clay walls either side of the gate
        pts = np.array([(x, z) for x, z, _ in w]); hs = [h for *_, h in w]; fine, hh = [], []
        for (p, q, h0, h1) in zip(pts[:-1], pts[1:], hs[:-1], hs[1:]):
            for t in np.linspace(0, 1, 5)[:-1]: fine.append(p + (q - p) * t); hh.append(h0 + (h1 - h0) * (t * t * (3 - 2 * t)))
        fine.append(pts[-1]); hh.append(hs[-1]); P = np.array(fine); T_ = np.gradient(P, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; N_ = np.c_[-T_[:, 1], T_[:, 0]]
        prof = [(-2.9, 0), (-2.5, .6), (-1.9, .94), (0, 1), (1.9, .94), (2.5, .6), (2.9, 0)]; V, F = [], []; m = len(prof)
        for p, nn, h in zip(P, N_, hh): V += [(p[0] + nn[0] * o, -1.5 + (h + 1.5) * f, p[1] + nn[1] * o) for o, f in prof]
        for i in range(len(P) - 1):
            for k in range(m - 1): A = i * m + k; F += [(A, A + 1, A + m + 1), (A, A + m + 1, A + m)]
        for i in (0, len(P) - 1): F += [(i * m, i * m + k, i * m + k + 1) for k in range(1, m - 1)]
        b.add(V, F, PAL['clay'])
    for p0, p1, p2 in TUSKS:                           # bent through the three measured points, thinning to the tip
        p0, p1, p2 = (np.array(p, float) for p in (p0, p1, p2)); c = (p1 - .25 * p0 - .25 * p2) * 2; P = bezier(p0 - [0, 1.0, 0], c, p2, 15)
        tube(b, P, np.linspace(2.35, 0.3, 15) ** 1.0, PAL['tusk'], 12)
    # shields: shallow ovals leaning on the walls
    V, F, UV = [], [], []
    for o, u, v, _ in SHIELDS.values():
        o, u, v = (np.array(x, float) for x in (o, u, v)); nrm = np.cross(u, v); nrm /= np.linalg.norm(nrm); nrm *= np.sign(nrm[2]); c = o + u / 2 + v / 2; k = len(V); n = 24
        V.append(c + nrm * 2.0); UV.append((.5, .5))
        for rr, lift in ((.6, 1.6), (1, .5)):
            for a in np.linspace(0, 2 * np.pi, n, endpoint=False): V.append(c + u * .42 * rr * np.cos(a) + v * .49 * rr * np.sin(a) + nrm * lift); UV.append((.5 + .46 * rr * np.cos(a), .5 + .48 * rr * np.sin(a)))
        for i in range(n): q = (i + 1) % n; F += [(k, k + 1 + i, k + 1 + q), (k + 1 + i, k + 1 + n + i, k + 1 + n + q), (k + 1 + i, k + 1 + n + q, k + 1 + q)]
    pics['textured_shields'] = textured(V, F, UV, 'shield')
    for (x, z), (c1, c2) in zip(DRUMS, (((214, 210, 196), (40, 36, 34)), ((206, 202, 190), (30, 26, 26)))):
        y = ground(x, z); lathe(b, (x, y, z), [(2.3, -.3), (3.2, 2.2), (3.4, 4.2), (3.0, 6.0), (3.1, 6.6), (2.9, 6.9), (.01, 6.9)], [c1, c1, c1, (176, 52, 36), PAL['cane'], PAL['cane']], 18)
        for k in range(46):                            # its spots
            a, t = rng.uniform(0, 2 * np.pi), rng.uniform(.3, 5.2); r = np.interp(t, [-.3, 2.2, 4.2, 6], [2.3, 3.2, 3.4, 3.0]); o = np.array([np.cos(a), 0, np.sin(a)]); V_, F_ = disk((x + o[0] * r, y + t, z + o[2] * r), o, rng.uniform(.16, .36), 6, .05); b.add(V_, F_, c2)
    x, z = VASE; y = ground(x, z) + .3; k = .84
    lathe(b, (x, y, z), [(r * k, h * k) for r, h in ((.01, 0), (1.9, 0), (2.9, 1.6), (2.5, 3.2), (1.0, 5.2), (.85, 6.6), (1.25, 7.4), (.9, 7.3))], PAL['pot'], 18)
    for s in (-1, 1): tube(b, [(x + s * .9 * k, y + 6.6 * k, z), (x + s * 2.0 * k, y + 6.3 * k, z), (x + s * 2.1 * k, y + 5.2 * k, z), (x + s * 1.5 * k, y + 4.4 * k, z)], [.22] * 4, PAL['pot'], 6)
    lathe(b, (x + .2, y - .5, z - .6), [(2.6, 0), (4.4, 1.1), (4.2, 1.2), (2.5, .2)], PAL['basket'], 18, CARPET)


def umbrella(b, x, z, y=None, chairs=False):
    y = ground(x, z) if y is None else y
    P = [(x, y - .5 + 2.45 * k + d, z) for k in range(11) for d in (-.12, 0, .12)]; tube(b, P, [.72, .86, .72] * 11, PAL['cane'], 9)
    lathe(b, (x, y, z), [(.01, 7.0), (6.0, 7.0), (6.25, 7.3), (6.2, 7.7), (.01, 7.7)], PAL['woodlt'], 20, CARPET)
    thatch_cone(b, (x, z), y + 15.8, y + 23.4, 6.9, 4, 26)


def build_clearing(b, pics):
    for x, z in UMBRELLAS: umbrella(b, x, z)
    for x, z in STUMPS:
        y = ground(x, z); lathe(b, (x, y, z), [(2.5, -.5), (2.15, 1.5), (2.1, 5.0)], PAL['stump'], 11, WOOD + TURNED); lathe(b, (x, y, z), [(2.1, 5.0), (.01, 5.05)], PAL['stumptop'], 11, WOOD)
    o, u, v, _ = TOTEM; o, u, v = (np.array(x, float) for x in (o, u, v)); c = o + u / 2; y0 = ground(c[0], c[2]) - 1; R = 3.1; V, F, UV = [], [], []; n = 20
    face = np.arctan2(-148 - c[2], 250 - c[0])             # carved on the side toward camera 4
    for i, (h, r) in enumerate(((0, 1.0), (.25, 1.04), (.5, .98), (.75, 1.03), (.96, .95))):
        for k in range(n + 1): a = face + np.pi + 2 * np.pi * k / n; V.append((c[0] + R * r * np.cos(a), y0 + 32 * h, c[2] + R * r * np.sin(a))); UV.append((abs(1 - 2 * ((k / n * 1.0 + .25) % 1)) , h / .96))
    for i in range(4):
        for k in range(n): A = i * (n + 1) + k; F += [(A, A + 1, A + n + 2), (A, A + n + 2, A + n + 1)]
    pics['textured_totem'] = textured(V, F, UV, 'totem'); lathe(b, (c[0], y0, c[2]), [(R * .95, 30.7), (1.6, 32.4), (.01, 32.8)], half('#a8b850', (140, 156, 70)), n)
    for x in GATE['posts']: post(b, x, GATE['z'], ground(x, GATE['z']) - 1, GATE['y'][0] + .5, 2.1, PAL['gate'])
    x0, x1 = GATE['beam']; block(b, ((x0 + x1) / 2, GATE['y'][0], GATE['z']), (x1 - x0, GATE['y'][1] - GATE['y'][0], 4.0), PAL['gate'], 0, .6, WOOD, .15)


# ------------------------------------------------------------------ either side, more simply
def build_cantina(b):
    p, pd, gr = PAL['pink'], PAL['pinkdk'], PAL['green']
    box = lambda x0, x1, y0, y1, z0, z1, c, kind=PLAIN, r=.25: b.add_mesh(cbox(x0, x1, y0, y1, z0, z1, r), c, kind=kind)
    box(-57, 56, -1, .12, 3, 70, PAL['floor'], r=.02); box(52, 72, -1, .1, 20, 48, PAL['floor'], r=.02)
    # the hall: walls with arched windows on the court and a door between two columns, a low tiled roof
    prof = [(-35.5, -1), (41.5, -1), (41.5, 27), (3, 38), (-35.5, 27)]
    b.add_mesh(hull([(x, y, z) for x, y in prof for z in (2.5, -90)]), p)
    for s, xe in ((-1, -39), (1, 46)):
        for k in range(18):                                # rows of tiles, running down the slope
            z = 4.5 - 97 * (k + .5) / 18; q = lambda x, y, d: (x, y + d, z)
            tube(b, [(3, 38.6, z), (xe, 38.6 - 11.6 * abs(xe - 3) / 38.5, z)], [1.5, 1.7], PAL['tile'], 7)
        quad(b, [(3, 38.4, 5), (xe, 38.4 - 11.6 * abs(xe - 3) / 38.5, 5), (xe, 38.4 - 11.6 * abs(xe - 3) / 38.5, -93), (3, 38.4, -93)], PAL['tile'])
    def window(c, out, w=5.2, h=13, y=6):
        """a round-topped window in a green frame on the wall at c, facing out"""
        o = np.array(out, float); s = np.cross([0, 1, 0], o); arc = [(-w, y)] + [(w * np.cos(a), y + h - w + w * np.sin(a)) for a in np.linspace(np.pi, 0, 11)] + [(w, y)]
        for k, lift, col in ((1.0, .12, gr), (.84, .3, PAL['glass'])):
            V = [np.array(c, float) + s * (u * k) + np.array([0, y + h * .45 + (v - y - h * .45) * k, 0]) + o * lift for u, v in arc]; b.add(V, [(0, i, i + 1) for i in range(1, len(V) - 1)], col)
        for a, d in (((-w * .84, y + 7), (w * .84, y + 7)), ((0, y + 1), (0, y + h - 1))): tube(b, [np.array(c, float) + s * q[0] + [0, q[1], 0] + o * .4 for q in (a, d)], [.28, .28], gr, 5)
    for x in (-26, 31): window((x, 0, 2.5), (0, 0, 1)); box(x - 6, x + 6, 4, 6.2, 2.5, 5, PAL['fence'], WOOD)
    for z in (-12, -32, -52, -72): window((41.5, 0, z), (1, 0, 0))
    box(-7, 10, 0, 22, 2.2, 2.9, gr); box(-5.4, 8.4, 0, 20.5, 2.6, 3.2, PAL['dark'])
    V, F = [], []; lathe(b, (1.5, 20, 3), [(9, 0), (7.6, 4.2), (4.2, 6.9), (.01, 7.8)], PAL['column'], 12, PLAIN, 0, np.pi)
    for x in (-12.5, 14.9): lathe(b, (x, 0, 6.5), [(3.3, 0), (3.3, 2.5), (2.4, 4.5), (2.0, 6), (1.8, 28), (2.5, 29), (2.5, 30)], PAL['column'], 14)
    box(-20, 22, 30, 32.2, 2, 9.5, PAL['column'])
    # the bell tower and its dome
    box(-9, 13, 28, 46, -18, 3.2, p); box(-10.5, 14.5, 44, 46.8, -19.5, 4.7, gr); box(-7, 11, 46, 48.5, -16, 1.4, p); lathe(b, (2, 48, -7.3), [(9.6, 0), (9.0, 4), (6.9, 7.5), (3.6, 9.8), (.01, 10.6)], PAL['dome'], 18)
    lathe(b, (2, 58, -7.3), [(.9, 0), (.9, 1.5), (.01, 3)], gr, 8); window((2, 27, 3.2), (0, 0, 1), 3.0, 9, 5)
    # the courtyard wall with a cane fence along the top, and the arch
    for x0, x1, z0, z1 in ((-59, -55.5, 3, 72), (-59, 57, 69, 72), (53, 57, 53, 72), (40, 57, 3, 6), (53, 57, 3, 15)): 
        box(x0, x1, -1, 12, z0, z1, pd); cx = x1 - x0 > z1 - z0; L = max(x1 - x0, z1 - z0)
        for k in range(int(L / 1.25)):
            t = k * 1.25 + .6; h = 17 + rng.uniform(-.5, .5); q = (x0 + t, (z0 + z1) / 2) if cx else ((x0 + x1) / 2, z0 + t); block(b, (q[0], 11.5, q[1]), (1.15, h - 11.5, .5) if cx else (.5, h - 11.5, 1.15), PAL['fence'], 0, .08, WOOD + TURNED)
    V, F = [], []; n = 20; cz = 34
    A = np.linspace(0, np.pi, n); ring = lambda r, yb: [(cz + r, yb)] + [(cz + r * np.cos(a), 12 + (r * .93) * np.sin(a)) for a in A] + [(cz - r, yb)]
    o, i_ = ring(19, -1), ring(14.2, -1); m = len(o)
    for x in (52.5, 58.5): V += [(x, y, z) for z, y in o] + [(x, y, z) for z, y in i_]
    for k in range(m - 1):
        for a, c, d, e in ((k, k + 1, m + k + 1, m + k), (2 * m + k, 2 * m + k + 1, 3 * m + k + 1, 3 * m + k), (k, k + 1, 2 * m + k + 1, 2 * m + k), (m + k, m + k + 1, 3 * m + k + 1, 3 * m + k)): F += [(a, c, d), (a, d, e)]
    b.add(V, F, pd)
    for z in (17, 51):
        b.add_mesh(hull([(x, y, z + d) for d in (-2, 2) for x, y in ((58, -1), (58, 13), (72, 5), (72, -1))]), p); lathe(b, (75, ground(75, z), z), [(1.6, -.3), (2.8, 3), (2.6, 5), (1.3, 7.4), (1.8, 8.2)], [PAL['pot'] * .7, (40, 34, 30), PAL['pot'] * .7, PAL['pot'] * .7], 14)
    for x, z in ((-33, 36), (-5, 52), (35, 53)): umbrella(b, x, z, .1)


def build_ruins(b):
    for x0, x1, y0, y1, c in ((326, 372, -2, 24, 'stone'), (328, 374, 24, 48, 'stone2'), (378, 398, -2, 30, 'stone2'), (376, 396, 30, 50, 'stone'), (335, 396, 50, 71, 'stone'), (397, 429, 50, 69, 'stone'),
                              (366, 423, 71, 91, 'stone2'), (412, 462, -2, 22, 'stone'), (413, 457, 22, 45, 'stone2'), (414, 441, 45, 64, 'stone')):
        block(b, ((x0 + x1) / 2, y0, -118 + rng.uniform(-1, 1)), (x1 - x0, y1 - y0, 24), PAL[c], rng.uniform(-.03, .03), 1.5, HAMMERED, .45)
    for x, z, s in ((442, -91, 6), (450, -94, 8), (456, -88, 6), (449, -85, 7), (464, -90, 5)): block(b, (x, -.5, z), (s * 1.6, s * .6, s), PAL['stone'], rng.uniform(-1, 1), .4, HAMMERED, .25)
    # the carved figure standing in front
    lathe(b, (375, 0, -99), [(7.4, -1), (7.2, 10), (6.4, 12), (6.8, 26), (6.0, 29), (6.8, 33), (6.9, 47), (6.2, 49), (6.6, 56), (.01, 57)], PAL['statue'], 16, HAMMERED)
    d = np.array([-.55, 0, .83]); s = np.array([.83, 0, .55]); at = lambda u, y, w: np.array([375.0, y, -99]) + s * u + d * w
    for u in (-2.6, 2.6): V, F = disk(at(u, 42, 6.9), d, 1.3, 9); b.add(V, F, PAL['dark'])
    b.add_mesh(hull([at(u, y, w) for u, y, w in ((-1.5, 36.5, 6.6), (1.5, 36.5, 6.6), (0, 36.5, 8.4), (-.6, 42, 6.6), (.6, 42, 6.6))]), PAL['statue'], kind=HAMMERED); b.add_mesh(hull([at(u, y, w) for u in (-3, 3) for y in (33.4, 35) for w in (6, 7.5)]), PAL['dark'])
    W = [(478, -345), (512, -235), (535, -152), (552, -100), (567, -56), (583, -5)]
    for p, q in zip(W[:-1], W[1:]):
        p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p); c = (p + q) / 2; block(b, (c[0], -2, c[1]), (L + 2, 35, 9), PAL['rubble'], np.arctan2(-(q - p)[1], (q - p)[0]), .8, HAMMERED, .3)
    for (x0, x1, z0, z1, y0, y1) in ((690, 764, -262, -172, -5, 76), (690, 742, -262, -172, 76, 112), (686, 746, -266, -168, 112, 118), (686, 768, -266, -168, 72, 78)): b.add_mesh(cbox(x0, x1, y0, y1, z0, z1, 1.0), PAL['stone2'], kind=HAMMERED)


def weld(m):
    """share the corners that are the same in every way (place, normal, color): half the file"""
    N = np.round(m.vertex_normals, 2); key = np.c_[np.round(m.vertices, 3), N, m.visual.vertex_colors]
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    w = trimesh.Trimesh(m.vertices[first], inv.ravel()[m.faces], vertex_normals=m.vertex_normals[first], process=False)
    w.visual = trimesh.visual.ColorVisuals(w, vertex_colors=m.visual.vertex_colors[first]); return w


def build(out):
    scene = trimesh.Scene(); pics = {}; parts = dict(village=Builder(), clearing=Builder(), bamboo=Builder(), cantina=Builder(), ruins=Builder(), outside=Builder())
    build_village(parts['village'], pics); build_clearing(parts['clearing'], pics)
    for f, t, r in POLES: pole(parts['bamboo'], f, t, r)
    for p in PLANTS: plant(parts['bamboo'], *p)
    build_cantina(parts['cantina']); build_ruins(parts['ruins']); build_mountains(parts['outside'])
    total = 0
    for n, b in parts.items():
        for k, m in b.meshes().items():
            nm = n if k == 'lit' else n + '_' + k; scene.add_geometry(weld(m), geom_name=nm, node_name=nm); total += len(m.faces); print('%-14s %6d triangles' % (nm, len(m.faces)))
    g = build_ground(); scene.add_geometry(g, geom_name='room_ground', node_name='room_ground'); total += len(g.faces)
    for n, m in pics.items(): scene.add_geometry(m, geom_name=n, node_name=n); total += len(m.faces)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); scene.export(out)
    print('wrote', out, '%.2f MB' % (os.path.getsize(out) / 1e6), 'triangles', total)


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'out', 'toon.glb'))
