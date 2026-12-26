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
from decimal import Decimal
from fractions import Fraction
from typing import Optional, Union

# A float is read as the number it prints as (1.005 means 1.005), so pass sums you
# computed yourself as a string, a Decimal, or an integer.
Number = Union[int, float, str, Decimal]


def _exact(val: Number, name: str) -> Fraction:
    try:
        return Fraction(Decimal(str(val)))
    except (ArithmeticError, ValueError):
        raise ValueError(f"{name} must be a number") from None


def _half_up(val: Fraction) -> int:
    """The nearest whole number, ties away from zero. cashback-margin.mjs rounds the same way."""
    whole = (2 * abs(val.numerator) + val.denominator) // (2 * val.denominator)
    return whole if val >= 0 else -whole


def _round(val: Fraction, places: int = 2) -> float:
    return _half_up(val * 10**places) / 10**places


def _pennies(val: Number, name: str) -> int:
    return _half_up(_exact(val, name) * 100)


SAME_FOR_BOTH = (
    "Assumes the discount and the cashback {same}. "
    "{effect}Give each offer its own rates to test this."
)


def _assumption(same_conversion: bool, same_repeat: bool) -> str:
    if same_conversion and same_repeat:
        return SAME_FOR_BOTH.format(
            same="win the same share of visitors and bring the same share back",
            effect="Under that assumption cashback can never come out behind. ",
        )
    if same_conversion:
        return SAME_FOR_BOTH.format(same="win the same share of visitors", effect="")
    if same_repeat:
        return SAME_FOR_BOTH.format(same="bring the same share of buyers back", effect="")
    return ""


@dataclass(frozen=True)
class MarginComparison:
    aov: float
    cashback_pct: float
    upfront_repeat_rate: float
    cashback_repeat_rate: float
    # Cashback first orders for every discount first order, from the same visitors.
    cashback_orders_per_upfront_order: float
    redemption_rate: float
    repeat_aov_multiplier: float
    gross_margin_pct: float
    # Per first order in each offer.
    upfront_discount_cost_per_order: float
    upfront_effective_discount_pct: float
    cashback_issued_per_order: float
    expected_cashback_redeemed_per_order: float
    upfront_expected_total_revenue_per_order: float
    cashback_expected_total_revenue_per_order: float
    cashback_effective_discount_pct: float
    margin_saved_pct_points: float
    # From the visitors who place one first order with the discount.
    upfront_net_gross_profit: float
    cashback_net_gross_profit: float
    profit_delta_favoring_cashback: float
    # What the comparison takes for granted, or "" when every rate was given separately.
    assumption: str


def compare_cashback_vs_discount(
    aov: Number,
    cashback_pct: Number,
    repeat_rate: Number = 0.35,
    redemption_rate: Number = 0.70,
    repeat_aov_multiplier: Number = 1.0,
    gross_margin_pct: Number = 60.0,
    upfront_repeat_rate: Optional[Number] = None,
    cashback_repeat_rate: Optional[Number] = None,
    upfront_conversion_rate: Optional[Number] = None,
    cashback_conversion_rate: Optional[Number] = None,
) -> MarginComparison:
    """
    Compare X% upfront discount code against X% cashback paid into native Shopify Store Credit.

    `repeat_rate` applies to both offers unless `upfront_repeat_rate` or `cashback_repeat_rate`
    says otherwise. Give both conversion rates (share of visitors who buy) or neither; only
    their ratio matters. With equal rates cashback can never come out behind, because the
    same shoppers buy and it costs the store less. `assumption` says so in the result.
    """
    if (upfront_conversion_rate is None) != (cashback_conversion_rate is None):
        raise ValueError("give both upfront_conversion_rate and cashback_conversion_rate, or neither")

    order = _exact(aov, "aov")
    pct = _exact(cashback_pct, "cashback_pct")
    repeat_up = _exact(repeat_rate if upfront_repeat_rate is None else upfront_repeat_rate, "upfront_repeat_rate")
    repeat_cb = _exact(repeat_rate if cashback_repeat_rate is None else cashback_repeat_rate, "cashback_repeat_rate")
    conv_up = _exact(1 if upfront_conversion_rate is None else upfront_conversion_rate, "upfront_conversion_rate")
    conv_cb = _exact(1 if cashback_conversion_rate is None else cashback_conversion_rate, "cashback_conversion_rate")
    redemption = _exact(redemption_rate, "redemption_rate")
    multiplier = _exact(repeat_aov_multiplier, "repeat_aov_multiplier")
    margin_pct = _exact(gross_margin_pct, "gross_margin_pct")

    if order <= 0:
        raise ValueError("aov must be positive")
    if not (0 < pct < 100):
        raise ValueError("cashback_pct must be between 0 and 100")
    if not (0 <= repeat_up <= 1 and 0 <= repeat_cb <= 1):
        raise ValueError("repeat rates must be between 0 and 1")
    if not (0 < conv_up <= 1 and 0 < conv_cb <= 1):
        raise ValueError("conversion rates must be above 0 and at most 1")
    if not (0 <= redemption <= 1):
        raise ValueError("redemption_rate must be between 0 and 1")
    if multiplier <= 0:
        raise ValueError("repeat_aov_multiplier must be positive")
    if not (0 < margin_pct <= 100):
        raise ValueError("gross_margin_pct must be between 0 and 100")

    # Order 1 plus the expected Order 2, before either offer's cost.
    revenue_up = order + repeat_up * order * multiplier
    revenue_cb = order + repeat_cb * order * multiplier

    # The discount is given on Order 1 whether or not the shopper returns. The same amount is
    # issued as cashback, but it costs the store only when the shopper returns and redeems it.
    offer = order * pct / 100
    redeemed = offer * repeat_cb * redemption

    # The same visitors may place more or fewer first orders with cashback than with a discount.
    orders_ratio = conv_cb / conv_up
    profit_up = revenue_up * margin_pct / 100 - offer
    profit_cb = (revenue_cb * margin_pct / 100 - redeemed) * orders_ratio

    effective_up = offer / revenue_up * 100
    effective_cb = redeemed / revenue_cb * 100

    return MarginComparison(
        aov=_round(order),
        cashback_pct=_round(pct),
        upfront_repeat_rate=_round(repeat_up, 4),
        cashback_repeat_rate=_round(repeat_cb, 4),
        cashback_orders_per_upfront_order=_round(orders_ratio, 4),
        redemption_rate=_round(redemption, 4),
        repeat_aov_multiplier=_round(multiplier, 3),
        gross_margin_pct=_round(margin_pct),
        upfront_discount_cost_per_order=_round(offer),
        upfront_effective_discount_pct=_round(effective_up),
        cashback_issued_per_order=_round(offer),
        expected_cashback_redeemed_per_order=_round(redeemed),
        upfront_expected_total_revenue_per_order=_round(revenue_up),
        cashback_expected_total_revenue_per_order=_round(revenue_cb),
        cashback_effective_discount_pct=_round(effective_cb),
        margin_saved_pct_points=_round(effective_up - effective_cb),
        upfront_net_gross_profit=_round(profit_up),
        cashback_net_gross_profit=_round(profit_cb),
        profit_delta_favoring_cashback=_round(profit_cb - profit_up),
        assumption=_assumption(conv_up == conv_cb, repeat_up == repeat_cb),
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
    eligible_subtotal: Number,
    returned_subtotal: Number,
    cashback_pct: Number,
    current_balance: Number,
    already_clawed_back: Number = 0,
) -> RefundClawback:
    """
    Calculate proportional store-credit clawback on partial or full item refunds.

    Works in whole cents, rounding half up, subtracts any prior partial clawbacks
    (for multi-step partial returns), and clamps the debit to the customer's
    current available Store Credit balance so debits never fail with INSUFFICIENT_FUNDS.
    """
    elig = _pennies(eligible_subtotal, "eligible_subtotal")
    ret = _pennies(returned_subtotal, "returned_subtotal")
    pct = _exact(cashback_pct, "cashback_pct")
    bal = _pennies(current_balance, "current_balance")
    prior = _pennies(already_clawed_back, "already_clawed_back")

    if elig <= 0:
        raise ValueError("eligible_subtotal must be positive")
    if ret < 0 or ret > elig:
        raise ValueError("returned_subtotal must be between 0 and eligible_subtotal")
    if not (0 <= pct <= 100):
        raise ValueError("cashback_pct must be between 0 and 100")
    if bal < 0 or prior < 0:
        raise ValueError("current_balance and already_clawed_back must be non-negative")

    original = _half_up(elig * pct / 100)
    target_total_clawback = _half_up(Fraction(original * ret, elig))
    incremental_clawback = max(0, target_total_clawback - prior)
    debit = min(incremental_clawback, bal)

    return RefundClawback(
        eligible_subtotal=elig / 100,
        returned_subtotal=ret / 100,
        cashback_pct=_round(pct),
        original_cashback_issued=original / 100,
        proportional_clawback=incremental_clawback / 100,
        debit_to_apply=debit / 100,
        unrecovered_shortfall=(incremental_clawback - debit) / 100,
        remaining_balance_after_debit=(bal - debit) / 100,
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
    pass_price: Number,
    aov: Number,
    base_cashback_pct: Number,
    vip_cashback_pct: Number,
) -> VipPassBreakeven:
    """Compute how many orders a shopper needs for a Paid VIP Pass cashback boost to pay for itself."""
    price = _exact(pass_price, "pass_price")
    order = _exact(aov, "aov")
    base_pct = _exact(base_cashback_pct, "base_cashback_pct")
    vip_pct = _exact(vip_cashback_pct, "vip_cashback_pct")
    if price <= 0 or order <= 0:
        raise ValueError("pass_price and aov must be positive")
    if vip_pct <= base_pct:
        raise ValueError("vip_cashback_pct must exceed base_cashback_pct")

    extra_per_order = order * (vip_pct - base_pct) / 100

    return VipPassBreakeven(
        pass_price=_round(price),
        aov=_round(order),
        base_cashback_pct=_round(base_pct),
        vip_cashback_pct=_round(vip_pct),
        extra_cashback_per_order=_round(extra_per_order),
        customer_breakeven_orders=_round(price / extra_per_order),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Shopify Native Store Credit Margin & Refund Calculator")
    sub = parser.add_subparsers(dest="cmd", required=True)

    pc = sub.add_parser("compare", help="Compare upfront discount code vs native store-credit cashback")
    pc.add_argument("--aov", required=True)
    pc.add_argument("--cashback-pct", required=True)
    pc.add_argument("--repeat-rate", default=0.35, help="share of buyers who order again, for both offers")
    pc.add_argument("--upfront-repeat-rate", help="repeat rate after a discount, if different")
    pc.add_argument("--cashback-repeat-rate", help="repeat rate after cashback, if different")
    pc.add_argument("--upfront-conversion-rate", help="share of visitors who buy with the discount")
    pc.add_argument("--cashback-conversion-rate", help="share of visitors who buy with cashback")
    pc.add_argument("--redemption-rate", default=0.70)
    pc.add_argument("--repeat-aov-multiplier", default=1)
    pc.add_argument("--gross-margin-pct", default=60)

    pr = sub.add_parser("refund", help="Compute proportional cashback clawback on partial/full returns")
    pr.add_argument("--eligible-subtotal", required=True)
    pr.add_argument("--returned-subtotal", required=True)
    pr.add_argument("--cashback-pct", required=True)
    pr.add_argument("--current-balance", required=True)
    pr.add_argument("--already-clawed-back", default=0)

    pv = sub.add_parser("vip-pass", help="Compute Paid VIP Pass shopper break-even order count")
    pv.add_argument("--pass-price", required=True)
    pv.add_argument("--aov", required=True)
    pv.add_argument("--base-cashback-pct", required=True)
    pv.add_argument("--vip-cashback-pct", required=True)

    args = vars(parser.parse_args())
    calculate = {
        "compare": compare_cashback_vs_discount,
        "refund": compute_refund_clawback,
        "vip-pass": compute_vip_pass_breakeven,
    }[args.pop("cmd")]
    try:
        res = calculate(**args)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(asdict(res), indent=2))


if __name__ == "__main__":
    main()
