"""Data models and constants for BillWise.

Uses Python dataclasses to represent bills, payment history records,
and application settings with clear serialization helpers.
"""

from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from typing import Any
import uuid


CATEGORIES: list[str] = [
    "Entertainment",
    "Mobile Recharge",
    "Internet",
    "Rent",
    "Electricity",
    "Water",
    "Education",
    "Software",
    "Music",
    "Health",
    "Transportation",
    "Other",
]

BILLING_FREQUENCIES: list[str] = ["Monthly", "Yearly"]


def current_timestamp_iso() -> str:
    """Return the current local timestamp formatted as an ISO string."""
    return datetime.now().isoformat(timespec="seconds")


@dataclass
class Bill:
    """Represents a recurring bill or subscription tracked by BillWise."""

    name: str
    amount: float
    category: str
    due_date: str
    billing_frequency: str
    preferred_billing_day: int = 1
    auto_renew: bool = True
    is_essential: bool = False
    cancellation_candidate: bool = False
    is_active: bool = True
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: str = field(default_factory=current_timestamp_iso)
    updated_at: str = field(default_factory=current_timestamp_iso)
    is_demo: bool = False

    def __post_init__(self) -> None:
        """Normalize fields and infer preferred billing day if needed."""
        self.name = str(self.name).strip()
        self.amount = round(float(self.amount), 2)
        self.category = str(self.category).strip()
        self.billing_frequency = str(self.billing_frequency).strip()
        self.notes = str(self.notes or "").strip()

        if self.preferred_billing_day < 1 or self.preferred_billing_day > 31:
            parsed_due = date.fromisoformat(self.due_date)
            self.preferred_billing_day = parsed_due.day

    def monthly_equivalent(self) -> float:
        """Return the monthly equivalent cost for this bill."""
        if not self.is_active:
            return 0.0
        if self.billing_frequency == "Yearly":
            return round(self.amount / 12.0, 2)
        return round(self.amount, 2)

    def yearly_equivalent(self) -> float:
        """Return the yearly equivalent cost for this bill."""
        if not self.is_active:
            return 0.0
        if self.billing_frequency == "Monthly":
            return round(self.amount * 12.0, 2)
        return round(self.amount, 2)

    def to_dict(self) -> dict[str, Any]:
        """Convert the Bill object into a JSON-serializable dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Bill":
        """Create a Bill object from a dictionary loaded from JSON."""
        due_date_str = str(data["due_date"])
        default_day = date.fromisoformat(due_date_str).day
        return cls(
            id=str(data.get("id") or uuid.uuid4()),
            name=str(data["name"]),
            amount=float(data["amount"]),
            category=str(data.get("category", "Other")),
            due_date=due_date_str,
            billing_frequency=str(data.get("billing_frequency", "Monthly")),
            preferred_billing_day=int(data.get("preferred_billing_day", default_day)),
            auto_renew=bool(data.get("auto_renew", True)),
            is_essential=bool(data.get("is_essential", False)),
            cancellation_candidate=bool(data.get("cancellation_candidate", False)),
            is_active=bool(data.get("is_active", True)),
            notes=str(data.get("notes", "")),
            created_at=str(data.get("created_at") or current_timestamp_iso()),
            updated_at=str(data.get("updated_at") or current_timestamp_iso()),
            is_demo=bool(data.get("is_demo", False)),
        )


@dataclass
class PaymentRecord:
    """Represents one completed bill or subscription payment."""

    bill_id: str
    bill_name: str
    category: str
    amount_paid: float
    original_due_date: str
    actual_payment_date: str
    billing_frequency: str
    payment_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self) -> dict[str, Any]:
        """Convert the PaymentRecord into a JSON-serializable dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PaymentRecord":
        """Create a PaymentRecord from a dictionary loaded from JSON."""
        return cls(
            payment_id=str(data.get("payment_id") or uuid.uuid4()),
            bill_id=str(data["bill_id"]),
            bill_name=str(data["bill_name"]),
            category=str(data.get("category", "Other")),
            amount_paid=round(float(data["amount_paid"]), 2),
            original_due_date=str(data["original_due_date"]),
            actual_payment_date=str(data["actual_payment_date"]),
            billing_frequency=str(data.get("billing_frequency", "Monthly")),
        )


@dataclass
class AppSettings:
    """Stores user-configurable BillWise preferences."""

    monthly_budget_limit: float = 0.0
    reminder_days: int = 7
    show_dashboard_insights: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Convert settings into a JSON-serializable dictionary."""
        return {
            "monthly_budget_limit": round(float(self.monthly_budget_limit), 2),
            "reminder_days": max(1, int(self.reminder_days)),
            "show_dashboard_insights": bool(self.show_dashboard_insights),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AppSettings":
        """Create AppSettings from a dictionary loaded from JSON."""
        return cls(
            monthly_budget_limit=max(0.0, round(float(data.get("monthly_budget_limit", 0.0)), 2)),
            reminder_days=max(1, int(data.get("reminder_days", 7))),
            show_dashboard_insights=bool(data.get("show_dashboard_insights", True)),
        )
