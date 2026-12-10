#!/usr/bin/env python3
"""
Shopify Native Store Credit — Cashback vs Discount Margin, Refund Clawback & Paid VIP Pass Math.

MIT License (c) 2026 Cambridge TCG Limited (https://rewardspro.io/)
Zero external dependencies — Python 3.9+ stdlib only.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from decimal import Decimal, ROUND_HALF_UP


def _money(val: float | Decimal) -> float:
    return float(Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


@dataclass(frozen=True)
class MarginComparison:
    aov: float
    cashback_pct: float
    repeat_rate: float
    redemption_rate: float
    repeat_aov_multiplier: float
    gross_margin_pct: float
    upfront_discount_cost_per_order: float
    upfront_effective_discount_pct: float
    cashback_issued_per_order: float
    expected_cashback_redeemed_per_order: float
    expected_total_revenue_per_cohort_order: float
    cashback_effective_discount_pct: float
    margin_saved_pct_points: float
    upfront_net_gross_profit: float
    cashback_net_gross_profit: float
    profit_delta_favoring_cashback: float


def compare_cashback_vs_discount(
    aov: float,
    cashback_pct: float,
    repeat_rate: float = 0.35,
    redemption_rate: float = 0.70,
    repeat_aov_multiplier: float = 1.0,
    gross_margin_pct: float = 60.0,
) -> MarginComparison:
    """Compare X% upfront discount code against X% cashback paid into native Shopify Store Credit."""
    if aov <= 0:
        raise ValueError("aov must be positive")
    if not (0 < cashback_pct < 100):
        raise ValueError("cashback_pct must be between 0 and 100")
    if not (0 <= repeat_rate <= 1):
        raise ValueError("repeat_rate must be between 0 and 1")
    if not (0 <= redemption_rate <= 1):
        raise ValueError("redemption_rate must be between 0 and 1")
    if repeat_aov_multiplier <= 0:
        raise ValueError("repeat_aov_multiplier must be positive")
    if not (0 < gross_margin_pct <= 100):
        raise ValueError("gross_margin_pct must be between 0 and 100")

    rate = cashback_pct / 100.0
    margin = gross_margin_pct / 100.0
    cogs_ratio = 1.0 - margin

    # Upfront coupon code: applied immediately on Order 1 regardless of whether shopper returns.
    upfront_discount = aov * rate
    repeat_rev_upfront = repeat_rate * (aov * repeat_aov_multiplier)
    upfront_total_rev = (aov - upfront_discount) + repeat_rev_upfront
    upfront_total_cogs = (aov + repeat_rev_upfront) * cogs_ratio
    upfront_profit = upfront_total_rev - upfront_total_cogs

    # Native Store Credit cashback: issued on Order 1, only redeemed when shopper returns AND redeems.
    cashback_issued = aov * rate
    effective_redemption_prob = repeat_rate * redemption_rate
    expected_redeemed = cashback_issued * effective_redemption_prob
    repeat_gross_rev = repeat_rate * (aov * repeat_aov_multiplier)
    # Gross merchandise value across Order 1 + expected Order 2
    total_gmv = aov + repeat_gross_rev
    # Cash received = full Order 1 + repeat GMV minus expected store credit applied
    cashback_net_rev = total_gmv - expected_redeemed
    cashback_total_cogs = total_gmv * cogs_ratio
    cashback_profit = cashback_net_rev - cashback_total_cogs

    effective_cb_discount_pct = (expected_redeemed / total_gmv) * 100.0
    upfront_effective_pct = (upfront_discount / total_gmv) * 100.0

    return MarginComparison(
        aov=_money(aov),
        cashback_pct=round(cashback_pct, 2),
        repeat_rate=round(repeat_rate, 4),
        redemption_rate=round(redemption_rate, 4),
        repeat_aov_multiplier=round(repeat_aov_multiplier, 3),
        gross_margin_pct=round(gross_margin_pct, 2),
        upfront_discount_cost_per_order=_money(upfront_discount),
        upfront_effective_discount_pct=round(upfront_effective_pct, 2),
        cashback_issued_per_order=_money(cashback_issued),
        expected_cashback_redeemed_per_order=_money(expected_redeemed),
        expected_total_revenue_per_cohort_order=_money(total_gmv),
        cashback_effective_discount_pct=round(effective_cb_discount_pct, 2),
        margin_saved_pct_points=round(upfront_effective_pct - effective_cb_discount_pct, 2),
        upfront_net_gross_profit=_money(upfront_profit),
        cashback_net_gross_profit=_money(cashback_profit),
        profit_delta_favoring_cashback=_money(cashback_profit - upfront_profit),
    )


@dataclass(frozen=True)
class RefundClawback:
    eligible_subtotal: float
    returned_subtotal: float
    cashback_pct: float
    original_cashback_issued: float
    proportional_clawback: float
    debit_to_apply: float
    unrecovered_shortfall: float
    remaining_balance_after_debit: float


def compute_refund_clawback(
    eligible_subtotal: float,
    returned_subtotal: float,
    cashback_pct: float,
    current_balance: float,
    already_clawed_back: float = 0.0,
) -> RefundClawback:
    """
    Calculate proportional store-credit clawback on partial or full item refunds.

    Uses Decimal HALF_UP rounding to cents, subtracts any prior partial clawbacks
    (for multi-step partial returns), and clamps the debit to the customer's
    current available Store Credit balance so debits never fail with INSUFFICIENT_FUNDS.
    """
    if eligible_subtotal <= 0:
        raise ValueError("eligible_subtotal must be positive")
    if returned_subtotal < 0 or returned_subtotal > eligible_subtotal:
        raise ValueError("returned_subtotal must be between 0 and eligible_subtotal")
    if not (0 <= cashback_pct <= 100):
        raise ValueError("cashback_pct must be between 0 and 100")
    if current_balance < 0 or already_clawed_back < 0:
        raise ValueError("current_balance and already_clawed_back must be non-negative")

    elig = Decimal(str(eligible_subtotal))
    ret = Decimal(str(returned_subtotal))
    pct = Decimal(str(cashback_pct)) / Decimal("100")
    bal = Decimal(str(current_balance))
    prior = Decimal(str(already_clawed_back))

    original = (elig * pct).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    target_total_clawback = (original * (ret / elig)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    incremental_clawback = max(Decimal("0.00"), target_total_clawback - prior)
    debit = min(incremental_clawback, bal)
    shortfall = max(Decimal("0.00"), incremental_clawback - debit)
    remaining = max(Decimal("0.00"), bal - debit)

    return RefundClawback(
        eligible_subtotal=float(elig),
        returned_subtotal=float(ret),
        cashback_pct=round(cashback_pct, 2),
        original_cashback_issued=float(original),
        proportional_clawback=float(incremental_clawback),
        debit_to_apply=float(debit),
        unrecovered_shortfall=float(shortfall),
        remaining_balance_after_debit=float(remaining),
    )


@dataclass(frozen=True)
class VipPassBreakeven:
    pass_price: float
    aov: float
    base_cashback_pct: float
    vip_cashback_pct: float
    extra_cashback_per_order: float
    customer_breakeven_orders: float


def compute_vip_pass_breakeven(
    pass_price: float,
    aov: float,
    base_cashback_pct: float,
    vip_cashback_pct: float,
) -> VipPassBreakeven:
    """Compute how many orders a shopper needs for a Paid VIP Pass cashback boost to pay for itself."""
    if pass_price <= 0 or aov <= 0:
        raise ValueError("pass_price and aov must be positive")
    if vip_cashback_pct <= base_cashback_pct:
        raise ValueError("vip_cashback_pct must exceed base_cashback_pct")

    extra_rate = (vip_cashback_pct - base_cashback_pct) / 100.0
    extra_per_order = aov * extra_rate
    breakeven = pass_price / extra_per_order

    return VipPassBreakeven(
        pass_price=_money(pass_price),
        aov=_money(aov),
        base_cashback_pct=round(base_cashback_pct, 2),
        vip_cashback_pct=round(vip_cashback_pct, 2),
        extra_cashback_per_order=_money(extra_per_order),
        customer_breakeven_orders=round(breakeven, 2),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Shopify Native Store Credit Margin & Refund Calculator")
    sub = parser.add_subparsers(dest="cmd", required=True)

    pc = sub.add_parser("compare", help="Compare upfront discount code vs native store-credit cashback")
    pc.add_argument("--aov", type=float, required=True)
    pc.add_argument("--cashback-pct", type=float, required=True)
    pc.add_argument("--repeat-rate", type=float, default=0.35)
    pc.add_argument("--redemption-rate", type=float, default=0.70)
    pc.add_argument("--repeat-aov-multiplier", type=float, default=1.0)
    pc.add_argument("--gross-margin-pct", type=float, default=60.0)

    pr = sub.add_parser("refund", help="Compute proportional cashback clawback on partial/full returns")
    pr.add_argument("--eligible-subtotal", type=float, required=True)
    pr.add_argument("--returned-subtotal", type=float, required=True)
    pr.add_argument("--cashback-pct", type=float, required=True)
    pr.add_argument("--current-balance", type=float, required=True)
    pr.add_argument("--already-clawed-back", type=float, default=0.0)

    pv = sub.add_parser("vip-pass", help="Compute Paid VIP Pass shopper break-even order count")
    pv.add_argument("--pass-price", type=float, required=True)
    pv.add_argument("--aov", type=float, required=True)
    pv.add_argument("--base-cashback-pct", type=float, required=True)
    pv.add_argument("--vip-cashback-pct", type=float, required=True)

    args = parser.parse_args()
    if args.cmd == "compare":
        res = compare_cashback_vs_discount(
            aov=args.aov,
            cashback_pct=args.cashback_pct,
            repeat_rate=args.repeat_rate,
            redemption_rate=args.redemption_rate,
            repeat_aov_multiplier=args.repeat_aov_multiplier,
            gross_margin_pct=args.gross_margin_pct,
        )
    elif args.cmd == "refund":
        res = compute_refund_clawback(
            eligible_subtotal=args.eligible_subtotal,
            returned_subtotal=args.returned_subtotal,
            cashback_pct=args.cashback_pct,
            current_balance=args.current_balance,
            already_clawed_back=args.already_clawed_back,
        )
    else:
        res = compute_vip_pass_breakeven(
            pass_price=args.pass_price,
            aov=args.aov,
            base_cashback_pct=args.base_cashback_pct,
            vip_cashback_pct=args.vip_cashback_pct,
        )
    print(json.dumps(asdict(res), indent=2))


if __name__ == "__main__":
    main()
