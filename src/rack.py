"""Racks sin ordenador, de 10" (6U) y de 6" (4U), para imprimir en la A1 mini: cuatro propuestas.

Todas con el estándar de Bay2Rack (y del mini rack de 10"): paneles de 254 / 152,4 mm, agujeros a 236,525 / 134,925 mm,
EIA de 3 agujeros por U, insertos M5. Fondo de 170 mm (un lateral cabe en la cama).

  A. Celosía topológica: laterales optimizados como las paredes del banco.
  B. Trabecular: celdas tipo hueso esponjoso, más densas abajo y junto a los postes.
  C. Óseo: cuatro postes que se ramifican en arcos y aspas; aro de ventilador arriba.
  D. Costillas: módulos de 2U apilables con costillas en arco; corona con ondas.

  python src/rack.py [A B C D]   -> build/rack_{X}_{10,6}.stl
"""
import os, sys, json, time
import numpy as np
import shapely
from shapely.geometry import box, Point, Polygon, LineString
from shapely.ops import unary_union
from scipy import ndimage
from scipy.spatial import cKDTree
from manifold3d import Manifold

sys.path.insert(0, os.path.dirname(__file__))
import bench as b
import geom as T

OUT = os.path.join(b.OUT, 'build')
U = 44.45
EIA = (6.35, 22.225, 38.1)
D = 170.0                 # depth: one side wall fits the bed
PD = 16.0                 # rack post depth
ZB = 16.0                 # first rack unit starts here
TOPH = 14.0               # frame above the units
TW = 5.0                  # side wall thickness
INS_D, INS_L = 6.4, 9.5   # M5 heat-set insert
SIZES = {'10': dict(W=254.0, HS=236.525, OPEN=222.25, NU=6),
         '6': dict(W=152.4, HS=134.925, OPEN=123.72, NU=4)}


def geo(s):
    p = dict(SIZES[s])
    p['ZT'] = ZB + p['NU'] * U
    p['H'] = p['ZT'] + TOPH
    p['XI'], p['XO'] = p['OPEN'] / 2, p['W'] / 2
    p['size'] = s
    return p


def bx(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def posts(p, z0=0.0, z1=None, front=True, rear=True):
    z1 = p['H'] if z1 is None else z1
    out = []
    for sx in (-1, 1):
        x0, x1 = sorted((sx * p['XI'], sx * p['XO']))
        if front:
            out.append(bx(x0, x1, 0, PD, z0, z1))
        if rear:
            out.append(bx(x0, x1, D - PD, D, z0, z1))
    return Manifold.batch_boolean(out, b.OpType.Add)


def finish(p, m, rear_holes=True):
    """Rack opening kept clear, flat outer faces, the M5 insert holes front and rear."""
    m = m - bx(-p['XI'], p['XI'], -10, D - PD, ZB, p['ZT'])
    m = m - bx(-500, 500, -50, 0, -50, 900) - bx(-500, 500, D, D + 50, -50, 900)
    m = m - bx(-500, 500, -50, D + 50, -50, 0) - bx(-500, 500, -50, D + 50, p['H'], 900)
    holes = []
    for u in range(p['NU']):
        for e in EIA:
            z = ZB + u * U + e
            for sx in (-1, 1):
                holes.append(b.cyl_y(sx * p['HS'] / 2, z, INS_D, -1, INS_L, tear=False))
                if rear_holes:
                    holes.append(b.cyl_y(sx * p['HS'] / 2, z, INS_D, D - INS_L, D + 1, tear=False))
    return m - Manifold.batch_boolean(holes, b.OpType.Add)


def slab2d(g, t, bevel=0.8, simp=0.25):
    """Region g extruded through t with both faces chamfered (local coordinates u, v, w)."""
    a = b.wall_slab(g.simplify(0.05), 1e9, 1e9, t, bevel, simp=simp, tol=-1e9)
    return a ^ a.mirror([0, 0, 1]).translate([0, 0, t])


def side_walls(p, g, t=TW):
    """g drawn in (y, z): the right wall has its outer face at x = XO; the left one is its mirror."""
    s = slab2d(g, t).transform([[0, 0, 1, p['XO'] - t], [1, 0, 0, 0], [0, 1, 0, 0]])
    return s + s.mirror([1, 0, 0])


def plate(g, z0, t):
    return slab2d(g, t).translate([0, 0, z0])


def field_polys(us, vs, mask, sigma=0.6):
    f = ndimage.gaussian_filter(mask.astype(float), sigma)
    return b.filled_polys(us, vs, f)


# ----------------------------------------------------------------------------- A. topology optimised walls
def topo_wall(p, h=1.5, vf=0.22):
    from simp import optimise
    H = p['H']
    ncol, nrow = int(round(D / h)), int(round(H / h))
    yc = (np.arange(ncol) + 0.5) * h
    zc = H - (np.arange(nrow) + 0.5) * h
    Yc, Zc = np.meshgrid(yc, zc)
    ps = (Yc < PD) | (Yc > D - PD) | (Zc < 10) | (Zc > H - 10)
    pv = np.zeros_like(ps)
    yj = np.arange(ncol + 1) * h
    zi = H - np.arange(nrow + 1) * h
    YJ, ZI = np.meshgrid(yj, zi)
    nid = lambda i, j: j * (nrow + 1) + i
    ndof = 2 * (nrow + 1) * (ncol + 1)
    ii, jj = np.nonzero((ZI <= 1e-6) & ((YJ <= 30) | (YJ >= D - 30)))
    fixed = np.unique(np.r_[2 * nid(ii, jj), 2 * nid(ii, jj) + 1])

    def load(mask, fy, fz):
        f = np.zeros(ndof)
        i_, j_ = np.nonzero(mask)
        n = nid(i_, j_)
        f[2 * n] += fy / len(n)
        f[2 * n + 1] += -fz / len(n)
        return f

    top = ZI >= H - 1e-6
    rack = (ZI >= ZB) & (ZI <= p['ZT'])
    front = rack & (np.abs(YJ - PD) < h / 2 + 1e-6)
    rear = rack & (np.abs(YJ - (D - PD)) < h / 2 + 1e-6)
    loads = [load(top, 1, 0), load(top, -1, 0), load(front, 0, -0.75) + load(rear, 0, -0.25)]
    path = os.path.join(OUT, f'rack_A_{p["size"]}_rho.npz')
    if os.path.exists(path):
        rho = np.load(path)['rho']
    else:
        rho, _ = optimise(nrow, ncol, loads, fixed, ps, pv, vf, rmin=3.0, am=False, weights=[1, 1, 1.2], verbose=False)
        np.savez_compressed(path, rho=rho)
    up = 4
    r = np.pad(rho, 2, mode='edge')
    rf = ndimage.zoom(r, up, order=3, grid_mode=True, mode='nearest')
    rf = ndimage.gaussian_filter(rf, 1.2 / (h / up))
    k = (np.arange(rf.shape[1]) + 0.5) / up - 2.0
    ys = k * h
    zs = H - ((np.arange(rf.shape[0]) + 0.5) / up - 2.0) * h
    dom = box(0, 0, D, H)
    g = b.filled_polys(ys, zs[::-1], rf[::-1]).intersection(dom)
    g = g.buffer(-1.2, quad_segs=12).buffer(1.2, quad_segs=12)
    frame = unary_union([box(0, 0, PD, H), box(D - PD, 0, D, H), box(0, 0, D, 10), box(0, H - 10, D, H)])
    g = unary_union([g, frame]).buffer(4.0, quad_segs=12).buffer(-4.0, quad_segs=12).intersection(dom)
    g = b.fill_small(g, Polygon(), min_area=80.0)
    return g


def concept_A(p):
    m = side_walls(p, topo_wall(p))
    m += posts(p)
    H, XO = p['H'], p['XO']
    bars = [bx(-XO, XO, 0, PD, p['ZT'] + 1, H), bx(-XO, XO, D - PD, D, p['ZT'] + 1, H),
            bx(-XO, XO, 0, PD, 0, ZB - 1), bx(-XO, XO, D - PD, D, 0, ZB - 1),
            bx(-9, 9, 0, D, H - 9, H), bx(-9, 9, 0, D, 0, 9)]
    m += Manifold.batch_boolean(bars, b.OpType.Add)
    return finish(p, m)


# ----------------------------------------------------------------------------- B. trabecular (Voronoi) walls and plates
def seeds(lo, hi, spacing, rng, tries=40000):
    pts = []
    P = np.empty((0, 2))
    c = rng.uniform(lo, hi, size=(tries, 2))
    for q in c:
        s = spacing(q)
        if len(P) == 0 or np.min(np.hypot(*(P - q).T)) >= s:
            P = np.vstack([P, q])
    return P


def voronoi(us, vs, S, t, solid, void, r_round=2.6, min_cell=40.0):
    h = us[1] - us[0]
    UU, VV = np.meshgrid(us, vs)
    dd, _ = cKDTree(S).query(np.c_[UU.ravel(), VV.ravel()], k=2)
    ridge = ((dd[:, 1] - dd[:, 0]) / 2).reshape(UU.shape)
    tt = t(UU, VV) if callable(t) else t
    cells = (ridge > tt / 2) & ~shapely.contains_xy(solid, UU, VV)
    rr = int(round(r_round / h))
    yy, xx = np.mgrid[-rr:rr + 1, -rr:rr + 1]
    cells = ndimage.binary_opening(cells, structure=(xx ** 2 + yy ** 2) <= rr * rr)
    lab, n = ndimage.label(cells)
    if n:
        area = ndimage.sum(cells, lab, range(1, n + 1)) * h * h
        cells = np.isin(lab, 1 + np.nonzero(area >= min_cell)[0])
    if void is not None:
        cells |= shapely.contains_xy(void, UU, VV)
    return ~cells


def trab_wall(p, rng):
    H = p['H']
    h = 0.4
    ys, zs = np.arange(0, D + h / 2, h), np.arange(0, H + h / 2, h)
    S = seeds((PD - 10, 0), (D - PD + 10, H), lambda q: 9.0 + 13.0 * (q[1] / H) * min(1.0, min(q[0], D - q[0]) / 45.0) + 2.0, rng)
    frame = unary_union([box(-1, -1, PD, H + 1), box(D - PD, -1, D + 1, H + 1), box(-1, -1, D + 1, 9), box(-1, H - 9, D + 1, H + 1)])
    mat = voronoi(ys, zs, S, lambda u, v: 2.6 + 1.4 * (1 - v / H), frame, None)
    g = field_polys(ys, zs, mat).intersection(box(0, 0, D, H))
    return b.fill_small(unary_union([g, frame.intersection(box(0, 0, D, H))]), Polygon(), 30.0)


def trab_plate(p, rng, ring):
    XO = p['XO']
    h = 0.4
    xs, ys = np.arange(-XO, XO + h / 2, h), np.arange(0, D + h / 2, h)
    S = seeds((-XO, 0), (XO, D), lambda q: 11.0 + 6.0 * (abs(q[0]) / XO), rng)
    frame = box(-XO - 1, -1, XO + 1, D + 1).difference(box(-XO + 10, 10, XO - 10, D - 10))
    void = None
    if ring:
        c = Point(0, D / 2)
        frame = unary_union([frame, c.buffer(ring + 5.0, 128).difference(c.buffer(ring, 128))])
        void = c.buffer(ring, 128)
    mat = voronoi(xs, ys, S, 3.0, frame, void)
    g = field_polys(xs, ys, mat).intersection(box(-XO, 0, XO, D))
    if void is not None:
        g = g.difference(void)
    return b.fill_small(unary_union([g, frame.intersection(box(-XO, 0, XO, D))]), void if void is not None else Polygon(), 30.0)


def concept_B(p):
    rng = np.random.default_rng(7 if p['size'] == '10' else 11)
    m = side_walls(p, trab_wall(p, rng))
    m += posts(p)
    ring = 58.0
    m += plate(trab_plate(p, rng, ring), p['H'] - 6.0, 6.0)
    m += plate(trab_plate(p, rng, None), 0.0, 6.0)
    return finish(p, m)


# ----------------------------------------------------------------------------- C. óseo: organic SDF skeleton
def bone(G, a, c, ra, rc, bow=(0, 0, 0), waist=0.28, n=26, k=8.0):
    a, c = np.asarray(a, float), np.asarray(c, float)
    P = T.bez([a, (a + c) / 2 + np.asarray(bow, float), c], n)
    s = np.linspace(0, 1, n)
    T.tube(G, P, (ra + (rc - ra) * s) * (1 - waist * np.sin(np.pi * s)), k)


def concept_C(p):
    H, XO, XI, ZT = p['H'], p['XO'], p['XI'], p['ZT']
    G = T.Grid((-XO - 16, -6, -4), (XO + 16, D + 6, H + 6), h=0.8)
    for sx in (-1, 1):
        for y0, y1 in ((0, PD), (D - PD, D)):
            lo, hi = (min(sx * XI, sx * XO), y0, 0), (max(sx * XI, sx * XO), y1, H)
            s = G.sl(np.array(lo) - 2, np.array(hi) + 2)
            G.put(s, T.round_box(*G.xyz(s), lo, hi, 2.0), 0)
    xs, yF, yR = XO - 6.5, PD / 2, D - PD / 2
    Hr = ZT - ZB
    for sx in (-1, 1):
        x = sx * xs
        bone(G, (x, yF + 3, ZB + 6), (x, yR - 3, ZT - 6), 6.5, 6.5, bow=(sx * 7, 0, 0))
        bone(G, (x, yF + 3, ZT - 6), (x, yR - 3, ZB + 6), 6.5, 6.5, bow=(sx * 7, 0, 0))
        bone(G, (x, yF, ZT - 2), (x, yR, ZT - 2), 5.5, 5.5, bow=(sx * 3, 0, -0.16 * Hr), waist=0.2)
        bone(G, (x, yF, ZB + 2), (x, yR, ZB + 2), 5.5, 5.5, bow=(sx * 3, 0, 0.16 * Hr), waist=0.2)
        zm = (ZB + ZT) / 2
        for dz in (-0.27 * Hr, 0.27 * Hr):
            bone(G, (x + sx * 3, D / 2, zm), (x, yF + 2, zm + dz), 4.2, 5.0, bow=(sx * 3, 0, 0), waist=0.15, k=6.0)
            bone(G, (x + sx * 3, D / 2, zm), (x, yR - 2, zm + dz), 4.2, 5.0, bow=(sx * 3, 0, 0), waist=0.15, k=6.0)
    for z, dzb in ((H - 7, 0.0), (7.0, 0.0)):
        bone(G, (-xs, yF, z), (xs, yF, z), 7.0, 7.0, bow=(0, 12, dzb), waist=0.3)
        bone(G, (-xs, yR, z), (xs, yR, z), 7.0, 7.0, bow=(0, -12, dzb), waist=0.3)
        for sx in (-1, 1):
            bone(G, (sx * xs, yF, z), (sx * xs, yR, z), 6.0, 6.0, bow=(-sx * 9, 0, 0), waist=0.3)
    ring = min(60.0, XO - 16)
    c0 = np.array([0.0, D / 2, H - 5.5])
    th = np.radians(np.arange(0, 361, 4.0))
    T.tube(G, np.c_[ring * np.cos(th), D / 2 + ring * np.sin(th), np.full(len(th), H - 5.5)], np.full(len(th), 4.5), 6.0)
    for sx in (-1, 1):
        for y in (yF, yR):
            d = np.array([sx * xs, y]) - c0[:2]
            a = c0[:2] + ring * d / np.linalg.norm(d)
            bone(G, (a[0], a[1], H - 5.5), (sx * xs, y, H - 7), 4.5, 6.5, bow=(0, 0, 2), waist=0.25)
    for sx in (-1, 1):                                           # under the floor: an X between the corners
        bone(G, (sx * xs, yF, 7), (-sx * xs, yR, 7), 6.5, 6.5, bow=(0, 0, 0), waist=0.35)
        for y in (yF, yR):
            s = G.sl((sx * xs - 14, y - 14, -4), (sx * xs + 14, y + 14, 14))
            x_, y_, z_ = G.xyz(s)
            G.put(s, np.hypot(np.hypot(x_ - sx * xs, y_ - y), (z_ - 4) * 1.6) - 10.0, 6.0)
    m = T.to_manifold(G)
    return finish(p, max(m.decompose(), key=lambda q: q.volume()))


# ----------------------------------------------------------------------------- D. costillas: stackable 2U rings
def rib_poly(y0, y1, zc, amp, hw):
    ys = np.linspace(y0, y1, 90)
    t = np.clip((ys - PD) / (D - 2 * PD), 0, 1)
    z = zc + amp * (np.sin(np.pi * t) - 0.5)
    dz = np.gradient(z, ys)
    n = np.c_[-dz, np.ones_like(dz)] / np.hypot(dz, 1)[:, None]
    w = hw(t)[:, None]
    c = np.c_[ys, z]
    return Polygon(np.vstack([c + n * w, (c - n * w)[::-1]]))


def concept_D(p):
    H, XO, ZT = p['H'], p['XO'], p['ZT']
    gap = 0.4
    parts = []
    nm = p['NU'] // 2
    for k in range(nm):
        z0, z1 = ZB + 2 * U * k + gap, ZB + 2 * U * (k + 1) - gap
        hm = z1 - z0
        ribs = [rib_poly(PD - 4, D - PD + 4, (j + 0.5) * hm / 4, 9.0 * (1 if k % 2 == 0 else -1),
                         lambda t: 1.5 + 2.6 * (1 - np.sin(np.pi * t)) ** 2) for j in range(4)]
        frame = unary_union([box(0, 0, PD, hm), box(D - PD, 0, D, hm), box(0, 0, D, 4.0), box(0, hm - 4.0, D, hm)])
        g = unary_union(ribs + [frame]).buffer(3.0, quad_segs=12).buffer(-3.0, quad_segs=12).intersection(box(0, 0, D, hm))
        mod = side_walls(p, g, t=6.0).translate([0, 0, z0])
        mod += posts(p, z0, z1)
        mod += bx(-XO, XO, D - PD, D, z0, z0 + 5) + bx(-XO, XO, D - PD, D, z1 - 5, z1)
        parts.append(mod)
    # plinth and crown
    ring = box(-XO, 0, XO, D).difference(box(-XO + 16, PD, XO - 16, D - PD))
    base = ring.buffer(-2, quad_segs=8).buffer(2, quad_segs=8)
    parts.append(plate(base, 0.0, ZB - gap))
    crown = box(-XO, 0, XO, D)
    xs = np.linspace(-XO + 18, XO - 18, 120)
    slots = [LineString(np.c_[xs, yk + 4.5 * np.sin(2 * np.pi * xs / (p['W'] / 3))]).buffer(3.2, quad_segs=12)
             for yk in np.arange(26, D - 20, 13.0)]
    crown = crown.difference(unary_union(slots)).buffer(-1, quad_segs=8).buffer(1, quad_segs=8)
    parts.append(plate(crown, ZT + gap, H - ZT - gap))
    m = Manifold.batch_boolean(parts, b.OpType.Add)
    return finish(p, m)


CONCEPTS = dict(A=concept_A, B=concept_B, C=concept_C, D=concept_D)

if __name__ == '__main__':
    res = {}
    for c in (sys.argv[1:] or list(CONCEPTS)):
        for s in ('10', '6'):
            t0 = time.time()
            p = geo(s)
            m = CONCEPTS[c](p)
            bb = m.bounding_box()
            res[f'{c}_{s}'] = dict(bodies=len(m.decompose()), volume_cm3=round(m.volume() / 1000, 1),
                                   size=[round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(bb[5] - bb[2], 1)],
                                   opening_mm3=round((m ^ bx(-p['XI'] + 0.1, p['XI'] - 0.1, 0.1, D - PD - 0.1, ZB + 0.1, p['ZT'] - 0.1)).volume(), 1),
                                   secs=round(time.time() - t0))
            b.write_stl(m, os.path.join(OUT, f'rack_{c}_{s}.stl'))
            print(c, s, res[f'{c}_{s}'], flush=True)
    path = os.path.join(OUT, 'rack.json')
    old = json.load(open(path)) if os.path.exists(path) else {}
    old.update(res)
    json.dump(old, open(path, 'w'), indent=1)
