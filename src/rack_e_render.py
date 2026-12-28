"""Hoja del rack E troceado: despiece del 10" (delante y detrás), despiece del 6" y detalle de una unión.

  python src/rack_e_render.py   -> rack_E_despiece.png / rack_E_despiece_vista.jpg
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
import bench as b
import render as R
import rack as K
import rack_e as E

OX6 = -420.0
DET = np.array([0.0, 450.0, 0.0])
EXPLODE = {'10': {'inferior_izquierda': (-45, 0, 0), 'inferior_derecha': (0, 0, 0),
                  'superior_izquierda': (-45, 0, 80), 'superior_derecha': (0, 0, 80)},
           '6': {'inferior': (0, 0, 0), 'superior': (0, 0, 70)}}
DIRS = {'+x': (1, 0, 0), '-x': (-1, 0, 0), '+y': (0, 1, 0), '-y': (0, -1, 0)}


def owner(s, q, zs, outer):
    """Which piece holds the countersink (outer=True) or the insert of a screw."""
    x, y, z = q['at']
    side = 'izquierda' if x < 0 else 'derecha'
    if q['where'] in ('cintura lateral', 'cintura trasera'):
        lvl = 'inferior' if outer else 'superior'
        return lvl if s == '6' else f'{lvl}_{side}'
    lvl = 'inferior' if z < zs else 'superior'
    return f"{lvl}_{'izquierda' if outer else 'derecha'}"


def hardware(s, ox, tag, explode=None, only=None):
    p = K.geo(s)
    zs = E.zseam(p)
    ex = explode or EXPLODE[s]
    cys = []
    for q in E.screws(p, zs):
        if only and not (owner(s, q, zs, True) in only and owner(s, q, zs, False) in only):
            continue
        d = np.array(DIRS[q['axis']], float)
        ax = q['axis'][1]
        at = np.array(q['at'], float)
        o1 = np.array(ex[owner(s, q, zs, True)], float) + ox
        o2 = np.array(ex[owner(s, q, zs, False)], float) + ox
        cys.append(dict(name=tag, c=tuple(at - d * 14.8 + o1), axis=ax, d=6.0, l=1.6, mat='steel', bevel=0.3))
        cys.append(dict(name=tag, c=tuple(at - d * 8.8 + o1), axis=ax, d=3.0, l=10.4, mat='steel', bevel=0.2))
        cys.append(dict(name=tag, c=tuple(at + d * (q['t'] + 2.9) + o2), axis=ax, d=4.6, l=5.7, mat='brass', bevel=0.3))
    return cys


if __name__ == '__main__':
    os.makedirs(R.RDIR, exist_ok=True)
    mats = dict(R.MATERIALS, petg_light=dict(color=(0.95, 0.52, 0.22), rough=0.32, coat=0.15))
    meshes, cyls = [], []
    for s, ox in (('10', 0.0), ('6', OX6)):
        for i, (name, off) in enumerate(EXPLODE[s].items()):
            V, F = R.read_stl(os.path.join(K.OUT, f'rackE_{s}_{name}.stl'))
            V = np.asarray(V, float) + np.array(off) + [ox, 0, 0]
            light = (i in (1, 2)) if s == '10' else (i == 1)
            meshes.append(dict(name=f'e{s}', npz=R.save_mesh(f'rackE_{s}_{name}', V, F),
                               mat='petg_light' if light else 'petg', smooth=35))
        cyls += hardware(s, np.array([ox, 0, 0]), f'hw{s}')
    det = {'inferior_derecha': (0, 0, 0), 'superior_derecha': (0, 0, 38)}
    for name, off in det.items():
        V, F = R.read_stl(os.path.join(K.OUT, f'rackE_10_{name}.stl'))
        V = np.asarray(V, float) + np.array(off) + DET
        meshes.append(dict(name='det', npz=R.save_mesh(f'rackE_det_{name}', V, F),
                           mat='petg_light' if name.startswith('inf') else 'petg', smooth=35))
    cyls += hardware('10', DET, 'hwdet', det, set(det))
    p10 = K.geo('10')
    zs = E.zseam(p10)
    views = [dict(out=os.path.join(R.RDIR, 'rackE_a.png'), show=['e10', 'hw10'], target=(-22, 85, 190), el=18, az=-38,
                  radius=265, zoom=1.0, res=(1200, 1300)),
             dict(out=os.path.join(R.RDIR, 'rackE_b.png'), show=['e10', 'hw10'], target=(-22, 85, 190), el=20, az=52,
                  radius=265, zoom=1.0, res=(1200, 1300)),
             dict(out=os.path.join(R.RDIR, 'rackE_c.png'), show=['e6', 'hw6'], target=(OX6, 85, 140), el=18, az=-38,
                  radius=185, zoom=1.0, res=(1200, 1300)),
             dict(out=os.path.join(R.RDIR, 'rackE_d.png'), show=['det', 'hwdet'], target=(112, 450 + 92, zs + 8), el=13,
                  az=-32, radius=92, res=(1200, 1300))]
    R.run_blender(dict(materials=mats, meshes=meshes, boxes=[], cylinders=cyls, views=views,
                       samples=int(os.environ.get('SAMPLES', 96))))
    tiles = [Image.open(v['out']) for v in views]
    w, h = tiles[0].size
    top, cap = 150, 120
    sheet = Image.new('RGB', (w * 4, top + h + cap), (245, 245, 247))
    dr = ImageDraw.Draw(sheet)
    title = 'Rack E ligero para la A1 mini: 10" en 4 piezas, 6" en 2'
    f = R.font(100, True)
    dr.text(((sheet.width - dr.textlength(title, font=f)) / 2, 14), title, fill=(25, 25, 30), font=f)
    caps = ['10": despiece por delante', '10": por detrás (columna y cintura)', '6": dos piezas', 'Unión: lengüeta + M3 en inserto']
    for i, im in enumerate(tiles):
        sheet.paste(im, (i * w, top), im)
        f = R.font(64)
        dr.text((i * w + (w - dr.textlength(caps[i], font=f)) / 2, top + h + 18), caps[i], fill=(70, 70, 76), font=f)
    out = os.path.join(b.OUT, 'rack_E_despiece.png')
    sheet.save(out)
    sheet.resize((2400, sheet.height * 2400 // sheet.width)).save(os.path.join(b.OUT, 'rack_E_despiece_vista.jpg'), quality=88)
    print(out)
