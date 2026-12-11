import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { scenario, truthCheck, planTable, parseBrief } from "./dashboard-logic.js";

const bundle = JSON.parse(readFileSync(new URL("./bundle.json", import.meta.url)));
const ch = bundle.meta.channels;
const sum = (o) => Object.values(o).reduce((a, b) => a + b, 0);

test("round 1 default scenario reproduces the bundle headline and allocation", () => {
  const s = scenario(bundle, 0, {});
  assert.equal(s.ok, true);
  assert.ok(Math.abs(s.liftPct - bundle.rounds[0].lift_pct) < 0.1, `${s.liftPct} vs ${bundle.rounds[0].lift_pct}`);
  for (const c of ch) assert.ok(Math.abs(s.alloc[c] - bundle.rounds[0].allocation[c]) <= 2, c);
  assert.equal(sum(s.alloc), 18750);
});

test("150% budget still sums exactly to the scaled budget", () => {
  const s = scenario(bundle, 0, { budgetMult: 1.5 });
  assert.equal(s.ok, true);
  assert.equal(sum(s.alloc), 28125);
});

test("margin below break-even sets saturated; margin 1.0 does not", () => {
  assert.equal(scenario(bundle, 0, { margin: 0.2 }).saturated, true);
  assert.equal(scenario(bundle, 0, { margin: 1.0 }).saturated, false);
});

test("two 60% minimum-share locks give an infeasible message, not an allocation", () => {
  const s = scenario(bundle, 0, { minShare: { meta: 0.6, ctv: 0.6 } });
  assert.equal(s.ok, false);
  assert.match(s.error, /infeasible/i);
});

test("a max share below what the budget needs gives an infeasible message", () => {
  const s = scenario(bundle, 0, { maxShare: Object.fromEntries(ch.map((c) => [c, 0.1])) });
  assert.equal(s.ok, false);
});

test("round 2 stays within each channel's cap of round 1", () => {
  const s = scenario(bundle, 1, { useCaps: true });
  assert.equal(s.ok, true);
  for (const c of ch) {
    const base = bundle.rounds[0].allocation[c];
    assert.ok(Math.abs(s.alloc[c] - base) <= bundle.rounds[1].caps[c] * base + 1, c);
  }
});

test("truth check flags search as over-credited and ctv as not", () => {
  const rows = truthCheck(bundle.rounds[0]);
  const by = Object.fromEntries(rows.map((r) => [r.channel, r]));
  assert.equal(by.search.flag, true);
  assert.equal(by.ctv.flag, false);
});

test("plan table multiplies weekly spend by the flight length", () => {
  const rows = planTable({ search: 1000, meta: 2000 }, 8);
  assert.deepEqual(rows, [
    { channel: "search", weekly: 1000, total: 8000 },
    { channel: "meta", weekly: 2000, total: 16000 },
  ]);
});

test("brief parsing reads budget, margin and flags a missing budget", () => {
  const a = parseBrief("Q1 launch, $150K, DTC skincare, awareness + sales, US. 70% gross margin.");
  assert.equal(a.budget, 150000);
  assert.equal(a.margin, 0.7);
  assert.equal(a.awareness, true);
  const b = parseBrief("Plan a launch for skincare");
  assert.equal(b.budget, null);
  assert.equal(b.margin, null);
});

import { liftWord } from "./dashboard-logic.js";

test("round 2 stays feasible and within scaled caps when the budget slider moves", () => {
  for (const mult of [0.5, 0.8, 1.2, 1.5]) {
    const s = scenario(bundle, 1, { useCaps: true, budgetMult: mult });
    assert.equal(s.ok, true, `mult ${mult}: ${s.error}`);
    assert.equal(sum(s.alloc), Math.round(18750 * mult));
    for (const c of ch) {
      const base = bundle.rounds[0].allocation[c] * mult;
      assert.ok(Math.abs(s.alloc[c] - base) <= bundle.rounds[1].caps[c] * base + 1, `${c} @${mult}`);
    }
  }
});

test("round 2 infeasible message names the shift caps as a possible cause", () => {
  const s = scenario(bundle, 1, { useCaps: true, minShare: { meta: 0.6, ctv: 0.6 } });
  assert.equal(s.ok, false);
  assert.match(s.error, /shift cap/i);
});

test("a channel whose minimum exceeds its maximum is infeasible", () => {
  const s = scenario(bundle, 0, { minShare: { search: 0.5 }, maxShare: { search: 0.3 } });
  assert.equal(s.ok, false);
  assert.match(s.error, /search/);
});

test("headline verb follows the sign of the change", () => {
  assert.equal(liftWord(4.2), "lifts");
  assert.equal(liftWord(0), "lifts");
  assert.equal(liftWord(-8.5), "lowers");
});

test("truth check tolerates channels with no history and carries the synthetic ground truth", () => {
  const round = { platform_roas: { a: null, b: 5 }, incremental_roi: { a: null, b: 2 },
    overcredit_ratio: { a: null, b: 2.5 }, true_overcredit_ratio: { a: null, b: 2.3 } };
  const rows = Object.fromEntries(truthCheck(round).map((r) => [r.channel, r]));
  assert.equal(rows.a.flag, false);
  assert.equal(rows.a.platformRoas, null);
  assert.equal(rows.b.trueRatio, 2.3);
});
