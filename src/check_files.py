"""Checks the published files without rebuilding anything:

  - every STL is a closed solid, sits on the bed and fits the A1 mini
  - every bench has the height given in the README
  - every 3MF opens and, if it is sliced, carries its G-code
  - every link and image of the Markdown files that points into the repository exists

  python src/check_files.py                       # exits with 1 if something is wrong
  python src/check_files.py --built 2 --abierto   # the bench just written by bench.py against the published one
  python src/check_files.py --rack 6              # the rack E pieces just written by rack_e.py against the last commit
"""
import glob, json, os, re, subprocess, sys, zipfile
from urllib.parse import unquote
import numpy as np

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BED = 180.0                     # A1 mini: 180 x 180 x 180
HEIGHT = {'2U': 99.9, '3U': 144.35}
OPEN_EDGES = 0                  # edges with a triangle on one side only
VOLUME_TOL = 0.05               # the optimiser does not land on the same bars on every machine
errors = []


def expect(ok, text):
    if not ok:
        errors.append(text)


def read(path, data=None):
    """Triangles of a binary STL, (n, 3, 3)."""
    if data is None:
        with open(path, 'rb') as f:
            data = f.read()
    n = int(np.frombuffer(data[80:84], '<u4')[0]) if len(data) >= 84 else 0
    if len(data) < 84 or len(data) != 84 + 50 * n:
        expect(False, f'{path}: truncated STL')
        n = max(0, min(n, (len(data) - 84) // 50))     # the whole triangles that are there
    rec = np.frombuffer(data[84:84 + 50 * n], dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    return rec['v'].astype(float)


def open_edges(tri):
    """Edges used an odd number of times once the corners are merged: holes in the surface."""
    _, idx = np.unique(np.round(tri.reshape(-1, 3), 4), axis=0, return_inverse=True)
    f = idx.reshape(-1, 3)
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1).astype(np.int64)
    _, count = np.unique(e[:, 0] * (idx.max() + 1) + e[:, 1], return_counts=True)
    return int((count % 2).sum())


def measure(path, data=None):
    tri = read(path, data)
    lo, hi = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0)
    volume = np.einsum('ij,ij->i', tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6000
    return dict(size=hi - lo, z0=lo[2], cm3=volume, holes=open_edges(tri))


def stls():
    for path in sorted(glob.glob('makerworld/stl/*.stl') + glob.glob('rack_E_imprimir/*.stl')):
        if not len(read(path)):
            continue                            # already reported: there is nothing to measure
        m = measure(path)
        print(f"{path}: {' x '.join(f'{v:.1f}' for v in m['size'])} mm, {m['cm3']:.1f} cm3, open edges {m['holes']}")
        expect(m['cm3'] > 0, f'{path}: inside out or empty')
        expect(m['holes'] <= OPEN_EDGES, f"{path}: {m['holes']} open edges")
        expect((m['size'] <= BED).all(), f"{path}: does not fit the {BED:.0f} mm bed")
        expect(abs(m['z0']) < 0.01, f"{path}: starts at z = {m['z0']:.2f}, not on the bed")
        for units, height in HEIGHT.items():
            if f'_{units}_' in path:
                expect(abs(m['size'][2] - height) < 0.05, f"{path}: {m['size'][2]:.2f} mm tall instead of {height}")


def projects():
    for path in sorted(glob.glob('**/*.3mf', recursive=True)):
        if path.startswith('build'):
            continue
        with zipfile.ZipFile(path) as z:
            bad, names = z.testzip(), z.namelist()
            expect(bad is None, f'{path}: damaged ({bad})')
            expect('3D/3dmodel.model' in names, f'{path}: no model inside')
            gcode = [n for n in names if n.endswith('.gcode')]
            if 'Metadata/slice_info.config' in names:
                expect(gcode and z.getinfo(gcode[0]).file_size > 100_000, f'{path}: sliced project without its G-code')
        print(f"{path}: opens, {'sliced' if gcode else 'model only'}")


def links():
    total = 0
    for page in sorted(glob.glob('**/*.md', recursive=True)):
        text = open(page, encoding='utf-8').read()
        found = re.findall(r'\]\(([^)\s]+)', text) + re.findall(r'(?:src|href)="([^"]+)"', text)
        for link in found:
            if re.match(r'[a-z]+:', link) or link.startswith('#'):
                continue
            total += 1
            target = os.path.normpath(os.path.join(os.path.dirname(page), unquote(link.split('#')[0])))
            expect(os.path.exists(target), f'{page}: broken link to {link}')
    print(f'{total} local links and images')


def same(name, new, old):
    print(f"{name}: {new['cm3']:.1f} cm3, published {old['cm3']:.1f} cm3, open edges {new['holes']}")
    expect(new['holes'] <= OPEN_EDGES, f"{name}: {new['holes']} open edges")
    expect(np.abs(new['size'] - old['size']).max() < 0.05, f"{name}: {new['size'].round(2)} mm, published {old['size'].round(2)}")
    expect(abs(new['cm3'] / old['cm3'] - 1) < VOLUME_TOL, f'{name}: volume more than {VOLUME_TOL:.0%} away from the published one')


def built(units, open_sides):
    name = f"build/itx_testbench_atx_{units}U{'_abierto' if open_sides else ''}"
    same(name, measure(name + '_print.stl'),
         measure(f"makerworld/stl/rack6_itx_bench_ATX_{units}U_{'open' if open_sides else 'closed'}.stl"))
    rep = json.load(open(name + '.json'))
    expect(rep['bodies'] == 1, f"{name}: {rep['bodies']} loose bodies")
    expect(not rep['floating_islands'], f"{name}: starts in mid-air at {rep['floating_islands']}")
    for key in ('psu_overlap_mm3', 'module_zone_overlap_mm3', 'panel_overlap_mm3'):
        expect(abs(rep[key]) < 0.5, f'{name}: {key} = {rep[key]}')


def rack(size):
    paths = sorted(glob.glob(f'rack_E_imprimir/rack{size}_E_*.stl'))
    expect(paths, f'no pieces for the {size}" rack')
    for path in paths:
        old = subprocess.run(['git', 'show', f'HEAD:{path}'], capture_output=True, check=True).stdout
        same(path, measure(path), measure(path, old))


if __name__ == '__main__':
    os.chdir(OUT)
    if '--built' in sys.argv:
        built(int(sys.argv[sys.argv.index('--built') + 1]), '--abierto' in sys.argv)
    elif '--rack' in sys.argv:
        rack(sys.argv[sys.argv.index('--rack') + 1])
    else:
        stls()
        projects()
        links()
    for text in errors:
        print('ERROR', text)
    sys.exit(bool(errors))
