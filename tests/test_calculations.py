"""Unit tests for financial calculations, cancellation savings, and insights."""

from datetime import date
import unittest

from backend.calculations import (
    calculate_actual_payments_this_month,
    calculate_cancellation_savings,
    calculate_monthly_equivalent,
    calculate_total_monthly_recurring,
    calculate_total_yearly_recurring,
    calculate_yearly_equivalent,
    generate_rule_based_insights,
)
from backend.models import AppSettings, Bill, PaymentRecord


class TestCalculations(unittest.TestCase):
    """Tests for monthly/yearly recurring math and savings planner logic."""

    def test_monthly_and_yearly_equivalents(self) -> None:
        monthly_bill = Bill(
            name="Netflix",
            amount=499.0,
            category="Entertainment",
            due_date="2026-12-10",
            billing_frequency="Monthly",
        )
        yearly_bill = Bill(
            name="Amazon Prime",
            amount=1499.0,
            category="Entertainment",
            due_date="2026-12-25",
            billing_frequency="Yearly",
        )

        self.assertEqual(calculate_monthly_equivalent(monthly_bill), 499.0)
        self.assertEqual(calculate_yearly_equivalent(monthly_bill), 5988.0)
        self.assertEqual(calculate_monthly_equivalent(yearly_bill), 124.92)
        self.assertEqual(calculate_yearly_equivalent(yearly_bill), 1499.0)

    def test_cancelled_subscription_excluded_from_totals(self) -> None:
        active_bill = Bill(
            name="Internet",
            amount=1000.0,
            category="Internet",
            due_date="2026-12-10",
            billing_frequency="Monthly",
            is_active=True,
        )
        cancelled_bill = Bill(
            name="Old Gym",
            amount=1500.0,
            category="Health",
            due_date="2026-12-12",
            billing_frequency="Monthly",
            is_active=False,
        )
        candidate_bill = Bill(
            name="Spotify",
            amount=199.0,
            category="Music",
            due_date="2026-12-14",
            billing_frequency="Monthly",
            is_active=True,
            cancellation_candidate=True,
        )

        bills = [active_bill, cancelled_bill, candidate_bill]
        self.assertEqual(calculate_total_monthly_recurring(bills), 1199.0)
        self.assertEqual(calculate_total_yearly_recurring(bills), 14388.0)

    def test_cancellation_savings_calculation(self) -> None:
        b1 = Bill(
            id="b1",
            name="Hostel Rent",
            amount=6000.0,
            category="Rent",
            due_date="2026-12-15",
            billing_frequency="Monthly",
            is_essential=True,
        )
        b2 = Bill(
            id="b2",
            name="Streaming Plus",
            amount=299.0,
            category="Entertainment",
            due_date="2026-12-20",
            billing_frequency="Monthly",
            is_essential=False,
            cancellation_candidate=True,
        )

        savings = calculate_cancellation_savings([b1, b2])
        self.assertEqual(savings["current_monthly"], 6299.0)
        self.assertEqual(savings["current_yearly"], 75588.0)
        self.assertEqual(savings["potential_monthly_savings"], 299.0)
        self.assertEqual(savings["potential_yearly_savings"], 3588.0)
        self.assertEqual(savings["projected_monthly"], 6000.0)
        self.assertEqual(savings["projected_yearly"], 72000.0)

    def test_actual_payments_this_month_distinct_from_recurring(self) -> None:
        payments = [
            PaymentRecord(
                bill_id="1",
                bill_name="Netflix",
                category="Entertainment",
                amount_paid=499.0,
                original_due_date="2026-12-05",
                actual_payment_date="2026-12-05",
                billing_frequency="Monthly",
            ),
            PaymentRecord(
                bill_id="2",
                bill_name="Electricity",
                category="Electricity",
                amount_paid=850.0,
                original_due_date="2026-11-28",
                actual_payment_date="2026-11-29",
                billing_frequency="Monthly",
            ),
        ]

        paid_total, paid_count = calculate_actual_payments_this_month(
            payments, reference_date=date(2026, 12, 8)
        )
        self.assertEqual(paid_total, 499.0)
        self.assertEqual(paid_count, 1)

    def test_rule_based_insights_generation(self) -> None:
        bills = [
            Bill(
                name="Netflix",
                amount=499.0,
                category="Entertainment",
                due_date="2026-12-10",
                billing_frequency="Monthly",
                is_essential=False,
                cancellation_candidate=True,
            )
        ]
        settings = AppSettings(monthly_budget_limit=400.0)
        insights = generate_rule_based_insights(bills, settings)
        combined = " ".join(insights)
        self.assertIn("Entertainment", combined)
        self.assertIn("Budget alert", combined)


if __name__ == "__main__":
    unittest.main()
