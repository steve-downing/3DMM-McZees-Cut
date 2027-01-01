"""Cut the valley's painted parts (gable, balcony panels, shields, totem, drum) out of the
1995 pictures, straightened, as textures: valley/data/*.png. STYLE.md: pictures stay pictures.

    python valley/pictures.py"""
import sys, os
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib')); sys.path.insert(0, HERE)
from bkgd import Bkgd  # noqa: E402
from layout import LH, lh, SHIELDS, TOTEM, FRIEZE  # noqa: E402

VS = None


def sample(k, W):
    """the 1995 picture of camera k, seen at world points W (h, w, 3)"""
    global VS
    if VS is None: VS = Bkgd().views(3)
    v = VS[k]; rgb = v['rgb'].astype(float); h, w = rgb.shape[:2]
    p = (W - v['mat'][3]) @ np.linalg.inv(v['mat'][:3]); f = (h / 2) / np.tan(v['fov'] / 2)
    x = p[..., 0] / -p[..., 2] * f + w / 2 - 0.5; y = -p[..., 1] / -p[..., 2] * f + h / 2 - 0.5
    return np.stack([map_coordinates(rgb[..., c], [y, x], order=1, mode='nearest') for c in range(3)], -1), (x > 2) & (x < w - 3) & (y > 2) & (y < h - 3)


def sheet(o, u, v, w, h):
    """points over the rectangle o + s u + t v (t from the top down)"""
    s, t = np.meshgrid((np.arange(w) + .5) / w, 1 - (np.arange(h) + .5) / h)
    return np.asarray(o, float) + s[..., None] * np.asarray(u, float) + t[..., None] * np.asarray(v, float)


def soften(a):
    """undo the 1995 palette dither a little"""
    from scipy.ndimage import gaussian_filter
    return np.stack([gaussian_filter(a[..., c], 0.8) for c in range(3)], -1)


def save(name, a): Image.fromarray(np.clip(soften(a), 0, 255).astype(np.uint8)).save(os.path.join(HERE, 'data', name + '.png')); print(name, a.shape)


if __name__ == '__main__':
    # the gable: camera 22 sees its lower part closest, camera 3 all of it
    g0, g1, gy0, gy1, gw = LH['gable']
    W = sheet(lh(g0, gy0, gw), lh(g1, gy0, gw) - lh(g0, gy0, gw), (0, gy1 - gy0, 0), 384, 256)
    a, _ = sample(2, W); b, ok = sample(21, W)
    save('gable', np.where(ok[..., None], b, a))
    # one balcony panel, clear of the tusks (the same pattern repeats along it)
    a, _ = sample(12, sheet(*FRIEZE[:3], 1100, 120)); save('panel', a[6:100, 371:498])
    # the left shield (the right one is the same, half hidden)
    a, _ = sample(12, sheet(*SHIELDS['SHIELDL'][:3], 256, 472)); save('shield', a[10:462, 14:230])
    # the totem: bamboo crosses one side or the other, so its clear half, mirrored
    a, ok = sample(3, sheet(*TOTEM[:3], 256, 768)); mid = 107
    left, right = a[62:740, 14:mid], a[62:740, mid:200][:, ::-1]
    n = min(left.shape[1], right.shape[1]); left, right = left[:, -n:], right[:, -n:]
    t = np.clip((np.arange(len(left)) / len(left) - 0.45) / 0.06, 0, 1)[:, None, None]
    half_ = left * (1 - t) + right * t
    save('totem', np.concatenate([half_, half_[:, ::-1]], 1))
