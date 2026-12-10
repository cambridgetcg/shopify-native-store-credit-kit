#!/usr/bin/env node
/**
 * Shopify Native Store Credit — Cashback vs Discount Margin, Refund Clawback & Paid VIP Pass Math.
 *
 * MIT License (c) 2026 Cambridge TCG Limited (https://rewardspro.io/)
 * Zero external dependencies — Node.js 20+ ESM.
 */
import { pathToFileURL } from "node:url";

const round2 = (n) => Math.round((n + Number.EPSILON) * 100) / 100;
const round4 = (n) => Math.round((n + Number.EPSILON) * 10000) / 10000;

export function compareCashbackVsDiscount({
  aov,
  cashbackPct,
  repeatRate = 0.35,
  redemptionRate = 0.7,
  repeatAovMultiplier = 1.0,
  grossMarginPct = 60.0,
}) {
  if (!(aov > 0)) throw new Error("aov must be positive");
  if (!(cashbackPct > 0 && cashbackPct < 100)) throw new Error("cashbackPct must be between 0 and 100");
  if (!(repeatRate >= 0 && repeatRate <= 1)) throw new Error("repeatRate must be between 0 and 1");
  if (!(redemptionRate >= 0 && redemptionRate <= 1)) throw new Error("redemptionRate must be between 0 and 1");
  if (!(repeatAovMultiplier > 0)) throw new Error("repeatAovMultiplier must be positive");
  if (!(grossMarginPct > 0 && grossMarginPct <= 100)) throw new Error("grossMarginPct must be between 0 and 100");

  const rate = cashbackPct / 100;
  const cogsRatio = 1 - grossMarginPct / 100;

  const upfrontDiscount = aov * rate;
  const repeatGrossRev = repeatRate * (aov * repeatAovMultiplier);
  const totalGmv = aov + repeatGrossRev;

  const upfrontProfit = (totalGmv - upfrontDiscount) - totalGmv * cogsRatio;
  const cashbackIssued = aov * rate;
  const expectedRedeemed = cashbackIssued * repeatRate * redemptionRate;
  const cashbackProfit = (totalGmv - expectedRedeemed) - totalGmv * cogsRatio;

  const upfrontEffectivePct = (upfrontDiscount / totalGmv) * 100;
  const cashbackEffectivePct = (expectedRedeemed / totalGmv) * 100;

  return {
    aov: round2(aov),
    cashback_pct: round2(cashbackPct),
    repeat_rate: round4(repeatRate),
    redemption_rate: round4(redemptionRate),
    repeat_aov_multiplier: Math.round(repeatAovMultiplier * 1000) / 1000,
    gross_margin_pct: round2(grossMarginPct),
    upfront_discount_cost_per_order: round2(upfrontDiscount),
    upfront_effective_discount_pct: round2(upfrontEffectivePct),
    cashback_issued_per_order: round2(cashbackIssued),
    expected_cashback_redeemed_per_order: round2(expectedRedeemed),
    expected_total_revenue_per_cohort_order: round2(totalGmv),
    cashback_effective_discount_pct: round2(cashbackEffectivePct),
    margin_saved_pct_points: round2(upfrontEffectivePct - cashbackEffectivePct),
    upfront_net_gross_profit: round2(upfrontProfit),
    cashback_net_gross_profit: round2(cashbackProfit),
    profit_delta_favoring_cashback: round2(cashbackProfit - upfrontProfit),
  };
}

export function computeRefundClawback({
  eligibleSubtotal,
  returnedSubtotal,
  cashbackPct,
  currentBalance,
  alreadyClawedBack = 0,
}) {
  if (!(eligibleSubtotal > 0)) throw new Error("eligibleSubtotal must be positive");
  if (returnedSubtotal < 0 || returnedSubtotal > eligibleSubtotal) {
    throw new Error("returnedSubtotal must be between 0 and eligibleSubtotal");
  }
  if (cashbackPct < 0 || cashbackPct > 100) throw new Error("cashbackPct must be between 0 and 100");
  if (currentBalance < 0 || alreadyClawedBack < 0) {
    throw new Error("currentBalance and alreadyClawedBack must be non-negative");
  }

  const original = round2(eligibleSubtotal * (cashbackPct / 100));
  const targetTotal = round2(original * (returnedSubtotal / eligibleSubtotal));
  const incremental = round2(Math.max(0, targetTotal - alreadyClawedBack));
  const debit = round2(Math.min(incremental, currentBalance));
  const shortfall = round2(Math.max(0, incremental - debit));
  const remaining = round2(Math.max(0, currentBalance - debit));

  return {
    eligible_subtotal: round2(eligibleSubtotal),
    returned_subtotal: round2(returnedSubtotal),
    cashback_pct: round2(cashbackPct),
    original_cashback_issued: original,
    proportional_clawback: incremental,
    debit_to_apply: debit,
    unrecovered_shortfall: shortfall,
    remaining_balance_after_debit: remaining,
  };
}

export function computeVipPassBreakeven({ passPrice, aov, baseCashbackPct, vipCashbackPct }) {
  if (!(passPrice > 0) || !(aov > 0)) throw new Error("passPrice and aov must be positive");
  if (!(vipCashbackPct > baseCashbackPct)) throw new Error("vipCashbackPct must exceed baseCashbackPct");

  const extraPerOrder = aov * ((vipCashbackPct - baseCashbackPct) / 100);
  return {
    pass_price: round2(passPrice),
    aov: round2(aov),
    base_cashback_pct: round2(baseCashbackPct),
    vip_cashback_pct: round2(vipCashbackPct),
    extra_cashback_per_order: round2(extraPerOrder),
    customer_breakeven_orders: round2(passPrice / extraPerOrder),
  };
}

function parseFlags(argv) {
  const flags = {};
  for (let i = 0; i < argv.length; i += 2) {
    const key = argv[i]?.replace(/^--/, "");
    const val = Number(argv[i + 1]);
    if (!key || Number.isNaN(val)) throw new Error(`Invalid flag pair: ${argv[i]} ${argv[i + 1]}`);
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
      repeatRate: f["repeat-rate"] ?? 0.35,
      redemptionRate: f["redemption-rate"] ?? 0.7,
      repeatAovMultiplier: f["repeat-aov-multiplier"] ?? 1.0,
      grossMarginPct: f["gross-margin-pct"] ?? 60.0,
    });
  } else if (cmd === "refund") {
    out = computeRefundClawback({
      eligibleSubtotal: f["eligible-subtotal"],
      returnedSubtotal: f["returned-subtotal"],
      cashbackPct: f["cashback-pct"],
      currentBalance: f["current-balance"],
      alreadyClawedBack: f["already-clawed-back"] ?? 0,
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
