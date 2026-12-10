"""Bill management and recurring renewal logic for BillWise."""

import calendar
from datetime import date
from pathlib import Path
from typing import Optional

from backend.models import (
    BILLING_FREQUENCIES,
    CATEGORIES,
    Bill,
    PaymentRecord,
    current_timestamp_iso,
)
from backend.storage import load_bills, load_payments, save_bills, save_payments


def validate_bill_inputs(
    name: str,
    amount: float | int | str,
    category: str,
    due_date: str | date,
    billing_frequency: str,
) -> tuple[str, float, str, str, str]:
    """Validate and normalize bill form inputs.

    Returns a clean tuple: (name, amount, category, due_date_iso, billing_frequency).
    Raises ValueError with a user-friendly message if validation fails.
    """
    clean_name = str(name or "").strip()
    if not clean_name:
        raise ValueError("Bill or subscription name cannot be empty.")

    try:
        numeric_amount = round(float(amount), 2)
    except (TypeError, ValueError) as exc:
        raise ValueError("Amount must be a valid number.") from exc

    if numeric_amount <= 0:
        raise ValueError("Amount must be greater than zero.")

    clean_category = str(category or "").strip()
    if not clean_category or clean_category not in CATEGORIES:
        raise ValueError("Please select a valid bill category.")

    if isinstance(due_date, date):
        due_date_iso = due_date.isoformat()
    else:
        due_date_str = str(due_date or "").strip()
        try:
            parsed_date = date.fromisoformat(due_date_str)
            due_date_iso = parsed_date.isoformat()
        except ValueError as exc:
            raise ValueError("Due date must be a valid date in YYYY-MM-DD format.") from exc

    clean_frequency = str(billing_frequency or "").strip()
    if clean_frequency not in BILLING_FREQUENCIES:
        raise ValueError("Billing frequency must be either Monthly or Yearly.")

    return clean_name, numeric_amount, clean_category, due_date_iso, clean_frequency


def calculate_next_due_date(
    current_due_date: date,
    billing_frequency: str,
    preferred_billing_day: Optional[int] = None,
) -> date:
    """Advance a due date by one calendar month or year.

    Preserves the preferred billing day where possible and handles
    month-end dates (e.g., Jan 31 -> Feb 28/29 -> Mar 31) and leap years.
    """
    target_day = preferred_billing_day or current_due_date.day

    if billing_frequency == "Monthly":
        next_month = current_due_date.month + 1
        next_year = current_due_date.year
        if next_month > 12:
            next_month = 1
            next_year += 1
        max_day = calendar.monthrange(next_year, next_month)[1]
        return date(next_year, next_month, min(target_day, max_day))

    if billing_frequency == "Yearly":
        next_year = current_due_date.year + 1
        next_month = current_due_date.month
        max_day = calendar.monthrange(next_year, next_month)[1]
        return date(next_year, next_month, min(target_day, max_day))

    raise ValueError(f"Unsupported billing frequency: {billing_frequency}")


def is_duplicate_bill(
    bills: list[Bill],
    name: str,
    amount: float,
    due_date: str,
    billing_frequency: str,
    exclude_bill_id: Optional[str] = None,
) -> bool:
    """Return True if an active bill with matching details already exists."""
    normalized_name = name.strip().lower()
    for bill in bills:
        if exclude_bill_id and bill.id == exclude_bill_id:
            continue
        if (
            bill.is_active
            and bill.name.strip().lower() == normalized_name
            and round(bill.amount, 2) == round(amount, 2)
            and bill.due_date == due_date
            and bill.billing_frequency == billing_frequency
        ):
            return True
    return False


def add_bill(
    name: str,
    amount: float | int | str,
    category: str,
    due_date: str | date,
    billing_frequency: str,
    auto_renew: bool = True,
    is_essential: bool = False,
    notes: str = "",
    cancellation_candidate: bool = False,
    data_dir: Path | str | None = None,
) -> Bill:
    """Validate inputs, prevent duplicate submissions, and save a new Bill."""
    clean_name, clean_amount, clean_category, due_iso, clean_freq = validate_bill_inputs(
        name, amount, category, due_date, billing_frequency
    )
    bills = load_bills(data_dir)

    if is_duplicate_bill(bills, clean_name, clean_amount, due_iso, clean_freq):
        raise ValueError(
            f"A matching active bill for '{clean_name}' on {due_iso} already exists."
        )

    parsed_due = date.fromisoformat(due_iso)
    new_bill = Bill(
        name=clean_name,
        amount=clean_amount,
        category=clean_category,
        due_date=due_iso,
        billing_frequency=clean_freq,
        preferred_billing_day=parsed_due.day,
        auto_renew=bool(auto_renew),
        is_essential=bool(is_essential),
        cancellation_candidate=bool(cancellation_candidate),
        is_active=True,
        notes=notes,
    )
    bills.append(new_bill)
    save_bills(bills, data_dir)
    return new_bill


def update_bill(
    bill_id: str,
    name: str,
    amount: float | int | str,
    category: str,
    due_date: str | date,
    billing_frequency: str,
    auto_renew: bool,
    is_essential: bool,
    notes: str = "",
    cancellation_candidate: Optional[bool] = None,
    data_dir: Path | str | None = None,
) -> Bill:
    """Update an existing bill's details and persist changes."""
    clean_name, clean_amount, clean_category, due_iso, clean_freq = validate_bill_inputs(
        name, amount, category, due_date, billing_frequency
    )
    bills = load_bills(data_dir)

    if is_duplicate_bill(
        bills,
        clean_name,
        clean_amount,
        due_iso,
        clean_freq,
        exclude_bill_id=bill_id,
    ):
        raise ValueError(
            f"Another active bill for '{clean_name}' on {due_iso} already exists."
        )

    for bill in bills:
        if bill.id == bill_id:
            if bill.due_date != due_iso:
                bill.preferred_billing_day = date.fromisoformat(due_iso).day
            bill.name = clean_name
            bill.amount = clean_amount
            bill.category = clean_category
            bill.due_date = due_iso
            bill.billing_frequency = clean_freq
            bill.auto_renew = bool(auto_renew)
            bill.is_essential = bool(is_essential)
            bill.notes = str(notes or "").strip()
            if cancellation_candidate is not None:
                bill.cancellation_candidate = bool(cancellation_candidate)
            bill.updated_at = current_timestamp_iso()
            save_bills(bills, data_dir)
            return bill

    raise ValueError(f"Bill with ID '{bill_id}' was not found.")


def delete_bill(bill_id: str, data_dir: Path | str | None = None) -> bool:
    """Delete a bill while preserving its historical payment records."""
    bills = load_bills(data_dir)
    remaining = [bill for bill in bills if bill.id != bill_id]
    if len(remaining) == len(bills):
        return False
    save_bills(remaining, data_dir)
    return True


def set_cancellation_candidate(
    bill_id: str,
    is_candidate: bool,
    data_dir: Path | str | None = None,
) -> Bill:
    """Mark or unmark an active subscription as a potential cancellation candidate."""
    bills = load_bills(data_dir)
    for bill in bills:
        if bill.id == bill_id:
            bill.cancellation_candidate = bool(is_candidate)
            bill.updated_at = current_timestamp_iso()
            save_bills(bills, data_dir)
            return bill
    raise ValueError(f"Bill with ID '{bill_id}' was not found.")


def set_bill_active_status(
    bill_id: str,
    is_active: bool,
    data_dir: Path | str | None = None,
) -> Bill:
    """Cancel or reactivate a subscription."""
    bills = load_bills(data_dir)
    for bill in bills:
        if bill.id == bill_id:
            bill.is_active = bool(is_active)
            if not bill.is_active:
                bill.cancellation_candidate = False
            bill.updated_at = current_timestamp_iso()
            save_bills(bills, data_dir)
            return bill
    raise ValueError(f"Bill with ID '{bill_id}' was not found.")


def mark_bill_as_paid(
    bill_id: str,
    payment_date: Optional[date] = None,
    data_dir: Path | str | None = None,
) -> tuple[PaymentRecord, Bill]:
    """Record a payment for the current billing cycle and advance the due date.

    Prevents duplicate payment entries for the same bill and original due date.
    """
    actual_date = payment_date or date.today()
    bills = load_bills(data_dir)
    payments = load_payments(data_dir)

    target_bill: Optional[Bill] = None
    for bill in bills:
        if bill.id == bill_id:
            target_bill = bill
            break

    if target_bill is None:
        raise ValueError(f"Bill with ID '{bill_id}' was not found.")

    if not target_bill.is_active:
        raise ValueError("Cannot mark a cancelled subscription as paid. Reactivate it first.")

    for existing in payments:
        if (
            existing.bill_id == target_bill.id
            and existing.original_due_date == target_bill.due_date
        ):
            raise ValueError(
                f"Payment for '{target_bill.name}' due on {target_bill.due_date} is already recorded."
            )

    payment_record = PaymentRecord(
        bill_id=target_bill.id,
        bill_name=target_bill.name,
        category=target_bill.category,
        amount_paid=target_bill.amount,
        original_due_date=target_bill.due_date,
        actual_payment_date=actual_date.isoformat(),
        billing_frequency=target_bill.billing_frequency,
    )

    current_due = date.fromisoformat(target_bill.due_date)
    next_due = calculate_next_due_date(
        current_due,
        target_bill.billing_frequency,
        target_bill.preferred_billing_day,
    )
    target_bill.due_date = next_due.isoformat()
    target_bill.updated_at = current_timestamp_iso()

    payments.append(payment_record)
    save_payments(payments, data_dir)
    save_bills(bills, data_dir)

    return payment_record, target_bill


def filter_and_sort_bills(
    bills: list[Bill],
    search_query: str = "",
    category_filter: str = "All",
    frequency_filter: str = "All",
    status_filter: str = "All",
    active_filter: str = "All",
    cancellation_only: bool = False,
    sort_by: str = "Due Date",
    status_resolver=None,
) -> list[Bill]:
    """Filter and sort bills using Python comprehensions and lambda keys."""
    query = search_query.strip().lower()
    filtered: list[Bill] = []

    for bill in bills:
        if query and query not in bill.name.lower():
            continue
        if category_filter != "All" and bill.category != category_filter:
            continue
        if frequency_filter != "All" and bill.billing_frequency != frequency_filter:
            continue
        if active_filter == "Active" and not bill.is_active:
            continue
        if active_filter == "Cancelled" and bill.is_active:
            continue
        if cancellation_only and not bill.cancellation_candidate:
            continue
        if status_filter != "All" and status_resolver is not None:
            if status_resolver(bill) != status_filter:
                continue
        filtered.append(bill)

    sort_key_map = {
        "Name": lambda b: b.name.lower(),
        "Amount": lambda b: -b.amount,
        "Due Date": lambda b: (not b.is_active, b.due_date, b.name.lower()),
        "Highest Yearly Cost": lambda b: -b.yearly_equivalent(),
    }
    key_func = sort_key_map.get(sort_by, sort_key_map["Due Date"])
    return sorted(filtered, key=key_func)
