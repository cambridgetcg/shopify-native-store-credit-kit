#!/usr/bin/env node
/**
 * Shopify Native Store Credit — Cashback vs Discount Margin, Refund Clawback & Paid VIP Pass Math.
 *
 * MIT License (c) 2026 Cambridge TCG Limited (https://rewardspro.io/)
 * Zero external dependencies — Node.js 20+ ESM.
 */
import { pathToFileURL } from "node:url";

// Exact fractions as [numerator, denominator] BigInts, denominator above zero.
// A number is read as the number it prints as (1.005 means 1.005), so pass sums you
// computed yourself as a string or a BigInt.
function exact(val, name) {
  const m = /^\s*([+-]?)(\d*)\.?(\d*)(?:e([+-]?\d+))?\s*$/i.exec(String(val));
  if (!m || !(m[2] || m[3])) throw new Error(`${name} must be a number`);
  const digits = BigInt(m[2] + m[3]) * (m[1] === "-" ? -1n : 1n);
  const shift = Number(m[4] ?? 0) - m[3].length;
  return shift >= 0 ? [digits * 10n ** BigInt(shift), 1n] : [digits, 10n ** BigInt(-shift)];
}
const whole = (n) => [BigInt(n), 1n];
const add = (a, b) => [a[0] * b[1] + b[0] * a[1], a[1] * b[1]];
const sub = (a, b) => add(a, [-b[0], b[1]]);
const mul = (...xs) => xs.reduce((a, b) => [a[0] * b[0], a[1] * b[1]]);
const div = (a, b) => mul(a, b[0] < 0n ? [-b[1], -b[0]] : [b[1], b[0]]);
const pct = (a) => div(a, whole(100));
const cmp = (a, b) => {
  const d = a[0] * b[1] - b[0] * a[1];
  return d < 0n ? -1 : d > 0n ? 1 : 0;
};
const between = (a, low, high) => cmp(a, whole(low)) >= 0 && cmp(a, whole(high)) <= 0;
const positive = (a) => a[0] > 0n;

/** The nearest whole number, ties away from zero. cashback_margin.py rounds the same way. */
function halfUp([n, d]) {
  const abs = (2n * (n < 0n ? -n : n) + d) / (2n * d);
  return n < 0n ? -abs : abs;
}
const round = (a, places = 2) => Number(halfUp(mul(a, whole(10 ** places)))) / 10 ** places;
const pennies = (val, name) => halfUp(mul(exact(val, name), whole(100)));
const money = (units) => Number(units) / 100;

function assumptionFor(sameConversion, sameRepeat) {
  const say = (same, effect = "") =>
    `Assumes the discount and the cashback ${same}. ${effect}Give each offer its own rates to test this.`;
  if (sameConversion && sameRepeat) {
    return say(
      "win the same share of visitors and bring the same share back",
      "Under that assumption cashback can never come out behind. ",
    );
  }
  if (sameConversion) return say("win the same share of visitors");
  if (sameRepeat) return say("bring the same share of buyers back");
  return "";
}

/**
 * Compare X% upfront discount code against X% cashback paid into native Shopify Store Credit.
 *
 * `repeatRate` applies to both offers unless `upfrontRepeatRate` or `cashbackRepeatRate` says
 * otherwise. Give both conversion rates (share of visitors who buy) or neither; only their
 * ratio matters. With equal rates cashback can never come out behind, because the same
 * shoppers buy and it costs the store less. `assumption` says so in the result.
 */
export function compareCashbackVsDiscount({
  aov,
  cashbackPct,
  repeatRate = 0.35,
  redemptionRate = 0.7,
  repeatAovMultiplier = 1.0,
  grossMarginPct = 60.0,
  upfrontRepeatRate,
  cashbackRepeatRate,
  upfrontConversionRate,
  cashbackConversionRate,
}) {
  if ((upfrontConversionRate == null) !== (cashbackConversionRate == null)) {
    throw new Error("give both upfrontConversionRate and cashbackConversionRate, or neither");
  }

  const order = exact(aov, "aov");
  const offerPct = exact(cashbackPct, "cashbackPct");
  const repeatUp = exact(upfrontRepeatRate ?? repeatRate, "upfrontRepeatRate");
  const repeatCb = exact(cashbackRepeatRate ?? repeatRate, "cashbackRepeatRate");
  const convUp = exact(upfrontConversionRate ?? 1, "upfrontConversionRate");
  const convCb = exact(cashbackConversionRate ?? 1, "cashbackConversionRate");
  const redemption = exact(redemptionRate, "redemptionRate");
  const multiplier = exact(repeatAovMultiplier, "repeatAovMultiplier");
  const marginPct = exact(grossMarginPct, "grossMarginPct");

  if (!positive(order)) throw new Error("aov must be positive");
  if (!positive(offerPct) || cmp(offerPct, whole(100)) >= 0) throw new Error("cashbackPct must be between 0 and 100");
  if (!between(repeatUp, 0, 1) || !between(repeatCb, 0, 1)) throw new Error("repeat rates must be between 0 and 1");
  if (!positive(convUp) || !positive(convCb) || !between(convUp, 0, 1) || !between(convCb, 0, 1)) {
    throw new Error("conversion rates must be above 0 and at most 1");
  }
  if (!between(redemption, 0, 1)) throw new Error("redemptionRate must be between 0 and 1");
  if (!positive(multiplier)) throw new Error("repeatAovMultiplier must be positive");
  if (!positive(marginPct) || !between(marginPct, 0, 100)) throw new Error("grossMarginPct must be between 0 and 100");

  // Order 1 plus the expected Order 2, before either offer's cost.
  const revenueUp = add(order, mul(repeatUp, order, multiplier));
  const revenueCb = add(order, mul(repeatCb, order, multiplier));

  // The discount is given on Order 1 whether or not the shopper returns. The same amount is
  // issued as cashback, but it costs the store only when the shopper returns and redeems it.
  const offer = pct(mul(order, offerPct));
  const redeemed = mul(offer, repeatCb, redemption);

  // The same visitors may place more or fewer first orders with cashback than with a discount.
  const ordersRatio = div(convCb, convUp);
  const profitUp = sub(pct(mul(revenueUp, marginPct)), offer);
  const profitCb = mul(sub(pct(mul(revenueCb, marginPct)), redeemed), ordersRatio);

  const effectiveUp = mul(div(offer, revenueUp), whole(100));
  const effectiveCb = mul(div(redeemed, revenueCb), whole(100));

  return {
    aov: round(order),
    cashback_pct: round(offerPct),
    upfront_repeat_rate: round(repeatUp, 4),
    cashback_repeat_rate: round(repeatCb, 4),
    // Cashback first orders for every discount first order, from the same visitors.
    cashback_orders_per_upfront_order: round(ordersRatio, 4),
    redemption_rate: round(redemption, 4),
    repeat_aov_multiplier: round(multiplier, 3),
    gross_margin_pct: round(marginPct),
    // Per first order in each offer.
    upfront_discount_cost_per_order: round(offer),
    upfront_effective_discount_pct: round(effectiveUp),
    cashback_issued_per_order: round(offer),
    expected_cashback_redeemed_per_order: round(redeemed),
    upfront_expected_total_revenue_per_order: round(revenueUp),
    cashback_expected_total_revenue_per_order: round(revenueCb),
    cashback_effective_discount_pct: round(effectiveCb),
    margin_saved_pct_points: round(sub(effectiveUp, effectiveCb)),
    // From the visitors who place one first order with the discount.
    upfront_net_gross_profit: round(profitUp),
    cashback_net_gross_profit: round(profitCb),
    profit_delta_favoring_cashback: round(sub(profitCb, profitUp)),
    // What the comparison takes for granted, or "" when every rate was given separately.
    assumption: assumptionFor(cmp(convUp, convCb) === 0, cmp(repeatUp, repeatCb) === 0),
  };
}

/** Works in whole cents, rounding half up, and never debits more than the current balance. */
export function computeRefundClawback({
  eligibleSubtotal,
  returnedSubtotal,
  cashbackPct,
  currentBalance,
  alreadyClawedBack = 0,
}) {
  const eligible = pennies(eligibleSubtotal, "eligibleSubtotal");
  const returned = pennies(returnedSubtotal, "returnedSubtotal");
  const earnPct = exact(cashbackPct, "cashbackPct");
  const balance = pennies(currentBalance, "currentBalance");
  const prior = pennies(alreadyClawedBack, "alreadyClawedBack");

  if (eligible <= 0n) throw new Error("eligibleSubtotal must be positive");
  if (returned < 0n || returned > eligible) {
    throw new Error("returnedSubtotal must be between 0 and eligibleSubtotal");
  }
  if (!between(earnPct, 0, 100)) throw new Error("cashbackPct must be between 0 and 100");
  if (balance < 0n || prior < 0n) {
    throw new Error("currentBalance and alreadyClawedBack must be non-negative");
  }

  const original = halfUp(pct(mul(whole(eligible), earnPct)));
  const targetTotal = halfUp([original * returned, eligible]);
  const incremental = targetTotal > prior ? targetTotal - prior : 0n;
  const debit = incremental < balance ? incremental : balance;

  return {
    eligible_subtotal: money(eligible),
    returned_subtotal: money(returned),
    cashback_pct: round(earnPct),
    original_cashback_issued: money(original),
    proportional_clawback: money(incremental),
    debit_to_apply: money(debit),
    unrecovered_shortfall: money(incremental - debit),
    remaining_balance_after_debit: money(balance - debit),
  };
}

export function computeVipPassBreakeven({ passPrice, aov, baseCashbackPct, vipCashbackPct }) {
  const price = exact(passPrice, "passPrice");
  const order = exact(aov, "aov");
  const basePct = exact(baseCashbackPct, "baseCashbackPct");
  const vipPct = exact(vipCashbackPct, "vipCashbackPct");
  if (!positive(price) || !positive(order)) throw new Error("passPrice and aov must be positive");
  if (cmp(vipPct, basePct) <= 0) throw new Error("vipCashbackPct must exceed baseCashbackPct");

  const extraPerOrder = pct(mul(order, sub(vipPct, basePct)));
  return {
    pass_price: round(price),
    aov: round(order),
    base_cashback_pct: round(basePct),
    vip_cashback_pct: round(vipPct),
    extra_cashback_per_order: round(extraPerOrder),
    customer_breakeven_orders: round(div(price, extraPerOrder)),
  };
}

function parseFlags(argv) {
  const flags = {};
  for (let i = 0; i < argv.length; i += 2) {
    const key = argv[i]?.replace(/^--/, "");
    const val = argv[i + 1]; // kept as text, so nothing is lost before the exact arithmetic
    if (!key || !val || Number.isNaN(Number(val))) throw new Error(`Invalid flag pair: ${argv[i]} ${argv[i + 1]}`);
    flags[key] = val;
  }
  return flags;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [cmd, ...rest] = process.argv.slice(2);
  const f = parseFlags(rest);
  let out;
  if (cmd === "compare") {
    out = compareCashbackVsDiscount({
      aov: f.aov,
      cashbackPct: f["cashback-pct"],
      repeatRate: f["repeat-rate"],
      redemptionRate: f["redemption-rate"],
      repeatAovMultiplier: f["repeat-aov-multiplier"],
      grossMarginPct: f["gross-margin-pct"],
      upfrontRepeatRate: f["upfront-repeat-rate"],
      cashbackRepeatRate: f["cashback-repeat-rate"],
      upfrontConversionRate: f["upfront-conversion-rate"],
      cashbackConversionRate: f["cashback-conversion-rate"],
    });
  } else if (cmd === "refund") {
    out = computeRefundClawback({
      eligibleSubtotal: f["eligible-subtotal"],
      returnedSubtotal: f["returned-subtotal"],
      cashbackPct: f["cashback-pct"],
      currentBalance: f["current-balance"],
      alreadyClawedBack: f["already-clawed-back"],
    });
  } else if (cmd === "vip-pass") {
    out = computeVipPassBreakeven({
      passPrice: f["pass-price"],
      aov: f.aov,
      baseCashbackPct: f["base-cashback-pct"],
      vipCashbackPct: f["vip-cashback-pct"],
    });
  } else {
    console.error("Usage: node cashback-margin.mjs <compare|refund|vip-pass> --flag value ...");
    process.exit(1);
  }
  console.log(JSON.stringify(out, null, 2));
}
