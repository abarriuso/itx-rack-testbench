"""ITX test bench for an ATX PSU with a 6" rack front (bay2rack interface).

Use coordinates (mm): x = width (0..170, left to right seen from the front),
y = depth (0 = front / rack, 170 = rear / PSU), z = height (0 = desk, H = top where the ITX board sits).
Printed upside down (top ring on the bed), like the original: no supports.

  python bench.py 2      -> 2U example
  python bench.py 3      -> 3U example
"""
import os, sys, json, zipfile, time
import numpy as np
import contourpy
import shapely
from scipy import ndimage
from shapely.geometry import Polygon, MultiPolygon, box, Point
from shapely.ops import unary_union
from manifold3d import Manifold, CrossSection, FillRule, OpType

sys.path.insert(0, os.path.dirname(__file__))
from simp import optimise

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)

# ----------------------------------------------------------------------------- parameters
W = D = 170.0                 # footprint of the original part: unchanged
U = 44.45                     # rack unit
PANEL_W = 152.4               # bay2rack rack_std = "6in"
HOLE_S = 152.4 - (254 - 236.525)          # 134.925 mm between rack hole centres
EIA = (6.35, 22.225, 38.1)    # bay2rack hole_pattern = "eia" (3 per U): every bay2rack panel fits
INS_D, INS_L = 6.4, 9.5       # bay2rack hw("M5") heat-set insert (rack_screw = M5, rack_fixing = heatset)
PANEL_T = 3.0                 # bay2rack panel_t: panels sit in a 3 mm recess, flush with the front
X_IN = HOLE_S / 2 - (INS_D / 2 + 2.4)     # bay2rack x_in: half width of the rack opening (61.86)
Z0 = 3.0                      # bottom of the rack units
TOP_M = 8.0                   # top beam above the rack units
POST_D = 16.0                 # depth of the rack posts
T_SIDE, T_REAR, T_RING = 4.5, 4.0, 2.4
T_SKIN = 0.9                  # side walls: a thin closed skin on the inside (2 perimeters) ...
T_TRUSS = T_SIDE - T_SKIN     # ... and the generative truss in relief on the outside
RMIN = 4.0                    # topology filter radius: members >= ~8 mm, few large holes (PETG: few retractions)
MIN_HOLE = 150.0              # openings / pockets smaller than this (mm2) are filled
VF_SIDE, VF_REAR = 0.25, 0.35
# finish of the optimised outlines
R_OPEN, R_CLOSE = 0.8, 3.0    # rounded member edges, filleted joints between members and with the frame
SIGMA = 0.6                   # blur of the density field before contouring (mm): no pixel wobble
AM_RES = 0.2                  # raster of the exact 45 deg pass on the finished outlines
BEVEL_SIDE, BEVEL_REAR = 1.0, 0.8          # 45 deg chamfer round the openings, on the outer face
CORNER_R, EDGE_C = 4.0, 0.8   # vertical outer corners; chamfer of the outer edges on the bed and on the desk
RING_W = 10.0                 # top ring width (ITX holes are 4.9 / 6.35 mm from the edges)
RING_R = 30.0                 # inner corners of the ring: round fillets instead of gussets
BOSS_D, BOSS_H = 10.0, 8.0    # under the ring, around the board holes
ITX_HOLES = [(6.35, 4.9), (163.83, 4.9), (163.83, 137.0), (6.35, 159.85)]   # measured on the original
ITX_INS_D, ITX_INS_L, ITX_THRU = 4.2, 6.0, 3.2                              # M3 heat-set insert (bay2rack hw M3)
# ATX PSU: 150 x 86 x 140, rear face against the inner face of the rear wall, sitting on the desk
PSU = dict(w=150.0, h=86.0, d=140.0)
PSU_X0 = (W - PSU['w']) / 2                # 10
PSU_Y1 = D - T_REAR                        # 166 (rear face of the PSU)
PSU_Y0 = PSU_Y1 - PSU['d']                 # 26
# ATX rear holes seen from outside, from the lower left corner of the 150 x 86 face: (6,16) (6,80) (144,80) (120,6)
# (NopSCADlib ATX500).  Fan up, fan down and mirrored mountings all land on these features:
PSU_SLOTS = [(6, 6, 16), (6, 70, 80), (144, 6, 16), (144, 70, 80)]          # x, z0, z1 (vertical slots)
PSU_HOLES = [(30, 80), (120, 80)]
PSU_SCREW_D = 3.8             # #6-32 clearance
PSU_CBORE_D, PSU_CBORE_T = 8.0, 1.6        # leaves 2.4 mm so the stock 6 mm PSU screws reach
OPEN_X = (PSU_X0 + 11.5, PSU_X0 + 138.5)   # rear opening (open to the desk): inlet, switch, vents
OPEN_Z1 = 75.0
OPEN_R = 8.0                  # its upper corners
# 3U: a 3.5" disk in a bay2rack dev1 tray in the top U, resting at the back on two ledges
HDD = dict(w=101.6, h=26.1, d=147.0)
DEV1_D = 155.0                # dev1_dims = [101.6, 26.1, 155]: the tunnel then reaches the ledges
MOUNT_CLEAR, MOUNT_WALL = 0.6, 2.0          # bay2rack defaults (mount_clear, mount_wall)
LEDGE_X = (40.0, 130.0)       # on the ribs of the upper PSU screws
LEDGE_W, LEDGE_FLAT, LEDGE_GAP = 7.0, 4.0, 0.4   # the panel slots (panel_hole_slot = 2) let the tray settle on them


def dims(nu):
    H = Z0 + nu * U + TOP_M
    return dict(nu=nu, H=H, rack_z0=Z0, rack_z1=Z0 + nu * U)


def hdd_tunnel(d):
    """Outer box of the bay2rack dev1 tunnel in the top U: x0, x1, y0, y1, z0, z1."""
    cw, ch = HDD['w'] + MOUNT_CLEAR, HDD['h'] + MOUNT_CLEAR
    zp = d['rack_z1'] - U + 0.395                       # bottom edge of the top panel
    z0 = zp + (U - 0.79 - ch) / 2 - MOUNT_WALL          # bay2rack tunnel_z0, centred in the 1U plate
    return (W / 2 - cw / 2 - MOUNT_WALL, W / 2 + cw / 2 + MOUNT_WALL, PANEL_T,
            PANEL_T + DEV1_D + MOUNT_CLEAR + 6, z0, z0 + ch + 2 * MOUNT_WALL)


def rrect(x0, y0, x1, y1, r, n=24):
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=n) if r > 0 else box(x0, y0, x1, y1)


# ----------------------------------------------------------------------------- 2D problems
def grid(L, H, h):
    ncol = int(round(L / h))
    nrow = int(np.ceil(H / h - 1e-6))
    return ncol, nrow, L / ncol, H / nrow


def elem_centres(L, H, ncol, nrow):
    hy, hz = L / ncol, H / nrow
    c = (np.arange(ncol) + 0.5) * hy
    r = np.arange(nrow)
    zc = H - (r + 0.5) * hz                 # row 0 on the bed = top of the bench
    return np.meshgrid(zc, c, indexing='ij')[::-1]   # (U, Z) arrays (nrow, ncol)


def node_ids(nrow, i, j):
    return j * (nrow + 1) + i


def side_geom(d):
    """Passive regions of a side wall, in (y, z)."""
    H = d['H']
    solid = unary_union([box(0, 0, 8.0, H), box(D - 5.0, 0, D, H), box(0, H - 4.0, D, H)])
    # cable window behind the rack posts, under the ring: PSU leads out to the board, front-panel wires
    win = box(POST_D + 8, H - 40, POST_D + 58, H - 14)
    void = win
    return solid, void


def side_window(d, r=5.0):
    """The cable window through the skin, (y, z): rounded top, 45 deg pointed bottom (a gable when printed)."""
    H = d['H']
    y0, y1, zt, zs = POST_D + 10, POST_D + 54, H - 14, H - 30
    half = (y1 - y0) / 2
    top = unary_union([box(y0, zs, y1, zt - r), box(y0 + r, zt - r, y1 - r, zt),
                       Point(y0 + r, zt - r).buffer(r, quad_segs=12), Point(y1 - r, zt - r).buffer(r, quad_segs=12)])
    return top.union(Polygon([(y0, zs), (y0 + half, zs - half), (y1, zs)]))


def rear_geom(d):
    """Passive regions of the rear wall, in (x, z)."""
    H, nu = d['H'], d['nu']
    pads = []
    for (px, z0, z1) in PSU_SLOTS:
        x = PSU_X0 + px
        pads.append(Point(x, z0).buffer(5.5).union(Point(x, z1).buffer(5.5)).convex_hull)
    for (px, z) in PSU_HOLES:
        # pad + rib up to the top band: printed upside down, a lone round pad would start in mid-air
        x = PSU_X0 + px
        pads.append(Point(x, z).buffer(5.5).union(box(x - 3.5, z, x + 3.5, H)))
    # columns beside the PSU: solid, full height (21.5 mm wide, they carry the PSU screws); the band above is designed
    solid = unary_union([box(0, 0, OPEN_X[0], H), box(OPEN_X[1], 0, W, H),
                         box(0, 0, T_SIDE, H), box(W - T_SIDE, 0, W, H), box(0, H - 4.0, W, H)] + pads)
    void = rrect(OPEN_X[0], -20, OPEN_X[1], OPEN_Z1, OPEN_R)
    # over the PSU: a window with a clean, straight band above it, clear of the ribs of the top PSU screws (x 40 / 130)
    # 3U: the top bay's network and power leads leave through it
    win = rrect(48, 60, 122, H - 16, 6.0) if nu >= 3 else rrect(48, 60, 122, H - 12, 6.0)
    void = void.union(win).buffer(4.0, quad_segs=12).buffer(-4.0, quad_segs=12)      # rounded where they meet
    solid = solid.union(box(48, win.bounds[3] - 8, 122, H).difference(void))
    solid = solid.difference(void)
    return solid, void


def rasterise(geom, U_, Z_):
    pts = shapely.points(U_.ravel(), Z_.ravel())
    return shapely.contains(geom, pts).reshape(U_.shape) if not geom.is_empty else np.zeros(U_.shape, bool)


def side_problem(d, h):
    H = d['H']
    ncol, nrow, hy, hz = grid(D, H, h)
    Yc, Zc = elem_centres(D, H, ncol, nrow)
    solid, void = side_geom(d)
    ps, pv = rasterise(solid, Yc, Zc), rasterise(void, Yc, Zc)
    ndof = 2 * (nrow + 1) * (ncol + 1)
    yj = np.arange(ncol + 1) * hy
    zi = H - np.arange(nrow + 1) * hz
    # supports: floor nodes under the front posts and the rear columns
    fx = [j for j in range(ncol + 1) if yj[j] <= POST_D + 1e-6 or yj[j] >= D - 5.0 - 1e-6]
    fixed = np.array([2 * node_ids(nrow, nrow, j) + k for j in fx for k in (0, 1)])
    top = [node_ids(nrow, 0, j) for j in range(ncol + 1)]
    loads = []
    f = np.zeros(ndof); f[2 * np.array(top) + 1] = 1.0 / len(top); loads.append(f)          # board + cooler (down)
    f = np.zeros(ndof); f[2 * np.array(top)] = 0.5 / len(top); loads.append(f)              # racking +y
    f = np.zeros(ndof); f[2 * np.array(top)] = -0.5 / len(top); loads.append(f)             # racking -y
    rz = [i for i in range(nrow + 1) if d['rack_z0'] <= zi[i] <= d['rack_z1']]
    fr = [node_ids(nrow, i, 0) for i in rz]
    f = np.zeros(ndof); f[2 * np.array(fr)] = 0.5 / len(fr); loads.append(f)                # pushing the rack panels
    return dict(nrow=nrow, ncol=ncol, loads=loads, fixed_dofs=fixed, passive_solid=ps, passive_void=pv,
                L=D, H=H, hy=hy, hz=hz)


def rear_problem(d, h):
    H = d['H']
    ncol, nrow, hx, hz = grid(W, H, h)
    Xc, Zc = elem_centres(W, H, ncol, nrow)
    solid, void = rear_geom(d)
    ps, pv = rasterise(solid, Xc, Zc), rasterise(void, Xc, Zc)
    ndof = 2 * (nrow + 1) * (ncol + 1)
    xj = np.arange(ncol + 1) * hx
    zi = H - np.arange(nrow + 1) * hz
    fx = [j for j in range(ncol + 1) if xj[j] <= OPEN_X[0] + 1e-6 or xj[j] >= OPEN_X[1] - 1e-6]
    fixed = np.array([2 * node_ids(nrow, nrow, j) + k for j in fx for k in (0, 1)])
    top = [node_ids(nrow, 0, j) for j in range(ncol + 1)]
    # PSU weight hanging on its screws
    scr = []
    for (px, z0, z1) in PSU_SLOTS:
        for z in (z0, z1):
            scr.append((PSU_X0 + px, z))
    for (px, z) in PSU_HOLES:
        scr.append((PSU_X0 + px, z))
    sn = [node_ids(nrow, int(round((H - z) / hz)), int(round(x / hx))) for x, z in scr]
    loads = []
    f = np.zeros(ndof); f[2 * np.array(sn) + 1] = 1.0 / len(sn); loads.append(f)
    f = np.zeros(ndof); f[2 * np.array(top) + 1] = 1.0 / len(top); loads.append(f)
    f = np.zeros(ndof); f[2 * np.array(top)] = 0.5 / len(top); loads.append(f)
    f = np.zeros(ndof); f[2 * np.array(top)] = -0.5 / len(top); loads.append(f)
    return dict(nrow=nrow, ncol=ncol, loads=loads, fixed_dofs=fixed, passive_solid=ps, passive_void=pv,
                L=W, H=H, hy=hx, hz=hz)


def run_problem(pb, volfrac, cache, h):
    if os.path.exists(cache):
        z = np.load(cache)
        if z['rho'].shape == (pb['nrow'], pb['ncol']):
            return z['rho']
    t = time.time()
    rho, hist = optimise(pb['nrow'], pb['ncol'], pb['loads'], pb['fixed_dofs'], pb['passive_solid'],
                         pb['passive_void'], volfrac, rmin=RMIN / h)
    np.savez_compressed(cache, rho=rho, hist=np.array(hist))
    print(f'  {os.path.basename(cache)}: {time.time() - t:.0f} s', flush=True)
    return rho


def polys_of(g):
    return list(g.geoms) if hasattr(g, 'geoms') else ([g] if not g.is_empty else [])


def filled_polys(uc, zc, f, level=0.5):
    """Region f >= level of a sampled field (contourpy), as one shapely geometry."""
    gen = contourpy.contour_generator(uc, zc, f, fill_type=contourpy.FillType.OuterOffset)
    polys = []
    for pts, offs in zip(*gen.filled(level, 1e9)):
        rings = [pts[offs[k]:offs[k + 1]] for k in range(len(offs) - 1)]
        polys.append(Polygon(rings[0], rings[1:]).buffer(0))
    return unary_union(polys)


def am_fix(g, L, H, res=AM_RES):
    """Exact 45 deg in print orientation (upside down, z_print = H - z): material that a 45 deg cone from the
    bed does not reach is cut away. The polish rounds the tops of the openings (flat ceilings when printed);
    this turns them back into sharp 45 deg gables, and leaves the rest of the smooth outline untouched."""
    ncol, nrow = int(np.ceil(L / res)), int(np.ceil(H / res))
    uc = (np.arange(ncol) + 0.5) * L / ncol
    zp = (np.arange(nrow) + 0.5) * H / nrow                   # print height of the rows, row 0 on the bed
    UU, ZZ = np.meshgrid(uc, H - zp)
    R = shapely.contains_xy(g, UU, ZZ)
    P = np.zeros_like(R)
    P[0] = R[0]
    for r in range(1, nrow):
        s = P[r - 1].copy()
        s[1:] |= P[r - 1][:-1]
        s[:-1] |= P[r - 1][1:]
        P[r] = R[r] & s
    cut = R & ~P
    if not cut.any():
        return g, 0.0
    f = np.pad(cut.astype(float), 1)
    uu = np.r_[uc[0] - L / ncol, uc, uc[-1] + L / ncol]
    zz = H - np.r_[zp[0] - H / nrow, zp, zp[-1] + H / nrow]
    cutg = filled_polys(uu, zz[::-1], f[::-1]).buffer(0.12, quad_segs=4)
    return g.difference(cutg), cut.sum() * (L / ncol) * (H / nrow)


def fill_small(g, void, min_area=MIN_HOLE):
    g = unary_union([Polygon(p.exterior, [i for i in p.interiors if Polygon(i).area >= min_area]) for p in polys_of(g)])
    return g.difference(void)


def rho_to_geom(rho, pb, solid, void, up=4):
    """Density field -> finished 2D region (shapely) in the (u, z) plane of the wall: a smooth level set,
    rounded members, filleted joints, small openings filled, then the exact 45 deg pass."""
    L, H, hy, hz = pb['L'], pb['H'], pb['hy'], pb['hz']
    dom = box(0, 0, L, H)
    r = np.pad(rho, 2, mode='edge')
    rf = ndimage.zoom(r, up, order=3, grid_mode=True, mode='nearest')
    rf = ndimage.gaussian_filter(rf, SIGMA / (hy / up))
    k = (np.arange(rf.shape[1]) + 0.5) / up - 2.0
    uc = k * hy
    zc = H - ((np.arange(rf.shape[0]) + 0.5) / up - 2.0) * hz
    g = filled_polys(uc, zc[::-1], rf[::-1]).intersection(dom)
    g = g.buffer(-R_OPEN, quad_segs=16).buffer(R_OPEN, quad_segs=16)                 # round the members
    g = unary_union([g, solid]).buffer(R_CLOSE, quad_segs=16).buffer(-R_CLOSE, quad_segs=16)   # fillet the joints
    g = fill_small(g.intersection(dom).difference(void), void)
    g, cut = am_fix(g, L, H)
    g = g.simplify(0.03)
    g = unary_union([p for p in polys_of(g) if p.area > 20])
    return g, cut


# ----------------------------------------------------------------------------- 3D helpers
def cs_from_geom(g):
    rings = []
    geoms = g.geoms if hasattr(g, 'geoms') else [g]
    for p in geoms:
        ext = np.asarray(p.exterior.coords)[:-1]
        if shapely.LinearRing(ext).is_ccw is False:
            ext = ext[::-1]
        rings.append(ext)
        for it in p.interiors:
            ri = np.asarray(it.coords)[:-1]
            if shapely.LinearRing(ri).is_ccw:
                ri = ri[::-1]
            rings.append(ri)
    return CrossSection(rings, FillRule.Positive)


def extrude(g, t):
    return Manifold.extrude(cs_from_geom(g), t)


def M(mat):
    return np.asarray(mat, float)


def bx(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def teardrop2d(d, tear=True, n=48):
    """Circle of diameter d in the (x, z) plane; tear: 45 deg roof towards -z (up when printed upside down)."""
    r = d / 2
    if not tear:
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        return np.c_[r * np.cos(a), r * np.sin(a)]
    a = np.linspace(-np.pi / 4, 5 * np.pi / 4, n)
    return np.vstack([np.c_[r * np.cos(a), r * np.sin(a)], [[0, -r * np.sqrt(2)]]])


def cyl_y(x, z, d, y0, y1, tear=True):
    """Hole along +y from y0 to y1 centred at (x, z)."""
    cs = CrossSection([teardrop2d(d, tear)])
    return Manifold.extrude(cs, y1 - y0).transform(M([[1, 0, 0, x], [0, 0, 1, y0], [0, 1, 0, z]]))


def slot_y(x, z0, z1, d, y0, y1):
    return Manifold.batch_hull([cyl_y(x, z0, d, y0, y1), cyl_y(x, z1, d, y0, y1)])


def cyl_z(x, y, d, z0, z1, n=48):
    return Manifold.cylinder(z1 - z0, d / 2, d / 2, n).translate([x, y, z0])


def wall_slab(g, L, H, t, bevel, simp=0.05, tol=1e-6):
    """A wall region g extruded through t (local z, outer face at z = 0) with an exact 45 deg chamfer of size bevel
    round its openings on the outer face: every edge of an opening sweeps a cone (apex at depth bevel).
    The outline on the edge of the domain (joints with the frame) is kept."""
    slab = extrude(g, t)
    if bevel <= 0:
        return slab
    cone = Manifold.cylinder(bevel + 0.02, bevel + 0.02, 0.0, 24).translate([0, 0, -0.02])
    pieces = []
    for p in polys_of(g.simplify(simp)):
        for ring in [p.exterior] + list(p.interiors):
            c = np.asarray(ring.coords)
            for a, b_ in zip(c[:-1], c[1:]):
                m = (a + b_) / 2
                if min(m[0], L - m[0], m[1], H - m[1]) > tol:          # not on the edge of the wall
                    pieces.append(Manifold.batch_hull([cone.translate([a[0], a[1], 0]), cone.translate([b_[0], b_[1], 0])]))
    return slab - Manifold.batch_boolean(pieces, OpType.Add) if pieces else slab


def prism_x(pts_yz, x0, x1):
    """Polygon in the (y, z) plane extruded along x from x0 to x1."""
    p = np.asarray(pts_yz, float)
    if shapely.LinearRing(p).is_ccw is False:
        p = p[::-1]
    return Manifold.extrude(CrossSection([p]), x1 - x0).transform(M([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]]))


def prism_y(pts_xz, y0, y1):
    """Polygon in the (x, z) plane extruded along y from y0 to y1."""
    p = np.asarray(pts_xz, float)
    if shapely.LinearRing(p).is_ccw is False:
        p = p[::-1]
    return Manifold.extrude(CrossSection([p]), y1 - y0).transform(M([[1, 0, 0, 0], [0, 0, 1, y0], [0, 1, 0, 0]]))


def envelope(H):
    """The original footprint with rounded vertical corners and 45 deg chamfers on the bed and desk edges."""
    r, c = CORNER_R, EDGE_C
    slabs = []
    for z, inset in ((0, c), (c, 0), (H - c, 0), (H - 0.01, c)):
        g = rrect(inset, inset, W - inset, D - inset, r - inset, 16)
        slabs.append(extrude(g, 0.01).translate([0, 0, min(z, H - 0.01)]))
    return Manifold.batch_hull(slabs)


def ledges(d):
    """3U: two ledges on the ribs of the upper PSU screws, under the back end of the disk tray.
    Flat top (4 mm, the only bit printed over air), 45 deg lead-in and 45 deg underside."""
    if d['nu'] < 3:
        return []
    zt = hdd_tunnel(d)[4] - LEDGE_GAP
    yw = D - T_REAR
    prof = [(yw + 1.0, zt), (yw - LEDGE_FLAT, zt), (yw - LEDGE_FLAT - 1.5, zt - 1.5), (yw + 1.0, zt - 1.5 - LEDGE_FLAT - 2.5)]
    return [prism_x(prof, x - LEDGE_W / 2, x + LEDGE_W / 2) for x in LEDGE_X]


# ----------------------------------------------------------------------------- the bench
def build(nu, h=1.0, verbose=True, open_sides=False):
    d = dims(nu)
    H = d['H']
    tag = f'{nu}U'
    cache = os.path.join(OUT, 'build')
    os.makedirs(cache, exist_ok=True)

    sp_ = side_problem(d, h)
    rp_ = rear_problem(d, h)
    if verbose: print(f'[{tag}] H = {H:.2f} mm  side grid {sp_["ncol"]}x{sp_["nrow"]}  rear grid {rp_["ncol"]}x{rp_["nrow"]}', flush=True)
    rho_s = run_problem(sp_, VF_SIDE, os.path.join(cache, f'side_{tag}_h{h}.npz'), h)
    rho_r = run_problem(rp_, VF_REAR, os.path.join(cache, f'rear_{tag}_h{h}.npz'), h)
    g_side, cut_s = rho_to_geom(rho_s, sp_, *side_geom(d))
    g_rear, cut_r = rho_to_geom(rho_r, rp_, *rear_geom(d))
    if verbose: print(f'[{tag}] 45 deg pass removed {cut_s:.0f} mm2 (side), {cut_r:.0f} mm2 (rear)', flush=True)

    # side walls: the truss in relief outside, the skin inside; (y, z) plane, local X=y, Y=z, Z=x
    dom_s = box(0, 0, D, H)
    opening = [p for p in polys_of(dom_s.difference(g_side)) if p.intersects(side_window(d).centroid)]
    win = side_window(d).intersection(opening[0]) if opening else side_window(d)
    skin2d, _ = am_fix(dom_s.difference(win), D, H)
    if open_sides:                               # the truss alone, full thickness, open both ways
        side = wall_slab(g_side.simplify(0.1), D, H, T_SIDE, BEVEL_SIDE)   # no skin to hide 0.05 mm notches
    else:
        side = wall_slab(g_side, D, H, T_TRUSS, BEVEL_SIDE) + extrude(skin2d, T_SKIN).translate([0, 0, T_TRUSS])
    left = side.transform(M([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]]))     # -> x=Z, y=X, z=Y
    right = left.mirror([1, 0, 0]).translate([W, 0, 0])                    # truss outside on both
    # rear wall: (x, z) plane extruded along y, outer face at y = D
    rear = wall_slab(g_rear, W, H, T_REAR, BEVEL_REAR).transform(M([[1, 0, 0, 0], [0, 0, -1, D], [0, 1, 0, 0]]))

    # top ring with round inner corners (on the bed when printing) and the board bosses under it
    ring2d = box(0, 0, W, D).difference(rrect(RING_W, RING_W, W - RING_W, D - RING_W, RING_R))
    ring = extrude(ring2d, T_RING).translate([0, 0, H - T_RING])
    bosses = Manifold.batch_boolean([cyl_z(x, y, BOSS_D, H - T_RING - BOSS_H, H) for x, y in ITX_HOLES], OpType.Add)

    # front: top beam, rack posts
    # top beam over the rack opening: a C channel open towards the desk (open upwards when printing),
    # its lower back edge chamfered
    z1 = d['rack_z1']
    beam = bx(0, W, 0, POST_D, z1, H) - bx(W / 2 - X_IN, W / 2 + X_IN, 3.0, POST_D - 3.0, z1 - 1, H - T_RING)
    xc = W / 2 - HOLE_S / 2
    a, c = INS_D / 2 + 2.0, 2.0                                       # insert column: 2 mm round the inserts
    beam = beam - prism_x([(POST_D - 2.0, z1 - 0.01), (POST_D + 0.01, z1 - 0.01), (POST_D + 0.01, z1 + 2.0)], xc + a, W - xc - a)
    posts = []
    col = [(xc - a, 5.5), (xc + a, 5.5), (xc + a, POST_D - c), (xc + a - c, POST_D), (xc - a + c, POST_D), (xc - a, POST_D - c)]
    for s in (1, -1):
        def X(a_, b_):
            return (a_, b_) if s > 0 else (W - b_, W - a_)
        xa, xb = X(0, 8.5)
        posts.append(bx(xa, xb, 0, 5.5, 0, H))                       # corner lip (outside the panels)
        xa, xb = X(8.5, W / 2 - X_IN)
        posts.append(bx(xa, xb, PANEL_T, 5.5, 0, z1))                # face the panels rest on
        pts = col if s > 0 else [(W - x, y) for x, y in col[::-1]]
        posts.append(extrude(Polygon(pts), z1))                      # insert column, back edges chamfered
    body = Manifold.batch_boolean([left, right, rear, ring, bosses, beam] + posts + ledges(d), OpType.Add)

    # ---- cuts
    cuts = []
    # panel recess: 152.4 mm panels flush with the front face
    cuts.append(bx(W / 2 - PANEL_W / 2 - 0.3, W / 2 + PANEL_W / 2 + 0.3, -1, PANEL_T, -1, d['rack_z1'] + 0.01))
    # rack opening behind the panels (bay2rack x_in): nothing of the bench in the modules' way
    cuts.append(bx(W / 2 - X_IN, W / 2 + X_IN, -1, D - T_REAR - 0.01, -1, d['rack_z1']))
    rack_zs = [Z0 + u * U + o for u in range(nu) for o in EIA]
    for z in rack_zs:
        for x in (W / 2 - HOLE_S / 2, W / 2 + HOLE_S / 2):
            cuts.append(cyl_y(x, z, INS_D, PANEL_T - 0.1, PANEL_T + INS_L + 0.8))
            cuts.append(cyl_y(x, z, 5.0, PANEL_T, POST_D - 2.0))       # room for the screw tip
    # ITX inserts (from the top) + through hole
    for x, y in ITX_HOLES:
        cuts.append(cyl_z(x, y, ITX_INS_D, H - ITX_INS_L, H + 1))
        cuts.append(Manifold.cylinder(0.5, ITX_THRU / 2, ITX_INS_D / 2, 48).translate([x, y, H - ITX_INS_L - 0.5]))   # 45 deg step
        cuts.append(cyl_z(x, y, ITX_THRU, H - T_RING - BOSS_H - 1, H + 1))
    # PSU screws: slots / holes + counterbore from outside
    for (px, z0, z1) in PSU_SLOTS:
        x = PSU_X0 + px
        cuts.append(slot_y(x, z0, z1, PSU_SCREW_D, D - T_REAR - 1, D + 1))
        cuts.append(slot_y(x, z0, z1, PSU_CBORE_D, D - PSU_CBORE_T, D + 1))
    for (px, z) in PSU_HOLES:
        x = PSU_X0 + px
        cuts.append(cyl_y(x, z, PSU_SCREW_D, D - T_REAR - 1, D + 1))
        cuts.append(cyl_y(x, z, PSU_CBORE_D, D - PSU_CBORE_T, D + 1))
    part = body - Manifold.batch_boolean(cuts, OpType.Add)
    if d['nu'] >= 3:                             # the ledges stand in the rack opening on purpose
        part = Manifold.batch_boolean([part] + ledges(d), OpType.Add)
    part = part ^ envelope(H)                    # inside the original footprint, corners rounded, edges chamfered
    return part, d, dict(side=g_side, rear=g_rear, skin=skin2d, window=win, rho_side=rho_s, rho_rear=rho_r,
                         rack_zs=rack_zs, am_cut=(cut_s, cut_r))


# ----------------------------------------------------------------------------- checks and export
def to_arrays(m):
    mesh = m.to_mesh()
    return np.asarray(mesh.vert_properties)[:, :3].astype(float), np.asarray(mesh.tri_verts).astype(np.int64)


def check(part, d):
    H = d['H']
    rep = {}
    bb = part.bounding_box()
    rep['bounds'] = [round(v, 3) for v in bb]
    rep['volume_cm3'] = round(part.volume() / 1000, 1)
    rep['genus'] = part.genus()
    rep['status'] = str(part.status())
    rep['bodies'] = len(part.decompose())
    # clearances: PSU, rack modules behind the panels (bay2rack mod_fw), ITX board above
    psu = bx(PSU_X0, PSU_X0 + PSU['w'], PSU_Y0, PSU_Y1, 0, PSU['h'])
    rep['psu_overlap_mm3'] = round((part ^ psu).volume(), 3)
    fw = HOLE_S - 5.5 - 6
    mods = bx(W / 2 - fw / 2, W / 2 + fw / 2, PANEL_T, PSU_Y0, d['rack_z0'] + 0.4, d['rack_z1'] - 0.4)
    rep['module_zone_overlap_mm3'] = round((part ^ mods).volume(), 3)
    rep['module_depth_in_front_of_psu_mm'] = round(PSU_Y0 - PANEL_T, 1)
    if d['nu'] >= 3:
        top = bx(W / 2 - fw / 2, W / 2 + fw / 2, PANEL_T, D - T_REAR, PSU['h'] + 1, d['rack_z1'] - 0.4)
        led = Manifold.batch_boolean([bx(x - LEDGE_W / 2 - 0.01, x + LEDGE_W / 2 + 0.01, 150, D, 80, 100) for x in LEDGE_X], OpType.Add)
        rep['top_bay_overlap_mm3'] = round(((part - led) ^ top).volume(), 3)
        rep['top_bay'] = f'{fw:.1f} x {d["rack_z1"] - 0.4 - PSU["h"] - 1:.1f} x {D - T_REAR - PANEL_T:.1f} mm (w x h x d)'
        # the bay2rack dev1 tray with a 3.5" disk: no collision, and how it rests on the ledges
        t = hdd_tunnel(d)
        tun = bx(*t)
        rep['hdd_tray_overlap_mm3'] = round((part ^ tun).volume(), 3)
        rep['hdd_tray_gap_to_ledges_mm'] = round(t[4] - (part ^ bx(t[0], t[1], t[2], t[3], 80, t[4])).bounding_box()[5], 2)
        rep['hdd_tray_on_ledges_mm'] = round(t[3] - (D - T_REAR - LEDGE_FLAT), 2)
        rep['hdd_tray_end_to_wall_mm'] = round(D - T_REAR - t[3], 2)
    panels = bx(W / 2 - PANEL_W / 2, W / 2 + PANEL_W / 2, 0, PANEL_T, d['rack_z0'] + 0.395, d['rack_z1'] - 0.395)
    rep['panel_overlap_mm3'] = round((part ^ panels).volume(), 3)
    # overhangs in print orientation (z_print = H - z): a face overhangs if its normal points down in print,
    # i.e. up (+z) in use coordinates, steeper than 45 deg, and it is not on the bed
    V, F = to_arrays(part)
    tri = V[F]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    a = np.linalg.norm(n, axis=1) / 2
    nz = n[:, 2] / np.maximum(np.linalg.norm(n, axis=1), 1e-12)
    zmax = tri[:, :, 2].max(1)
    nb = zmax < H - 1e-3
    for deg in (40, 30):     # faces flatter than deg from horizontal (print orientation)
        rep[f'overhang_below_{deg}deg_mm2'] = round(a[(nz > np.cos(np.radians(deg))) & nb].sum(), 1)
    rep['flat_ceiling_area_mm2'] = round(a[(nz > 0.999) & nb].sum(), 1)
    rep['floating_islands'] = islands(part, d)
    rep['bed_contact_mm2'] = round(a[(nz > 0.999) & (tri[:, :, 2].min(1) > H - 1e-3)].sum(), 1)
    return rep


def islands(part, d, step=0.2):
    """Regions that start in mid-air when printed upside down: a layer polygon touching nothing in the layer below."""
    pr = to_print(part, d)
    found, prev = [], None
    for z in np.arange(step / 2, d['H'], step):
        polys = [Polygon(r) for r in pr.slice(z).to_polygons() if len(r) > 2]
        outer = [p for p in polys if p.exterior.is_ccw]
        cur = unary_union(outer).difference(unary_union([p for p in polys if not p.exterior.is_ccw])) if outer else None
        if prev is not None and cur is not None and not cur.is_empty:
            for p in (cur.geoms if hasattr(cur, 'geoms') else [cur]):
                if p.area > 0.05 and p.intersection(prev.buffer(0.05)).area < 1e-6:
                    found.append([round(float(z), 2)] + [round(v, 1) for v in p.centroid.coords[0]])
        prev = cur
    return found


def to_print(part, d):
    """Upside down on the bed (top ring down), like the original."""
    return part.rotate([180, 0, 0]).translate([0, D, d['H']])


def write_stl(m, path):
    V, F = to_arrays(m)
    tri = V[F]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(F), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    rec['n'], rec['v'] = n, tri
    with open(path, 'wb') as f:
        f.write(b'ITX bench ATX'.ljust(80, b' '))
        f.write(np.uint32(len(F)).tobytes())
        f.write(rec.tobytes())


def write_3mf(m, path, name, bed=(180.0, 180.0)):
    """Plain 3MF (core spec), centred on the A1 mini bed.  Bambu Studio / OrcaSlicer open it as is."""
    V, F = to_arrays(m)
    bb = m.bounding_box()
    tx, ty = bed[0] / 2 - (bb[0] + bb[3]) / 2, bed[1] / 2 - (bb[1] + bb[4]) / 2
    verts = '\n'.join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in V)
    tris = '\n'.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in F)
    model = f'''<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">
<metadata name="Title">{name}</metadata>
<metadata name="Application">itx_testbench_atx/bench.py</metadata>
<resources>
<object id="1" type="model" name="{name}">
<mesh><vertices>
{verts}
</vertices><triangles>
{tris}
</triangles></mesh>
</object>
</resources>
<build><item objectid="1" transform="1 0 0 0 1 0 0 0 1 {tx:.4f} {ty:.4f} 0"/></build>
</model>'''
    ct = '''<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
</Types>'''
    rels = '''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>'''
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', ct)
        z.writestr('_rels/.rels', rels)
        z.writestr('3D/3dmodel.model', model)


if __name__ == '__main__':
    open_sides = '--abierto' in sys.argv         # sides without the inner skin
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    nu = int(args[0]) if len(args) > 0 else 2
    h = float(args[1]) if len(args) > 1 else 1.0
    part, d, info = build(nu, h, open_sides=open_sides)
    rep = check(part, d)
    print(json.dumps(rep, indent=1))
    name = f'itx_testbench_atx_{nu}U' + ('_abierto' if open_sides else '')
    pr = to_print(part, d)
    write_3mf(pr, os.path.join(OUT, name + '.3mf'), f'ITX test bench ATX {nu}U')
    write_stl(pr, os.path.join(OUT, 'build', name + '_print.stl'))
    write_stl(part, os.path.join(OUT, 'build', name + '_use.stl'))
    json.dump(dict(rep, H=d['H'], rack_zs=info['rack_zs']), open(os.path.join(OUT, 'build', name + '.json'), 'w'), indent=1)
