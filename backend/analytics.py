"""Pandas data preparation and Plotly interactive chart builders for BillWise."""

from typing import Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from backend.models import Bill, PaymentRecord
from backend.reminders import classify_bill_status, get_days_remaining


CHART_PALETTE = [
    "#818CF8",
    "#38BDF8",
    "#22C55E",
    "#F59E0B",
    "#A78BFA",
    "#2DD4BF",
    "#FB7185",
    "#60A5FA",
    "#FBBF24",
    "#34D399",
    "#C084FC",
    "#94A3B8",
]


def _apply_dark_theme(fig: go.Figure, height: int = 360) -> go.Figure:
    """Apply consistent BillWise fintech dark styling to a Plotly figure."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(23,32,51,0.45)",
        font=dict(color="#F8FAFC", family="Inter, Segoe UI, sans-serif", size=12),
        height=height,
        margin=dict(l=16, r=16, t=42, b=20),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color="#94A3B8", size=11),
        ),
        hoverlabel=dict(
            bgcolor="#111827",
            bordercolor="#818CF8",
            font=dict(color="#F8FAFC", size=12),
        ),
    )
    fig.update_xaxes(
        gridcolor="rgba(148,163,184,0.12)",
        zerolinecolor="rgba(148,163,184,0.15)",
        tickfont=dict(color="#94A3B8"),
    )
    fig.update_yaxes(
        gridcolor="rgba(148,163,184,0.12)",
        zerolinecolor="rgba(148,163,184,0.15)",
        tickfont=dict(color="#94A3B8"),
    )
    return fig


def bills_to_dataframe(bills: list[Bill]) -> pd.DataFrame:
    """Convert a list of Bill objects into an analytics-ready Pandas DataFrame."""
    if not bills:
        return pd.DataFrame(
            columns=[
                "id",
                "name",
                "category",
                "amount",
                "billing_frequency",
                "due_date",
                "monthly_cost",
                "yearly_cost",
                "is_essential",
                "expense_type",
                "cancellation_candidate",
                "is_active",
                "status",
                "days_remaining",
            ]
        )

    rows = []
    for bill in bills:
        rows.append(
            {
                "id": bill.id,
                "name": bill.name,
                "category": bill.category,
                "amount": bill.amount,
                "billing_frequency": bill.billing_frequency,
                "due_date": bill.due_date,
                "monthly_cost": bill.monthly_equivalent(),
                "yearly_cost": bill.yearly_equivalent(),
                "is_essential": bill.is_essential,
                "expense_type": "Essential" if bill.is_essential else "Optional",
                "cancellation_candidate": bill.cancellation_candidate,
                "is_active": bill.is_active,
                "status": classify_bill_status(bill),
                "days_remaining": get_days_remaining(bill.due_date),
            }
        )
    return pd.DataFrame(rows)


def payments_to_dataframe(payments: list[PaymentRecord]) -> pd.DataFrame:
    """Convert PaymentRecord objects into a Pandas DataFrame."""
    if not payments:
        return pd.DataFrame(
            columns=[
                "payment_id",
                "bill_id",
                "bill_name",
                "category",
                "amount_paid",
                "original_due_date",
                "actual_payment_date",
                "billing_frequency",
            ]
        )
    return pd.DataFrame([payment.to_dict() for payment in payments])


def create_category_bar_chart(df: pd.DataFrame) -> Optional[go.Figure]:
    """Create an interactive bar chart showing monthly recurring spending by category."""
    active_df = df[df["is_active"]] if not df.empty else df
    if active_df.empty:
        return None

    grouped = (
        active_df.groupby("category", as_index=False)[["monthly_cost", "yearly_cost"]]
        .sum()
        .sort_values("monthly_cost", ascending=False)
    )
    total = grouped["monthly_cost"].sum()
    grouped["share_pct"] = (grouped["monthly_cost"] / total * 100).round(1) if total > 0 else 0.0

    fig = px.bar(
        grouped,
        x="category",
        y="monthly_cost",
        color="category",
        color_discrete_sequence=CHART_PALETTE,
        custom_data=["yearly_cost", "share_pct"],
        labels={"category": "Category", "monthly_cost": "Monthly Cost (₹)"},
        title="Monthly Recurring Spending by Category",
    )
    fig.update_traces(
        hovertemplate=(
            "<b>%{x}</b><br>"
            "Monthly: ₹%{y:,.2f}<br>"
            "Yearly: ₹%{customdata[0]:,.2f}<br>"
            "Share: %{customdata[1]:.1f}%<extra></extra>"
        ),
        showlegend=False,
    )
    return _apply_dark_theme(fig)


def create_expense_donut_chart(df: pd.DataFrame) -> Optional[go.Figure]:
    """Create a donut chart showing percentage distribution across categories."""
    active_df = df[df["is_active"]] if not df.empty else df
    if active_df.empty:
        return None

    grouped = (
        active_df.groupby("category", as_index=False)["monthly_cost"]
        .sum()
        .sort_values("monthly_cost", ascending=False)
    )

    fig = px.pie(
        grouped,
        names="category",
        values="monthly_cost",
        hole=0.58,
        color_discrete_sequence=CHART_PALETTE,
        title="Recurring Expense Distribution",
    )
    fig.update_traces(
        textposition="inside",
        textinfo="percent",
        hovertemplate="<b>%{label}</b><br>Monthly: ₹%{value:,.2f}<br>Share: %{percent}<extra></extra>",
    )
    return _apply_dark_theme(fig)


def create_monthly_vs_yearly_chart(df: pd.DataFrame) -> Optional[go.Figure]:
    """Compare monthly equivalent vs yearly cost across categories."""
    active_df = df[df["is_active"]] if not df.empty else df
    if active_df.empty:
        return None

    grouped = (
        active_df.groupby("category", as_index=False)[["monthly_cost", "yearly_cost"]]
        .sum()
        .sort_values("yearly_cost", ascending=False)
    )

    fig = go.Figure(
        data=[
            go.Bar(
                name="Monthly Cost (₹)",
                x=grouped["category"],
                y=grouped["monthly_cost"],
                marker_color="#38BDF8",
                hovertemplate="<b>%{x}</b><br>Monthly: ₹%{y:,.2f}<extra></extra>",
            ),
            go.Bar(
                name="Yearly Cost (₹)",
                x=grouped["category"],
                y=grouped["yearly_cost"],
                marker_color="#818CF8",
                hovertemplate="<b>%{x}</b><br>Yearly: ₹%{y:,.2f}<extra></extra>",
            ),
        ]
    )
    fig.update_layout(
        barmode="group",
        title="Monthly vs Yearly Cost Comparison by Category",
        xaxis_title="Category",
        yaxis_title="Amount (₹)",
    )
    return _apply_dark_theme(fig)


def create_individual_yearly_cost_chart(df: pd.DataFrame) -> Optional[go.Figure]:
    """Horizontal bar chart of yearly cost per active subscription."""
    active_df = df[df["is_active"]] if not df.empty else df
    if active_df.empty:
        return None

    ordered = active_df.sort_values("yearly_cost", ascending=True)
    total_yearly = ordered["yearly_cost"].sum()
    ordered = ordered.copy()
    ordered["share_pct"] = (
        (ordered["yearly_cost"] / total_yearly * 100).round(1) if total_yearly > 0 else 0.0
    )

    fig = px.bar(
        ordered,
        x="yearly_cost",
        y="name",
        orientation="h",
        color="category",
        color_discrete_sequence=CHART_PALETTE,
        custom_data=["monthly_cost", "share_pct", "billing_frequency"],
        labels={"yearly_cost": "Yearly Cost (₹)", "name": "Subscription / Bill"},
        title="Individual Subscription Yearly Cost",
    )
    fig.update_traces(
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Yearly: ₹%{x:,.2f}<br>"
            "Monthly Eq.: ₹%{customdata[0]:,.2f}<br>"
            "Frequency: %{customdata[2]}<br>"
            "Share: %{customdata[1]:.1f}%<extra></extra>"
        )
    )
    dynamic_height = max(340, min(680, 110 + len(ordered) * 34))
    return _apply_dark_theme(fig, height=dynamic_height)


def create_payment_history_trend_chart(payments_df: pd.DataFrame) -> Optional[go.Figure]:
    """Plot actual recorded payments over time without generating fake history."""
    if payments_df.empty:
        return None

    df_copy = payments_df.copy()
    df_copy["payment_dt"] = pd.to_datetime(df_copy["actual_payment_date"])
    df_copy["month_label"] = df_copy["payment_dt"].dt.strftime("%Y-%m")

    monthly = (
        df_copy.groupby("month_label", as_index=False)["amount_paid"]
        .sum()
        .sort_values("month_label")
    )
    total = monthly["amount_paid"].sum()
    monthly["share_pct"] = (monthly["amount_paid"] / total * 100).round(1) if total > 0 else 0.0

    fig = go.Figure(
        data=[
            go.Scatter(
                x=monthly["month_label"],
                y=monthly["amount_paid"],
                mode="lines+markers",
                line=dict(color="#22C55E", width=3),
                marker=dict(size=9, color="#38BDF8", line=dict(color="#F8FAFC", width=1.5)),
                customdata=monthly["share_pct"],
                hovertemplate=(
                    "<b>Month: %{x}</b><br>"
                    "Total Paid: ₹%{y:,.2f}<br>"
                    "Share of Recorded Payments: %{customdata:.1f}%<extra></extra>"
                ),
            )
        ]
    )
    fig.update_layout(
        title="Recorded Payment History Trend",
        xaxis_title="Month",
        yaxis_title="Actual Paid (₹)",
    )
    return _apply_dark_theme(fig)


def create_essential_vs_optional_chart(df: pd.DataFrame) -> Optional[go.Figure]:
    """Compare essential vs optional recurring expenses."""
    active_df = df[df["is_active"]] if not df.empty else df
    if active_df.empty:
        return None

    grouped = active_df.groupby("expense_type", as_index=False)[
        ["monthly_cost", "yearly_cost"]
    ].sum()

    fig = px.pie(
        grouped,
        names="expense_type",
        values="yearly_cost",
        hole=0.55,
        color="expense_type",
        color_discrete_map={"Essential": "#22C55E", "Optional": "#F59E0B"},
        custom_data=["monthly_cost"],
        title="Essential vs Optional Yearly Spend",
    )
    fig.update_traces(
        textinfo="label+percent",
        hovertemplate=(
            "<b>%{label}</b><br>"
            "Yearly: ₹%{value:,.2f}<br>"
            "Monthly: ₹%{customdata[0]:,.2f}<br>"
            "Share: %{percent}<extra></extra>"
        ),
    )
    return _apply_dark_theme(fig)


def create_savings_comparison_chart(savings: dict[str, float]) -> go.Figure:
    """Visualize before-and-after spending for the Smart Savings Planner."""
    fig = go.Figure(
        data=[
            go.Bar(
                name="Current Spend",
                x=["Monthly Recurring", "Yearly Recurring"],
                y=[savings["current_monthly"], savings["current_yearly"]],
                marker_color="#818CF8",
                hovertemplate="<b>Current %{x}</b><br>₹%{y:,.2f}<extra></extra>",
            ),
            go.Bar(
                name="After Cancellations",
                x=["Monthly Recurring", "Yearly Recurring"],
                y=[savings["projected_monthly"], savings["projected_yearly"]],
                marker_color="#22C55E",
                hovertemplate="<b>Projected %{x}</b><br>₹%{y:,.2f}<extra></extra>",
            ),
        ]
    )
    fig.update_layout(
        barmode="group",
        title="Before vs After Cancellation Spending",
        yaxis_title="Amount (₹)",
    )
    return _apply_dark_theme(fig, height=340)
