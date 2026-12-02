// Browser side of render.mjs: loads scene.json + binary STLs, builds Crucible parts, renders the requested views.
import { CrucibleRenderer } from 'crucible';

const S = 0.01;                                   // mm -> scene units (a 400 mm trailer is 4 units)
const CREASE = Math.cos((40 * Math.PI) / 180);    // faces closer than 40 degrees share a smooth normal

function parseStl(buf) {
  const dv = new DataView(buf);
  const n = dv.getUint32(80, true);
  if (84 + n * 50 !== buf.byteLength) throw new Error('not a binary STL');
  const tri = new Float32Array(n * 9);
  for (let i = 0; i < n; i++) for (let k = 0; k < 9; k++) tri[i * 9 + k] = dv.getFloat32(84 + i * 50 + 12 + k * 4, true);
  return tri;
}

// CAD (x right, y back, z up, mm) -> scene (y up): (x, z, -y) * S, with the model's floor at 0.
function toScene(tri, lift) {
  const out = new Float32Array(tri.length);
  for (let i = 0; i < tri.length; i += 3) {
    out[i] = tri[i] * S; out[i + 1] = (tri[i + 2] + lift) * S; out[i + 2] = -tri[i + 1] * S;
  }
  return out;
}

function smooth(pos) {
  const nt = pos.length / 9;
  const fn = new Float32Array(nt * 3);
  const key = (x, y, z) => `${Math.round(x * 2000)},${Math.round(y * 2000)},${Math.round(z * 2000)}`;
  const at = new Map();
  for (let t = 0; t < nt; t++) {
    const o = t * 9;
    const ax = pos[o + 3] - pos[o], ay = pos[o + 4] - pos[o + 1], az = pos[o + 5] - pos[o + 2];
    const bx = pos[o + 6] - pos[o], by = pos[o + 7] - pos[o + 1], bz = pos[o + 8] - pos[o + 2];
    let nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx;
    const l = Math.hypot(nx, ny, nz) || 1;
    for (let c = 0; c < 3; c++) {
      const k = key(pos[o + c * 3], pos[o + c * 3 + 1], pos[o + c * 3 + 2]);
      let a = at.get(k); if (!a) at.set(k, a = []); a.push(t);
    }
    fn[t * 3] = nx / l; fn[t * 3 + 1] = ny / l; fn[t * 3 + 2] = nz / l;
  }
  const nrm = new Float32Array(pos.length);
  for (let t = 0; t < nt; t++) {
    const o = t * 9, fx = fn[t * 3], fy = fn[t * 3 + 1], fz = fn[t * 3 + 2];
    for (let c = 0; c < 3; c++) {
      let sx = 0, sy = 0, sz = 0;
      for (const u of at.get(key(pos[o + c * 3], pos[o + c * 3 + 1], pos[o + c * 3 + 2]))) {
        const ux = fn[u * 3], uy = fn[u * 3 + 1], uz = fn[u * 3 + 2];
        if (ux * fx + uy * fy + uz * fz > CREASE) { sx += ux; sy += uy; sz += uz; }
      }
      const l = Math.hypot(sx, sy, sz) || 1;
      nrm[o + c * 3] = sx / l; nrm[o + c * 3 + 1] = sy / l; nrm[o + c * 3 + 2] = sz / l;
    }
  }
  return nrm;
}

const IDENT = new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);

export async function run(opts) {
  const base = '/scene/';
  const desc = await (await fetch(base + 'scene.json')).json();
  const palette = desc[opts.palette === 'user' ? 'user_colours' : 'ref_colours'];
  const want = opts.only ? new RegExp(opts.only) : null;
  const skip = opts.skip ? new RegExp(opts.skip) : null;
  const meshes = [];
  let lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
  for (const p of desc.parts) {
    if ((want && !want.test(p.name)) || (skip && skip.test(p.name))) continue;
    const file = p.stl.split('/').pop();
    const r = await fetch(base + encodeURIComponent(file));
    if (!r.ok) continue;
    const tri = parseStl(await r.arrayBuffer());
    if (!tri.length) continue;
    for (let i = 0; i < tri.length; i += 3) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], tri[i + k]); hi[k] = Math.max(hi[k], tri[i + k]); }
    meshes.push({ p, tri });
  }
  const lift = -lo[2];
  const parts = meshes.map(({ p, tri }) => {
    const positions = toScene(tri, lift);
    const normals = smooth(positions);
    const indices = new Uint32Array(positions.length / 3); for (let i = 0; i < indices.length; i++) indices[i] = i;
    const col = palette[p.color] || [0.5, 0.5, 0.5];
    const dark = p.color === 'K';
    return { name: p.name, geometry: { positions, normals, indices }, matrix: IDENT,
             material: { color: col, metallic: 0, roughness: dark ? 0.45 : 0.55, emission: p.color === 'L' ? 0.25 : 0 } };
  });
  const mid = [(lo[0] + hi[0]) / 2 * S, (hi[2] - lo[2]) / 2 * S, -(lo[1] + hi[1]) / 2 * S];
  const radius = Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) / 2 * S;
  const canvas = document.querySelector('canvas');
  canvas.width = opts.width; canvas.height = opts.height;
  const renderer = new CrucibleRenderer(canvas, parts, {
    samples: 4, memoryBudgetMiB: 1024, ground: opts.ground, hdr: opts.hdr !== false,
    background: opts.background,
    environment: { keyIntensity: 1.5, fillIntensity: 0, ambientIntensity: 1.5, ...(opts.environment || {}) },
  });
  const fov = opts.fov;
  const dist = (radius / Math.sin((fov * Math.PI) / 360)) * 0.86;
  const shots = {};
  for (const v of opts.views) {
    const az = (v.az * Math.PI) / 180, el = (v.el * Math.PI) / 180;
    // az 0 looks at the front (camera on the -Y side of the CAD frame), +az swings toward +X
    const dir = [Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el)];
    const eye = [mid[0] + dir[0] * dist, mid[1] + dir[1] * dist, mid[2] + dir[2] * dist];
    renderer.render({ eye, target: mid, fov });
    shots[v.name] = canvas.toDataURL('image/png');
  }
  window.__bounds = { lo, hi, parts: parts.length, triangles: meshes.reduce((a, m) => a + m.tri.length / 9, 0) };
  return shots;
}
