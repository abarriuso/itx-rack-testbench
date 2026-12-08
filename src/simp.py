"""2D topology optimisation (SIMP) with an additive-manufacturing overhang filter.

Plane-stress Q4 elements of 1 x h mm.  Grid rows run from the print bed upwards:
row 0 lies on the bed, so the AM filter (Langelaar 2016) keeps every solid element
supported by one of the three elements below it: no overhang steeper than 45 deg.

Chain:  x (design) -> density filter -> Heaviside projection -> AM filter -> rho (printed)
Objective: weighted sum of compliances of several load cases.  Volume on rho.
"""
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu
from scipy.ndimage import correlate


def ke_q4(nu=0.3):
    A11 = np.array([[12, 3, -6, -3], [3, 12, 3, 0], [-6, 3, 12, -3], [-3, 0, -3, 12]])
    A12 = np.array([[-6, -3, 0, 3], [-3, -6, -3, -6], [0, -3, -6, 3], [3, -6, 3, -6]])
    B11 = np.array([[-4, 3, -2, 9], [3, -4, -9, 4], [-2, -9, -4, -3], [9, 4, -3, -4]])
    B12 = np.array([[2, -3, 4, -9], [-3, 2, 9, -2], [4, 9, 2, 3], [-9, -2, 3, 2]])
    return 1 / (1 - nu ** 2) / 24 * (np.block([[A11, A12], [A12.T, A11]]) + nu * np.block([[B11, B12], [B12.T, B11]]))


class AMFilter:
    """Langelaar's AM filter. b, rho: (nrow, ncol), row 0 on the print bed."""

    def __init__(self, P=40.0, xi0=0.5, eps=1e-4):
        self.P, self.eps = P, eps
        self.Q = P + np.log(3) / np.log(xi0)

    def _smax(self, s):                       # s: (3, ncol)
        ls = np.log(np.clip(s, 1e-9, None)) * self.P
        m = ls.max(0)
        lse = m + np.log(np.exp(ls - m).sum(0))
        sig = np.exp(lse / self.Q)
        w = np.exp(ls - lse)                    # s_k^P / S
        dsig = (self.P / self.Q) * sig * w / np.clip(s, 1e-9, None)   # d sig / d s_k
        return sig, dsig

    def forward(self, b):
        nr, nc = b.shape
        rho = np.empty_like(b)
        self.cache = []
        rho[0] = b[0]
        e = self.eps
        for r in range(1, nr):
            pr = np.pad(rho[r - 1], 1)
            s = np.stack([pr[:-2], pr[1:-1], pr[2:]])
            sig, dsig = self._smax(s)
            d = b[r] - sig
            q = np.sqrt(d * d + e)
            rho[r] = 0.5 * (b[r] + sig - q + np.sqrt(e))
            self.cache.append((0.5 * (1 - d / q), 0.5 * (1 + d / q), dsig))
        return rho

    def backward(self, *grads):
        """d f / d b for each d f / d rho (same order)."""
        outs = []
        for g in grads:
            lam = g.copy()
            db = np.empty_like(g)
            for r in range(g.shape[0] - 1, 0, -1):
                dx, ds, dsig = self.cache[r - 1]
                db[r] = lam[r] * dx
                mu = lam[r] * ds                          # (ncol,)
                contrib = dsig * mu                       # (3, ncol): to columns j-1, j, j+1
                acc = np.zeros(g.shape[1] + 2)
                acc[0:-2] += contrib[0]
                acc[1:-1] += contrib[1]
                acc[2:] += contrib[2]
                lam[r - 1] += acc[1:-1]
            db[0] = lam[0]
            outs.append(db)
        return outs


def optimise(nrow, ncol, loads, fixed_dofs, passive_solid, passive_void, volfrac,
             rmin=3.0, iters=(40, 25, 25, 25, 30), betas=(1, 2, 4, 8, 16), eta=0.5,
             weights=None, am=True, emin=1e-6, penal=3.0, move=0.15, verbose=True, snap=None):
    """Grid: element (r, c), r = 0 on the print bed.  Node (i, j), i in [0, nrow], j in [0, ncol];
    node i lies at the bottom edge of element row i... i.e. node row i is the bed-side edge of element row i.
    Node id n = j * (nrow + 1) + i; dofs 2n (along columns), 2n+1 (along rows, + away from bed).
    loads: list of dense force vectors.  Returns rho (printed densities)."""
    KE = ke_q4()
    nel = nrow * ncol
    I, J = np.meshgrid(np.arange(nrow), np.arange(ncol), indexing='ij')
    n0 = J * (nrow + 1) + I          # node on bed side, left
    n1 = n0 + (nrow + 1)             # bed side, right
    # element node order counter-clockwise with "up" = away from bed: n0, n1, n1+1, n0+1
    nodes = np.stack([n0, n1, n1 + 1, n0 + 1], -1).reshape(-1, 4)
    edof = np.stack([2 * nodes, 2 * nodes + 1], -1).reshape(-1, 8)
    iK = np.repeat(edof, 8, axis=1).ravel()
    jK = np.tile(edof, (1, 8)).ravel()
    ndof = 2 * (nrow + 1) * (ncol + 1)
    free = np.setdiff1d(np.arange(ndof), fixed_dofs)
    F = np.stack(loads, 1)
    w = np.ones(len(loads)) if weights is None else np.asarray(weights, float)

    # density filter (cone kernel)
    R = int(np.ceil(rmin)) - 1
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
    kern = np.maximum(0, rmin - np.sqrt(xx ** 2 + yy ** 2))
    Hs = correlate(np.ones((nrow, ncol)), kern, mode='constant')

    def dfilt(x):
        return correlate(x, kern, mode='constant') / Hs

    def dfilt_T(g):
        return correlate(g / Hs, kern, mode='constant')

    amf = AMFilter()
    ps, pv = passive_solid.astype(bool), passive_void.astype(bool)
    act = ~(ps | pv)
    x = np.full((nrow, ncol), volfrac)
    x[ps], x[pv] = 1.0, 0.0
    n_act = act.sum()
    target = volfrac * n_act + ps.sum()      # material budget incl. passive solid

    def chain(x, beta):
        xt = dfilt(x)
        th = np.tanh(beta * eta)
        den = th + np.tanh(beta * (1 - eta))
        xb = (th + np.tanh(beta * (xt - eta))) / den
        dxb = beta * (1 - np.tanh(beta * (xt - eta)) ** 2) / den
        xb = np.where(ps, 1.0, np.where(pv, 0.0, xb))
        rho = amf.forward(xb) if am else xb
        rho = np.where(ps, 1.0, np.where(pv, 0.0, rho))
        return xt, xb, dxb, rho

    hist = []
    it_total = 0
    for stage, (nit, beta) in enumerate(zip(iters, betas)):
        for it in range(nit):
            it_total += 1
            xt, xb, dxb, rho = chain(x, beta)
            if snap is not None:
                snap(it_total, beta, rho)            # e.g. to record how the design evolves
            E = emin + rho.ravel(order='C') ** penal * (1 - emin)
            sK = (KE.ravel()[None, :] * E[:, None]).ravel()
            K = sp.coo_matrix((sK, (iK, jK)), shape=(ndof, ndof)).tocsc()
            K = K[free][:, free]
            lu = splu(K.tocsc())
            U = np.zeros_like(F)
            U[free] = lu.solve(F[free])
            c = 0.0
            dc = np.zeros(nel)
            for k in range(F.shape[1]):
                ue = U[edof, k]
                ce = np.einsum('ij,jk,ik->i', ue, KE, ue)
                c += w[k] * (E * ce).sum()
                dc += w[k] * (-penal * rho.ravel() ** (penal - 1) * (1 - emin) * ce)
            dc = dc.reshape(nrow, ncol)
            dv = np.ones((nrow, ncol))
            dc[ps | pv] = 0
            dv[ps | pv] = 0
            if am:
                dc, dv = amf.backward(dc, dv)
            dc = dfilt_T(dc * dxb)
            dv = dfilt_T(dv * dxb)
            dc = np.minimum(dc, -1e-12)
            dv = np.maximum(dv, 1e-12)
            # OC with the true (nonlinear) volume of the chain
            l1, l2 = 1e-9, 1e9
            while (l2 - l1) / (l1 + l2) > 1e-4:
                lmid = 0.5 * (l1 + l2)
                xn = np.clip(x * np.sqrt(-dc / dv / lmid), np.maximum(0, x - move), np.minimum(1, x + move))
                xn[ps], xn[pv] = 1.0, 0.0
                vol = chain(xn, beta)[3].sum()
                if vol > target:
                    l1 = lmid
                else:
                    l2 = lmid
            change = np.abs(xn - x).max()
            x = xn
            hist.append(c)
            if verbose and (it_total % 10 == 0 or it == nit - 1):
                gray = ((rho > 0.1) & (rho < 0.9)).mean()
                print(f'  it {it_total:3d} beta {beta:2d} c {c:10.4f} vol {rho.mean():.3f} gray {gray:.3f} ch {change:.3f}', flush=True)
    rho = chain(x, betas[-1])[3]
    return rho, hist
