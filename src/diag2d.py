"""Walls in PRINT orientation (bed at the bottom) with overhanging boundary edges."""
import os, sys
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(__file__))
import bench

def edges(g):
    for p in (g.geoms if hasattr(g, 'geoms') else [g]):
        for ring, hole in [(p.exterior, False)] + [(i, True) for i in p.interiors]:
            c = np.asarray(ring.coords)
            ccw = ring.is_ccw
            for a, b in zip(c[:-1], c[1:]):
                yield a, b, ccw, hole

def overhangs(g, H):
    out = []
    for a, b, ccw, hole in edges(g):
        # print coords: u, zp = H - z
        A = np.array([a[0], H - a[1]]); B = np.array([b[0], H - b[1]])
        t = B - A; L = np.linalg.norm(t)
        if L < 1e-9: continue
        # outward normal of the solid: exterior ring ccw in use coords -> after the flip it is cw
        n = np.array([t[1], -t[0]]) / L          # right-hand normal
        if not ccw: n = -n                         # (use-ccw ring becomes cw after flipping z)
        n = -n
        if hole: n = -n
        if A[1] < 1e-6 and B[1] < 1e-6: continue   # on the bed
        ang = np.degrees(np.arccos(np.clip(-n[1], -1, 1)))   # 0 = facing straight down
        out.append((A, B, ang, L))
    return out

nu = int(sys.argv[1]); h = float(sys.argv[2])
part, d, info = bench.build(nu, h, verbose=False)
H = d['H']
fig, axs = plt.subplots(1, 2, figsize=(22, 8))
for ax, key in zip(axs, ['side', 'rear']):
    g = info[key]
    for p in (g.geoms if hasattr(g, 'geoms') else [g]):
        x, y = p.exterior.xy; ax.fill(x, H - np.array(y), color='#cfe0c5')
        for it in p.interiors:
            x, y = it.xy; ax.fill(x, H - np.array(y), color='white')
    tot45 = tot60 = 0
    for A, B, ang, L in overhangs(g, H):
        if ang < 45:
            ax.plot([A[0], B[0]], [A[1], B[1]], color='red' if ang < 30 else 'orange', lw=2.5)
            tot45 += L
            if ang < 30: tot60 += L
    ax.set_aspect('equal'); ax.grid(alpha=.3)
    ax.set_title(f'{key} (print orientation, bed at bottom): overhang edges >45deg {tot45:.0f} mm, >60deg (red) {tot60:.0f} mm')
plt.tight_layout(); plt.savefig(os.path.join(bench.OUT, 'build', f'diag2d_{nu}U_h{h}.png'), dpi=55)
