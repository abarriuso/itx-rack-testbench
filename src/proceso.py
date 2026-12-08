"""El proceso de diseño generativo en una imagen, con el lateral del 3U: proceso_generativo.png.

  python src/proceso.py     # repite la optimización del lateral guardando cada iteración (unos 4 min, se guarda
                            # en build/proceso/) y usa el render build/blender/3U_part.png
"""
import os, sys, json, textwrap
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Rectangle, Polygon as MPoly
from scipy import ndimage
import shapely
from shapely.affinity import affine_transform
from shapely.geometry import box, LineString
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(__file__))
import bench as b

BUILD = os.path.join(b.OUT, 'build')
PDIR = os.path.join(b.OUT, 'proceso')
NPZ = os.path.join(BUILD, 'proceso')
RDIR = os.path.join(BUILD, 'blender')

ORANGE, DARK, GREY, LIGHT = '#d4561c', '#2b2b30', '#8a8a92', '#fbf3ee'
BLUE, RED, GREEN = '#1f6fb4', '#d62728', '#2e8b57'
PETG = LinearSegmentedColormap.from_list('petg', ['#ffffff', '#f6c7a9', ORANGE, '#7d2e0c'])
plt.rcParams.update({'font.family': ['Segoe UI', 'DejaVu Sans'], 'font.size': 11, 'axes.edgecolor': GREY,
                     'axes.linewidth': 0.6, 'hatch.linewidth': 0.6})
NPAGES = 8
d3 = b.dims(3)
H = d3['H']


# ----------------------------------------------------------------------------- helpers
def geom_path(g):
    verts, codes = [], []
    for p in b.polys_of(g):
        p = orient(p, 1.0)
        for ring in [p.exterior] + list(p.interiors):
            c = np.asarray(ring.coords)
            verts += c.tolist()
            codes += [Path.MOVETO] + [Path.LINETO] * (len(c) - 2) + [Path.CLOSEPOLY]
    return Path(verts, codes)


def draw(ax, g, **kw):
    if g is not None and not g.is_empty:
        ax.add_patch(PathPatch(geom_path(g), **kw))


def outline(ax, g, **kw):
    for p in b.polys_of(g):
        for ring in [p.exterior] + list(p.interiors):
            c = np.asarray(ring.coords)
            ax.plot(c[:, 0], c[:, 1], **kw)


def to_print(g, L):
    """(u, z) of a wall in use orientation -> as printed: turned over, bed at the bottom."""
    return affine_transform(g, [-1, 0, 0, -1, L, H])


def page(title, num):
    fig = plt.figure(figsize=(13.333, 7.5), dpi=150)
    fig.text(0.04, 0.915, title, fontsize=23, weight='bold', color=DARK)
    fig.add_artist(plt.Line2D([0.04, 0.96], [0.895, 0.895], color=ORANGE, lw=2))
    fig.text(0.04, 0.03, 'Banco de pruebas ITX con fuente ATX y frontal de rack de 6"  ·  proceso de diseño generativo',
             fontsize=9, color=GREY)
    fig.text(0.96, 0.03, f'{num} / {NPAGES}', fontsize=9, color=GREY, ha='right')
    return fig


def para(fig, x, y, text, width=46, size=11.5, color=DARK, gap=0.6, weight='normal'):
    """Paragraphs separated by blank lines; '- ' starts a bullet. Returns the y below the text."""
    lh = size / 72 / 7.5 * 1.45
    for block in text.strip().split('\n\n'):
        lines = []
        for item in block.strip().split('\n'):
            item = item.strip()
            if item.startswith('- '):
                w = textwrap.wrap(item[2:], width - 3)
                lines += ['•  ' + w[0]] + ['    ' + l for l in w[1:]]
            else:
                lines += textwrap.wrap(item, width)
        fig.text(x, y, '\n'.join(lines), fontsize=size, color=color, va='top', linespacing=1.45, weight=weight)
        y -= lh * len(lines) + lh * gap
    return y


def crop_rgba(path, pad=20):
    im = plt.imread(path)
    a = im[..., 3] > 0.03
    rows, cols = np.where(a.any(1))[0], np.where(a.any(0))[0]
    r0, r1 = max(rows[0] - pad, 0), min(rows[-1] + pad, im.shape[0])
    c0, c1 = max(cols[0] - pad, 0), min(cols[-1] + pad, im.shape[1])
    return im[r0:r1, c0:c1]


def image(fig, rect, path, title=None):
    ax = fig.add_axes(rect)
    ax.imshow(crop_rgba(path))
    ax.set_axis_off()
    if title:
        ax.set_title(title, fontsize=11, color=DARK)
    return ax


def wall_axes(fig, rect, L, title=None, frame=True):
    ax = fig.add_axes(rect)
    ax.set_aspect('equal')
    ax.set_xticks([])
    ax.set_yticks([])
    if not frame:
        for s in ax.spines.values():
            s.set_visible(False)
    if title:
        ax.set_title(title, fontsize=11, color=DARK)
    return ax


def show_rho(ax, rho, L, cmap=PETG, print_view=False, interp='nearest'):
    if print_view:
        rho = rho[::-1, ::-1]
    ax.imshow(rho, cmap=cmap, vmin=0, vmax=1, extent=[0, L, 0, H], origin='upper', interpolation=interp)
    ax.set_xlim(0, L)
    ax.set_ylim(0, H)


def unsupported(rho):
    """Solid elements (rho > 0.5) that no 45 deg cone from the bed reaches: they would print in mid-air.
    Row 0 lies on the bed."""
    S = rho > 0.5
    P = np.zeros_like(S)
    P[0] = S[0]
    for r in range(1, S.shape[0]):
        s = P[r - 1].copy()
        s[1:] |= P[r - 1][:-1]
        s[:-1] |= P[r - 1][1:]
        P[r] = S[r] & s
    return S & ~P


def arrow(ax, x, y, dx, dy, color=BLUE, lw=1.6):
    ax.annotate('', xy=(x + dx, y + dy), xytext=(x, y),
                arrowprops=dict(arrowstyle='-|>', color=color, lw=lw, shrinkA=0, shrinkB=0, mutation_scale=11))


def ground(ax, x0, x1, y=0):
    for x in np.linspace(x0, x1, max(2, int((x1 - x0) / 6) + 1)):
        ax.add_patch(MPoly([(x, y), (x - 3, y - 6), (x + 3, y - 6)], closed=True, fc='white', ec=DARK, lw=0.8))
    ax.plot([x0 - 4, x1 + 4], [y - 7.5, y - 7.5], color=DARK, lw=0.8)


def pipeline(rho, pb, solid, void):
    """bench.rho_to_geom, keeping every step."""
    L, hy, hz, up = pb['L'], pb['hy'], pb['hz'], 4
    dom = box(0, 0, L, H)
    r = np.pad(rho, 2, mode='edge')
    rf = ndimage.zoom(r, up, order=3, grid_mode=True, mode='nearest')
    rf = ndimage.gaussian_filter(rf, b.SIGMA / (hy / up))
    uc = ((np.arange(rf.shape[1]) + 0.5) / up - 2.0) * hy
    zc = H - ((np.arange(rf.shape[0]) + 0.5) / up - 2.0) * hz
    g0 = b.filled_polys(uc, zc[::-1], rf[::-1]).intersection(dom)
    g1 = g0.buffer(-b.R_OPEN, quad_segs=16).buffer(b.R_OPEN, quad_segs=16)
    g2 = unary_union([g1, solid]).buffer(b.R_CLOSE, quad_segs=16).buffer(-b.R_CLOSE, quad_segs=16)
    g3 = b.fill_small(g2.intersection(dom).difference(void), void)
    g4, cut = b.am_fix(g3, L, H)
    g5 = unary_union([p for p in b.polys_of(g4.simplify(0.03)) if p.area > 20])
    return dict(rf=rf, rf_ext=[uc[0], uc[-1], zc[-1], zc[0]], g0=g0, g1=g1, g2=g2, g3=g3, g4=g4, g5=g5, cut=cut)


def load_run(name):
    z = np.load(os.path.join(NPZ, name + '.npz'))
    return {k: z[k] for k in z.files}



def side_problem_panel(ax):
    solid, void = b.side_geom(d3)
    ax.add_patch(Rectangle((0, 0), b.D, H, fc=LIGHT, ec=ORANGE, lw=0.8))
    draw(ax, solid, fc=GREY, ec='none')
    draw(ax, void, fc='white', ec=GREY, hatch='////', lw=0.6)
    ground(ax, 0, b.POST_D)
    ground(ax, b.D - 5, b.D)
    for yy in np.linspace(14, 156, 7):
        arrow(ax, yy, H + 18, 0, -16)
    for zz in np.linspace(d3['rack_z0'] + 8, d3['rack_z1'] - 8, 4):
        arrow(ax, -20, zz, 18, 0)
    ax.text(85, 60, 'aquí decide\nel algoritmo', ha='center', fontsize=10, color=ORANGE)
    ax.set_xlim(-24, b.D + 4)
    ax.set_ylim(-10, H + 22)


def run_side():
    path = os.path.join(NPZ, 'side_3U_am.npz')
    if not os.path.exists(path):
        from simp import optimise
        os.makedirs(NPZ, exist_ok=True)
        pb = b.side_problem(d3, 1.0)
        snaps = []
        rho, hist = optimise(pb['nrow'], pb['ncol'], pb['loads'], pb['fixed_dofs'], pb['passive_solid'],
                             pb['passive_void'], b.VF_SIDE, rmin=b.RMIN, snap=lambda it, beta, r: snaps.append(r.astype(np.float32)))
        np.savez_compressed(path, rho=rho, hist=np.array(hist), snaps=np.array(snaps))
    return load_run('side_3U_am')


if __name__ == '__main__':
    run = run_side()
    rho = np.load(os.path.join(BUILD, 'side_3U_h1.0.npz'))['rho']
    print('repetición = pieza:', float(np.abs(run['rho'] - rho).max()) < 1e-6)
    g, _ = b.rho_to_geom(rho, b.side_problem(d3, 1.0), *b.side_geom(d3))

    fig = plt.figure(figsize=(16, 3.9), dpi=150)
    fig.text(0.02, 0.86, 'Cómo se generó la celosía (lateral del 3U)', fontsize=20, weight='bold', color=DARK)
    steps = [('1. Lo fijo, los apoyos y las cargas', None), ('2. Iteración 5', 5), ('3. Iteración 40', 40),
             ('4. Iteración 145: final', 145), ('5. Contorno suavizado, a 45°', 'g')]
    w, gap = 0.145, 0.012
    for k, (ttl, it) in enumerate(steps):
        ax = wall_axes(fig, [0.02 + k * (w + gap), 0.16, w, 0.54], b.D, frame=(k > 0))
        ax.set_anchor('N')
        fig.text(0.02 + k * (w + gap), 0.72, ttl, fontsize=11, color=DARK)
        if it is None:
            side_problem_panel(ax)
        elif it == 'g':
            draw(ax, g, fc=ORANGE, ec=DARK, lw=0.5)
            ax.set_xlim(0, b.D)
            ax.set_ylim(0, H)
        else:
            show_rho(ax, run['snaps'][it - 1], b.D)
    image(fig, [0.80, 0.10, 0.19, 0.60], os.path.join(RDIR, '3U_part.png')).set_anchor('N')
    fig.text(0.80, 0.72, '6. Pieza en 3D', fontsize=11, color=DARK)
    fig.text(0.02, 0.05, 'Gris: material fijo · rayado: hueco obligatorio · azul: cargas (placa y disipador, pulsar los paneles; también empujones laterales) · '
             'naranja: densidad de material. Optimización topológica SIMP con filtro de impresión a 45°, 25 % del material, '
             '145 iteraciones.', fontsize=9.5, color=GREY)
    out = os.path.join(b.OUT, 'proceso_generativo.png')
    fig.savefig(out, dpi=150, facecolor='white')
    print(out)
