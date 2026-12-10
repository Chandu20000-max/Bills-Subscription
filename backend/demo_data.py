"""Demonstration dataset loader and cleaner for BillWise.

Generates realistic bills with due dates relative to the current date
without overwriting or duplicating user-created records.
"""

from datetime import date, timedelta
from pathlib import Path
from typing import Optional

from backend.models import Bill
from backend.storage import load_bills, save_bills


DEMO_BILL_SPECS = [
    {
        "id": "demo-bill-internet",
        "name": "Internet (Demo)",
        "amount": 1000.0,
        "category": "Internet",
        "offset_days": -2,
        "billing_frequency": "Monthly",
        "auto_renew": True,
        "is_essential": True,
        "cancellation_candidate": False,
        "notes": "Demo broadband fiber plan (overdue example).",
    },
    {
        "id": "demo-bill-electricity",
        "name": "Electricity (Demo)",
        "amount": 850.0,
        "category": "Electricity",
        "offset_days": 0,
        "billing_frequency": "Monthly",
        "auto_renew": False,
        "is_essential": True,
        "cancellation_candidate": False,
        "notes": "Demo monthly electricity bill (due today).",
    },
    {
        "id": "demo-bill-netflix",
        "name": "Netflix (Demo)",
        "amount": 499.0,
        "category": "Entertainment",
        "offset_days": 1,
        "billing_frequency": "Monthly",
        "auto_renew": True,
        "is_essential": False,
        "cancellation_candidate": True,
        "notes": "Demo OTT streaming plan (due tomorrow, cancellation candidate).",
    },
    {
        "id": "demo-bill-spotify",
        "name": "Spotify (Demo)",
        "amount": 199.0,
        "category": "Music",
        "offset_days": 3,
        "billing_frequency": "Monthly",
        "auto_renew": True,
        "is_essential": False,
        "cancellation_candidate": True,
        "notes": "Demo music streaming subscription (cancellation candidate).",
    },
    {
        "id": "demo-bill-mobile",
        "name": "Mobile Recharge (Demo)",
        "amount": 399.0,
        "category": "Mobile Recharge",
        "offset_days": 5,
        "billing_frequency": "Monthly",
        "auto_renew": False,
        "is_essential": True,
        "cancellation_candidate": False,
        "notes": "Demo 5G mobile recharge plan (due within 7 days).",
    },
    {
        "id": "demo-bill-cloud",
        "name": "Cloud Storage (Demo)",
        "amount": 130.0,
        "category": "Software",
        "offset_days": 7,
        "billing_frequency": "Monthly",
        "auto_renew": True,
        "is_essential": False,
        "cancellation_candidate": False,
        "notes": "Demo cloud drive backup (exact 7-day boundary).",
    },
    {
        "id": "demo-bill-rent",
        "name": "Hostel Rent (Demo)",
        "amount": 6000.0,
        "category": "Rent",
        "offset_days": 14,
        "billing_frequency": "Monthly",
        "auto_renew": False,
        "is_essential": True,
        "cancellation_candidate": False,
        "notes": "Demo monthly hostel accommodation fee.",
    },
    {
        "id": "demo-bill-prime",
        "name": "Amazon Prime (Demo)",
        "amount": 1499.0,
        "category": "Entertainment",
        "offset_days": 25,
        "billing_frequency": "Yearly",
        "auto_renew": True,
        "is_essential": False,
        "cancellation_candidate": False,
        "notes": "Demo annual Prime membership (yearly billing).",
    },
]


def build_demo_bills(reference_date: Optional[date] = None) -> list[Bill]:
    """Create Bill instances for the demonstration dataset relative to reference_date."""
    today = reference_date or date.today()
    demo_bills: list[Bill] = []
    for spec in DEMO_BILL_SPECS:
        due = today + timedelta(days=spec["offset_days"])
        demo_bills.append(
            Bill(
                id=spec["id"],
                name=spec["name"],
                amount=spec["amount"],
                category=spec["category"],
                due_date=due.isoformat(),
                billing_frequency=spec["billing_frequency"],
                preferred_billing_day=due.day,
                auto_renew=spec["auto_renew"],
                is_essential=spec["is_essential"],
                cancellation_candidate=spec["cancellation_candidate"],
                is_active=True,
                notes=spec["notes"],
                is_demo=True,
            )
        )
    return demo_bills


def load_demo_data(
    data_dir: Path | str | None = None,
    reference_date: Optional[date] = None,
) -> tuple[int, int]:
    """Add missing demo bills without duplicating or overwriting user-created data.

    Returns (added_count, skipped_existing_count).
    """
    existing_bills = load_bills(data_dir)
    existing_ids = {bill.id for bill in existing_bills}
    existing_demo_names = {
        bill.name.strip().lower() for bill in existing_bills if bill.is_demo
    }

    added = 0
    skipped = 0
    for demo_bill in build_demo_bills(reference_date):
        if (
            demo_bill.id in existing_ids
            or demo_bill.name.strip().lower() in existing_demo_names
        ):
            skipped += 1
            continue
        existing_bills.append(demo_bill)
        existing_ids.add(demo_bill.id)
        added += 1

    if added > 0:
        save_bills(existing_bills, data_dir)

    return added, skipped


def clear_demo_data(data_dir: Path | str | None = None) -> int:
    """Remove only demonstration bills while preserving all user-created records."""
    existing_bills = load_bills(data_dir)
    demo_ids = {spec["id"] for spec in DEMO_BILL_SPECS}
    kept_bills = [
        bill for bill in existing_bills if not (bill.is_demo or bill.id in demo_ids)
    ]
    removed_count = len(existing_bills) - len(kept_bills)
    if removed_count > 0:
        save_bills(kept_bills, data_dir)
    return removed_count
