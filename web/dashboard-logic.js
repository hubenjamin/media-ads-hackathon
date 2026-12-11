// Pure dashboard logic (no DOM): scenarios, truth check, plan table, brief parsing.
import { allocate, steadyResponse } from "./optimizer.js";

const AWARENESS = ["ctv", "tiktok"];

export function roundToDollars(x, budget) {
  const chans = Object.keys(x);
  const out = {};
  for (const c of chans) out[c] = Math.floor(x[c]);
  let rem = Math.round(budget) - chans.reduce((t, c) => t + out[c], 0);
  const order = [...chans].sort((a, b) => x[b] - Math.floor(x[b]) - (x[a] - Math.floor(x[a])));
  for (let i = 0; rem !== 0; i++, rem -= Math.sign(rem)) out[order[i % order.length]] += Math.sign(rem);
  return out;
}

// opts: { budgetMult, margin, minShare:{ch:share}, maxShare:{ch:share}, useCaps }
export function scenario(bundle, roundIdx, opts = {}) {
  const meta = bundle.meta;
  const round = bundle.rounds[roundIdx];
  const chans = meta.channels;
  const B = meta.budget_weekly * (opts.budgetMult ?? 1);
  const margin = opts.margin ?? meta.margin;
  const lo = {};
  const hi = {};
  for (const c of chans) {
    const floor = AWARENESS.includes(c) ? meta.awareness_floor_share : 0;
    lo[c] = Math.max(floor, opts.minShare?.[c] ?? 0) * B;
    hi[c] = (opts.maxShare?.[c] ?? 1) * B;
    if (opts.useCaps && roundIdx > 0) {
      const base = bundle.rounds[roundIdx - 1].allocation[c] * (opts.budgetMult ?? 1); // caps scale with the budget
      const cap = round.caps[c];
      lo[c] = Math.max(lo[c], base * (1 - cap));
      hi[c] = Math.min(hi[c], base * (1 + cap));
    }
  }
  let a;
  try {
    a = allocate(round.fit, B, lo, hi, margin);
  } catch (e) {
    const why = opts.useCaps && roundIdx > 0 ? " (round 2 also limits each channel to its shift cap from the last cycle)" : "";
    return { ok: false, error: e.message + why };
  }
  const even = Object.fromEntries(chans.map((c) => [c, B / chans.length]));
  const evenRevenue = chans.reduce((t, c) => t + steadyResponse(even[c], round.fit[c]), 0);
  const profitEven = margin * evenRevenue - B;
  return {
    ok: true,
    x: a.x,
    alloc: roundToDollars(a.x, B),
    evenAlloc: roundToDollars(even, B),
    revenue: a.revenue,
    evenRevenue,
    liftPct: 100 * (a.revenue / evenRevenue - 1),
    profit: a.profit,
    profitEven,
    profitLiftPct: profitEven !== 0 ? (100 * (a.profit - profitEven)) / Math.abs(profitEven) : null,
    saturated: a.saturated,
    marginalRoi: a.marginalRoi,
    lam: a.lam,
    budget: B,
    margin,
  };
}

export function truthCheck(round, threshold = 1.5) {
  return Object.keys(round.platform_roas).map((channel) => {
    const ratio = round.overcredit_ratio[channel];
    return {
      channel,
      platformRoas: round.platform_roas[channel],
      incrementalRoi: round.incremental_roi[channel],
      ratio,
      trueRatio: round.true_overcredit_ratio?.[channel] ?? null,
      flag: ratio != null && ratio > threshold,
    };
  });
}

export function planTable(alloc, weeks) {
  return Object.entries(alloc).map(([channel, weekly]) => ({ channel, weekly, total: weekly * weeks }));
}

export function parseBrief(text) {
  const m = text.match(/\$\s?([\d,.]+)\s*([kKmM])?/);
  let budget = null;
  if (m) {
    budget = parseFloat(m[1].replace(/,/g, ""));
    const u = (m[2] || "").toLowerCase();
    if (u === "k") budget *= 1e3;
    if (u === "m") budget *= 1e6;
  }
  const g = text.match(/(\d{1,3}(?:\.\d+)?)\s*%\s*(?:gross\s*)?margin/i);
  const margin = g ? parseFloat(g[1]) / 100 : null;
  return { budget, margin, awareness: /awareness/i.test(text), sales: /sales|revenue|conversion/i.test(text) };
}

export function liftWord(liftPct) {
  return liftPct >= 0 ? "lifts" : "lowers";
}
