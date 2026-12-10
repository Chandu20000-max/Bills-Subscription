"""Unit tests for seven-day reminder boundaries and overdue detection."""

from datetime import date, timedelta
import unittest

from backend.models import Bill
from backend.reminders import (
    STATUS_DUE_TODAY,
    STATUS_DUE_TOMORROW,
    STATUS_OVERDUE,
    STATUS_SCHEDULED,
    STATUS_UPCOMING,
    classify_bill_status,
    get_overdue_bills,
    get_upcoming_bills,
)


class TestReminders(unittest.TestCase):
    """Tests for due date classification and seven-day reminder window."""

    def setUp(self) -> None:
        self.today = date(2026, 12, 8)

    def _make_bill(self, name: str, offset_days: int, is_active: bool = True) -> Bill:
        due = self.today + timedelta(days=offset_days)
        return Bill(
            name=name,
            amount=500.0,
            category="Software",
            due_date=due.isoformat(),
            billing_frequency="Monthly",
            is_active=is_active,
        )

    def test_status_classifications(self) -> None:
        self.assertEqual(classify_bill_status(self._make_bill("Over", -1), self.today), STATUS_OVERDUE)
        self.assertEqual(classify_bill_status(self._make_bill("Today", 0), self.today), STATUS_DUE_TODAY)
        self.assertEqual(classify_bill_status(self._make_bill("Tomorrow", 1), self.today), STATUS_DUE_TOMORROW)
        self.assertEqual(classify_bill_status(self._make_bill("Day5", 5), self.today), STATUS_UPCOMING)
        self.assertEqual(classify_bill_status(self._make_bill("Day7", 7), self.today), STATUS_UPCOMING)
        self.assertEqual(classify_bill_status(self._make_bill("Day8", 8), self.today), STATUS_SCHEDULED)

    def test_seven_day_boundary_and_overdue_detection(self) -> None:
        overdue = self._make_bill("Internet", -2)
        due_today = self._make_bill("Power", 0)
        due_seven = self._make_bill("Cloud", 7)
        due_eight = self._make_bill("Rent", 8)
        cancelled_soon = self._make_bill("Cancelled", 2, is_active=False)

        bills = [overdue, due_today, due_seven, due_eight, cancelled_soon]

        upcoming = get_upcoming_bills(bills, days_window=7, reference_date=self.today)
        overdue_list = get_overdue_bills(bills, reference_date=self.today)

        self.assertEqual([b.name for b in upcoming], ["Power", "Cloud"])
        self.assertEqual([b.name for b in overdue_list], ["Internet"])


if __name__ == "__main__":
    unittest.main()
