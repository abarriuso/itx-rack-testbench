"""Racks v2, más elaborados: todo es un campo de distancia continuo (uniones suaves entre postes, laterales y techo)
y los cuatro comparten el chasis: postes con insertos M5 y marcas de U, asa de transporte en cada lateral, aro para
un ventilador de 120 con sus cuatro tetones, peine para cables detrás y huecos para tacos de goma.

  E. Giroide graduado: laterales y techo de giroide, más denso abajo y junto a los postes.
  F. Óseo ramificado: árboles que crecen desde las esquinas y se abren hasta el marco; el techo se ramifica al aro.
  G. Piel y celosía: piel fina con perforación hexagonal graduada y la celosía optimizada en relieve por fuera.
  H. Lamas torsionadas: aletas que giran con la altura (abiertas en medio, cerradas arriba y abajo); techo de turbina.

  python src/rack2.py [E F G H]   -> build/rack_{X}_{10,6}.stl
"""
import os, sys, json, time
import numpy as np
import shapely
from shapely.geometry import box, Point, Polygon
from shapely.ops import unary_union
from scipy import ndimage

sys.path.insert(0, os.path.dirname(__file__))
import bench as b
import geom as T
import rack as K

PD, D, ZB, U = K.PD, K.D, K.ZB, K.U
STEP = float(os.environ.get('RACK_STEP', 0.6))
FAN_R0, FAN_R1, FAN_S = 58.5, 66.0, 105.0 / 2       # 120 fan: opening, ring, screw square
TR = 10.0                                            # top and bottom side rails
HANDLE = dict(len=40.0, r=12.5, rim=6.0)
CLOSED = '--cerrado' in sys.argv          # closed shell: skins on the sides, back and floor; vents only on top
SKIN = (12.8, 10.8)                       # closed side skin, from the outer face inward (mm)


def sl_side(G, sx, lo, hi):
    if sx > 0:
        return G.sl(lo, hi)
    return G.sl((-hi[0], lo[1], lo[2]), (-lo[0], hi[1], hi[2]))


def handle_d(p, y, z, extra=0.0):
    """2D distance (y, z) to the carry slot in the side wall."""
    yc, zc = D / 2, p['H'] - 32.0
    hl = HANDLE['len']
    yy = np.clip(y - yc, -hl, hl)
    return np.hypot(y - yc - yy, z - zc) - (HANDLE['r'] + extra)


# ----------------------------------------------------------------------------- shared chassis
def chassis(G, p):
    XO, XI, H, ZT = p['XO'], p['XI'], p['H'], p['ZT']
    parts = []
    for sx in (-1, 1):
        for y0, y1 in ((0, PD), (D - PD, D)):
            parts.append(((min(sx * XI, sx * XO), y0, 0), (max(sx * XI, sx * XO), y1, H), 1.5))
        parts.append(((min(sx * (XO - TR), sx * XO), 0, H - TR), (max(sx * (XO - TR), sx * XO), D, H), 2.0))
        parts.append(((min(sx * (XO - TR), sx * XO), 0, 0), (max(sx * (XO - TR), sx * XO), D, TR), 2.0))
    for y0, y1 in ((0, PD), (D - PD, D)):
        parts.append(((-XO, y0, ZT + 1), (XO, y1, H), 2.0))
        parts.append(((-XO, y0, 0), (XO, y1, ZB - 1), 2.0))
    for lo, hi, r in parts:
        s = G.sl(np.array(lo) - 3, np.array(hi) + 3)
        G.put(s, T.round_box(*G.xyz(s), lo, hi, r), 3.0)
    # handle rims
    for sx in (-1, 1):
        s = sl_side(G, sx, (XO - 9, D / 2 - 70, H - 60), (XO + 1, D / 2 + 70, H - 4))
        x, y, z = G.xyz(s)
        xa = sx * x
        d2 = handle_d(p, y, z)
        ring = np.maximum(d2 - HANDLE['rim'], -d2)
        G.put(s, T.rext(ring, xa, XO - 7.0, XO, 1.5), 3.0)
    # fan ring and the four bosses
    s = G.sl((-FAN_R1 - 30, D / 2 - FAN_R1 - 30, H - 12), (FAN_R1 + 30, D / 2 + FAN_R1 + 30, H + 2))
    x, y, z = G.xyz(s)
    rr = np.hypot(x, y - D / 2)
    d = T.rext(np.maximum(FAN_R0 - rr, rr - FAN_R1), z, H - 8, H + 4, 1.5)
    for bx_ in (-FAN_S, FAN_S):
        for by in (-FAN_S, FAN_S):
            q = np.array([bx_, D / 2 + by])
            boss = np.hypot(x - q[0], y - q[1]) - 5.5
            arm = T.seg2(x, y, q, np.array([0.0, D / 2]) + (FAN_R1 - 2) * (q - [0, D / 2]) / np.linalg.norm(q - [0, D / 2])) - 3.5
            d = T.smin(d, T.rext(np.minimum(boss, arm), z, H - 8, H + 4, 1.2), 3.0)
    G.put(s, d, 3.0)


def closed_shell(G, p, skin=SKIN):
    """Side skins behind the relief, a back panel with a cable slot, a solid floor, and a grille in the fan ring."""
    XO, H, ZT = p['XO'], p['H'], p['ZT']
    for sx in (-1, 1):
        s = sl_side(G, sx, (XO - skin[0] - 2, PD - 6, 2), (XO - skin[1] + 2, D - PD + 6, H - 2))
        x, y, z = G.xyz(s)
        xa = sx * x
        G.put(s, T.rext(T.rrect2(y, z, (PD - 3, 5), (D - PD + 3, H - 5), 2.0) + 0 * xa, xa, XO - skin[0], XO - skin[1], 0.8), 2.5)
    s = G.sl((-XO, D - 8, 0), (XO, D + 2, H))
    x, y, z = G.xyz(s)
    back = T.rext(T.rrect2(x, z, (-XO + 3, 4), (XO - 3, H - 4), 2.0) + 0 * y, y, D - 3.0, D + 2, 0.8)
    hl = 45.0 if p['size'] == '10' else 30.0
    slot = T.seg2(x, z, np.array([-hl, ZB + 18.0]), np.array([hl, ZB + 18.0])) - 10.0
    G.put(s, np.maximum(back, -(slot + 0 * y)), 2.5)
    s = G.sl((-XO, 0, -3), (XO, D, 8))
    x, y, z = G.xyz(s)
    G.put(s, T.rext(T.rrect2(x, y, (-XO + 3, 3), (XO - 3, D - 3), 3.0) + 0 * z, z, -3, 3.2, 0.8), 3.0)
    s = G.sl((-FAN_R0 - 3, D / 2 - FAN_R0 - 3, H - 8), (FAN_R0 + 3, D / 2 + FAN_R0 + 3, H + 2))
    x, y, z = G.xyz(s)
    px, py = x, y - D / 2
    rr = np.hypot(px, py)
    g = np.minimum.reduce([np.abs(rr - rc) - 1.3 for rc in (13.0, 25.5, 38.0, 50.5)] + [rr - 6.0])
    for a in np.radians([45, 135, 225, 315]):
        g = np.minimum(g, T.seg2(px, py, np.zeros(2), (FAN_R0 + 2) * np.array([np.cos(a), np.sin(a)])) - 1.6)
    g = np.maximum(g, rr - FAN_R0 - 2)
    G.put(s, T.rext(g, z, H - 3.2, H + 3, 0.6), 1.5)


def organic_holes(p, x, y, avoid):
    """Round vent holes of varying size scattered like bone pores (smaller toward the edges)."""
    from scipy.spatial import cKDTree
    XO = p['XO']
    rng = np.random.default_rng(13 if p['size'] == '10' else 17)
    S = K.seeds((-XO + 12, 12), (XO - 12, D - 12), lambda q: 10.5, rng, tries=20000)
    edge = np.minimum(XO - 12 - np.abs(S[:, 0]), np.minimum(S[:, 1] - 12, D - 12 - S[:, 1]))
    r = 1.6 + 2.4 * np.clip(edge / 30.0, 0, 1)
    kd = cKDTree(S)
    shp = np.broadcast(x, y).shape
    X, Y = np.broadcast_to(x, shp).ravel(), np.broadcast_to(y, shp).ravel()
    dd, ii = kd.query(np.c_[X, Y], k=3)
    h = np.min(dd - r[ii], axis=1).reshape(shp)
    return np.maximum(h, -avoid)


def details(p, m):
    """Exact cuts on the finished part: flat sides, U marks, rubber feet, cable comb, fan opening and screw holes."""
    XO, XI, H = p['XO'], p['XI'], p['H']
    m = m - K.bx(XO, 900, -50, 300, -50, 900) - K.bx(-900, -XO, -50, 300, -50, 900)
    cuts = []
    for u in range(p['NU'] + 1):
        z = ZB + u * U
        for sx in (-1, 1):
            x0, x1 = sorted((sx * (XI + 1.2), sx * (XO - 1.2)))
            cuts.append(K.bx(x0, x1, -1, 0.6, z - 0.35, z + 0.35))
    for sx in (-1, 1):
        for y in (9.0, D - 9.0):
            cuts.append(b.cyl_z(sx * (XO - 8.0), y, 10.6, -1, 1.6))
    if not CLOSED:
        for x in np.arange(-XI + 10, XI - 9, 14.0):
            cuts.append(K.bx(x - 2.2, x + 2.2, D - PD - 1, D + 1, ZB - 9, ZB))
        cuts.append(b.cyl_z(0, D / 2, 2 * FAN_R0, H - 20, H + 1, n=128))
    for bx_ in (-FAN_S, FAN_S):
        for by in (-FAN_S, FAN_S):
            cuts.append(b.cyl_z(bx_, D / 2 + by, 4.3, H - 20, H + 1))
    return m - b.Manifold.batch_boolean(cuts, b.OpType.Add)


def handle_cut(G, p):
    for sx in (-1, 1):
        s = sl_side(G, sx, (p['XO'] - 20, D / 2 - 60, p['H'] - 50), (p['XO'] + 2, D / 2 + 60, p['H'] - 14))
        x, y, z = G.xyz(s)
        G.put(s, handle_d(p, y, z) + 0 * x, 1.5, op='sub')


# ----------------------------------------------------------------------------- E. gyroid
def gyroid(x, y, z, L):
    k = 2 * np.pi / L
    return (np.sin(k * x) * np.cos(k * y) + np.sin(k * y) * np.cos(k * z) + np.sin(k * z) * np.cos(k * x)), k


def concept_E(G, p):
    XO, H = p['XO'], p['H']
    L = 17.0 if p['size'] == '10' else 15.0
    for sx in (-1, 1):
        s = sl_side(G, sx, (XO - 14, PD - 4, 4), (XO + 1, D - PD + 4, H - 4))
        x, y, z = G.xyz(s)
        xa = sx * x
        g, k = gyroid(xa, y, z, L)
        near = np.maximum(np.exp(-np.clip(np.minimum(y - PD, D - PD - y), 0, None) / 16.0), np.exp(-z / 50.0))
        d = (np.abs(g) - (0.3 + 0.62 * near)) / (1.3 * k)
        d = T.smax(d, T.round_box(xa, y, z, (XO - (11.4 if CLOSED else 9), PD - 2, 6), (XO, D - PD + 2, H - 6), 1.0), 1.0)
        G.put(s, d, 3.0)
    for z0, z1, tt in ((H - 9, H, 0.55),) + (() if CLOSED else ((0, 8, 0.8),)):
        s = G.sl((-XO + 4, PD - 4, z0 - 2), (XO - 4, D - PD + 4, z1 + 2))
        x, y, z = G.xyz(s)
        g, k = gyroid(x, y, z, L)
        d = (np.abs(g) - tt) / (1.3 * k)
        d = T.smax(d, T.round_box(x, y, z, (-XO + 6, PD - 2, z0), (XO - 6, D - PD + 2, z1), 1.0), 1.0)
        if z0 > 0:
            d = np.maximum(d, FAN_R0 + 1 - np.hypot(x, y - D / 2))
        G.put(s, d, 3.0)


# ----------------------------------------------------------------------------- F. branching bone
def grow(root, ang, length, r, depth, rng, rect, out, spread=26.0, shrink=0.74):
    a = np.radians(ang)
    d = np.array([np.cos(a), np.sin(a)])
    end = root + length * d
    (y0, z0), (y1, z1) = rect
    hit = False
    ts = []
    for i, (lo, hi) in enumerate(((y0, y1), (z0, z1))):
        if abs(d[i]) > 1e-9:
            for lim in (lo, hi):
                t = (lim - root[i]) / d[i]
                if 0 < t < length:
                    ts.append(t)
    if ts:
        end = root + min(ts) * d
        hit = True
    out.append((root.copy(), end.copy(), r, r * 0.82, depth))
    if hit or depth == 0:
        return
    for sg in (-1, 1):
        grow(end, ang + sg * spread + rng.normal(0, 6), length * shrink * rng.uniform(0.9, 1.1), r * 0.8, depth - 1, rng,
             rect, out, spread, shrink)


def bone(G, a, c, ra, rc, bow, waist=0.22, n=None, k=5.0):
    a, c = np.asarray(a, float), np.asarray(c, float)
    ln = float(np.linalg.norm(c - a))
    if ln < 2.0:
        return
    n = n or int(np.clip(ln / 4.0, 3, 18))                   # spans longer than the radius change: no degenerate cones
    P = T.bez([a, (a + c) / 2 + np.asarray(bow, float), c], n)
    s = np.linspace(0, 1, n)
    T.tube(G, P, (ra + (rc - ra) * s) * (1 - waist * np.sin(np.pi * s)), k)


def concept_F(G, p):
    XO, H = p['XO'], p['H']
    rng = np.random.default_rng(3 if p['size'] == '10' else 5)
    rect = ((PD - 1, 6.0), (D - PD + 1, H - 6.0))
    segs = []
    L0 = 0.30 * H
    grow(np.array([PD + 2, 8.0]), 64, L0, 6.5, 4, rng, rect, segs)
    grow(np.array([D - PD - 2, 8.0]), 116, L0, 6.5, 4, rng, rect, segs)
    grow(np.array([PD + 2, H - 8.0]), -58, 0.7 * L0, 5.0, 3, rng, rect, segs)
    grow(np.array([D - PD - 2, H - 8.0]), -122, 0.7 * L0, 5.0, 3, rng, rect, segs)
    for sx in (-1, 1):
        for a2, c2, ra, rc, dep in segs:
            ln = np.linalg.norm(c2 - a2)
            nrm = np.array([-(c2 - a2)[1], (c2 - a2)[0]]) / max(ln, 1e-6)
            x0 = XO - (4.0 if CLOSED else 5.5)
            xa = x0 + (1.6 if dep % 2 else -1.6)
            xc = x0 + (-1.6 if dep % 2 else 1.6)
            bw = rng.normal(0, 0.07) * ln * nrm
            f = 0.85 if CLOSED else 1.0
            bone(G, (sx * xa, a2[0], a2[1]), (sx * xc, c2[0], c2[1]), ra * f, max(rc * f, 2.6), (0, bw[0], bw[1]))
    # roof: from the four corners into the fan ring
    c0 = np.array([0.0, D / 2])
    for sx in (-1, 1):
        for y in (PD / 2 + 2, D - PD / 2 - 2):
            root = np.array([sx * (XO - 6), y])
            ang = np.degrees(np.arctan2(*(c0 - root)[::-1]))
            for sg in (-1, 0, 1):
                a2 = ang + sg * 30
                e = root + 0.55 * np.linalg.norm(c0 - root) * np.array([np.cos(np.radians(a2)), np.sin(np.radians(a2))])
                if np.linalg.norm(e - c0) < FAN_R1:
                    e = c0 + (FAN_R1 - 2) * (e - c0) / np.linalg.norm(e - c0)
                tip = c0 + (FAN_R1 - 2) * (e - c0) / np.linalg.norm(e - c0)
                bone(G, (root[0], root[1], H - 6), (e[0], e[1], H - 5.5), 6.0, 4.2, (0, 0, 1.5))
                bone(G, (e[0], e[1], H - 5.5), (tip[0], tip[1], H - 5), 4.2, 3.8, (0, 0, 0), waist=0.1)
    for sx in (-1, 1):                                       # under the floor: an X
        bone(G, (sx * (XO - 6), PD / 2, 6), (-sx * (XO - 6), D - PD / 2, 6), 6.5, 6.5, (0, 0, 0), waist=0.35, k=6.0)
    if CLOSED:                                               # a roof over the branches, pierced with bone-like pores
        s = G.sl((-XO, 0, H - 8), (XO, D, H + 2))
        x, y, z = G.xyz(s)
        rr = np.hypot(x, y - D / 2)
        roof = T.rext(T.rrect2(x, y, (-XO + 4, 4), (XO - 4, D - 4), 4.0) + 0 * z, z, H - 3.2, H + 3, 0.6)
        roof = np.maximum(roof, FAN_R0 - rr)
        holes = organic_holes(p, x, y, rr - FAN_R1 - 3.0)
        G.put(s, np.maximum(roof, -(holes + 0 * z)), 2.0)


# ----------------------------------------------------------------------------- G. skin with relief truss
def topo_wall_handle(p, h=1.5, vf=0.24):
    from simp import optimise
    H = p['H']
    ncol, nrow = int(round(D / h)), int(round(H / h))
    yc = (np.arange(ncol) + 0.5) * h
    zc = H - (np.arange(nrow) + 0.5) * h
    Yc, Zc = np.meshgrid(yc, zc)
    hd = handle_d(p, Yc, Zc)
    pv = hd < 0
    ps = ((Yc < PD) | (Yc > D - PD) | (Zc < 10) | (Zc > H - 10) | (hd < HANDLE['rim'])) & ~pv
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
    grip = np.abs(handle_d(p, YJ, ZI) - HANDLE['rim'] / 2) < h
    loads = [load(top, 1, 0), load(top, -1, 0),
             load(rack & (np.abs(YJ - PD) < h / 2 + 1e-6), 0, -0.75) + load(rack & (np.abs(YJ - (D - PD)) < h / 2 + 1e-6), 0, -0.25),
             load(grip, 0, 1.0)]                              # carried by the handle
    path = os.path.join(K.OUT, f'rack_G_{p["size"]}_rho.npz')
    if os.path.exists(path):
        rho = np.load(path)['rho']
    else:
        rho, _ = optimise(nrow, ncol, loads, fixed, ps, pv, vf, rmin=3.2, am=False, weights=[1, 1, 1.2, 0.8], verbose=False)
        np.savez_compressed(path, rho=rho)
    up = 4
    r = np.pad(rho, 2, mode='edge')
    rf = ndimage.zoom(r, up, order=3, grid_mode=True, mode='nearest')
    rf = ndimage.gaussian_filter(rf, 1.2 / (h / up))
    kk = (np.arange(rf.shape[1]) + 0.5) / up - 2.0
    ys, zs = kk * h, H - ((np.arange(rf.shape[0]) + 0.5) / up - 2.0) * h
    dom = box(0, 0, D, H)
    g = b.filled_polys(ys, zs[::-1], rf[::-1]).intersection(dom)
    g = g.buffer(-1.4, quad_segs=12).buffer(1.4, quad_segs=12)
    frame = unary_union([box(0, 0, PD, H), box(D - PD, 0, D, H), box(0, 0, D, 10), box(0, H - 10, D, H)])
    g = unary_union([g, frame]).buffer(4.5, quad_segs=12).buffer(-4.5, quad_segs=12).intersection(dom)
    return b.fill_small(g, Polygon(), min_area=80.0)


def hex_holes(u, v, pitch, rin):
    """Signed distance to a hexagonal lattice of holes (inradius rin, pointy side along v)."""
    hr = pitch * np.sqrt(3) / 2
    best = np.full(np.broadcast(u, v).shape, 1e9, np.float32)
    j0 = np.floor(v / hr)
    for dj in (0, 1):
        j = j0 + dj
        off = np.mod(j, 2) * pitch / 2
        uc = np.round((u - off) / pitch) * pitch + off
        px, py = np.abs(u - uc), np.abs(v - j * hr)
        kx, ky, kz = -0.866025404, 0.5, 0.577350269
        dd = np.minimum(kx * px + ky * py, 0)
        px, py = px - 2 * dd * kx, py - 2 * dd * ky
        cl = np.clip(px, -kz * rin, kz * rin)
        dist = np.hypot(px - cl, py - rin) * np.sign(py - rin)
        best = np.minimum(best, dist)
    return best


def concept_G(G, p):
    XO, H = p['XO'], p['H']
    g = topo_wall_handle(p)
    d2 = T.sdf2(g, G.ax[1].astype(float), G.ax[2].astype(float))       # (y, z)
    for sx in (-1, 1):
        s = sl_side(G, sx, (XO - 10, -2, -2), (XO + 1, D + 2, H + 2))
        x, y, z = G.xyz(s)
        xa = sx * x
        dd = d2[s[1], s[2]][None, :, :]
        truss = T.rext(dd, xa, XO - 6.0, XO + 3.0, 1.6)                   # relief on the outside
        skin = T.rext(T.rrect2(y, z, (PD - 2, 8), (D - PD + 2, H - 8), 2.0) + 0 * xa, xa, XO - 7.4, XO - 5.4, 0.6)
        rin = 1.6 + 1.6 * np.clip((dd - 3.0) / 10.0, 0, 1)
        holes = np.maximum(hex_holes(y + 0 * xa, z + 0 * xa, 8.5, rin), 3.4 - dd)
        if not CLOSED:
            skin = np.maximum(skin, -holes)
        G.put(s, np.minimum(truss, skin), 2.5)
    # roof: perforated skin, four ribs underneath from the ring to the corners
    s = G.sl((-XO, 0, H - 12), (XO, D, H + 2))
    x, y, z = G.xyz(s)
    rr = np.hypot(x, y - D / 2)
    skin = T.rext(T.rrect2(x, y, (-XO + 4, 4), (XO - 4, D - 4), 4.0), z, H - 2.6, H + 3, 0.6)
    ribs = np.full(np.broadcast(x, y).shape, 1e9, np.float32)
    for sx in (-1, 1):
        for yy in (PD / 2, D - PD / 2):
            ribs = np.minimum(ribs, T.seg2(x, y, np.array([0, D / 2]), np.array([sx * (XO - 6), yy])) - 3.2)
    ribs = T.rext(np.maximum(ribs, FAN_R0 - rr), z, H - 8, H + 3, 1.4)
    far = np.minimum(np.minimum(rr - FAN_R1, XO - 10 - np.abs(x)), np.minimum(y - PD, D - PD - y))
    far = np.minimum(far, (np.minimum.reduce([T.seg2(x, y, np.array([0, D / 2]), np.array([sx * (XO - 6), yy]))
                                              for sx in (-1, 1) for yy in (PD / 2, D - PD / 2)]) - 3.2))
    holes = np.maximum(hex_holes(x, y, 9.0, 1.8 + 1.6 * np.clip(far / 14.0, 0, 1)), 3.0 - far)
    skin = np.maximum(skin, -holes)
    if CLOSED:
        skin = np.maximum(skin, FAN_R0 - rr)
    G.put(s, np.minimum(skin, ribs), 3.0)
    if CLOSED:
        return
    s = G.sl((-XO, 0, -2), (XO, D, 10))
    x, y, z = G.xyz(s)
    bot = T.rext(T.rrect2(x, y, (-XO + 4, 4), (XO - 4, D - 4), 4.0), z, -3, 2.6, 0.6)
    far = np.minimum(XO - 12 - np.abs(x), np.minimum(y - PD - 2, D - PD - 2 - y))
    holes = np.maximum(hex_holes(x, y, 9.0, 2.8), 2.0 - far)
    G.put(s, np.maximum(bot, -holes), 3.0)


# ----------------------------------------------------------------------------- H. twisted fins
def concept_H(G, p):
    XO, H = p['XO'], p['H']
    fw, ft, rr_ = (10.0 if CLOSED else 13.0), 2.4, 1.0
    pitch = 10.5
    ys = np.arange(PD + 7, D - PD - 6, pitch)
    ys = ys + (D - PD - 7 - ys[-1]) / 2 - 0.0
    z0, z1 = 8.0, H - 8.0
    for sx in (-1, 1):
        s = sl_side(G, sx, (XO - 16, PD - 2, z0 - 2), (XO + 1, D - PD + 2, z1 + 2))
        x, y, z = G.xyz(s)
        xa = sx * x
        u = np.clip((z - z0) / (z1 - z0), 0, 1)
        phi = np.radians(62.0) * (2 * u - 1) * sx
        c, sn = np.cos(phi), np.sin(phi)
        dx = xa - (XO - (5.5 if CLOSED else 7.5))
        d = np.full(np.broadcast(xa, y, z).shape, 1e9, np.float32)
        for yi in ys:
            dy = y - yi
            a = dx * c + dy * sn
            bb = -dx * sn + dy * c
            qa, qb = np.abs(a) - (fw / 2 - rr_), np.abs(bb) - (ft / 2 - rr_)
            d = np.minimum(d, np.hypot(np.maximum(qa, 0), np.maximum(qb, 0)) + np.minimum(np.maximum(qa, qb), 0) - rr_)
        d = np.maximum(d, T.round_box(xa, y, z, (XO - (11.2 if CLOSED else 15), PD - 1, z0 - 4), (XO, D - PD + 1, z1 + 4), 1.0))
        G.put(s, d, 2.5)
    # roof: tilted radial blades round the fan ring, like a turbine
    s = G.sl((-XO, 0, H - 12), (XO, D, H + 2))
    x, y, z = G.xyz(s)
    px, py = x, y - D / 2
    rr = np.hypot(px, py)
    th = np.arctan2(py, px)
    nb = 28
    tilt = np.radians(38.0)
    dphi = (np.mod(th, 2 * np.pi / nb) - np.pi / nb)
    t_ = rr * np.sin(dphi)                                     # across the blade
    zc = z - (H - 5.0)
    bt = t_ * np.cos(tilt) - zc * np.sin(tilt)
    bh = t_ * np.sin(tilt) + zc * np.cos(tilt)
    blade = np.maximum(np.abs(bt) - 1.2, np.abs(bh) - 6.0)
    blade = np.maximum(blade, FAN_R1 - 2 - rr)
    blade = np.maximum(blade, T.round_box(x, y, z, (-XO + 4, PD - 2, H - 10), (XO - 4, D - PD + 2, H + 3), 1.0))
    G.put(s, blade, 2.0)
    # floor: a plinth with two diagonal bars
    s = G.sl((-XO, 0, -2), (XO, D, 12))
    x, y, z = G.xyz(s)
    d = np.minimum(T.seg2(x, y, np.array([-XO + 8, 10.0]), np.array([XO - 8, D - 10])),
                   T.seg2(x, y, np.array([XO - 8, 10.0]), np.array([-XO + 8, D - 10]))) - 5.0
    G.put(s, T.rext(d, z, -3, 7.0, 2.0), 4.0)


CONCEPTS = dict(E=concept_E, F=concept_F, G=concept_G, H=concept_H)


def build(c, s):
    t0 = time.time()
    p = K.geo(s)
    XO, H = p['XO'], p['H']
    G = T.Grid((-XO - 14, -6, -6), (XO + 14, D + 6, H + 6), h=STEP)
    chassis(G, p)
    CONCEPTS[c](G, p)
    if CLOSED:
        closed_shell(G, p, (7.4, 5.4) if c == 'G' else SKIN)
    handle_cut(G, p)
    m = T.to_manifold(G)
    m = K.finish(p, m)
    m = details(p, m)
    parts = sorted(m.decompose(), key=lambda q: -q.volume())
    m = parts[0].simplify(0.015)
    bb = m.bounding_box()
    res = dict(crumbs=len(parts) - 1, volume_cm3=round(m.volume() / 1000, 1), tris=m.num_tri(),
               size=[round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(bb[5] - bb[2], 1)],
               opening_mm3=round((m ^ K.bx(-p['XI'] + 0.1, p['XI'] - 0.1, 0.1, D - PD - 0.1, ZB + 0.1, p['ZT'] - 0.1)).volume(), 1),
               secs=round(time.time() - t0))
    b.write_stl(m, os.path.join(K.OUT, f'rack_{c}{"c" if CLOSED else ""}_{s}.stl'))
    return res


if __name__ == '__main__':
    out = {}
    for c in ([a for a in sys.argv[1:] if not a.startswith('--')] or list(CONCEPTS)):
        for s in ('10', '6'):
            key = f'{c}{"c" if CLOSED else ""}_{s}'
            out[key] = build(c, s)
            print(key, out[key], flush=True)
    path = os.path.join(K.OUT, 'rack.json')
    old = json.load(open(path)) if os.path.exists(path) else {}
    old.update(out)
    json.dump(old, open(path, 'w'), indent=1)
