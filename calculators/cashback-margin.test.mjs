import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import {
  compareCashbackVsDiscount,
  computeRefundClawback,
  computeVipPassBreakeven,
} from "./cashback-margin.mjs";

test("compareCashbackVsDiscount matches Python model", () => {
  const res = compareCashbackVsDiscount({
    aov: 100,
    cashbackPct: 10,
    repeatRate: 0.35,
    redemptionRate: 0.7,
    grossMarginPct: 60,
  });
  assert.equal(res.upfront_discount_cost_per_order, 10);
  assert.equal(res.expected_cashback_redeemed_per_order, 2.45);
  assert.equal(res.profit_delta_favoring_cashback, 7.55);
  assert.ok(res.cashback_effective_discount_pct < res.upfront_effective_discount_pct);
});

test("computeRefundClawback clamps safely to available balance", () => {
  const res = computeRefundClawback({
    eligibleSubtotal: 200,
    returnedSubtotal: 120,
    cashbackPct: 5,
    currentBalance: 4,
  });
  assert.equal(res.original_cashback_issued, 10);
  assert.equal(res.proportional_clawback, 6);
  assert.equal(res.debit_to_apply, 4);
  assert.equal(res.unrecovered_shortfall, 2);
  assert.equal(res.remaining_balance_after_debit, 0);
});

test("computeRefundClawback tracks incremental partial refunds", () => {
  const res = computeRefundClawback({
    eligibleSubtotal: 200,
    returnedSubtotal: 150,
    cashbackPct: 5,
    currentBalance: 7.5,
    alreadyClawedBack: 2.5,
  });
  assert.equal(res.proportional_clawback, 5);
  assert.equal(res.debit_to_apply, 5);
  assert.equal(res.remaining_balance_after_debit, 2.5);
});

test("computeVipPassBreakeven computes exact break-even orders", () => {
  const res = computeVipPassBreakeven({
    passPrice: 25,
    aov: 100,
    baseCashbackPct: 5,
    vipCashbackPct: 10,
  });
  assert.equal(res.extra_cashback_per_order, 5);
  assert.equal(res.customer_breakeven_orders, 5);
});

// The same cases run against cashback_margin.py, so the two versions can't drift apart.
const calculate = {
  compare: compareCashbackVsDiscount,
  refund: computeRefundClawback,
  "vip-pass": computeVipPassBreakeven,
};
const camel = (name) => name.replace(/_(.)/g, (_, c) => c.toUpperCase());
for (const { name, calculate: kind, input, expect } of JSON.parse(
  readFileSync(new URL("./test-vectors.json", import.meta.url), "utf8"),
)) {
  test(`shared vector: ${name}`, () => {
    const res = calculate[kind](Object.fromEntries(Object.entries(input).map(([k, v]) => [camel(k), v])));
    for (const [field, value] of Object.entries(expect)) assert.equal(res[field], value, field);
  });
}

test("rejects one conversion rate without the other, and input that isn't a number", () => {
  assert.throws(() => compareCashbackVsDiscount({ aov: 100, cashbackPct: 10, upfrontConversionRate: 0.04 }), /or neither/);
  assert.throws(() => compareCashbackVsDiscount({ aov: "ten", cashbackPct: 10 }), /aov must be a number/);
  assert.throws(() => compareCashbackVsDiscount({ aov: NaN, cashbackPct: 10 }), /aov must be a number/);
});
