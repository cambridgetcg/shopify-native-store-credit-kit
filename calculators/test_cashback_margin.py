import json
import unittest
from pathlib import Path

from cashback_margin import (
    compare_cashback_vs_discount,
    compute_refund_clawback,
    compute_vip_pass_breakeven,
)


class TestCashbackMargin(unittest.TestCase):
    def test_cashback_saves_margin_vs_upfront_discount(self) -> None:
        res = compare_cashback_vs_discount(
            aov=100.0,
            cashback_pct=10.0,
            repeat_rate=0.35,
            redemption_rate=0.70,
            gross_margin_pct=60.0,
        )
        self.assertEqual(res.upfront_discount_cost_per_order, 10.0)
        self.assertEqual(res.cashback_issued_per_order, 10.0)
        # 10 * 0.35 * 0.70 = 2.45 redeemed per cohort order
        self.assertEqual(res.expected_cashback_redeemed_per_order, 2.45)
        self.assertEqual(res.profit_delta_favoring_cashback, 7.55)
        self.assertLess(res.cashback_effective_discount_pct, res.upfront_effective_discount_pct)

    def test_partial_refund_clawback_clamped_to_balance(self) -> None:
        # $200 order @ 5% = $10 issued; $120 returned = $6 clawback; balance $4 -> debit $4, shortfall $2
        res = compute_refund_clawback(
            eligible_subtotal=200.0,
            returned_subtotal=120.0,
            cashback_pct=5.0,
            current_balance=4.0,
        )
        self.assertEqual(res.original_cashback_issued, 10.0)
        self.assertEqual(res.proportional_clawback, 6.0)
        self.assertEqual(res.debit_to_apply, 4.0)
        self.assertEqual(res.unrecovered_shortfall, 2.0)
        self.assertEqual(res.remaining_balance_after_debit, 0.0)

    def test_multi_step_partial_refunds_avoid_double_clawback(self) -> None:
        # First refund $50 of $200 -> $2.50 clawed back; cumulative returned now $150 -> incremental $5.00
        res = compute_refund_clawback(
            eligible_subtotal=200.0,
            returned_subtotal=150.0,
            cashback_pct=5.0,
            current_balance=7.50,
            already_clawed_back=2.50,
        )
        self.assertEqual(res.proportional_clawback, 5.0)
        self.assertEqual(res.debit_to_apply, 5.0)
        self.assertEqual(res.remaining_balance_after_debit, 2.50)

    def test_vip_pass_breakeven(self) -> None:
        res = compute_vip_pass_breakeven(
            pass_price=25.0,
            aov=100.0,
            base_cashback_pct=5.0,
            vip_cashback_pct=10.0,
        )
        self.assertEqual(res.extra_cashback_per_order, 5.0)
        self.assertEqual(res.customer_breakeven_orders, 5.0)

    def test_shared_vectors(self) -> None:
        # The same cases run against cashback-margin.mjs, so the two versions can't drift apart.
        calculate = {
            "compare": compare_cashback_vs_discount,
            "refund": compute_refund_clawback,
            "vip-pass": compute_vip_pass_breakeven,
        }
        for case in json.loads(Path(__file__).with_name("test-vectors.json").read_text()):
            with self.subTest(case["name"]):
                res = calculate[case["calculate"]](**case["input"])
                for field, value in case["expect"].items():
                    self.assertEqual(getattr(res, field), value, field)

    def test_validation_errors(self) -> None:
        with self.assertRaises(ValueError):
            compare_cashback_vs_discount(aov=0, cashback_pct=10)
        with self.assertRaises(ValueError):
            compute_refund_clawback(100, 150, 5, 5)
        with self.assertRaises(ValueError):
            compute_vip_pass_breakeven(20, 100, 10, 5)
        with self.assertRaises(ValueError):
            compare_cashback_vs_discount(aov=100, cashback_pct=10, upfront_conversion_rate=0.04)
        with self.assertRaises(ValueError):
            compare_cashback_vs_discount(aov="ten", cashback_pct=10)
        with self.assertRaises(ValueError):
            compare_cashback_vs_discount(aov=float("nan"), cashback_pct=10)


if __name__ == "__main__":
    unittest.main()
