"""Hoja de los racks v2: por propuesta, vista general (10" y 6" con aparatos) y detalle del lateral y el techo.

  python src/rack2_render.py [E F G H]              -> racks_v2.png / racks_v2_vista.jpg
  python src/rack2_render.py [E F G H] --cerrado    -> racks_cerrados.png / racks_cerrados_vista.jpg
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
import bench as b
import render as R
import rack as K
import rack_render as RR

NAMES = {'E': 'E. Giroide graduado', 'F': 'F. Óseo ramificado', 'G': 'G. Piel y celosía', 'H': 'H. Lamas torsionadas'}
SUBS = {'E': 'superficie mínima continua, más densa abajo y junto a los postes',
        'F': 'ramas que crecen desde las esquinas hasta el marco y el aro',
        'G': 'piel con perforación hexagonal graduada y celosía optimizada en relieve',
        'H': 'aletas que giran con la altura; techo de turbina alrededor del ventilador'}

def fan120(p, tag):
    """A 120 mm fan sitting on the top grille, screwed through the four holes."""
    H, yc = p['H'], K.D / 2
    bxs = [dict(name=tag, b=(-60, 60, yc - 60, yc + 60, H, H + 25), mat='psu', bevel=4.0)]
    cys = [dict(name=tag, c=(0, yc, H + 25.1), axis='z', d=114, l=0.4, mat='grille'),
           dict(name=tag, c=(0, yc, H + 25.4), axis='z', d=40, l=0.8, mat='anod', bevel=0.4)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            cys.append(dict(name=tag, c=(sx * 52.5, yc + sy * 52.5, H + 25.6), axis='z', d=6.5, l=1.2, mat='steel', bevel=0.3))
    return bxs, cys


if __name__ == '__main__':
    closed = '--cerrado' in sys.argv
    names = [a for a in sys.argv[1:] if not a.startswith('--')] or list(NAMES)
    suf = 'c' if closed else ''
    os.makedirs(R.RDIR, exist_ok=True)
    mats = dict(R.MATERIALS, key=dict(color=(0.82, 0.82, 0.83), rough=0.45))
    meshes, boxes, cyls, views = [], [], [], []
    for s, ox in (('10', 0.0), ('6', RR.OX6)):
        bx_, cy_ = RR.gear(K.geo(s), ox, f'gear{s}')
        boxes += bx_
        cyls += cy_
    p10 = K.geo('10')
    if closed:
        bx_, cy_ = fan120(p10, 'fan120')
        boxes += bx_
        cyls += cy_
    for c in names:
        for s, ox in (('10', 0.0), ('6', RR.OX6)):
            V, F = R.read_stl(os.path.join(K.OUT, f'rack_{c}{suf}_{s}.stl'))
            V = np.asarray(V, float) + [ox, 0, 0]
            meshes.append(dict(name=f'rack_{c}{s}', npz=R.save_mesh(f'rack_{c}{suf}_{s}', V, F), mat='petg', smooth=35))
        both = ['gear10', 'gear6', f'rack_{c}10', f'rack_{c}6']
        if closed:
            views.append(dict(out=os.path.join(R.RDIR, f'rack2c_{c}_a.png'), show=both + ['fan120'], target=(-92, 80, 138),
                              el=22, az=-42, radius=360, res=(1300, 1000)))
            views.append(dict(out=os.path.join(R.RDIR, f'rack2c_{c}_b.png'), show=['gear10', f'rack_{c}10'],
                              target=(0, 90, p10['H'] / 2 + 10), el=30, az=56, radius=330, res=(1300, 1000)))
        else:
            views.append(dict(out=os.path.join(R.RDIR, f'rack2_{c}_a.png'), show=both, target=(-92, 80, 128),
                              el=19, az=-42, radius=345, res=(1300, 1000)))
            views.append(dict(out=os.path.join(R.RDIR, f'rack2_{c}_b.png'), show=['gear10', f'rack_{c}10'],
                              target=(p10['XO'] - 45, 88, p10['H'] / 2 + 4), el=24, az=-14, radius=255, res=(1300, 1000)))
    R.run_blender(dict(materials=mats, meshes=meshes, boxes=boxes, cylinders=cyls, views=views,
                       samples=int(os.environ.get('SAMPLES', 96))))
    tiles = [Image.open(v['out']) for v in views]
    w, h = tiles[0].size
    top, cap = 170, 150
    sheet = Image.new('RGB', (w * 2, top + len(names) * (h + cap)), (245, 245, 247))
    dr = ImageDraw.Draw(sheet)
    title = ('Racks cerrados de 10" y 6" · rejilla arriba · ventilador de 120 opcional' if closed
             else 'Racks de 10" y 6" para la A1 mini · v2')
    f = R.font(64 if closed else 70, True)
    dr.text(((sheet.width - dr.textlength(title, font=f)) / 2, 40), title, fill=(25, 25, 30), font=f)
    tags = ('con ventilador de 120 encima', 'sin ventilador: trasera cerrada y paso de cables') if closed else None
    for i, c in enumerate(names):
        y0 = top + i * (h + cap)
        sheet.paste(tiles[2 * i], (0, y0), tiles[2 * i])
        sheet.paste(tiles[2 * i + 1], (w, y0), tiles[2 * i + 1])
        f1, f2, f3 = R.font(50, True), R.font(36), R.font(32)
        if tags:
            for k, t_ in enumerate(tags):
                dr.text((k * w + 40, y0 + 24), t_, fill=(90, 90, 96), font=f3)
        dr.text(((2 * w - dr.textlength(NAMES[c], font=f1)) / 2, y0 + h + 8), NAMES[c], fill=(25, 25, 30), font=f1)
        dr.text(((2 * w - dr.textlength(SUBS[c], font=f2)) / 2, y0 + h + 76), SUBS[c], fill=(80, 80, 86), font=f2)
    base = 'racks_cerrados' if closed else 'racks_v2'
    out = os.path.join(b.OUT, base + '.png')
    sheet.save(out)
    sheet.resize((2000, sheet.height * 2000 // sheet.width)).save(os.path.join(b.OUT, base + '_vista.jpg'), quality=88)
    print(out)
