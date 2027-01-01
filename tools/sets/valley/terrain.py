"""Measure the valley's ground from the 26 camera views.

    python valley/terrain.py            -> valley/data/ground.npz

ground.npz: a height grid (x, z every STEP units) and how grassy each spot is (0 dirt, 1 grass).
Spots no camera sees are filled in smoothly from the ones around them."""
import sys, os
import numpy as np
from scipy import ndimage
from scipy.interpolate import griddata
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
from cloud import clouds  # noqa: E402

X0, X1, Z0, Z1, STEP = -160, 560, -500, 230, 5
# things standing on the ground, not ground: x, z, radius
THINGS = [(97, -277, 32), (232, -256, 32), (235, -114, 9), (235, -78, 9), (126, -254, 5), (204, -237, 6),
          (239, -95, 5), (255, -80, 5)]
BOXES = [(-62, 62, -5, 75), (-10, 52, -95, 2), (325, 470, -135, -100), (222, 274, 64, 72)]


def load():
    vs, cl = clouds(3, 1)
    P = []; N = []; C = []; V = []
    for c in cl:
        ok = ~c['hole'] & ~c['edge'] & np.isfinite(c['d']) & (c['d'] < 4000)
        P.append(c['P'][ok]); N.append(c['n'][ok]); C.append(c['rgb'][ok]); V.append(np.full(ok.sum(), c['view']))
    return [np.concatenate(a) for a in (P, N, C, V)]


def ground(P, N, C):
    ok = (N[:, 1] > 0.72) & (P[:, 1] < 24) & (P[:, 1] > -2)
    P, C = P[ok], C[ok].astype(float)
    for x, z, r in THINGS: k = np.hypot(P[:, 0] - x, P[:, 2] - z) > r; P, C = P[k], C[k]
    for a, b, c, d in BOXES: k = ~((P[:, 0] > a) & (P[:, 0] < b) & (P[:, 2] > c) & (P[:, 2] < d)); P, C = P[k], C[k]
    nx, nz = (X1 - X0) // STEP + 1, (Z1 - Z0) // STEP + 1
    i = np.round((P[:, 0] - X0) / STEP).astype(int); j = np.round((P[:, 2] - Z0) / STEP).astype(int)
    k = (i >= 0) & (i < nx) & (j >= 0) & (j < nz); i, j, P, C = i[k], j[k], P[k], C[k]
    cell = i * nz + j; o = np.argsort(cell, kind='stable'); cell = cell[o]; y = P[o, 1]; C = C[o]
    H = np.full((nx, nz), np.nan); G = np.full((nx, nz), np.nan)
    # grass is greener than it is red; dirt is the other way around
    for ids in np.split(np.arange(len(cell)), np.flatnonzero(np.diff(cell)) + 1):
        if len(ids) < 3: continue
        a = divmod(cell[ids[0]], nz); H[a] = np.percentile(y[ids], 35)
        c = C[ids].mean(0); G[a] = np.clip(((c[1] - c[0]) / (c.max() + 4) + 0.02) / 0.07, 0, 1)   # (the mean undoes the palette's dither)
    known = ~np.isnan(H)
    # cells well above all their neighbors are bits of things
    med = ndimage.generic_filter(np.where(known, H, np.nan), np.nanmedian, size=5, mode='nearest')
    H[known & (H > med + 4)] = np.nan; known = ~np.isnan(H)
    pts = np.argwhere(known); gi = np.stack(np.mgrid[0:nx, 0:nz], -1).reshape(-1, 2)
    fill = griddata(pts, H[known], gi, method='linear').reshape(nx, nz)
    near = griddata(pts, H[known], gi, method='nearest').reshape(nx, nz)
    fill = np.where(np.isnan(fill), near, fill)
    smooth = ndimage.gaussian_filter(fill, 2.0)
    out = np.where(known, H, smooth)
    out = ndimage.gaussian_filter(out, 0.55)
    gf = griddata(pts, G[known], gi, method='nearest').reshape(nx, nz)
    gf = ndimage.gaussian_filter(ndimage.median_filter(gf, 3), 0.6)
    return out, gf, known


if __name__ == '__main__':
    P, N, C, V = load()
    H, G, known = ground(P, N, C)
    os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
    np.savez_compressed(os.path.join(HERE, 'data', 'ground.npz'), H=H.astype(np.float32), G=G.astype(np.float32), known=known, x0=X0, z0=Z0, step=STEP)
    print('ground', H.shape, 'known %.0f%%' % (100 * known.mean()), 'height', H.min().round(1), H.max().round(1))
