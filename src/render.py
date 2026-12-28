"""Presentation renders with Blender (Cycles): the bench with the ATX PSU, the 6" rack panels, the ITX board and,
in the 3U, a 3.5" disk in a bay2rack dev1 tray resting on its ledges. Also the comparison with the original.

  python render.py 2 3             -> render_2U.png, render_3U.png and comparativa.png (needs build/stats.json)
  python render.py 2 3 --abierto   -> render_2U_abierto.png, render_3U_abierto.png (sides without the skin)

Uses the STLs written by bench.py (build/*_use.stl); Blender 5.x at BLENDER.
"""
import os, sys, json, subprocess, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
import bench as b

BLENDER = os.environ.get('BLENDER', r'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe')
BUILD = os.path.join(b.OUT, 'build')
RDIR = os.path.join(BUILD, 'blender')
ZOOM = 1.0                                  # the whole bench in the frame (0.85 cuts the near corner of the 3U)
MATERIALS = {
    'petg': dict(color=(0.80, 0.25, 0.04), rough=0.32, coat=0.15),          # PETG, orange
    'petg_grey': dict(color=(0.10, 0.10, 0.11), rough=0.38, coat=0.1),     # the bay2rack tray
    'anod': dict(color=(0.018, 0.018, 0.02), rough=0.42, metal=0.6),       # rack panels
    'steel': dict(color=(0.55, 0.56, 0.58), rough=0.3, metal=1.0),
    'psu': dict(color=(0.035, 0.035, 0.04), rough=0.55, metal=0.4),
    'grille': dict(color=(0.01, 0.01, 0.012), rough=0.6),
    'pcb': dict(color=(0.012, 0.10, 0.035), rough=0.6, coat=0.0, spec_=0.3),
    'brass': dict(color=(0.75, 0.55, 0.22), rough=0.3, metal=1.0),
    'alu': dict(color=(0.62, 0.63, 0.65), rough=0.35, metal=1.0),
}


def read_stl(path):
    with open(path, 'rb') as f:
        data = f.read()
    if data[:5] == b'solid' and b'facet' in data[:400]:
        v = np.array(re.findall(rb'vertex\s+(\S+)\s+(\S+)\s+(\S+)', data), dtype=float)
    else:
        n = int(np.frombuffer(data[80:84], np.uint32)[0])
        rec = np.frombuffer(data[84:84 + 50 * n], dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
        v = rec['v'].reshape(-1, 3).astype(float)
    return weld(v)


def weld(v, tol=1e-4):
    key = np.round(v / tol).astype(np.int64)
    uq, inv = np.unique(key, axis=0, return_inverse=True)
    V = np.zeros((len(uq), 3))
    V[inv.ravel()] = v
    F = inv.reshape(-1, 3)
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    return V, F


def save_mesh(name, V, F):
    p = os.path.join(RDIR, name + '.npz')
    np.savez(p, V=V, F=F)
    return p


def original_mesh():
    """The original part, put in use orientation in the same frame (0..170, 0..170, 0..77)."""
    import xml.etree.ElementTree as ET
    ns = '{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}'
    mesh = ET.parse(os.path.join(BUILD, 'original_object_1.model')).getroot().find(f'{ns}resources/{ns}object/{ns}mesh')
    V = np.array([[float(v.get(k)) for k in 'xyz'] for v in mesh.find(f'{ns}vertices')])
    F = np.array([[int(t.get(k)) for k in ('v1', 'v2', 'v3')] for t in mesh.find(f'{ns}triangles')])
    V = V + np.array([85.0, 85.0, 38.5])           # the object is stored in use orientation (the 3MF item flips it)
    return V, F


def ghosts(nu):
    d = b.dims(nu)
    H = d['H']
    boxes, cyls, meshes = [], [], []
    psu = (b.PSU_X0, b.PSU_X0 + b.PSU['w'], b.PSU_Y0, b.PSU_Y1, 0, b.PSU['h'])
    boxes.append(dict(name='psu', b=psu, mat='psu', bevel=1.5))
    cyls.append(dict(name='fan', c=(b.W / 2, (b.PSU_Y0 + b.PSU_Y1) / 2, b.PSU['h'] + 0.15), axis='z', d=118, l=0.4, mat='grille'))
    xs = (b.W / 2 - b.HOLE_S / 2, b.W / 2 + b.HOLE_S / 2)
    for u in range(nu):
        z0 = d['rack_z0'] + u * b.U
        if nu >= 3 and u == nu - 1:
            continue                                     # the top U: the disk tray
        boxes.append(dict(name='panel', b=(b.W / 2 - b.PANEL_W / 2, b.W / 2 + b.PANEL_W / 2, 0, b.PANEL_T,
                                           z0 + 0.395, z0 + b.U - 0.395), mat='anod', bevel=0.6))
        for x in xs:
            for o in (b.EIA[0], b.EIA[2]):
                cyls.append(dict(name='screw', c=(x, -1.2, z0 + o), axis='y', d=9.5, l=2.4, mat='steel', bevel=0.8))
    if nu >= 3:
        # bay2rack dev1 tray (part = rack_module, module_type = dev1, dev1_dims = [101.6, 26.1, 155]), as exported
        V, F = read_stl(os.path.join(BUILD, 'bay2rack_dev1_hdd.stl'))
        zp = d['rack_z1'] - b.U + 0.395
        V = np.c_[b.W / 2 - V[:, 0], V[:, 2], zp + (b.U - 0.79) + V[:, 1]]       # module frame -> bench
        meshes.append(dict(name='tray', npz=save_mesh(f'tray_{nu}U', V, F), mat='petg_grey', smooth=25))
        t = b.hdd_tunnel(d)
        zc = t[4] + b.MOUNT_WALL + 0.3
        boxes.append(dict(name='hdd', b=(b.W / 2 - b.HDD['w'] / 2, b.W / 2 + b.HDD['w'] / 2, b.PANEL_T, b.PANEL_T + b.HDD['d'],
                                         zc, zc + b.HDD['h']), mat='alu', bevel=1.5))
        for x in xs:
            for o in (b.EIA[0], b.EIA[2]):
                cyls.append(dict(name='screw', c=(x, -1.2, zp - 0.395 + o), axis='y', d=9.5, l=2.4, mat='steel', bevel=0.8))
    boxes.append(dict(name='board', b=(0, 170, 0, 170, H + 6, H + 7.6), mat='pcb', bevel=0.4))
    for x, y in b.ITX_HOLES:
        cyls.append(dict(name='standoff', c=(x, y, H + 3), axis='z', d=5.5, l=6, mat='brass', bevel=0.2))
    return boxes, cyls, meshes


def run_blender(scene):
    p = os.path.join(RDIR, 'scene.json')
    json.dump(scene, open(p, 'w'), indent=1)
    r = subprocess.run([BLENDER, '-b', '--factory-startup', '-P', os.path.join(os.path.dirname(__file__), 'blender_scene.py'),
                        '--', p], capture_output=True, text=True, timeout=3600)
    out = [l for l in r.stdout.splitlines() if l.startswith(('wrote', 'cycles', 'Error', 'Traceback'))]
    print('\n'.join(out), flush=True)
    if r.returncode != 0 or any(l.startswith(('Error', 'Traceback')) for l in out):
        print(r.stdout[-3000:], r.stderr[-3000:])
        raise RuntimeError('blender failed')


def font(size, bold=False):
    for f in (('segoeuib.ttf' if bold else 'segoeui.ttf'), 'arial.ttf'):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


def fit(dr, text, size, width, bold=False):
    """The font at this size, or smaller if the text would not fit in the width."""
    while size > 12 and dr.textlength(text, font=font(size, bold)) > width:
        size -= 2
    return font(size, bold)


def compose(tiles, captions, title, out, sub=None):
    """Tiles (RGBA renders with transparent background) on a light backdrop, one caption under each."""
    ims = [Image.open(t) for t in tiles]
    w, h = ims[0].size
    top, cap = 200 if sub else 130, 120           # the sheets are shown at a fifth of their size: big lettering
    sheet = Image.new('RGB', (w * len(ims), h + top + cap), (245, 245, 247))
    dr = ImageDraw.Draw(sheet)
    for i, (im, c) in enumerate(zip(ims, captions)):
        sheet.paste(im, (i * w, top), im)
        f = fit(dr, c, 62, w - 60)
        dr.text((i * w + (w - dr.textlength(c, font=f)) / 2, top + h + 16), c, fill=(60, 60, 66), font=f)
    f = fit(dr, title, 84, sheet.width - 60, True)
    dr.text(((sheet.width - dr.textlength(title, font=f)) / 2, 14), title, fill=(25, 25, 30), font=f)
    if sub:
        f = fit(dr, sub, 60, sheet.width - 60)
        dr.text(((sheet.width - dr.textlength(sub, font=f)) / 2, 114), sub, fill=(90, 90, 96), font=f)
    sheet.save(out)
    print(out)


def bench_mesh(nu, suf=''):
    V, F = read_stl(os.path.join(BUILD, f'itx_testbench_atx_{nu}U{suf}_use.stl'))
    return save_mesh(f'bench_{nu}U{suf}', V, F)


if __name__ == '__main__':
    os.makedirs(RDIR, exist_ok=True)
    suf = '_abierto' if '--abierto' in sys.argv else ''
    nus = [int(a) for a in sys.argv[1:] if not a.startswith('--')] or [2, 3]
    stats = json.load(open(os.path.join(BUILD, 'stats.json')))
    samples = 160
    # ---- per variant: assembled front, assembled rear, the part alone
    for nu in nus:
        d = b.dims(nu)
        H = d['H']
        boxes, cyls, meshes = ghosts(nu)
        meshes = [dict(name='bench', npz=bench_mesh(nu, suf), mat='petg', smooth=28)] + meshes
        all_ = ['bench', 'psu', 'fan', 'panel', 'screw', 'tray', 'hdd', 'board', 'standoff']
        c = (85, 85, H / 2)
        rad = 0.5 * np.sqrt(170 ** 2 + 170 ** 2 + H ** 2)
        views = [
            dict(out=os.path.join(RDIR, f'{nu}U{suf}_front.png'), show=all_, target=c, el=20, az=-118, radius=rad, zoom=ZOOM),
            dict(out=os.path.join(RDIR, f'{nu}U{suf}_rear.png'), show=all_, target=c, el=24, az=52, radius=rad, zoom=ZOOM),
            dict(out=os.path.join(RDIR, f'{nu}U{suf}_part.png'), show=['bench'], target=c, el=22, az=-140, radius=rad, zoom=ZOOM),
        ]
        if nu >= 3 and not suf:   # inside the top bay: the tray resting on the ledges, seen from the back through the window
            views.append(dict(out=os.path.join(RDIR, f'{nu}U_ledges.png'), show=['bench', 'tray', 'hdd'],
                              target=(129, 160, 96), el=2, az=180, radius=17, lens=200, zoom=1.0,
                              clip=(85, 300, -50, 300, -50, 300), res=(1400, 1000)))
        run_blender(dict(materials=MATERIALS, meshes=meshes, boxes=boxes, cylinders=cyls, views=views, samples=samples))
        s = stats.get(f'{nu}U{suf}', {})
        tiles = [v['out'] for v in views[:3]]
        caps = ['frontal: rack de 6" (bay2rack)', 'trasera: fuente ATX',
                'la pieza: laterales abiertos, solo celosía' if suf else
                'la pieza: celosía por fuera, piel por dentro']
        compose(tiles, caps, f'ITX test bench ATX {nu}U' + (' laterales abiertos' if suf else '') + f'  -  170 x 170 x {H:.1f} mm',
                os.path.join(b.OUT, f'render_{nu}U{suf}.png'),
                f'{s.get("grams", "?")} g de PETG, {s.get("time", "?")} (A1 mini 0.4, capa 0.24, sin soportes)' if s else None)
        if nu >= 3 and not suf:
            compose([views[3]['out']], ['corte por x = 85: el final de la bandeja, en la repisa'],
                    'Disco de 3,5" en el 3U: apoyo trasero', os.path.join(b.OUT, 'render_3U_apoyos_disco.png'))
    # ---- comparison: the original and the examples alone, same camera and scale
    if not suf and os.path.exists(os.path.join(BUILD, 'original_object_1.model')):
        V, F = original_mesh()
        meshes = [dict(name='orig', npz=save_mesh('orig', V, F), mat='petg', smooth=28)]
        views = [dict(out=os.path.join(RDIR, 'cmp_orig.png'), show=['orig'], target=(85, 85, 72), el=20, az=-125,
                      radius=150, res=(1100, 1100))]
        for nu in (2, 3):
            meshes.append(dict(name=f'b{nu}', npz=bench_mesh(nu), mat='petg', smooth=28))
            views.append(dict(out=os.path.join(RDIR, f'cmp_{nu}U.png'), show=[f'b{nu}'], target=(85, 85, 72), el=20,
                              az=-125, radius=150, res=(1100, 1100)))
        run_blender(dict(materials=MATERIALS, meshes=meshes, views=views, samples=samples))
        so, s2, s3 = stats['orig'], stats['2U'], stats['3U']
        compose([v['out'] for v in views],
                [f'Original (SFX): 77 mm, {so["grams"]} g, {so["time"]}',
                 f'2U (ATX): {b.dims(2)["H"]:.1f} mm, {s2["grams"]} g, {s2["time"]}',
                 f'3U (ATX): {b.dims(3)["H"]:.1f} mm, {s3["grams"]} g, {s3["time"]}'],
                'Original y los dos ejemplos, a la misma escala',
                os.path.join(b.OUT, 'comparativa.png'),
                'Mismo perfil: A1 mini 0.4, Bambu PETG HF, capa 0.24, 4 perimetros, giroide 15 %, sin soportes')
