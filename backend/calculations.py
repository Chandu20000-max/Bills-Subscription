"""Financial calculation engine and rule-based insights for BillWise."""

from datetime import date
from typing import Optional

from backend.models import AppSettings, Bill, PaymentRecord


def format_inr(amount: float) -> str:
    """Format a numeric amount in Indian Rupees with two decimal places."""
    return f"₹{round(float(amount), 2):,.2f}"


def calculate_monthly_equivalent(bill: Bill) -> float:
    """Return the monthly equivalent recurring cost for an active bill."""
    return bill.monthly_equivalent()


def calculate_yearly_equivalent(bill: Bill) -> float:
    """Return the yearly equivalent recurring cost for an active bill."""
    return bill.yearly_equivalent()


def calculate_total_monthly_recurring(bills: list[Bill]) -> float:
    """Sum monthly equivalent costs across all active bills."""
    total = sum(bill.monthly_equivalent() for bill in bills if bill.is_active)
    return round(total, 2)


def calculate_total_yearly_recurring(bills: list[Bill]) -> float:
    """Sum yearly equivalent costs across all active bills."""
    total = sum(bill.yearly_equivalent() for bill in bills if bill.is_active)
    return round(total, 2)


def calculate_actual_payments_this_month(
    payments: list[PaymentRecord], reference_date: Optional[date] = None
) -> tuple[float, int]:
    """Calculate total cash actually paid and payment count in the current month."""
    today = reference_date or date.today()
    monthly_payments = [
        payment
        for payment in payments
        if date.fromisoformat(payment.actual_payment_date).year == today.year
        and date.fromisoformat(payment.actual_payment_date).month == today.month
    ]
    total = round(sum(payment.amount_paid for payment in monthly_payments), 2)
    return total, len(monthly_payments)


def calculate_actual_payments_this_year(
    payments: list[PaymentRecord], reference_date: Optional[date] = None
) -> tuple[float, int]:
    """Calculate total cash actually paid and payment count in the current year."""
    today = reference_date or date.today()
    yearly_payments = [
        payment
        for payment in payments
        if date.fromisoformat(payment.actual_payment_date).year == today.year
    ]
    total = round(sum(payment.amount_paid for payment in yearly_payments), 2)
    return total, len(yearly_payments)


def calculate_category_breakdown(bills: list[Bill]) -> list[dict]:
    """Group active recurring expenses by category with monthly, yearly, and share %."""
    active_bills = [bill for bill in bills if bill.is_active]
    total_monthly = calculate_total_monthly_recurring(active_bills)

    grouped: dict[str, dict] = {}
    for bill in active_bills:
        entry = grouped.setdefault(
            bill.category,
            {
                "category": bill.category,
                "monthly_total": 0.0,
                "yearly_total": 0.0,
                "count": 0,
            },
        )
        entry["monthly_total"] = round(
            entry["monthly_total"] + bill.monthly_equivalent(), 2
        )
        entry["yearly_total"] = round(
            entry["yearly_total"] + bill.yearly_equivalent(), 2
        )
        entry["count"] += 1

    results = list(grouped.values())
    for item in results:
        if total_monthly > 0:
            item["share_pct"] = round((item["monthly_total"] / total_monthly) * 100.0, 1)
        else:
            item["share_pct"] = 0.0

    return sorted(results, key=lambda row: (-row["monthly_total"], row["category"]))


def calculate_essential_vs_optional(bills: list[Bill]) -> dict[str, dict[str, float]]:
    """Compare monthly and yearly spending between essential and optional active bills."""
    active_bills = [bill for bill in bills if bill.is_active]
    essential = [bill for bill in active_bills if bill.is_essential]
    optional = [bill for bill in active_bills if not bill.is_essential]

    return {
        "Essential": {
            "count": len(essential),
            "monthly_total": round(sum(b.monthly_equivalent() for b in essential), 2),
            "yearly_total": round(sum(b.yearly_equivalent() for b in essential), 2),
        },
        "Optional": {
            "count": len(optional),
            "monthly_total": round(sum(b.monthly_equivalent() for b in optional), 2),
            "yearly_total": round(sum(b.yearly_equivalent() for b in optional), 2),
        },
    }


def calculate_cancellation_savings(
    bills: list[Bill],
    selected_bill_ids: Optional[set[str]] = None,
) -> dict[str, float]:
    """Calculate before-and-after recurring costs for selected cancellation candidates."""
    active_bills = [bill for bill in bills if bill.is_active]
    current_monthly = calculate_total_monthly_recurring(active_bills)
    current_yearly = calculate_total_yearly_recurring(active_bills)

    if selected_bill_ids is None:
        candidates = [bill for bill in active_bills if bill.cancellation_candidate]
    else:
        candidates = [bill for bill in active_bills if bill.id in selected_bill_ids]

    monthly_savings = round(sum(bill.monthly_equivalent() for bill in candidates), 2)
    yearly_savings = round(sum(bill.yearly_equivalent() for bill in candidates), 2)

    return {
        "current_monthly": current_monthly,
        "current_yearly": current_yearly,
        "potential_monthly_savings": monthly_savings,
        "potential_yearly_savings": yearly_savings,
        "projected_monthly": max(0.0, round(current_monthly - monthly_savings, 2)),
        "projected_yearly": max(0.0, round(current_yearly - yearly_savings, 2)),
        "selected_count": len(candidates),
    }


def generate_rule_based_insights(
    bills: list[Bill],
    settings: Optional[AppSettings] = None,
    selected_bill_ids: Optional[set[str]] = None,
) -> list[str]:
    """Generate dynamic rule-based financial insights from current bill records."""
    active_bills = [bill for bill in bills if bill.is_active]
    if not active_bills:
        return ["Add active bills or load demo data to generate spending insights."]

    insights: list[str] = []

    categories = calculate_category_breakdown(active_bills)
    if categories:
        top_cat = categories[0]
        insights.append(
            f"{top_cat['category']} is your highest spending category at "
            f"{format_inr(top_cat['monthly_total'])}/month ({top_cat['share_pct']}% of recurring expenses)."
        )

    optional_bills = [bill for bill in active_bills if not bill.is_essential]
    if optional_bills:
        optional_yearly = round(sum(b.yearly_equivalent() for b in optional_bills), 2)
        insights.append(
            f"You have {len(optional_bills)} optional subscription"
            f"{'s' if len(optional_bills) != 1 else ''} costing {format_inr(optional_yearly)} per year."
        )
        most_expensive_opt = max(optional_bills, key=lambda b: b.yearly_equivalent())
        insights.append(
            f"Review your most expensive optional subscription: {most_expensive_opt.name} "
            f"({format_inr(most_expensive_opt.yearly_equivalent())}/year)."
        )
    else:
        insights.append("All active bills are currently marked as essential expenses.")

    savings = calculate_cancellation_savings(active_bills, selected_bill_ids)
    if savings["selected_count"] > 0:
        insights.append(
            f"Your {int(savings['selected_count'])} selected cancellation candidate"
            f"{'s' if savings['selected_count'] != 1 else ''} could save you "
            f"{format_inr(savings['potential_yearly_savings'])} per year "
            f"({format_inr(savings['potential_monthly_savings'])}/month)."
        )

    if settings and settings.monthly_budget_limit > 0:
        monthly_total = calculate_total_monthly_recurring(active_bills)
        if monthly_total > settings.monthly_budget_limit:
            excess = round(monthly_total - settings.monthly_budget_limit, 2)
            insights.append(
                f"Budget alert: recurring monthly expenses exceed your "
                f"{format_inr(settings.monthly_budget_limit)} limit by {format_inr(excess)}."
            )
        else:
            remaining = round(settings.monthly_budget_limit - monthly_total, 2)
            insights.append(
                f"You are within your monthly budget with {format_inr(remaining)} remaining headroom."
            )

    return insights
