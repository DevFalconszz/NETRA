// Formações determinísticas de partículas. São arte conceitual: não representam dados reais.
export const STAGES = 7;

function rng(seed) {
  return () => {
    seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const TAU = Math.PI * 2;
const FRAGMENTS = [[-4.2, 1.8, -.6], [-2.1, -2.2, .4], [-.4, 2.6, -1], [1.6, -1.2, .8], [3.8, 2.1, -.3],
  [4.6, -2.4, .2], [-3.9, -.3, 1], [.9, .4, -1.4], [2.2, 3.1, .5]];

export function buildShapes(n) {
  const r = rng(7);
  const g = () => (r() + r() + r() + r() - 2) * 1.1;
  const shapes = Array.from({ length: STAGES }, () => new Float32Array(n * 3));
  const seeds = new Float32Array(n);
  const put = (k, i, x, y, z) => { const a = shapes[k]; a[i * 3] = x; a[i * 3 + 1] = y; a[i * 3 + 2] = z; };

  for (let i = 0; i < n; i++) {
    seeds[i] = r();

    // 0 — vórtice (hero)
    {
      const rad = Math.pow(r(), 0.72) * 4.7 + 0.12;
      const ang = rad * 1.15 + (i % 3) * 2.0944 + (r() - 0.5) * 0.45;
      put(0, i, Math.cos(ang) * rad, Math.sin(ang) * rad * 0.52, (r() - 0.5) * 0.7 + Math.sin(ang) * rad * 0.35);
    }
    // 1 — fragmentos isolados
    {
      const c = FRAGMENTS[i % FRAGMENTS.length];
      put(1, i, c[0] + g() * 0.5, c[1] + g() * 0.42, c[2] + g() * 0.42);
    }
    // 2 — núcleo
    {
      const y = 1 - (2 * (i + 0.5)) / n;
      const rr = Math.sqrt(1 - y * y);
      const th = i * 2.39996;
      let rad = 2.35 * (0.95 + 0.1 * r());
      if (r() < 0.14) rad *= 0.15 + r() * 0.7;
      put(2, i, Math.cos(th) * rr * rad, y * rad, Math.sin(th) * rr * rad);
    }
    // 3 — arquitetura: app → core → fontes
    {
      const nodes = [[-2.9, 0.5, 0, 0.5], [-0.2, 0, 0, 0.8], [2.5, 1.5, 0, 0.32], [2.9, -0.1, 0.4, 0.32], [2.4, -1.6, -0.2, 0.32]];
      const edges = [[0, 1], [1, 2], [1, 3], [1, 4]];
      if (r() < 0.45) {
        const nd = nodes[Math.min(nodes.length - 1, Math.floor(r() * nodes.length * 1.4))];
        const u = r() * TAU, v = Math.acos(2 * r() - 1), rd = nd[3] * Math.cbrt(r());
        put(3, i, nd[0] + Math.sin(v) * Math.cos(u) * rd, nd[1] + Math.cos(v) * rd, nd[2] + Math.sin(v) * Math.sin(u) * rd);
      } else {
        const e = edges[Math.floor(r() * edges.length)], t = r(), a = nodes[e[0]], b = nodes[e[1]];
        put(3, i, a[0] + (b[0] - a[0]) * t + g() * 0.05, a[1] + (b[1] - a[1]) * t + g() * 0.05, a[2] + (b[2] - a[2]) * t + g() * 0.05);
      }
    }
    // 4 — gateway: anéis protegendo o núcleo
    {
      const c = r();
      if (c < 0.5) {
        const a = r() * TAU, b = r() * TAU, R = 2.85, t = 0.1 + r() * 0.06;
        put(4, i, (R + t * Math.cos(b)) * Math.cos(a), (R + t * Math.cos(b)) * Math.sin(a), t * Math.sin(b));
      } else if (c < 0.8) {
        const a = r() * TAU, b = r() * TAU, R = 1.8, t = 0.07 + r() * 0.05;
        const x = (R + t * Math.cos(b)) * Math.cos(a), y0 = (R + t * Math.cos(b)) * Math.sin(a), z0 = t * Math.sin(b);
        const tilt = 1.15;
        put(4, i, x, y0 * Math.cos(tilt) - z0 * Math.sin(tilt), y0 * Math.sin(tilt) + z0 * Math.cos(tilt));
      } else {
        const u = r() * TAU, v = Math.acos(2 * r() - 1), rd = 0.6 * Math.cbrt(r());
        put(4, i, Math.sin(v) * Math.cos(u) * rd, Math.cos(v) * rd, Math.sin(v) * Math.sin(u) * rd);
      }
    }
    // 5 — degraus do caminho
    {
      const k = Math.floor(r() * 4), h = (k + 1) * 0.95;
      put(5, i, -3.15 + k * 2.1 + (r() - 0.5) * 1.6, -1.9 + h * (1 - Math.pow(r(), 1.8)), (r() - 0.5) * 1.3);
    }
    // 6 — N
    {
      const P = [[-1.5, -1.95], [-1.5, 1.95], [1.5, -1.95], [1.5, 1.95]];
      const s = Math.min(2, Math.floor(r() * 3)), t = r();
      put(6, i, (P[s][0] + (P[s + 1][0] - P[s][0]) * t) * 1.15 + g() * 0.09,
        (P[s][1] + (P[s + 1][1] - P[s][1]) * t) * 1.15 + g() * 0.09, (r() - 0.5) * 0.45);
    }
  }
  return { shapes, seeds };
}
