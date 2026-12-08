"""Signed-distance field helpers shared by the rack scripts: a voxel Grid, smooth min/max, round cones and tubes,
rounded boxes and rectangles, and meshing with marching cubes into a manifold3d solid."""
import os
import numpy as np
from manifold3d import Manifold, Mesh
from skimage.measure import marching_cubes
import shapely
from scipy import ndimage

STEP = float(os.environ.get('GEOM_STEP', 0.5))   # default voxel size, mm
BIG = 50.0


def smin(a, b_, k):
    if k <= 0:
        return np.minimum(a, b_)
    h = np.clip(k - np.abs(a - b_), 0, None) / k
    return np.minimum(a, b_) - h * h * k * 0.25


def smax(a, b_, k):
    return -smin(-a, -b_, k)


class Grid:
    def __init__(self, lo, hi, h=STEP):
        self.h = h
        self.lo = np.asarray(lo, float)
        self.n = (np.ceil((np.asarray(hi, float) - self.lo) / h) + 1).astype(int)
        self.ax = [(self.lo[i] + h * np.arange(self.n[i])).astype(np.float32) for i in range(3)]
        self.F = np.full(tuple(self.n), BIG, np.float32)

    def sl(self, lo, hi):
        i0 = np.maximum(np.floor((np.asarray(lo, float) - self.lo) / self.h).astype(int), 0)
        i1 = np.minimum(np.ceil((np.asarray(hi, float) - self.lo) / self.h).astype(int) + 1, self.n)
        return tuple(slice(int(a), int(max(a, c))) for a, c in zip(i0, i1))

    def xyz(self, s):
        return (self.ax[0][s[0]][:, None, None], self.ax[1][s[1]][None, :, None], self.ax[2][s[2]][None, None, :])

    def put(self, s, v, k=0.0, op='add'):
        if op == 'add':
            self.F[s] = smin(self.F[s], v, k)
        else:
            self.F[s] = smax(self.F[s], -v, k)


def round_cone(x, y, z, a, c, r1, r2):
    """Distance to a cone with spherical ends (radius r1 at a, r2 at c)."""
    ba = c - a
    l2 = float(ba @ ba)
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1.0 / l2
    px, py, pz = x - a[0], y - a[1], z - a[2]
    yy = px * ba[0] + py * ba[1] + pz * ba[2]
    zz = yy - l2
    x2 = (px * l2 - ba[0] * yy) ** 2 + (py * l2 - ba[1] * yy) ** 2 + (pz * l2 - ba[2] * yy) ** 2
    y2 = yy * yy * l2
    z2 = zz * zz * l2
    k = np.sign(rr) * rr * rr * x2
    d3 = (np.sqrt(x2 * a2 * il2) + yy * rr) * il2 - r1
    d3 = np.where(np.sign(yy) * a2 * y2 < k, np.sqrt(x2 + y2) * il2 - r1, d3)
    return np.where(np.sign(zz) * a2 * z2 > k, np.sqrt(x2 + z2) * il2 - r2, d3)


def tube(G, P, R, k=0.0, op='add'):
    """Smooth tube through points P with radii R (each span a round cone), merged into the field in one go."""
    P, R = np.asarray(P, float), np.asarray(R, float)
    pad = R.max() + k + 1.5
    s = G.sl(P.min(0) - pad, P.max(0) + pad)
    L = np.full(tuple(q.stop - q.start for q in s), BIG, np.float32)
    for i in range(len(P) - 1):
        a, c = P[i], P[i + 1]
        if float((c - a) @ (c - a)) < 1e-6:
            continue
        m = max(R[i], R[i + 1]) + k + 1.5
        ss = G.sl(np.minimum(a, c) - m, np.maximum(a, c) + m)
        loc = tuple(slice(q.start - o.start, q.stop - o.start) for q, o in zip(ss, s))
        L[loc] = np.minimum(L[loc], round_cone(*G.xyz(ss), a, c, R[i], R[i + 1]))
    G.put(s, L, k, op)


def bez(P, n):
    P = [np.asarray(p, float) for p in P]
    s = np.linspace(0, 1, n)[:, None]
    if len(P) == 2:
        return P[0] + (P[1] - P[0]) * s
    if len(P) == 3:
        return (1 - s) ** 2 * P[0] + 2 * (1 - s) * s * P[1] + s ** 2 * P[2]
    return (1 - s) ** 3 * P[0] + 3 * (1 - s) ** 2 * s * P[1] + 3 * (1 - s) * s ** 2 * P[2] + s ** 3 * P[3]


def round_box(x, y, z, lo, hi, r):
    c = [(l + h) / 2 for l, h in zip(lo, hi)]
    e = [(h - l) / 2 - r for l, h in zip(lo, hi)]
    qx, qy, qz = np.abs(x - c[0]) - e[0], np.abs(y - c[1]) - e[1], np.abs(z - c[2]) - e[2]
    out = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2)
    return out + np.minimum(np.maximum(np.maximum(qx, qy), qz), 0) - r


def rrect2(x, y, lo, hi, r):
    c = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2]
    qx = np.abs(x - c[0]) - ((hi[0] - lo[0]) / 2 - r)
    qy = np.abs(y - c[1]) - ((hi[1] - lo[1]) / 2 - r)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def seg2(x, y, a, c):
    ba = c - a
    h = np.clip(((x - a[0]) * ba[0] + (y - a[1]) * ba[1]) / float(ba @ ba), 0, 1)
    return np.hypot(x - a[0] - ba[0] * h, y - a[1] - ba[1] * h)


def rext(d2, z, z0, z1, r):
    """Slab between z0 and z1 over d2 < 0 with its edges rounded to r."""
    wx = d2 + r
    wz = np.abs(z - (z0 + z1) / 2) - (z1 - z0) / 2 + r
    return np.hypot(np.maximum(wx, 0), np.maximum(wz, 0)) + np.minimum(np.maximum(wx, wz), 0) - r


def to_manifold(G):
    v, f, _, _ = marching_cubes(G.F, 0.0, spacing=(G.h,) * 3, allow_degenerate=False)
    v = (v + G.lo).astype(np.float32)
    m = Manifold(Mesh(vert_properties=v, tri_verts=f.astype(np.uint32)))
    if m.volume() < 0 or m.status().name != 'NoError':
        m = Manifold(Mesh(vert_properties=v, tri_verts=f[:, ::-1].astype(np.uint32).copy()))
    return m


def sdf2(g, X, Y):
    """Signed distance to the outline of g on the grid X x Y (negative inside); exact near the edge."""
    inside = shapely.contains_xy(g, *np.meshgrid(X, Y, indexing='ij'))
    h = float(X[1] - X[0])
    d = np.where(inside, -ndimage.distance_transform_edt(inside), ndimage.distance_transform_edt(~inside)) * h
    near = np.abs(d) < 4.0
    ii, jj = np.nonzero(near)
    ex = shapely.distance(g.boundary, shapely.points(X[ii], Y[jj]))
    d[ii, jj] = np.where(inside[ii, jj], -ex, ex)
    return d.astype(np.float32)
