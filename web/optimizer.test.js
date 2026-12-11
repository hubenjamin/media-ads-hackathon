import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { allocate } from "./optimizer.js";

const fx = JSON.parse(readFileSync(new URL("../tests/fixtures/optimizer_cases.json", import.meta.url)));
const close = (a, b, rel = 1e-3, abs = 1e-3) => Math.abs(a - b) <= Math.max(abs, rel * Math.abs(b));

for (const c of fx.cases) {
  test(`parity with python: ${c.name}`, () => {
    const r = allocate(c.params, c.budget, c.lo, c.hi, c.margin);
    for (const ch of fx.channels) {
      assert.ok(close(r.x[ch], c.expect.x[ch]), `${ch}: js ${r.x[ch]} vs py ${c.expect.x[ch]}`);
    }
    assert.equal(r.saturated, c.expect.saturated);
    assert.ok(close(r.revenue, c.expect.revenue), `revenue ${r.revenue} vs ${c.expect.revenue}`);
    assert.ok(close(r.profit, c.expect.profit, 1e-3, 1.0), `profit ${r.profit} vs ${c.expect.profit}`);
  });
}

for (const c of fx.infeasible) {
  test(`infeasible throws: ${c.name}`, () => {
    assert.throws(() => allocate(c.params, c.budget, c.lo, c.hi, c.margin), /infeasible/);
  });
}

test("invalid margin throws", () => {
  const c = fx.cases[1];
  assert.throws(() => allocate(c.params, c.budget, c.lo, c.hi, 0), /margin/);
});
