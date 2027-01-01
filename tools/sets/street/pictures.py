"""Cut the street's painted parts (signs, posters, the clock's face, the pottery shop's wall, the
popcorn cart's side) out of the 1995 pictures, straightened, as textures: street/data/*.png.
Only what a camera really sees is used; what stands in front is filled in from around it.

    python street/pictures.py"""
import sys, os
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
from bkgd import Bkgd, depth  # noqa: E402

# name: cameras, corner, along, up, pixels per unit, how far off the plane still counts
CUTS = dict(
    cafe=([14], (-57.3, 22.2, -46.8), (45.1, 0, 0), (0, 6.2, -3.3), 11, 3),
    chinese=([9, 1], (2.1, 49.0, -32.4), (0, 0, 5.8), (0, 50.6, 0), 8, 6),
    libreria=([1], (166.1, 40.6, 43.6), (0, 0, -13.4), (0, 6.3, 0), 10, 4),
    fleur=([0], (271.9, 27.6, 63.6), (0, 0, -7.2), (0, 9.8, 0), 10, 4),
    poster1=([0], (310.6, 4.5, 92.8), (0, 0, -5.3), (0, 13, 0), 10, 3),
    poster2=([0], (310.6, 14, 75.4), (0, 0, -4.7), (0, 6.2, 0), 10, 3),
    poster3=([0], (310.6, 9.8, 71), (0, 0, -4.8), (0, 8.2, 0), 10, 3),
    poster4=([0], (310.6, 11.3, 52), (0, 0, -6), (0, 5.8, 0), 10, 3),
    poster5=([0], (310.6, 11.5, 45.8), (0, 0, -5.3), (0, 8.5, 0), 10, 3),
    ad=([0], (307.5, 22, 97), (0, 0, -22), (0, 33, 0), 6, 4),
    lanternshop=([4], (9.0, 11.5, -39.8), (0, 0, -14.4), (0, 9, 0), 12, 2.0),
    strip=([4], (9.0, 11.5, -59.0), (0, 0, -5.6), (0, 19.6, 0), 12, 2.0),
    pottery=([3], (82.0, 0.3, -55.0), (38.0, 0, 0), (0, 33, 0), 12, 4),
    marketwin=([3, 9], (123.8, 9.2, -46.0), (17, 0, 0), (0, 17.2, 0), 12, 3),
    clock=([22], (-301.1, 23.6, 1.9), (0, 0, -7.2), (0, 7.1, 0), 24, 1.5),
    cart=([22], (-340.3, 4.8, 34.8), (-9.6, 0, -23.1), (0, 16.6, 0), 16, 5),
    decodoor=([25], (-172.6, 0.2, -41.3), (35.8, 0, 0), (0, 23, 0), 12, 3),
    puppets=([25], (-104.5, 7.8, -50.2), (13.5, 0, 0), (0, 13.5, 0), 14, 6),
)


def main():
    VS = Bkgd().views(0); out = os.path.join(HERE, 'data'); os.makedirs(out, exist_ok=True)
    for v in VS: v['d'] = depth(v)
    for name, (cams, o, u, up, ppu, tol) in CUTS.items():
        w, h = (max(8, int(round(np.linalg.norm(k) * ppu))) for k in (u, up))
        s, t = np.meshgrid((np.arange(w) + .5) / w, 1 - (np.arange(h) + .5) / h)
        W = np.asarray(o, float) + s[..., None] * np.asarray(u, float) + t[..., None] * np.asarray(up, float)
        pic = np.zeros((h, w, 3)); have = np.zeros((h, w), bool)
        for k in cams:
            v = VS[k]; H, Wd = v['z'].shape; f = (H / 2) / np.tan(v['fov'] / 2)
            p = (W - v['mat'][3]) @ np.linalg.inv(v['mat'][:3]); dz = np.maximum(-p[..., 2], 1e-3)
            x = p[..., 0] / dz * f + Wd / 2 - .5; y = -p[..., 1] / dz * f + H / 2 - .5
            ok = (x > 0) & (x < Wd - 1) & (y > 0) & (y < H - 1)
            near = np.abs(v['d'][np.clip(np.round(y), 0, H - 1).astype(int), np.clip(np.round(x), 0, Wd - 1).astype(int)] - dz) < tol
            ok &= near & ~have
            a = np.stack([map_coordinates(gaussian_filter(v['rgb'][..., c].astype(float), .55), [y, x], order=1, mode='nearest') for c in range(3)], -1)
            pic[ok] = a[ok]; have |= ok
        if not have.any(): print(name, 'NOT SEEN'); continue
        i = distance_transform_edt(~have, return_distances=False, return_indices=True); pic = pic[i[0], i[1]]
        g = np.percentile(pic.max(-1), 97); pic = np.clip(pic * min(1.9, 235 / max(g, 1)), 0, 255)    # the player lights it again
        Image.fromarray(pic.astype(np.uint8)).save(os.path.join(out, name + '.png')); print(name, (w, h), 'seen %.0f%%' % (100 * have.mean()))


if __name__ == '__main__': main()
