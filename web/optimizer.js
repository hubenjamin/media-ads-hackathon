// JS port of src/mediamix/optimize.py + curves.py (equal-marginal-ROI allocation).
// Params per channel: { vmax, k, s, theta }. Weekly spend in dollars.

export function steadyResponse(x, p) {
  const a = x / (1 - p.theta);
  const as = Math.pow(a, p.s);
  return (p.vmax * as) / (Math.pow(p.k, p.s) + as);
}

export function marginalRoi(x, p) {
  const a = x / (1 - p.theta);
  const ks = Math.pow(p.k, p.s);
  return (p.vmax * p.s * ks * Math.pow(a, p.s - 1)) / Math.pow(ks + Math.pow(a, p.s), 2) / (1 - p.theta);
}

function spendAt(lam, p, lo, hi) {
  if (lo >= hi) return lo;
  if (marginalRoi(Math.max(lo, 1e-9), p) <= lam) return lo;
  if (marginalRoi(hi, p) >= lam) return hi;
  let a = Math.max(lo, 1e-9);
  let b = hi;
  for (let i = 0; i < 100; i++) {
    const mid = 0.5 * (a + b);
    if (marginalRoi(mid, p) > lam) a = mid;
    else b = mid;
  }
  return 0.5 * (a + b);
}

const sum = (o, chans) => chans.reduce((t, c) => t + o[c], 0);

export function allocate(params, budget, lo, hi, margin = 0.65) {
  if (!(margin > 0 && margin <= 1)) throw new Error("margin must be in (0, 1]");
  const chans = Object.keys(params);
  for (const c of chans) {
    if (lo[c] > hi[c] + 1e-9) throw new Error(`infeasible: ${c} minimum exceeds its maximum`);
  }
  if (sum(lo, chans) > budget + 1e-9) throw new Error("infeasible: sum of channel minimums exceeds budget");
  if (sum(hi, chans) < budget - 1e-9) throw new Error("infeasible: sum of channel maximums is below budget");

  const total = (lam) => chans.reduce((t, c) => t + spendAt(lam, params[c], lo[c], hi[c]), 0);
  let a = Math.log(1e-15);
  let b = Math.log(1e9);
  for (let i = 0; i < 200; i++) {
    const mid = 0.5 * (a + b);
    if (total(Math.exp(mid)) > budget) a = mid;
    else b = mid;
  }
  const lam = Math.exp(0.5 * (a + b));
  const x = {};
  for (const c of chans) x[c] = spendAt(lam, params[c], lo[c], hi[c]);

  let gap = budget - sum(x, chans);
  const room = (c) => (gap > 0 ? hi[c] - x[c] : x[c] - lo[c]);
  for (const c of [...chans].sort((u, v) => room(v) - room(u))) {
    const step = Math.min(Math.abs(gap), room(c));
    x[c] += Math.sign(gap) * step;
    gap -= Math.sign(gap) * step;
    if (Math.abs(gap) < 1e-12) break;
  }

  const revenue = chans.reduce((t, c) => t + steadyResponse(x[c], params[c]), 0);
  const mroi = {};
  for (const c of chans) mroi[c] = marginalRoi(Math.max(x[c], 1e-9), params[c]);
  return {
    x,
    marginalRoi: mroi,
    lam,
    revenue,
    profit: margin * revenue - sum(x, chans),
    saturated: lam < 1 / margin,
  };
}
