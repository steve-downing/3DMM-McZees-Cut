"""Where things stand in the valley (AD-Landscape, background 3), in world units.

Measured from the depth buffers of the 26 camera views: circles fitted to the huts' walls
and the umbrellas, slices through the bamboo at three heights, corners read off the pictures."""
import numpy as np

# the longhouse: its own frame has u along the front (to the viewer's right), y up and w back
# from the front wall
LH = dict(mid=(181.6, -373.5), u=(0.893, -0.45), w=(-0.45, -0.893),
          half=42.5, depth=86.0,          # the walls
          gable=(-40, 40, 54.0, 102.0, -2.0))


def lh(u, y, w):
    m, U, W = (np.array(LH[k]) for k in ('mid', 'u', 'w'))
    U = U / np.linalg.norm(U); W = W / np.linalg.norm(W)
    p = m + u * U + w * W
    return np.array([p[0], y, p[1]])


HUTS = [  # center x, z, wall radius, door from and to (degrees, 0 = +x, 90 = +z), which way the door posts stand
    dict(c=(96.5, -281.5), r=25.0, door=(-12, 22)),
    dict(c=(235.7, -251.7), r=25.5, door=(118, 152)),
]
UMBRELLAS = [(233.5, -112.7), (235.0, -78.0)]
STUMPS = [(220.9, -77.5), (223.6, -104.4), (241.1, -103.5), (241.5, -66.3), (244.8, -87.2)]
GATE = dict(z=68.5, posts=(231.0, 267.0), beam=(225.4, 272.0), y=(36.5, 41.5))
TUSKS = [((171.3, 0, -301.8), (176.0, 16.1, -302.8), (193.4, 26.2, -304.6)),
         ((205.0, 0, -301.5), (201.0, 15.5, -301.8), (183.6, 26.0, -303.0))]
WALLS = [[(171.5, -294.9, 15.2), (159.6, -299.9, 16.3), (145, -306.5, 15.8), (129.9, -313.7, 16.2), (109.1, -323.6, 15.9), (88, -332.5, 16.5), (70, -341, 16.5)],
         [(207.5, -296.4, 15.0), (216, -298.5, 16.3), (226, -303.5, 15.6), (240, -311, 15.6)]]
SHIELDS = dict(SHIELDL=((161.6, 2.4, -297.6), (6.2, 0, 2.6), (0, 12.4, 0), 12), SHIELDR=((210.5, 2.4, -296.6), (6.2, 0, -1.6), (0, 12.4, 0), 2))
TOTEM = ((263.0, 2.0, -104.0), (6.4, 0, 0.6), (0, 30.0, 0), 3)
FRIEZE = (lh(-41, 28.3, 2), lh(41, 28.3, 2) - lh(-41, 28.3, 2), (0, 8.6, 0), 12)
DRUMS = [(126.0, -255.5), (121.0, -246.5)]
VASE = (205.0, -240.6)
