"""Slice a print-oriented STL with the Bambu Studio CLI: A1 mini 0.4, Bambu PETG HF, textured PEI.

  python slice.py <model.stl> <out_dir> <project_name.3mf> [process overrides key=value ...]

Writes the Bambu Studio project (.3mf with the plate already sliced) and prints grams and time.
The system presets are flattened (their "inherits" chains resolved) because the CLI wants full presets.
"""
import json, os, sys, glob, subprocess

BS = r'C:/Program Files/Bambu Studio'
ROOT = os.path.join(BS, 'resources/profiles/BBL')
PROCESS = '0.24mm Draft @BBL A1M'
FILAMENT = 'Bambu PETG HF @BBL A1M'
MACHINE = 'Bambu Lab A1 mini 0.4 nozzle'
# robust and quick in PETG: 4 walls carry the load (the members are 5 mm thick: almost all wall),
# sparse gyroid only fills the posts, no supports (every overhang is 45 deg or a 3-4 mm bridge)
DEFAULTS = {'wall_loops': '4', 'sparse_infill_density': '15%', 'sparse_infill_pattern': 'gyroid',
            'enable_support': '0', 'curr_bed_type': 'Textured PEI Plate', 'top_shell_layers': '4',
            'bottom_shell_layers': '3', 'seam_position': 'aligned'}


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def find(kind, name):
    p = os.path.join(ROOT, kind, name + '.json')
    if os.path.exists(p):
        return p
    for f in glob.glob(os.path.join(ROOT, kind, '**', '*.json'), recursive=True):
        try:
            if load(f).get('name') == name:
                return f
        except (OSError, ValueError, AttributeError):
            pass                                 # not a preset
    raise FileNotFoundError(f'{kind}: {name}')


def flat(kind, name):
    d = load(find(kind, name))
    if d.get('inherits'):
        base = flat(kind, d['inherits'])
        base.update(d)
        d = base
    d.pop('inherits', None)
    return d


def slice_stl(stl, outdir, project, overrides=None):
    os.makedirs(outdir, exist_ok=True)
    m, p, f = flat('machine', MACHINE), flat('process', PROCESS), flat('filament', FILAMENT)
    p.update(DEFAULTS)
    overrides = dict(overrides or {})
    arrange = overrides.pop('_arrange', '1')     # '0': keep the STL where it is (for parts that nearly fill the bed)
    p.update(overrides)
    for d in (m, p, f):
        d['from'] = 'system'
    paths = []
    for n, d in (('machine', m), ('process', p), ('filament', f)):
        q = os.path.join(outdir, f'_{n}.json')
        with open(q, 'w', encoding='utf-8') as out:
            json.dump(d, out, indent=1)
        paths.append(os.path.abspath(q))
    res = os.path.join(outdir, 'result.json')
    if os.path.exists(res):
        os.remove(res)
    cmd = [os.path.join(BS, 'bambu-studio.exe'), '--arrange', arrange, '--slice', '0',
           '--load-settings', f'{paths[0]};{paths[1]}', '--load-filaments', paths[2],
           '--export-3mf', project, '--outputdir', os.path.abspath(outdir), os.path.abspath(stl)]
    try:
        run = subprocess.run(cmd, capture_output=True, timeout=900)
    finally:
        for q in paths:
            os.remove(q)
    if not os.path.exists(res):
        raise RuntimeError(f'Bambu Studio ended with {run.returncode} and no result: {run.stderr[-500:].decode(errors="replace")}')
    r = load(res)
    for g in glob.glob(os.path.join(outdir, 'plate_*.gcode')):
        os.remove(g)
    os.remove(res)
    if r.get('return_code') != 0:
        raise RuntimeError(r.get('error_string'))
    pl = r['sliced_plates'][0]
    t = pl['total_predication']
    return dict(grams=round(pl['filaments'][0]['total_used_g'], 1), seconds=round(t),
                time=f'{int(t // 3600)} h {int(t % 3600 // 60):02d} min',
                overhang_wall_s=round(pl['feature_type_times'].get('Overhang wall', 0)),
                bridge_s=round(pl['feature_type_times'].get('Bridge', 0)),
                travel_s=round(pl['feature_type_times'].get('Travel', 0)),
                warning=pl.get('warning_message', ''))


if __name__ == '__main__':
    ov = dict(a.split('=', 1) for a in sys.argv[4:])
    print(json.dumps(slice_stl(sys.argv[1], sys.argv[2], sys.argv[3], ov), indent=1))
