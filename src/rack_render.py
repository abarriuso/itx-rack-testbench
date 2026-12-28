"""Hoja de las cuatro propuestas de rack: cada una con el de 10" (6U) y el de 6" (4U), con aparatos montados.

  python src/rack_render.py [A B C D]   -> racks_propuestas.png / racks_propuestas_vista.jpg
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
import bench as b
import render as R
import rack as K

NAMES = {'A': 'A. Celosía topológica', 'B': 'B. Trabecular', 'C': 'C. Óseo', 'D': 'D. Costillas'}
SUBS = {'A': 'laterales optimizados como las paredes del banco',
        'B': 'celdas de hueso esponjoso, más densas abajo',
        'C': 'postes que se ramifican; aro de 120 arriba',
        'D': 'módulos de 2U apilables, costillas en arco'}
OX6 = -235.0


def gear(p, ox, tag):
    W, XI, HS, NU = p['W'], p['XI'], p['HS'], p['NU']
    bxs, cys = [], []

    def ears(u0, n):
        for sx in (-1, 1):
            for uu in sorted({u0, u0 + n - 1}):   # once on a 1U panel: two screws in one place render black
                cys.append(dict(name=tag, c=(ox + sx * HS / 2, -3.6, K.ZB + uu * K.U + K.EIA[1]), axis='y', d=9.0, l=1.2,
                                mat='steel', bevel=0.3))

    def panel(u0, n, lip=None):
        z0, z1 = K.ZB + u0 * K.U + 0.4, K.ZB + (u0 + n) * K.U - 0.4
        bxs.append(dict(name=tag, b=(ox - W / 2, ox + W / 2, -3.0, 0.0, z0, z1 if lip is None else z0 + lip), mat='anod', bevel=0.6))
        ears(u0, n)
        return z0, z1

    big = W > 200
    # switch
    z0, z1 = panel(NU - 1, 1)
    bxs.append(dict(name=tag, b=(ox - XI + 3, ox + XI - 3, 0.0, 120.0 if big else 100.0, z0 + 3, z1 - 3), mat='psu', bevel=1.0))
    n = 16 if big else 8
    for i in range(n):
        x = ox + (i - (n - 1) / 2) * 12.5
        bxs.append(dict(name=tag, b=(x - 5.6, x + 5.6, -3.5, -2.9, z0 + 15, z0 + 28), mat='grille', bevel=0.2))
    # patch panel
    z0, z1 = panel(NU - 2, 1)
    n = 12 if big else 6
    for i in range(n):
        x = ox + (i - (n - 1) / 2) * 16.0
        bxs.append(dict(name=tag, b=(x - 7.2, x + 7.2, -4.2, -2.9, z0 + 13, z0 + 30), mat='key', bevel=0.6))
        bxs.append(dict(name=tag, b=(x - 4.0, x + 4.0, -4.4, -4.1, z0 + 16, z0 + 24), mat='grille', bevel=0.1))
    # shelf with a mini PC
    nu_s = 2 if big else 1
    z0, z1 = panel(NU - 2 - nu_s, nu_s, lip=14.0)
    bxs.append(dict(name=tag, b=(ox - XI + 1, ox + XI - 1, 0.0, 150.0, z0, z0 + 1.6), mat='anod', bevel=0.3))
    if big:
        bxs.append(dict(name=tag, b=(ox - 100, ox + 17, 15.0, 127.0, z0 + 1.6, z0 + 52.6), mat='alu', bevel=4.0))
        bxs.append(dict(name=tag, b=(ox + 30, ox + 100, 20.0, 110.0, z0 + 1.6, z0 + 28.0), mat='psu', bevel=3.0))
    else:
        bxs.append(dict(name=tag, b=(ox - 50, ox + 50, 15.0, 115.0, z0 + 1.6, z0 + 36.6), mat='alu', bevel=4.0))
    return bxs, cys


if __name__ == '__main__':
    names = sys.argv[1:] or list(NAMES)
    os.makedirs(R.RDIR, exist_ok=True)
    mats = dict(R.MATERIALS, key=dict(color=(0.82, 0.82, 0.83), rough=0.45))
    meshes, boxes, cyls, views = [], [], [], []
    for s, ox in (('10', 0.0), ('6', OX6)):
        bx_, cy_ = gear(K.geo(s), ox, 'gear')
        boxes += bx_
        cyls += cy_
    for c in names:
        for s, ox in (('10', 0.0), ('6', OX6)):
            V, F = R.read_stl(os.path.join(K.OUT, f'rack_{c}_{s}.stl'))
            V = np.asarray(V, float) + [ox, 0, 0]
            meshes.append(dict(name=f'rack_{c}', npz=R.save_mesh(f'rack_{c}_{s}', V, F), mat='petg', smooth=35))
        views.append(dict(out=os.path.join(R.RDIR, f'rack_{c}.png'), show=['gear', f'rack_{c}'], target=(-92, 80, 128),
                          el=19, az=-42, radius=345, res=(1300, 1000)))
    R.run_blender(dict(materials=mats, meshes=meshes, boxes=boxes, cylinders=cyls, views=views,
                       samples=int(os.environ.get('SAMPLES', 96))))
    tiles = [Image.open(v['out']) for v in views]
    w, h = tiles[0].size
    top, cap = 170, 150
    cols = 2
    rows = (len(tiles) + 1) // 2
    sheet = Image.new('RGB', (w * cols, top + rows * (h + cap)), (245, 245, 247))
    dr = ImageDraw.Draw(sheet)
    title = 'Racks de 10" y 6" para la A1 mini'
    f = R.font(70, True)
    dr.text(((sheet.width - dr.textlength(title, font=f)) / 2, 40), title, fill=(25, 25, 30), font=f)
    for i, (c, im) in enumerate(zip(names, tiles)):
        x0, y0 = (i % cols) * w, top + (i // cols) * (h + cap)
        sheet.paste(im, (x0, y0), im)
        f1, f2 = R.font(48, True), R.font(36)
        dr.text((x0 + (w - dr.textlength(NAMES[c], font=f1)) / 2, y0 + h + 10), NAMES[c], fill=(25, 25, 30), font=f1)
        dr.text((x0 + (w - dr.textlength(SUBS[c], font=f2)) / 2, y0 + h + 76), SUBS[c], fill=(80, 80, 86), font=f2)
    out = os.path.join(b.OUT, 'racks_propuestas.png')
    sheet.save(out)
    sheet.resize((2000, sheet.height * 2000 // sheet.width)).save(os.path.join(b.OUT, 'racks_propuestas_vista.jpg'), quality=88)
    print(out)
