"""Fill B-rep pieces with small cubes (voxels) so overlaps can be tested quickly at many poses.
A voxel is filled when its centre is inside the piece (ray parity along Z on the tessellated surface)."""
import numpy as np

ORIGIN = np.array([-400.0, -400.0, -100.0])
NY, NZ = 1200, 700                       # grid extent used to pack (i, j, k) into one integer
JITTER = np.array([0.00137, 0.00071])    # keeps rays off shared mesh edges


def keys_of(points, res):
    idx = np.floor((points - ORIGIN) / res).astype(np.int64)
    return (idx[:, 0] * NY + idx[:, 1]) * NZ + idx[:, 2]


def centres_of(keys, res):
    k = keys % NZ
    rest = keys // NZ
    return ORIGIN + (np.stack([rest // NY, rest % NY, k], axis=1) + 0.5) * res


def fill(part, res=1.0):
    """Sorted voxel keys inside one piece."""
    verts, tris = part.tessellate(0.08, 0.3)
    if not tris:
        return np.empty(0, np.int64)
    v = np.array([(p.X, p.Y, p.Z) for p in verts])
    t = v[np.array(tris)]
    cols, zs = [], []
    ox, oy = ORIGIN[0] + JITTER[0], ORIGIN[1] + JITTER[1]
    for a, b, c in t:
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-10:
            continue                                      # triangle seen edge-on: it cannot be crossed by a Z ray
        i0 = int(np.ceil((min(a[0], b[0], c[0]) - ox) / res - 0.5))
        i1 = int(np.floor((max(a[0], b[0], c[0]) - ox) / res - 0.5))
        j0 = int(np.ceil((min(a[1], b[1], c[1]) - oy) / res - 0.5))
        j1 = int(np.floor((max(a[1], b[1], c[1]) - oy) / res - 0.5))
        if i1 < i0 or j1 < j0:
            continue
        ii, jj = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1), indexing="ij")
        x = ox + (ii + 0.5) * res
        y = oy + (jj + 0.5) * res
        wa = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / den
        wb = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / den
        wc = 1.0 - wa - wb
        hit = (wa >= 0) & (wb >= 0) & (wc >= 0)
        if hit.any():
            cols.append(ii[hit] * NY + jj[hit])
            zs.append((wa * a[2] + wb * b[2] + wc * c[2])[hit])
    if not cols:
        return np.empty(0, np.int64)
    cols, zs = np.concatenate(cols), np.concatenate(zs)
    order = np.lexsort((zs, cols))
    cols, zs = cols[order], zs[order]
    starts = np.flatnonzero(np.r_[True, cols[1:] != cols[:-1]])
    out = []
    for s, e in zip(starts, np.r_[starts[1:], len(cols)]):
        col, run = cols[s], zs[s:e]
        for z0, z1 in zip(run[0::2], run[1::2]):
            k0 = int(np.ceil((z0 - ORIGIN[2]) / res - 0.5))
            k1 = int(np.floor((z1 - ORIGIN[2]) / res - 0.5))
            if k1 >= k0:
                out.append(col * NZ + np.arange(k0, k1 + 1))
    return np.unique(np.concatenate(out)) if out else np.empty(0, np.int64)


def union(arrays):
    arrays = [a for a in arrays if len(a)]
    return np.unique(np.concatenate(arrays)) if arrays else np.empty(0, np.int64)


def member(keys, sorted_set):
    if not len(sorted_set):
        return np.zeros(len(keys), bool)
    pos = np.clip(np.searchsorted(sorted_set, keys), 0, len(sorted_set) - 1)
    return sorted_set[pos] == keys
