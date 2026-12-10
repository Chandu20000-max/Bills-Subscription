"""Date comparison and reminder classification logic for BillWise."""

from datetime import date
from typing import Optional

from backend.models import Bill


STATUS_OVERDUE = "Overdue"
STATUS_DUE_TODAY = "Due Today"
STATUS_DUE_TOMORROW = "Due Tomorrow"
STATUS_UPCOMING = "Upcoming"
STATUS_SCHEDULED = "Scheduled"
STATUS_CANCELLED = "Cancelled"


def get_days_remaining(
    due_date_str: str, reference_date: Optional[date] = None
) -> int:
    """Return signed day difference (due_date - today). Negative means overdue."""
    today = reference_date or date.today()
    due = date.fromisoformat(due_date_str)
    return (due - today).days


def classify_bill_status(
    bill: Bill, reference_date: Optional[date] = None
) -> str:
    """Classify an active bill into Overdue, Due Today, Due Tomorrow, Upcoming, or Scheduled."""
    if not bill.is_active:
        return STATUS_CANCELLED

    days = get_days_remaining(bill.due_date, reference_date)
    if days < 0:
        return STATUS_OVERDUE
    if days == 0:
        return STATUS_DUE_TODAY
    if days == 1:
        return STATUS_DUE_TOMORROW
    if 2 <= days <= 7:
        return STATUS_UPCOMING
    return STATUS_SCHEDULED


def get_status_urgency_color(status: str) -> str:
    """Map payment status to the UI color category (red, orange, blue, muted)."""
    if status == STATUS_OVERDUE:
        return "red"
    if status in (STATUS_DUE_TODAY, STATUS_DUE_TOMORROW, STATUS_UPCOMING):
        return "orange"
    if status == STATUS_SCHEDULED:
        return "blue"
    return "muted"


def format_days_remaining_label(
    due_date_str: str, reference_date: Optional[date] = None
) -> str:
    """Return a readable string describing days remaining or overdue duration."""
    days = get_days_remaining(due_date_str, reference_date)
    if days < -1:
        return f"{abs(days)} days overdue"
    if days == -1:
        return "1 day overdue"
    if days == 0:
        return "Due today"
    if days == 1:
        return "1 day left"
    return f"{days} days left"


def build_reminder_message(
    bill: Bill, reference_date: Optional[date] = None
) -> str:
    """Build a natural-language reminder alert for a bill."""
    days = get_days_remaining(bill.due_date, reference_date)
    if days < 0:
        return f"Your {bill.name} bill is overdue ({abs(days)} day{'s' if abs(days) != 1 else ''} past due)."
    if days == 0:
        return f"Your {bill.name} payment is due today."
    if days == 1:
        return f"Your {bill.name} payment is due tomorrow."
    return f"Your {bill.name} payment is due in {days} days."


def get_overdue_bills(
    bills: list[Bill], reference_date: Optional[date] = None
) -> list[Bill]:
    """Return all active bills whose due date is before reference_date."""
    overdue = [
        bill
        for bill in bills
        if bill.is_active and get_days_remaining(bill.due_date, reference_date) < 0
    ]
    return sorted(overdue, key=lambda b: (b.due_date, b.name.lower()))


def get_upcoming_bills(
    bills: list[Bill],
    days_window: int = 7,
    reference_date: Optional[date] = None,
) -> list[Bill]:
    """Return active bills due from today through days_window days ahead (inclusive)."""
    upcoming = [
        bill
        for bill in bills
        if bill.is_active
        and 0 <= get_days_remaining(bill.due_date, reference_date) <= days_window
    ]
    return sorted(upcoming, key=lambda b: (b.due_date, b.name.lower()))


def get_scheduled_bills(
    bills: list[Bill],
    after_days: int = 7,
    reference_date: Optional[date] = None,
) -> list[Bill]:
    """Return active bills scheduled strictly more than after_days ahead."""
    scheduled = [
        bill
        for bill in bills
        if bill.is_active and get_days_remaining(bill.due_date, reference_date) > after_days
    ]
    return sorted(scheduled, key=lambda b: (b.due_date, b.name.lower()))


def get_next_upcoming_payments(
    bills: list[Bill],
    limit: int = 5,
    reference_date: Optional[date] = None,
) -> list[Bill]:
    """Return the next N active bills ordered by soonest due date (including overdue)."""
    active = [bill for bill in bills if bill.is_active]
    ordered = sorted(active, key=lambda b: (b.due_date, b.name.lower()))
    return ordered[:limit]
