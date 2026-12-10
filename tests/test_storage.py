"""Unit tests for JSON storage, persistence, and corrupted/missing file recovery."""

import json
from pathlib import Path
import tempfile
import unittest

from backend.models import AppSettings, Bill, PaymentRecord
from backend.storage import (
    load_bills,
    load_payments,
    load_settings,
    save_bills,
    save_payments,
    save_settings,
)


class TestStorage(unittest.TestCase):
    """Tests for JSON persistence and safe recovery."""

    def test_missing_json_files_auto_created(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            data_path = Path(tmp_dir) / "nested_data"
            bills = load_bills(data_path)
            payments = load_payments(data_path)
            settings = load_settings(data_path)

            self.assertEqual(bills, [])
            self.assertEqual(payments, [])
            self.assertEqual(settings.reminder_days, 7)
            self.assertTrue((data_path / "bills.json").exists())
            self.assertTrue((data_path / "payments.json").exists())
            self.assertTrue((data_path / "settings.json").exists())

    def test_empty_json_file_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            data_path = Path(tmp_dir)
            (data_path / "bills.json").write_text("", encoding="utf-8")
            (data_path / "payments.json").write_text("   ", encoding="utf-8")

            bills = load_bills(data_path)
            payments = load_payments(data_path)

            self.assertEqual(bills, [])
            self.assertEqual(payments, [])
            self.assertEqual(json.loads((data_path / "bills.json").read_text(encoding="utf-8")), [])

    def test_corrupted_json_file_recovery_creates_backup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            data_path = Path(tmp_dir)
            bills_file = data_path / "bills.json"
            bills_file.write_text("{broken json!!!", encoding="utf-8")

            bills = load_bills(data_path)

            self.assertEqual(bills, [])
            backups = list(data_path.glob("bills.json.corrupted.*.bak"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_text(encoding="utf-8"), "{broken json!!!")
            self.assertEqual(json.loads(bills_file.read_text(encoding="utf-8")), [])

    def test_json_persistence_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            data_path = Path(tmp_dir)
            bill = Bill(
                name="Internet Fiber",
                amount=999.0,
                category="Internet",
                due_date="2026-12-15",
                billing_frequency="Monthly",
                is_essential=True,
                notes="100 Mbps plan",
            )
            payment = PaymentRecord(
                bill_id=bill.id,
                bill_name=bill.name,
                category=bill.category,
                amount_paid=999.0,
                original_due_date="2026-11-15",
                actual_payment_date="2026-11-15",
                billing_frequency="Monthly",
            )
            settings = AppSettings(
                monthly_budget_limit=8000.0,
                reminder_days=10,
                show_dashboard_insights=False,
            )

            save_bills([bill], data_path)
            save_payments([payment], data_path)
            save_settings(settings, data_path)

            loaded_bills = load_bills(data_path)
            loaded_payments = load_payments(data_path)
            loaded_settings = load_settings(data_path)

            self.assertEqual(len(loaded_bills), 1)
            self.assertEqual(loaded_bills[0].name, "Internet Fiber")
            self.assertEqual(loaded_bills[0].amount, 999.0)
            self.assertEqual(len(loaded_payments), 1)
            self.assertEqual(loaded_payments[0].amount_paid, 999.0)
            self.assertEqual(loaded_settings.monthly_budget_limit, 8000.0)
            self.assertEqual(loaded_settings.reminder_days, 10)
            self.assertFalse(loaded_settings.show_dashboard_insights)


if __name__ == "__main__":
    unittest.main()
