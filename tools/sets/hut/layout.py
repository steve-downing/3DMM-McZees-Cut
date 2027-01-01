"""Where the jungle hut sits. Its four walls are square to each other but turned 27 degrees
in 3DMM's world, so everything here is measured and built in the hut's own frame (x along
the door wall, y up, z from the cabinet wall to the door wall) and turned into place."""
import numpy as np
YAW = np.radians(-27.0); OX, OZ = 165.0, -415.0          # fitted to the wall points
X0, X1, Z0, Z1 = -44.3, 38.15, -39.15, 40.45             # the four walls' faces


def world(p):
    """hut frame -> 3DMM's world units"""
    p = np.asarray(p, float); c, s = np.cos(YAW), np.sin(YAW)
    return np.stack([OX + p[..., 0] * c - p[..., 2] * s, p[..., 1], OZ + p[..., 0] * s + p[..., 2] * c], -1)


def local(p):
    p = np.asarray(p, float); c, s = np.cos(YAW), np.sin(YAW); x, z = p[..., 0] - OX, p[..., 2] - OZ
    return np.stack([x * c + z * s, p[..., 1], -x * s + z * c], -1)


def matrix():
    M = np.eye(4); c, s = np.cos(YAW), np.sin(YAW)
    M[:3, :3] = [[c, 0, -s], [0, 1, 0], [s, 0, c]]; M[:3, 3] = [OX, 0, OZ]; return M


# the painted board leaning on the wall by the desk: bowed across, tipped back (fitted)
def board_x(y, z): return 29.47 + 0.182 * y + 0.133 * (z - 18.2) + 0.0956 * (z - 18.2) ** 2
BOARD = dict(z0=15.3, z1=20.9, y1=18.9)
# the two carved masks on the cabinet wall: shallow bowls (center x, y, half sizes, depth)
MASKS = dict(mask_dark=dict(c=(-26.1, 20.55), r=(4.45, 7.55), d=1.95, taper=0.16), mask_pale=dict(c=(18.35, 22.95), r=(3.65, 4.25), d=1.25, taper=0.2))
MAP = dict(x0=26.45, x1=34.55, z0=-0.55, z1=6.45)
def desk_y(x): return 4.69 + 0.1883 * x                    # the desk's sloping top (plane fit)


def mask_point(m, s, t):
    """a mask's surface: s across, t up, both -1..1 inside the unit disk; narrower toward the chin"""
    (cx, cy), (rx, ry) = m['c'], m['r']
    w = 1 - m['taper'] * (1 - t) * 0.9 * (t < 0.4) * np.clip((0.4 - t) / 1.4, 0, 1)
    h = np.sqrt(np.clip(1 - s * s - t * t, 0, 1)) ** 0.6
    return np.stack([cx + s * rx * w, cy + t * ry, Z0 + 0.1 + m['d'] * h], -1)
