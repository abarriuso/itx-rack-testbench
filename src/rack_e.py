"""Rack E (giroide graduado, cerrado) troceado para la A1 mini (180 x 180 x 180).

  10" (6U): cuatro piezas. Corte horizontal en el límite de la U 3 y vertical por el centro (x = 0).
  6" (4U): dos piezas. Corte horizontal en el límite de la U 2.

Uniones (todas con tornillo M3 avellanado x 12 en inserto M3; holgura de 0,2 en las caras del solape):
  - cintura en cada lateral: la pieza de arriba baja una lengüeta por dentro; 3 tornillos desde fuera
  - cintura trasera: igual, por dentro de la trasera; tornillos desde atrás
  - columna trasera (solo 10"): la mitad derecha mete una lengüeta por detrás de la izquierda; tornillos desde atrás
  - travesaños delanteros de abajo y de arriba (solo 10"): lengüeta encajada; un tornillo desde delante en cada uno
Las piezas de abajo se imprimen tal cual (suelo en la cama) y las de arriba boca abajo (techo en la cama), sin soportes.

  python src/rack_e.py [10 6] [--laminar]   -> rack_E_imprimir/*.stl (+ .3mf laminados), build/rack_E_piezas.json
"""
import os, sys, json, time
import numpy as np
from manifold3d import Manifold

sys.path.insert(0, os.path.dirname(__file__))
import bench as b
import geom as T
import rack as K
import rack2 as R2

R2.CLOSED = True
PD, D, ZB, U = K.PD, K.D, K.ZB, K.U
STEP = R2.STEP
OUT = os.path.join(b.OUT, 'rack_E_imprimir')
C = 0.2                     # clearance on the faces of every lap
YB0, YB1 = 157.0, 163.5     # back: inner layer y in [YB0, YB1], outer layer y in [YB1, D]
YF = 8.0                    # front beams: outer layer y < YF, inner layer y in [YF, PD]
LAP = 9.0                   # the upper piece's inner tongues reach zs - LAP
SP = 12.0                   # x = 0 seam: the right half's tongues reach x = -SP
XL_OUT = 8.0                # side belt: outer layer thickness
INS_D, INS_L = 4.0, 6.0     # M3 heat-set insert hole
BIG = 2000.0
# light version: only what does not carry load gets thinner (posts, beams, rails, belts, spine and laps unchanged)
GYR = (8.6, 0.18, 0.26)      # side gyroid: depth from the outer face, sheet parameter at rest and its rise by the posts
SKIN_E = (8.6, 7.6)         # side closure: a 1 mm wall at the bottom of the gyroid's pores, from the outer face inward
BACK, FLOOR = 1.2, 1.2       # back panel and floor: thin walls where there is nothing else
ROOF = (6.5, 0.38)           # roof gyroid: thickness and sheet parameter
GRIP = 11.0                  # depth of the sunk handle


def zseam(p):
    return ZB + (p['NU'] // 2) * U


def split_x(p):
    return p['W'] > 180


# ----------------------------------------------------------------------------- geometry
def walls(G, p, zs):
    """Concept E with the gyroid also densest round the belt, and a roof cut flat on the top face (it prints on it)."""
    XO, H = p['XO'], p['H']
    L = 17.0 if p['size'] == '10' else 15.0
    for sx in (-1, 1):
        s = R2.sl_side(G, sx, (XO - 14, PD - 4, 4), (XO + 1, D - PD + 4, H - 4))
        x, y, z = G.xyz(s)
        xa = sx * x
        g, k = R2.gyroid(xa, y, z, L)
        near = np.maximum.reduce([np.exp(-np.clip(np.minimum(y - PD, D - PD - y), 0, None) / 16.0) + 0 * z,
                                  0.2 * np.exp(-z / 50.0) + 0 * y, np.exp(-np.abs(z - (zs - 4)) / 16.0) + 0 * y])
        d = (np.abs(g) - (GYR[1] + GYR[2] * near)) / (1.3 * k)
        d = T.smax(d, T.round_box(xa, y, z, (XO - GYR[0], PD - 2, 6), (XO + 2, D - PD + 2, H - 6), 1.0), 1.0)
        G.put(s, d, 3.0)
    z0, z1 = H - ROOF[0], H + 2
    s = G.sl((-XO + 4, PD - 4, z0 - 2), (XO - 4, D - PD + 4, z1 + 2))
    x, y, z = G.xyz(s)
    g, k = R2.gyroid(x, y, z, L)
    d = (np.abs(g) - ROOF[1]) / (1.3 * k)
    d = T.smax(d, T.round_box(x, y, z, (-XO + 6, PD - 2, z0), (XO - 6, D - PD + 2, z1), 1.0), 1.0)
    d = np.maximum(d, R2.FAN_R0 + 1 - np.hypot(x, y - D / 2))
    G.put(s, d, 3.0)


def slots(p):
    """Cable slots in the back: (x centre, half straight length); on the 10" one per half, clear of the seam."""
    return [(-50.0, 25.0), (50.0, 25.0)] if split_x(p) else [(0.0, 25.0)]


def shell(G, p):
    """rack2.closed_shell with the cable slots of slots(p)."""
    XO, H = p['XO'], p['H']
    sk = SKIN_E
    for sx in (-1, 1):
        s = R2.sl_side(G, sx, (XO - sk[0] - 2, PD - 6, 2), (XO - sk[1] + 2, D - PD + 6, H - 2))
        x, y, z = G.xyz(s)
        xa = sx * x
        G.put(s, T.rext(T.rrect2(y, z, (PD - 3, 5), (D - PD + 3, H - 5), 2.0) + 0 * xa, xa, XO - sk[0], XO - sk[1], 0.4), 2.5)
    s = G.sl((-XO, D - 8, 0), (XO, D + 2, H))
    x, y, z = G.xyz(s)
    back = T.rext(T.rrect2(x, z, (-XO + 3, 4), (XO - 3, H - 4), 2.0) + 0 * y, y, D - BACK, D + 2, 0.4)
    G.put(s, back, 2.5)
    s = G.sl((-XO, 0, -3), (XO, D, 8))
    x, y, z = G.xyz(s)
    G.put(s, T.rext(T.rrect2(x, y, (-XO + 3, 3), (XO - 3, D - 3), 3.0) + 0 * z, z, -3, FLOOR, 0.4), 3.0)
    F0 = R2.FAN_R0
    s = G.sl((-F0 - 3, D / 2 - F0 - 3, H - 8), (F0 + 3, D / 2 + F0 + 3, H + 2))
    x, y, z = G.xyz(s)
    px, py = x, y - D / 2
    rr = np.hypot(px, py)
    g = np.minimum.reduce([np.abs(rr - rc) - 1.3 for rc in (13.0, 25.5, 38.0, 50.5)] + [rr - 6.0])
    for a in np.radians([45, 135, 225, 315]):
        g = np.minimum(g, T.seg2(px, py, np.zeros(2), (F0 + 2) * np.array([np.cos(a), np.sin(a)])) - 1.6)
    g = np.maximum(g, rr - F0 - 2)
    G.put(s, T.rext(g, z, H - 3.2, H + 3, 0.6), 1.5)


def joint_solids(G, p, zs):
    """Solid stock where the laps and the screws go: a belt round the seam, and on the 10" a spine down the back
    and two pads in the roof where the x = 0 seam crosses the beams and the fan ring."""
    XO, XI, H = p['XO'], p['XI'], p['H']
    r2 = np.sqrt(0.5)
    mem = XO - SKIN_E[0]                                   # inner face of the thin side wall
    w = mem + 0.5 - XI
    for sx in (-1, 1):
        # side belt: full height band outside the thin wall; inside it, a wedge with 45 deg faces down to the inner face
        s = R2.sl_side(G, sx, (XI - 2, PD - 6, zs - 16 - w), (XO + 2, D - PD + 6, zs + 8 + w))
        x, y, z = G.xyz(s)
        xa = sx * x
        outer = T.round_box(xa, y, z, (mem - 0.5, PD - 3, zs - 12), (XO, D - PD + 3, zs + 4), 2.0)
        inner = T.round_box(xa, y, z, (XI, PD - 3, zs - 12 - w), (mem + 0.5, D - PD + 3, zs + 4 + w), 1.0)
        inner = np.maximum(inner, np.maximum(((zs - 12) - (xa - XI) - z) * r2, (z - (zs + 4) - (xa - XI)) * r2))
        G.put(s, np.minimum(outer, inner), 3.0)
    bxs = []
    if split_x(p):
        bxs.append(((-SP - 2, YB0, 0), (SP + 2, D, H)))
        for y0, y1 in ((0, 27), (143, D)):
            bxs.append(((-SP - 2, y0, H - 13), (SP + 2, y1, H + 2)))
    for lo, hi in bxs:
        s = G.sl(np.array(lo) - 4, np.array(hi) + 4)
        G.put(s, T.round_box(*G.xyz(s), lo, hi, 2.0), 3.0)
    # back belt: stands 10 mm off the back panel with 45 deg faces above and below (it prints both ways up)
    lo, hi = (-XI - 3, YB0, zs - 23), (XI + 3, D, zs + 15)
    s = G.sl(np.array(lo) - 4, np.array(hi) + 4)
    x, y, z = G.xyz(s)
    d = np.maximum(np.maximum(T.round_box(x, y, z, lo, hi, 2.0), ((zs - 12) - (y - YB0) - z) * r2), (z - (zs + 4) - (y - YB0)) * r2 + 0 * x)
    G.put(s, d, 3.0)
    # handle: solid stock 2 mm deeper than the grip; where it stands in from the thin wall its top slopes at 45 deg
    ztr = H - 32.0 + R2.HANDLE['r'] + R2.HANDLE['rim']
    for sx in (-1, 1):
        s = R2.sl_side(G, sx, (XO - GRIP - 6, D / 2 - 70, H - 60), (XO + 1, D / 2 + 70, H - 4))
        x, y, z = G.xyz(s)
        xa = sx * x
        st = T.rext(R2.handle_d(p, y, z) - R2.HANDLE['rim'], xa, XO - GRIP - 2, XO, 1.0)
        G.put(s, np.maximum(st, (z - ztr + np.maximum(mem - xa, 0)) * r2), 2.5)


def grip(G, p):
    """Sunk carry handle instead of a slot through the wall: the cabinet stays closed, the fingers pull on a flat lip
    and the face under it slopes at 45 deg (it is a ceiling when the upper piece prints upside down)."""
    XO, H = p['XO'], p['H']
    zt = H - 32.0 + R2.HANDLE['r']
    for sx in (-1, 1):
        s = R2.sl_side(G, sx, (XO - GRIP - 4, D / 2 - 70, H - 60), (XO + 2, D / 2 + 70, H - 8))
        x, y, z = G.xyz(s)
        xa = sx * x
        d = np.maximum(np.maximum(R2.handle_d(p, y, z) + 0 * xa, (XO - GRIP) - xa),
                       ((zt - 12.0) - (xa - (XO - GRIP)) - z) * np.sqrt(0.5))
        G.put(s, d, 1.0, op='sub')


def cable_slot(p):
    zc = ZB + 18.0
    return Manifold.batch_boolean([Manifold.batch_hull([b.cyl_y(xc - hl, zc, 20.0, YB0 - 3, D + 1, tear=False),
                                                        b.cyl_y(xc + hl, zc, 20.0, YB0 - 3, D + 1, tear=False)])
                                   for xc, hl in slots(p)], b.OpType.Add)


def screw(at, axis, t_out):
    """Cut for an M3 countersunk screw entering at `at` along `axis` ('+x', '-x', '+y', '-y'):
    90 deg countersink, 3.4 clearance through the outer layer (t_out), then the 4.0 insert hole."""
    parts = [Manifold.cylinder(0.6, 3.3, 3.3, 40).translate([0, 0, -0.6]),
             Manifold.cylinder(1.6, 3.3, 1.7, 40),
             Manifold.cylinder(t_out + 0.8, 1.7, 1.7, 32).translate([0, 0, -0.5]),
             Manifold.cylinder(INS_L + 0.1, INS_D / 2, INS_D / 2, 32).translate([0, 0, t_out - 0.1])]
    m = Manifold.batch_boolean(parts, b.OpType.Add)
    rot = {'+x': [0, 90, 0], '-x': [0, -90, 0], '+y': [-90, 0, 0], '-y': [90, 0, 0]}[axis]
    return m.rotate(rot).translate(list(at))


def screws(p, zs):
    XO, H = p['XO'], p['H']
    out = []
    zb = zs - LAP / 2
    for y in (45.0, 85.0, 125.0):                                       # side belts, from outside
        out.append(dict(at=(XO, y, zb), axis='-x', t=XL_OUT, where='cintura lateral'))
        out.append(dict(at=(-XO, y, zb), axis='+x', t=XL_OUT, where='cintura lateral'))
    for x in ((-85.0, -45.0, 45.0, 85.0) if split_x(p) else (-35.0, 35.0)):   # back belt, from behind
        out.append(dict(at=(x, D, zb), axis='-y', t=D - YB1, where='cintura trasera'))
    if split_x(p):
        for z in (8.0, 75.0, 115.0, 185.0, 235.0, H - 7.0):            # back spine
            out.append(dict(at=(-SP / 2, D, z), axis='-y', t=D - YB1, where='columna trasera'))
        for z in (ZB / 2 + 1, p['ZT'] + 1 + (H - p['ZT'] - 1) / 2):    # front beams, from the front
            out.append(dict(at=(-SP / 2, 0.0, z), axis='+y', t=YF, where='travesaño delantero'))
    return out


def model(s):
    p = K.geo(s)
    XO, H = p['XO'], p['H']
    zs = zseam(p)
    G = T.Grid((-XO - 14, -6, -6), (XO + 14, D + 6, H + 6), h=STEP)
    R2.chassis(G, p)
    walls(G, p, zs)
    shell(G, p)
    joint_solids(G, p, zs)
    grip(G, p)
    m = T.to_manifold(G)
    m = K.finish(p, m)
    m = R2.details(p, m)
    m = m - cable_slot(p)
    bodies = sorted(m.decompose(), key=lambda q: -q.volume())
    m = bodies[0].simplify(0.015)
    sc = screws(p, zs)
    m = m - Manifold.batch_boolean([screw(q['at'], q['axis'], q['t']) for q in sc], b.OpType.Add)
    return p, zs, m, sc, [round(q.volume(), 1) for q in bodies[1:6]]


# ----------------------------------------------------------------------------- split
def box6(x0, x1, y0, y1, z0, z1):
    return K.bx(x0, x1, y0, y1, z0, z1)


def grow(t, c=C):
    x0, x1, y0, y1, z0, z1 = t
    return box6(x0 - c, x1 + c, y0 - c, y1 + c, z0 - c, z1 + c)


def union(ms):
    return Manifold.batch_boolean(ms, b.OpType.Add) if ms else None


def regions(p, zs):
    """Two partitions of space whose products are the pieces.  A tongue belongs to the piece across the seam;
    the piece it is carved out of loses the tongue grown by the clearance, so the plain seam faces stay flush."""
    XO, XI, ZT = p['XO'], p['XI'], p['ZT']
    xl = XO - XL_OUT                                       # side belt lap plane
    zt = [(-xl, -(XI - 1), PD, D - PD, zs - LAP, zs),      # side belt tongues (inner layer)
          (XI - 1, xl, PD, D - PD, zs - LAP, zs),
          (-XI, XI, YB0 - 1, YB1, zs - LAP, zs)]           # back belt tongue
    lower = box6(-BIG, BIG, -BIG, BIG, -BIG, zs) - union([grow(t) for t in zt])
    upper = box6(-BIG, BIG, -BIG, BIG, zs, BIG) + union([box6(*t) for t in zt])
    out = dict(z=(lower, upper), ztongues=zt)
    if split_x(p):
        xt = [(-SP, 0.0, YB0 - 1, YB1, -BIG, BIG),
              (-SP, 0.0, YF, PD, -BIG, ZB),
              (-SP, 0.0, YF, PD, ZT, BIG)]
        left = box6(-BIG, 0, -BIG, BIG, -BIG, BIG) - union([grow(t) for t in xt])
        right = box6(0, BIG, -BIG, BIG, -BIG, BIG) + union([box6(*t) for t in xt])
        out['x'] = (left, right)
        out['xtongues'] = xt
    return out


def pieces(p, zs, m):
    rg = regions(p, zs)
    lo, up = rg['z']
    if 'x' in rg:
        le, ri = rg['x']
        spec = [('inferior_izquierda', lo ^ le, False), ('inferior_derecha', lo ^ ri, False),
                ('superior_izquierda', up ^ le, True), ('superior_derecha', up ^ ri, True)]
    else:
        spec = [('inferior', lo, False), ('superior', up, True)]
    out = []
    for name, reg, flip in spec:
        q = m ^ reg
        bodies = sorted(q.decompose(), key=lambda r: -r.volume())
        out.append(dict(name=name, m=bodies[0], flip=flip, crumbs=[round(r.volume(), 1) for r in bodies[1:]]))
    return out


def print_pose(q, flip):
    if flip:
        q = q.rotate([180, 0, 0])
    bb = q.bounding_box()
    q = q.translate([90 - (bb[0] + bb[3]) / 2, 90 - (bb[1] + bb[4]) / 2, -bb[2]])
    bb = q.bounding_box()
    return q, [round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(bb[5] - bb[2], 1)]


def build(s, do_slice=False):
    t0 = time.time()
    p, zs, m, sc, crumbs = model(s)
    os.makedirs(OUT, exist_ok=True)
    b.write_stl(m, os.path.join(K.OUT, f'rackE_{s}_entero.stl'))
    ps = pieces(p, zs, m)
    res = dict(seam_z=round(zs, 2), crumbs_model=crumbs, volume_cm3=round(m.volume() / 1000, 1),
               opening_mm3=round((m ^ K.bx(-p['XI'] + 0.1, p['XI'] - 0.1, 0.1, D - PD - 0.1, ZB + 0.1, p['ZT'] - 0.1)).volume(), 1),
               screws=len(sc), pieces={})
    vol = 0.0
    for i, a in enumerate(ps):
        for c in ps[i + 1:]:
            ov = (a['m'] ^ c['m']).volume()
            if ov > 0.01:
                res.setdefault('overlaps', {})[f"{a['name']}/{c['name']}"] = round(ov, 2)
    for q in ps:
        vol += q['m'].volume()
        b.write_stl(q['m'], os.path.join(K.OUT, f"rackE_{s}_{q['name']}.stl"))
        pr, size = print_pose(q['m'], q['flip'])
        fn = f"rack{s}_E_{q['name']}"
        b.write_stl(pr, os.path.join(OUT, fn + '.stl'))
        r = dict(print_xyz=size, fits=all(v <= 180 for v in size), volume_cm3=round(q['m'].volume() / 1000, 1),
                 crumbs_mm3=q['crumbs'], tris=q['m'].num_tri())
        if do_slice:
            import slice as SL
            r.update(SL.slice_stl(os.path.join(OUT, fn + '.stl'), OUT,
                                  fn + '.3mf', {'_arrange': '0'}))
        res['pieces'][q['name']] = r
        print(s, q['name'], r, flush=True)
    res['clearance_cm3'] = round((m.volume() - vol) / 1000, 2)
    res['secs'] = round(time.time() - t0)
    return res


NAMES = {'10': ['inferior_izquierda', 'inferior_derecha', 'superior_izquierda', 'superior_derecha'],
         '6': ['inferior', 'superior']}


def slice_only(s, res):
    """Slice the print copies already written (no rebuild)."""
    import slice as SL
    for name in NAMES[s]:
        fn = f'rack{s}_E_{name}'
        r = SL.slice_stl(os.path.join(OUT, fn + '.stl'), OUT,
                         fn + '.3mf', {'_arrange': '0'})
        res['pieces'][name].update(r)
        print(s, name, r, flush=True)


if __name__ == '__main__':
    sizes = [a for a in sys.argv[1:] if not a.startswith('--')] or ['10', '6']
    path = os.path.join(K.OUT, 'rack_E_piezas.json')
    old = json.load(open(path)) if os.path.exists(path) else {}
    if '--solo-laminar' in sys.argv:
        for s in sizes:
            slice_only(s, old[s])
            json.dump(old, open(path, 'w'), indent=1, ensure_ascii=False)
        sys.exit()
    for s in sizes:
        old[s] = build(s, '--laminar' in sys.argv)
        print(s, {k: v for k, v in old[s].items() if k != 'pieces'}, flush=True)
    json.dump(old, open(path, 'w'), indent=1, ensure_ascii=False)
