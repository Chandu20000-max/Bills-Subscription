"""Unit tests for bill CRUD, validation, recurring renewals, and demo data."""

from datetime import date
from pathlib import Path
import tempfile
import unittest

from backend.bill_manager import (
    add_bill,
    calculate_next_due_date,
    delete_bill,
    mark_bill_as_paid,
    set_bill_active_status,
    set_cancellation_candidate,
    update_bill,
)
from backend.demo_data import clear_demo_data, load_demo_data
from backend.storage import load_bills, load_payments


class TestBillManager(unittest.TestCase):
    """Tests for CRUD lifecycle, validation, renewals, and demo safety."""

    def test_add_edit_delete_bill_and_preserve_payments(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            data_path = Path(tmp_dir)
            created = add_bill(
                name="Spotify",
                amount=199,
                category="Music",
                due_date="2026-12-10",
                billing_frequency="Monthly",
                data_dir=data_path,
            )
            self.assertEqual(len(load_bills(data_path)), 1)

            updated = update_bill(
                bill_id=created.id,
                name="Spotify Duo",
                amount=249,
                category="Music",
                due_date="2026-12-12",
                billing_frequency="Monthly",
                auto_renew=True,
                is_essential=False,
                notes="Updated plan",
                data_dir=data_path,
            )
            self.assertEqual(updated.name, "Spotify Duo")
            self.assertEqual(updated.amount, 249.0)

            mark_bill_as_paid(created.id, payment_date=date(2026, 12, 8), data_dir=data_path)
            self.assertEqual(len(load_payments(data_path)), 1)

            deleted = delete_bill(created.id, data_dir=data_path)
            self.assertTrue(deleted)
            self.assertEqual(len(load_bills(data_path)), 0)
            self.assertEqual(len(load_payments(data_path)), 1)

    def test_invalid_inputs_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            data_path = Path(tmp_dir)
            with self.assertRaises(ValueError):
                add_bill("", 100, "Other", "2026-12-10", "Monthly", data_dir=data_path)
            with self.assertRaises(ValueError):
                add_bill("Netflix", 0, "Entertainment", "2026-12-10", "Monthly", data_dir=data_path)
            with self.assertRaises(ValueError):
                add_bill("Netflix", -50, "Entertainment", "2026-12-10", "Monthly", data_dir=data_path)
            with self.assertRaises(ValueError):
                add_bill("Netflix", "abc", "Entertainment", "2026-12-10", "Monthly", data_dir=data_path)

    def test_mark_as_paid_and_prevent_duplicate_payment(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            data_path = Path(tmp_dir)
            bill = add_bill(
                name="Mobile Recharge",
                amount=399,
                category="Mobile Recharge",
                due_date="2026-12-15",
                billing_frequency="Monthly",
                data_dir=data_path,
            )

            payment, renewed_bill = mark_bill_as_paid(
                bill.id, payment_date=date(2026, 12, 15), data_dir=data_path
            )
            self.assertEqual(payment.original_due_date, "2026-12-15")
            self.assertEqual(payment.actual_payment_date, "2026-12-15")
            self.assertEqual(renewed_bill.due_date, "2027-01-15")

            bills = load_bills(data_path)
            bills[0].due_date = "2026-12-15"
            from backend.storage import save_bills

            save_bills(bills, data_path)

            with self.assertRaises(ValueError):
                mark_bill_as_paid(bill.id, payment_date=date(2026, 12, 15), data_dir=data_path)

    def test_january_31_and_leap_year_renewals(self) -> None:
        feb_2025 = calculate_next_due_date(date(2025, 1, 31), "Monthly", preferred_billing_day=31)
        self.assertEqual(feb_2025, date(2025, 2, 28))
        mar_2025 = calculate_next_due_date(feb_2025, "Monthly", preferred_billing_day=31)
        self.assertEqual(mar_2025, date(2025, 3, 31))

        feb_2024 = calculate_next_due_date(date(2024, 1, 31), "Monthly", preferred_billing_day=31)
        self.assertEqual(feb_2024, date(2024, 2, 29))
        mar_2024 = calculate_next_due_date(feb_2024, "Monthly", preferred_billing_day=31)
        self.assertEqual(mar_2024, date(2024, 3, 31))

        next_yr = calculate_next_due_date(date(2024, 2, 29), "Yearly", preferred_billing_day=29)
        self.assertEqual(next_yr, date(2025, 2, 28))
        leap_return = calculate_next_due_date(date(2027, 2, 28), "Yearly", preferred_billing_day=29)
        self.assertEqual(leap_return, date(2028, 2, 29))

        jan_next = calculate_next_due_date(date(2026, 12, 15), "Monthly", preferred_billing_day=15)
        self.assertEqual(jan_next, date(2027, 1, 15))

    def test_cancellation_flag_and_reactivation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            data_path = Path(tmp_dir)
            bill = add_bill(
                name="Cloud Drive",
                amount=130,
                category="Software",
                due_date="2026-12-20",
                billing_frequency="Monthly",
                data_dir=data_path,
            )
            flagged = set_cancellation_candidate(bill.id, True, data_dir=data_path)
            self.assertTrue(flagged.cancellation_candidate)

            cancelled = set_bill_active_status(bill.id, False, data_dir=data_path)
            self.assertFalse(cancelled.is_active)

            reactivated = set_bill_active_status(bill.id, True, data_dir=data_path)
            self.assertTrue(reactivated.is_active)

    def test_demo_data_no_duplicates_and_preserves_user_data(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            data_path = Path(tmp_dir)
            user_bill = add_bill(
                name="My Custom Gym",
                amount=1200,
                category="Health",
                due_date="2026-12-20",
                billing_frequency="Monthly",
                data_dir=data_path,
            )

            added_1, skipped_1 = load_demo_data(data_path, reference_date=date(2026, 12, 8))
            self.assertEqual(added_1, 8)
            self.assertEqual(skipped_1, 0)

            added_2, skipped_2 = load_demo_data(data_path, reference_date=date(2026, 12, 8))
            self.assertEqual(added_2, 0)
            self.assertEqual(skipped_2, 8)
            self.assertEqual(len(load_bills(data_path)), 9)

            removed = clear_demo_data(data_path)
            self.assertEqual(removed, 8)
            remaining = load_bills(data_path)
            self.assertEqual(len(remaining), 1)
            self.assertEqual(remaining[0].id, user_bill.id)


if __name__ == "__main__":
    unittest.main()
