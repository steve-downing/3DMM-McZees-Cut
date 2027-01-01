"""Cut the hut's painted parts out of the 1995 pictures, straightened, as textures:
hut/data/*.png. STYLE.md: pictures stay pictures.

    python hut/pictures.py"""
import sys, os
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib')); sys.path.insert(0, HERE)
from bkgd import Bkgd  # noqa: E402
from layout import world  # noqa: E402

VS = None


def sample(k, L):
    """the 1995 picture of camera k, seen at the hut's own points L (h, w, 3)"""
    global VS
    if VS is None: VS = Bkgd().views(4)
    v = VS[k]; rgb = v['rgb'].astype(float); h, w = rgb.shape[:2]
    p = (world(L) - v['mat'][3]) @ np.linalg.inv(v['mat'][:3]); f = (h / 2) / np.tan(v['fov'] / 2)
    x = p[..., 0] / -p[..., 2] * f + w / 2 - 0.5; y = -p[..., 1] / -p[..., 2] * f + h / 2 - 0.5
    return np.stack([map_coordinates(rgb[..., c], [y, x], order=1, mode='nearest') for c in range(3)], -1), (x > 2) & (x < w - 3) & (y > 2) & (y < h - 3)


def sheet(o, u, v, w, h):
    """points over the rectangle o + s u + t v (t from the top down)"""
    s, t = np.meshgrid((np.arange(w) + .5) / w, 1 - (np.arange(h) + .5) / h)
    return np.asarray(o, float) + s[..., None] * np.asarray(u, float) + t[..., None] * np.asarray(v, float)


def soften(a, s=0.8):
    """undo the 1995 palette dither a little"""
    return np.stack([gaussian_filter(a[..., c], s) for c in range(a.shape[2])], -1)


def save(name, a, mode='RGB'):
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), mode).save(os.path.join(HERE, 'data', name + '.png')); print(name, a.shape)


def floor_points(rect, s, y0, y1):
    """every camera's pixels of the floor (or what lies on it), averaged over a grid of s per unit"""
    from cloud import clouds
    from layout import local
    x0, z0, x1, z1 = rect; W, H = int((x1 - x0) * s), int((z1 - z0) * s); S = np.zeros((H, W, 3)); n = np.zeros((H, W))
    for c in clouds(4, 1)[1]:
        L = local(c['P']); k = (L[:, 1] > y0) & (L[:, 1] < y1) & (c['n'][:, 1] > 0.8) & (L[:, 0] > x0) & (L[:, 0] < x1) & (L[:, 2] > z0) & (L[:, 2] < z1)
        u = ((L[k, 0] - x0) * s).astype(int); v = ((L[k, 2] - z0) * s).astype(int); g = (u < W) & (v < H); col = c['rgb'][k][g].astype(float)
        wt = 1 / np.maximum(c['d'][k][g], 5) ** 2 * 400        # nearer cameras say more
        for i in range(3): np.add.at(S[..., i], (v[g], u[g]), col[:, i] * wt)
        np.add.at(n, (v[g], u[g]), wt)
    return S, n


def fill(S, n, s=1.0):
    """average, with gaps closed from their surroundings"""
    out = S / np.maximum(n, 1e-9)[..., None]; have = n > 0
    for sig in (0.7, 1.5, 3, 6, 12, 25):
        if have.all(): break
        w = gaussian_filter(have.astype(float), sig); f = np.stack([gaussian_filter(out[..., i] * have, sig) for i in range(3)], -1) / np.maximum(w, 1e-9)[..., None]
        new = ~have & (w > 0.02); out[new] = f[new]; have |= new
    return out


def flatten(a, sig, mask=None, amount=1.0):
    """take out the sunlight and shadow: divide by the local brightness"""
    m = np.ones(a.shape[:2]) if mask is None else mask.astype(float); L = a.mean(-1)
    lo = gaussian_filter(L * m, sig) / np.maximum(gaussian_filter(m, sig), 1e-3); return a * ((np.median(L[m > 0]) / np.maximum(lo, 6)) ** amount)[..., None]


def rug():
    """the zebra skin: its outline from the depth (it lies 0.13 above the floor), its picture from every camera"""
    import json
    from skimage import measure, morphology
    R = (-18, -20, 18, 21); s = 14
    S, n = floor_points(R, s, 0.045, 0.6); F, nf = floor_points(R, s, -0.02, 0.03)
    sm = lambda a: gaussian_filter((a > 0).astype(float), 3)
    inside = (sm(n) > sm(nf)) & (sm(n) > 0.04)
    yy, xx = np.mgrid[0:n.shape[0], 0:n.shape[1]]; inside |= np.hypot(xx / s + R[0] - 0.65, yy / s + R[1] - 2.67) < 4.5      # under the pedestal
    inside = morphology.closing(morphology.opening(inside, morphology.disk(3)), morphology.disk(12)); lab = measure.label(inside); inside = lab == np.argmax(np.bincount(lab[lab > 0]))
    from scipy.ndimage import binary_fill_holes
    inside = binary_fill_holes(inside)
    c = max(measure.find_contours(np.pad(gaussian_filter(inside.astype(float), 2), 1), 0.5), key=len) - 1
    c = measure.approximate_polygon(c, 1.6); pts = [[round(float(p[1] / s + R[0]), 2), round(float(p[0] / s + R[1]), 2)] for p in c[:-1]]
    json.dump(dict(rect=R, outline=pts), open(os.path.join(HERE, 'data', 'rug.json'), 'w')); print('rug outline', len(pts))
    a = fill(S, n * (n > 0)); a = flatten(a, 40, inside, 0.7); a = a * 0.6 + a.mean(-1, keepdims=True) * 0.4; save('rug', soften(a, 0.9) * 1.25)


def noise(shape, cell, rng):
    """smooth value noise that tiles both ways"""
    h, w = shape; cy, cx = (cell, cell) if np.isscalar(cell) else cell; g = rng.random((h // cy, w // cx)); g = np.tile(g, (3, 3))
    im = Image.fromarray((g * 255).astype(np.uint8)).resize((w * 3, h * 3), Image.BICUBIC); return np.asarray(im).astype(float)[h:2 * h, w:2 * w] / 255


def floor(S=896):
    """the woven brick floor, drawn to the 1995 picture's plan (averaged from every camera): cells 3.5 units square
    between long dark joints that run with z, by turns a pair of bricks along z and a pair across. It tiles
    both ways, 28 units (8 cells) square."""
    rng = np.random.default_rng(9); n = 8; c = S // n; img = np.zeros((S, S, 3)); base = np.array([108, 86, 84], float)
    yy, xx = np.mgrid[0:c, 0:c].astype(float)
    for i in range(n):
        for j in range(n):
            along = (i + j) % 2 == 0; a = xx if along else yy
            which = (a >= c / 2).astype(int); d = np.minimum(a % (c / 2), c / 2 - a % (c / 2)); ends = np.minimum(yy, c - 1 - yy) if along else np.full((c, c), 99.0)
            sh = np.stack([rng.uniform(0.92, 1.08) * np.array([1 + rng.uniform(-.05, .05), 1, 1 + rng.uniform(-.05, .05)]) for _ in range(2)])[which]
            joint = 1 - (0.42 if along else 0.16) * np.exp(-(d / 2.2) ** 2) - 0.13 * np.exp(-(ends / 2.0) ** 2); long_ = 1 - 0.5 * np.exp(-(np.minimum(xx, c - 1 - xx) / 2.4) ** 2)
            img[i * c:(i + 1) * c, j * c:(j + 1) * c] = base * sh * (joint * long_)[..., None]
    m = 0.5 * noise((S, S), 112, rng) + 0.3 * noise((S, S), 28, rng) + 0.2 * noise((S, S), 7, rng); save('floor', soften(img * (0.72 + 0.56 * m)[..., None], 0.8))


def plaster(S=768):
    """the mud walls, drawn: ochre, rippled across by the hands that laid it, with the branching dark cracks of
    the 1995 picture. It tiles both ways, 20 units square."""
    from PIL import ImageDraw, ImageFilter
    rng = np.random.default_rng(5); m = 0.5 * noise((S, S), 96, rng) + 0.3 * noise((S, S), 32, rng) + 0.2 * noise((S, S), 8, rng)
    rip = noise((S, S), (6, 48), rng); rip = rip - np.roll(rip, 3, 0)
    img = np.array([196, 160, 112], float) * (0.78 + 0.42 * m + 0.2 * rip)[..., None]
    layer = Image.new('L', (S * 3, S * 3), 0); d = ImageDraw.Draw(layer)
    def crack(x, y, a, n, w):
        for _ in range(n):
            a += rng.uniform(-0.55, 0.55); L = rng.uniform(8, 20); q = (x + L * np.cos(a), y + L * np.sin(a))
            for i in range(-1, 2):
                for j in range(-1, 2): d.line([(x + S + i * S, y + S + j * S), (q[0] + S + i * S, q[1] + S + j * S)], fill=int(90 + 110 * min(w / 4, 1)), width=max(1, int(round(w * rng.uniform(0.6, 1.3)))))
            x, y = q
            if w > 1.5 and rng.random() < 0.3: crack(x, y, a + rng.choice([-1, 1]) * rng.uniform(0.6, 1.3), n // 2, w * 0.55)
            w *= 0.97
    for _ in range(34): crack(rng.uniform(0, S), rng.uniform(0, S), rng.uniform(0, 6.28), rng.integers(7, 15), rng.uniform(3, 6.5))
    c = np.asarray(layer.filter(ImageFilter.GaussianBlur(1.1))).astype(float)[S:2 * S, S:2 * S] / 255; lip = np.clip(np.roll(c, -3, 0) - c, 0, 1)
    save('plaster', img * (1 - 0.6 * c)[..., None] * (1 + 0.5 * lip)[..., None])


if __name__ == '__main__':
    from layout import MAP, MASKS, BOARD, board_x, desk_y, mask_point
    os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
    save('portrait', soften(sample(10, sheet((21.35, 15.75, 40), (-6.2, 0, 0), (0, 7.75, 0), 256, 320))[0]) * 1.25)
    save('frieze', soften(sample(0, sheet((1.8, 24.25, 39.9), (-10.5, 0, 0), (0, 3.5, 0), 420, 140))[0], 1.2) * 1.7)
    save('attic', soften(sample(13, sheet((-43.6, 37.9, -23.2), (0, 0, -14), (0, 3.2, 0), 448, 102))[0]) * 1.7)
    s, t = np.meshgrid((np.arange(200) + .5) / 200, 1 - (np.arange(675) + .5) / 675); z = BOARD['z0'] + s * (BOARD['z1'] - BOARD['z0']); y = t * BOARD['y1']
    save('board', soften(sample(9, np.stack([board_x(y, z), y, z], -1))[0]) * 1.5)
    s, t = np.meshgrid((np.arange(280) + .5) / 280, (np.arange(320) + .5) / 320); x = MAP['x1'] - t * (MAP['x1'] - MAP['x0']); z = MAP['z0'] + s * (MAP['z1'] - MAP['z0'])
    save('map', soften(sample(9, np.stack([x, desk_y(x) + 0.05, z], -1))[0]) * 1.5)
    for (n, m), cam in zip(MASKS.items(), (13, 1)):
        s, t = np.meshgrid(np.linspace(-1, 1, 256), np.linspace(1, -1, 384)); r = np.maximum(np.hypot(s, t) / 0.97, 1); save(n, soften(sample(cam, mask_point(m, s / r, t / r))[0]) * 1.6)
    plaster(); floor(); rug()
