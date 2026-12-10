"""BillWise â€” Subscription and Bills Reminder (PY-026).

Main Streamlit application providing a modern dark-themed fintech UI
connected to a modular Python backend and local JSON storage.
"""

from datetime import date, datetime
from pathlib import Path
from typing import Optional

import pandas as pd
import streamlit as st

from backend.analytics import (
    bills_to_dataframe,
    create_category_bar_chart,
    create_essential_vs_optional_chart,
    create_expense_donut_chart,
    create_individual_yearly_cost_chart,
    create_monthly_vs_yearly_chart,
    create_payment_history_trend_chart,
    create_savings_comparison_chart,
    payments_to_dataframe,
)
from backend.bill_manager import (
    add_bill,
    delete_bill,
    filter_and_sort_bills,
    mark_bill_as_paid,
    set_bill_active_status,
    set_cancellation_candidate,
    update_bill,
)
from backend.calculations import (
    calculate_actual_payments_this_month,
    calculate_actual_payments_this_year,
    calculate_cancellation_savings,
    calculate_essential_vs_optional,
    calculate_total_monthly_recurring,
    calculate_total_yearly_recurring,
    format_inr,
    generate_rule_based_insights,
)
from backend.demo_data import clear_demo_data, load_demo_data
from backend.models import BILLING_FREQUENCIES, CATEGORIES, AppSettings, Bill
from backend.reminders import (
    STATUS_CANCELLED,
    STATUS_DUE_TODAY,
    STATUS_DUE_TOMORROW,
    STATUS_OVERDUE,
    STATUS_SCHEDULED,
    STATUS_UPCOMING,
    build_reminder_message,
    classify_bill_status,
    format_days_remaining_label,
    get_days_remaining,
    get_next_upcoming_payments,
    get_overdue_bills,
    get_scheduled_bills,
    get_status_urgency_color,
    get_upcoming_bills,
)
from backend.storage import (
    export_full_backup_json,
    load_bills,
    load_payments,
    load_settings,
    save_bills,
    save_payments,
    save_settings,
)


APP_DIR = Path(__file__).resolve().parent
CSS_PATH = APP_DIR / "assets" / "styles.css"

NAV_PAGES = [
    ("Dashboard", "ðŸ“Š"),
    ("Add Bill", "âž•"),
    ("Manage Bills", "ðŸ—‚ï¸"),
    ("Upcoming Payments", "â°"),
    ("Expense Analytics", "ðŸ“ˆ"),
    ("Payment History", "ðŸ§¾"),
    ("Savings Planner", "ðŸ’¡"),
    ("Settings", "âš™ï¸"),
    ("About Project", "ðŸŽ“"),
]


st.set_page_config(
    page_title="BillWise | Subscription & Bills Reminder",
    page_icon="ðŸ’³",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_custom_css() -> None:
    """Load and inject custom fintech dark-theme CSS into Streamlit."""
    if CSS_PATH.exists():
        css_text = CSS_PATH.read_text(encoding="utf-8")
        st.markdown(f"<style>{css_text}</style>", unsafe_allow_html=True)


def init_session_state() -> None:
    """Initialize required Streamlit session state keys."""
    defaults = {
        "current_page": "Dashboard",
        "editing_bill_id": None,
        "confirm_delete_id": None,
        "confirm_cancel_id": None,
        "flash_success": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def navigate_to(page_name: str) -> None:
    """Switch active page cleanly and rerun."""
    st.session_state["current_page"] = page_name
    st.session_state["editing_bill_id"] = None
    st.session_state["confirm_delete_id"] = None
    st.session_state["confirm_cancel_id"] = None
    st.rerun()


def show_flash_message() -> None:
    """Display and clear any cross-rerun confirmation message."""
    msg = st.session_state.pop("flash_success", None)
    if msg:
        st.success(msg)


def render_page_header(title: str, subtitle: str) -> None:
    """Render a consistent modern page header banner."""
    st.markdown(
        f"""
        <div class="bw-page-header">
            <div>
                <h1 class="bw-page-title">{title}</h1>
                <p class="bw-page-subtitle">{subtitle}</p>
            </div>
            <div class="bw-date-pill">ðŸ“… {date.today().strftime("%A, %d %b %Y")}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str, value: str, note: str, accent_class: str = "bw-accent-primary"
) -> None:
    """Render a styled KPI metric card."""
    st.markdown(
        f"""
        <div class="bw-kpi-card {accent_class}">
            <div class="bw-kpi-label">{label}</div>
            <div class="bw-kpi-value">{value}</div>
            <div class="bw-kpi-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def status_badge_html(status: str) -> str:
    """Return an HTML pill badge colored by payment urgency."""
    urgency = get_status_urgency_color(status)
    class_map = {
        "red": "bw-badge-red",
        "orange": "bw-badge-orange",
        "blue": "bw-badge-blue",
        "muted": "bw-badge-muted",
    }
    css_class = class_map.get(urgency, "bw-badge-muted")
    return f'<span class="bw-badge {css_class}">{status}</span>'


def render_empty_state(title: str, description: str) -> None:
    """Render a clean, encouraging empty-state box."""
    st.markdown(
        f"""
        <div class="bw-empty-state">
            <div class="bw-empty-title">{title}</div>
            <p class="bw-empty-desc">{description}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar(bills: list[Bill]) -> None:
    """Render sidebar branding, current date, quick counters, and page navigation."""
    with st.sidebar:
        st.markdown(
            f"""
            <div class="bw-brand-box">
                <div class="bw-brand-row">
                    <div class="bw-logo-badge">â‚¹</div>
                    <div>
                        <p class="bw-brand-title">BillWise</p>
                        <p class="bw-brand-tagline">Track Smart. Pay on Time. Save More.</p>
                    </div>
                </div>
                <div class="bw-date-pill">ðŸ“… {date.today().strftime("%d %b %Y")}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("**Navigation**")
        current = st.session_state["current_page"]
        for page_name, icon in NAV_PAGES:
            is_active = current == page_name
            if st.button(
                f"{icon}  {page_name}",
                key=f"nav_{page_name}",
                type="primary" if is_active else "secondary",
                width="stretch",
            ):
                navigate_to(page_name)

        st.divider()
        active_bills = [b for b in bills if b.is_active]
        overdue_count = len(get_overdue_bills(active_bills))
        upcoming_7_count = len(get_upcoming_bills(active_bills, days_window=7))
        st.caption(
            f"Active: **{len(active_bills)}**  |  Due â‰¤7d: **{upcoming_7_count}**  |  Overdue: **{overdue_count}**"
        )
        st.caption("PY-026 â€¢ Batch B-17 â€¢ Python Hackathon")


def render_budget_banner(monthly_recurring: float, settings: AppSettings) -> None:
    """Display monthly budget progress and warning when a limit is configured."""
    if settings.monthly_budget_limit <= 0:
        return

    limit = settings.monthly_budget_limit
    ratio = monthly_recurring / limit
    progress_val = min(1.0, max(0.0, ratio))

    if monthly_recurring > limit:
        excess = round(monthly_recurring - limit, 2)
        st.error(
            f"Budget Exceeded: Monthly recurring expenses ({format_inr(monthly_recurring)}) "
            f"exceed your configured budget of {format_inr(limit)} by {format_inr(excess)}."
        )
    else:
        remaining = round(limit - monthly_recurring, 2)
        st.info(
            f"Monthly Budget: {format_inr(monthly_recurring)} of {format_inr(limit)} used "
            f"({ratio * 100:.1f}%). Remaining headroom: {format_inr(remaining)}."
        )
    st.progress(progress_val)


def render_dashboard_page(bills: list[Bill], payments, settings: AppSettings) -> None:
    """Render the financial overview Dashboard page."""
    render_page_header(
        "Financial Dashboard",
        "Overview of recurring subscriptions, upcoming dues, cash payments, and potential savings.",
    )
    show_flash_message()

    active_bills = [b for b in bills if b.is_active]
    monthly_recurring = calculate_total_monthly_recurring(bills)
    yearly_recurring = calculate_total_yearly_recurring(bills)
    due_7_days = get_upcoming_bills(bills, days_window=7)
    overdue_bills = get_overdue_bills(bills)
    paid_this_month_total, paid_this_month_count = calculate_actual_payments_this_month(payments)
    savings = calculate_cancellation_savings(bills)

    row1 = st.columns(4)
    with row1[0]:
        render_kpi_card(
            "Monthly Recurring",
            format_inr(monthly_recurring),
            "Estimated monthly commitment",
            "bw-accent-primary",
        )
    with row1[1]:
        render_kpi_card(
            "Yearly Recurring",
            format_inr(yearly_recurring),
            "Annualized active bill cost",
            "bw-accent-secondary",
        )
    with row1[2]:
        render_kpi_card(
            "Active Subscriptions",
            str(len(active_bills)),
            f"{len(bills) - len(active_bills)} cancelled",
            "bw-accent-success",
        )
    with row1[3]:
        render_kpi_card(
            "Due in Next 7 Days",
            str(len(due_7_days)),
            "Includes today through +7 days",
            "bw-accent-warning" if due_7_days else "bw-accent-success",
        )

    row2 = st.columns(3)
    with row2[0]:
        render_kpi_card(
            "Overdue Bills",
            str(len(overdue_bills)),
            "Requires immediate payment" if overdue_bills else "No overdue payments",
            "bw-accent-error" if overdue_bills else "bw-accent-success",
        )
    with row2[1]:
        render_kpi_card(
            "Paid This Month",
            format_inr(paid_this_month_total),
            f"{paid_this_month_count} actual payment(s) recorded",
            "bw-accent-success",
        )
    with row2[2]:
        render_kpi_card(
            "Potential Yearly Savings",
            format_inr(savings["potential_yearly_savings"]),
            f"{int(savings['selected_count'])} cancellation candidate(s) flagged",
            "bw-accent-warning",
        )

    render_budget_banner(monthly_recurring, settings)

    st.markdown("#### Quick Actions")
    qa_cols = st.columns(3)
    with qa_cols[0]:
        if st.button("âž• Add New Bill", type="primary", width="stretch"):
            navigate_to("Add Bill")
    with qa_cols[1]:
        if st.button("â° View Upcoming Payments", width="stretch"):
            navigate_to("Upcoming Payments")
    with qa_cols[2]:
        if st.button("ðŸ“ˆ View Analytics", width="stretch"):
            navigate_to("Expense Analytics")

    st.markdown("")

    if not active_bills:
        render_empty_state(
            "No Active Bills or Subscriptions Yet",
            "Start by adding your first recurring bill or load the hackathon demonstration dataset to explore BillWise.",
        )
        c1, c2 = st.columns(2)
        with c1:
            if st.button("âž• Add Your First Bill", type="primary", width="stretch"):
                navigate_to("Add Bill")
        with c2:
            if st.button("ðŸ“¦ Load Demo Data", width="stretch"):
                added, _ = load_demo_data()
                st.session_state["flash_success"] = (
                    f"Loaded {added} demonstration bills with dynamic dates."
                )
                st.rerun()
        return

    if len(overdue_bills) == 0 and len(due_7_days) == 0:
        st.success(
            "All payments are up to date! You have no overdue bills and nothing due in the next 7 days."
        )

    df = bills_to_dataframe(bills)
    chart_cols = st.columns([1.2, 1.0])
    with chart_cols[0]:
        with st.container(border=True):
            bar_fig = create_category_bar_chart(df)
            if bar_fig is not None:
                st.plotly_chart(bar_fig, width="stretch")
    with chart_cols[1]:
        with st.container(border=True):
            donut_fig = create_expense_donut_chart(df)
            if donut_fig is not None:
                st.plotly_chart(donut_fig, width="stretch")

    bottom_cols = st.columns([1.45, 1.0] if settings.show_dashboard_insights else [1.0])
    with bottom_cols[0]:
        st.markdown("#### Next 5 Upcoming Payments")
        next_five = get_next_upcoming_payments(bills, limit=5)
        if not next_five:
            render_empty_state(
                "No Upcoming Payments",
                "All active recurring payments are settled.",
            )
        else:
            for bill in next_five:
                status = classify_bill_status(bill)
                days_text = format_days_remaining_label(bill.due_date)
                with st.container(border=True):
                    c_info, c_amt, c_status = st.columns([2.2, 1.1, 1.2])
                    with c_info:
                        demo_tag = (
                            ' <span class="bw-badge bw-badge-purple">Demo</span>'
                            if bill.is_demo
                            else ""
                        )
                        st.markdown(
                            f"**{bill.name}**{demo_tag}<br>"
                            f"<span style='color:#94A3B8;font-size:0.84rem;'>{bill.category} â€¢ Due {bill.due_date}</span>",
                            unsafe_allow_html=True,
                        )
                    with c_amt:
                        st.markdown(
                            f"**{format_inr(bill.amount)}**<br>"
                            f"<span style='color:#94A3B8;font-size:0.82rem;'>{bill.billing_frequency}</span>",
                            unsafe_allow_html=True,
                        )
                    with c_status:
                        st.markdown(
                            f"{status_badge_html(status)}<br>"
                            f"<span style='color:#94A3B8;font-size:0.8rem;'>{days_text}</span>",
                            unsafe_allow_html=True,
                        )

    if settings.show_dashboard_insights:
        with bottom_cols[1]:
            st.markdown("#### Smart Rule-Based Insights")
            insights = generate_rule_based_insights(bills, settings)
            with st.container(border=True):
                for tip in insights:
                    st.markdown(f"- {tip}")
                st.caption("Generated dynamically via deterministic Python rules.")


def render_add_bill_page() -> None:
    """Render the Add Bill creation form with full validation."""
    render_page_header(
        "Add New Bill or Subscription",
        "Record a recurring expense with automatic monthly/yearly cost calculations and reminders.",
    )
    show_flash_message()

    with st.container(border=True):
        with st.form("add_bill_form", clear_on_submit=False):
            col1, col2 = st.columns(2)
            with col1:
                name = st.text_input(
                    "Bill / Subscription Name *",
                    placeholder="e.g., Netflix, Hostel Rent, Jio Fiber",
                )
                amount = st.number_input(
                    "Amount (â‚¹) *",
                    min_value=0.0,
                    value=0.0,
                    step=50.0,
                    format="%.2f",
                    help="Enter a positive amount in Indian Rupees.",
                )
                category = st.selectbox(
                    "Category *",
                    options=CATEGORIES,
                    index=0,
                )
            with col2:
                due_date = st.date_input(
                    "Next Due Date *",
                    value=date.today(),
                    help="Past dates are permitted and will appear as Overdue.",
                )
                billing_frequency = st.radio(
                    "Billing Frequency *",
                    options=BILLING_FREQUENCIES,
                    horizontal=True,
                )
                expense_class = st.radio(
                    "Expense Classification",
                    options=["Optional", "Essential"],
                    horizontal=True,
                )

            opt_col1, opt_col2 = st.columns(2)
            with opt_col1:
                auto_renew = st.checkbox("Auto-Renewal Enabled", value=True)
            with opt_col2:
                cancellation_candidate = st.checkbox(
                    "Mark as Potential Cancellation Candidate", value=False
                )

            notes = st.text_area(
                "Optional Notes",
                placeholder="Plan details, shared members, or payment method notes...",
                height=80,
            )

            submitted = st.form_submit_button(
                "ðŸ’¾ Save Bill / Subscription", type="primary", width="stretch"
            )

        if due_date < date.today():
            st.warning(
                f"Selected due date ({due_date.isoformat()}) is in the past. "
                "This bill will be classified as **Overdue** until marked as paid."
            )

        if submitted:
            try:
                created = add_bill(
                    name=name,
                    amount=amount,
                    category=category,
                    due_date=due_date,
                    billing_frequency=billing_frequency,
                    auto_renew=auto_renew,
                    is_essential=(expense_class == "Essential"),
                    notes=notes,
                    cancellation_candidate=cancellation_candidate,
                )
                st.success(
                    f"Added **{created.name}** ({format_inr(created.amount)} / {created.billing_frequency}). "
                    f"Yearly equivalent: **{format_inr(created.yearly_equivalent())}**."
                )
                st.info("You can view, edit, or mark it as paid immediately in **Manage Bills**.")
            except ValueError as err:
                st.error(str(err))


def render_manage_bills_page(bills: list[Bill]) -> None:
    """Render Manage Bills with search, filters, sorting, and full CRUD actions."""
    render_page_header(
        "Manage Bills & Subscriptions",
        "Search, filter, edit, mark paid, flag for cancellation, or cancel subscriptions.",
    )
    show_flash_message()

    if not bills:
        render_empty_state(
            "No Bills Recorded",
            "Add a bill or load demonstration data from Settings to manage recurring expenses.",
        )
        if st.button("âž• Add a Bill Now", type="primary"):
            navigate_to("Add Bill")
        return

    with st.container(border=True):
        f_col1, f_col2, f_col3 = st.columns([1.6, 1.0, 1.0])
        with f_col1:
            search_query = st.text_input(
                "Search by Bill Name", placeholder="Type name to filter..."
            )
        with f_col2:
            category_filter = st.selectbox("Category", ["All"] + CATEGORIES)
        with f_col3:
            frequency_filter = st.selectbox("Frequency", ["All"] + BILLING_FREQUENCIES)

        f_col4, f_col5, f_col6, f_col7 = st.columns([1.0, 1.0, 1.0, 1.0])
        with f_col4:
            status_filter = st.selectbox(
                "Payment Status",
                [
                    "All",
                    STATUS_OVERDUE,
                    STATUS_DUE_TODAY,
                    STATUS_DUE_TOMORROW,
                    STATUS_UPCOMING,
                    STATUS_SCHEDULED,
                    STATUS_CANCELLED,
                ],
            )
        with f_col5:
            active_filter = st.selectbox("Subscription State", ["All", "Active", "Cancelled"])
        with f_col6:
            sort_by = st.selectbox(
                "Sort By", ["Due Date", "Name", "Amount", "Highest Yearly Cost"]
            )
        with f_col7:
            st.write("")
            cancellation_only = st.checkbox("Cancellation Candidates Only")

    filtered_bills = filter_and_sort_bills(
        bills=bills,
        search_query=search_query,
        category_filter=category_filter,
        frequency_filter=frequency_filter,
        status_filter=status_filter,
        active_filter=active_filter,
        cancellation_only=cancellation_only,
        sort_by=sort_by,
        status_resolver=classify_bill_status,
    )

    st.caption(f"Showing **{len(filtered_bills)}** of **{len(bills)}** total bill(s).")

    if not filtered_bills:
        render_empty_state(
            "No Matching Bills Found",
            "Try clearing your search query or adjusting the active filters.",
        )
        return

    tab_cards, tab_table = st.tabs(["ðŸ“‹ Interactive Cards", "ðŸ“Š Summary Table"])

    with tab_table:
        table_rows = []
        for b in filtered_bills:
            table_rows.append(
                {
                    "Name": b.name,
                    "Category": b.category,
                    "Amount (â‚¹)": b.amount,
                    "Frequency": b.billing_frequency,
                    "Next Due Date": b.due_date,
                    "Monthly Eq. (â‚¹)": b.monthly_equivalent(),
                    "Yearly Eq. (â‚¹)": b.yearly_equivalent(),
                    "Status": classify_bill_status(b),
                    "Cancellation Flag": "Yes" if b.cancellation_candidate else "No",
                    "State": "Active" if b.is_active else "Cancelled",
                }
            )
        st.dataframe(pd.DataFrame(table_rows), width="stretch", hide_index=True)

    with tab_cards:
        for bill in filtered_bills:
            status = classify_bill_status(bill)
            days_label = (
                "Inactive" if not bill.is_active else format_days_remaining_label(bill.due_date)
            )
            with st.container(border=True):
                top_left, top_mid, top_right = st.columns([2.1, 1.3, 1.2])
                with top_left:
                    badges = [status_badge_html(status)]
                    if bill.is_demo:
                        badges.append('<span class="bw-badge bw-badge-purple">Demo</span>')
                    badges.append(
                        '<span class="bw-badge bw-badge-green">Essential</span>'
                        if bill.is_essential
                        else '<span class="bw-badge bw-badge-muted">Optional</span>'
                    )
                    if bill.cancellation_candidate:
                        badges.append(
                            '<span class="bw-badge bw-badge-orange">Cancellation Candidate</span>'
                        )
                    st.markdown(
                        f"**{bill.name}** &nbsp; {' '.join(badges)}<br>"
                        f"<span style='color:#94A3B8;font-size:0.86rem;'>"
                        f"{bill.category} â€¢ {bill.billing_frequency} â€¢ Auto-renew: {'Yes' if bill.auto_renew else 'No'}"
                        f"</span>",
                        unsafe_allow_html=True,
                    )
                    if bill.notes:
                        st.caption(f"Notes: {bill.notes}")

                with top_mid:
                    st.markdown(
                        f"**Amount:** {format_inr(bill.amount)}<br>"
                        f"<span style='color:#94A3B8;font-size:0.84rem;'>"
                        f"Monthly Eq: {format_inr(bill.monthly_equivalent())}<br>"
                        f"Yearly Eq: {format_inr(bill.yearly_equivalent())}"
                        f"</span>",
                        unsafe_allow_html=True,
                    )

                with top_right:
                    st.markdown(
                        f"**Due:** {bill.due_date}<br>"
                        f"<span style='color:#94A3B8;font-size:0.84rem;'>{days_label}</span>",
                        unsafe_allow_html=True,
                    )

                act_cols = st.columns(5)
                with act_cols[0]:
                    if bill.is_active:
                        if st.button(
                            "âœ… Mark Paid",
                            key=f"pay_{bill.id}",
                            type="primary",
                            width="stretch",
                        ):
                            try:
                                _, renewed = mark_bill_as_paid(bill.id)
                                st.session_state["flash_success"] = (
                                    f"Recorded payment for **{bill.name}**. Next due date: **{renewed.due_date}**."
                                )
                                st.rerun()
                            except ValueError as err:
                                st.error(str(err))
                    else:
                        if st.button(
                            "ðŸ”„ Reactivate",
                            key=f"reactivate_{bill.id}",
                            type="primary",
                            width="stretch",
                        ):
                            set_bill_active_status(bill.id, True)
                            st.session_state["flash_success"] = (
                                f"Reactivated **{bill.name}**."
                            )
                            st.rerun()

                with act_cols[1]:
                    if st.button("âœï¸ Edit", key=f"edit_{bill.id}", width="stretch"):
                        if st.session_state["editing_bill_id"] == bill.id:
                            st.session_state["editing_bill_id"] = None
                        else:
                            st.session_state["editing_bill_id"] = bill.id
                        st.rerun()

                with act_cols[2]:
                    if bill.is_active:
                        if bill.cancellation_candidate:
                            if st.button(
                                "âœ– Unflag Cancel",
                                key=f"unflag_{bill.id}",
                                width="stretch",
                            ):
                                set_cancellation_candidate(bill.id, False)
                                st.session_state["flash_success"] = (
                                    f"Removed cancellation flag from **{bill.name}**."
                                )
                                st.rerun()
                        else:
                            if st.button(
                                "ðŸš© Flag Cancel",
                                key=f"flag_{bill.id}",
                                width="stretch",
                            ):
                                set_cancellation_candidate(bill.id, True)
                                st.session_state["flash_success"] = (
                                    f"Marked **{bill.name}** as a potential cancellation candidate."
                                )
                                st.rerun()

                with act_cols[3]:
                    if bill.is_active:
                        if st.button(
                            "ðŸš« Cancel Sub",
                            key=f"cancel_ask_{bill.id}",
                            width="stretch",
                        ):
                            st.session_state["confirm_cancel_id"] = bill.id
                            st.session_state["confirm_delete_id"] = None
                            st.rerun()

                with act_cols[4]:
                    if st.button("ðŸ—‘ï¸ Delete", key=f"del_ask_{bill.id}", width="stretch"):
                        st.session_state["confirm_delete_id"] = bill.id
                        st.session_state["confirm_cancel_id"] = None
                        st.rerun()

                if st.session_state.get("confirm_cancel_id") == bill.id:
                    st.warning(
                        f"Confirm cancelling **{bill.name}**? It will be excluded from future recurring totals."
                    )
                    cc1, cc2 = st.columns(2)
                    with cc1:
                        if st.button(
                            "Yes, Cancel Subscription",
                            key=f"confirm_cancel_yes_{bill.id}",
                            type="primary",
                            width="stretch",
                        ):
                            set_bill_active_status(bill.id, False)
                            st.session_state["confirm_cancel_id"] = None
                            st.session_state["flash_success"] = (
                                f"Cancelled subscription **{bill.name}**."
                            )
                            st.rerun()
                    with cc2:
                        if st.button(
                            "Keep Active",
                            key=f"confirm_cancel_no_{bill.id}",
                            width="stretch",
                        ):
                            st.session_state["confirm_cancel_id"] = None
                            st.rerun()

                if st.session_state.get("confirm_delete_id") == bill.id:
                    st.error(
                        f"Are you sure you want to delete **{bill.name}**? "
                        "Past payment history records will still be preserved."
                    )
                    dc1, dc2 = st.columns(2)
                    with dc1:
                        if st.button(
                            "Yes, Delete Permanently",
                            key=f"confirm_del_yes_{bill.id}",
                            type="primary",
                            width="stretch",
                        ):
                            delete_bill(bill.id)
                            st.session_state["confirm_delete_id"] = None
                            st.session_state["flash_success"] = (
                                f"Deleted **{bill.name}** (payment history preserved)."
                            )
                            st.rerun()
                    with dc2:
                        if st.button(
                            "Cancel Delete",
                            key=f"confirm_del_no_{bill.id}",
                            width="stretch",
                        ):
                            st.session_state["confirm_delete_id"] = None
                            st.rerun()

                if st.session_state.get("editing_bill_id") == bill.id:
                    st.divider()
                    st.markdown(f"**Edit {bill.name}**")
                    with st.form(f"edit_form_{bill.id}"):
                        ec1, ec2 = st.columns(2)
                        with ec1:
                            new_name = st.text_input("Name", value=bill.name)
                            new_amount = st.number_input(
                                "Amount (â‚¹)",
                                min_value=0.0,
                                value=float(bill.amount),
                                step=10.0,
                                format="%.2f",
                            )
                            cat_idx = (
                                CATEGORIES.index(bill.category)
                                if bill.category in CATEGORIES
                                else 0
                            )
                            new_category = st.selectbox("Category", CATEGORIES, index=cat_idx)
                        with ec2:
                            new_due = st.date_input(
                                "Due Date", value=date.fromisoformat(bill.due_date)
                            )
                            freq_idx = (
                                BILLING_FREQUENCIES.index(bill.billing_frequency)
                                if bill.billing_frequency in BILLING_FREQUENCIES
                                else 0
                            )
                            new_freq = st.radio(
                                "Billing Frequency",
                                BILLING_FREQUENCIES,
                                index=freq_idx,
                                horizontal=True,
                            )
                            new_essential = st.checkbox(
                                "Essential Expense", value=bill.is_essential
                            )
                            new_auto = st.checkbox("Auto-Renew", value=bill.auto_renew)

                        new_notes = st.text_area("Notes", value=bill.notes, height=70)
                        sc1, sc2 = st.columns(2)
                        with sc1:
                            save_edit = st.form_submit_button(
                                "ðŸ’¾ Save Changes", type="primary", width="stretch"
                            )
                        with sc2:
                            cancel_edit = st.form_submit_button(
                                "Close Editor", width="stretch"
                            )

                    if cancel_edit:
                        st.session_state["editing_bill_id"] = None
                        st.rerun()

                    if save_edit:
                        try:
                            update_bill(
                                bill_id=bill.id,
                                name=new_name,
                                amount=new_amount,
                                category=new_category,
                                due_date=new_due,
                                billing_frequency=new_freq,
                                auto_renew=new_auto,
                                is_essential=new_essential,
                                notes=new_notes,
                            )
                            st.session_state["editing_bill_id"] = None
                            st.session_state["flash_success"] = (
                                f"Updated **{new_name}** successfully."
                            )
                            st.rerun()
                        except ValueError as err:
                            st.error(str(err))


def _render_reminder_card(bill: Bill, key_prefix: str) -> None:
    """Render a reminder alert card with a direct Mark as Paid button."""
    status = classify_bill_status(bill)
    reminder_msg = build_reminder_message(bill)
    days_text = format_days_remaining_label(bill.due_date)

    with st.container(border=True):
        c1, c2, c3 = st.columns([2.4, 1.1, 1.0])
        with c1:
            st.markdown(
                f"{status_badge_html(status)} &nbsp; **{bill.name}** "
                f"<span style='color:#94A3B8;font-size:0.84rem;'>({bill.category})</span><br>"
                f"<span style='color:#F8FAFC;font-size:0.93rem;'>{reminder_msg}</span>",
                unsafe_allow_html=True,
            )
        with c2:
            st.markdown(
                f"**{format_inr(bill.amount)}**<br>"
                f"<span style='color:#94A3B8;font-size:0.83rem;'>Due {bill.due_date} ({days_text})</span>",
                unsafe_allow_html=True,
            )
        with c3:
            if st.button(
                "âœ… Mark as Paid",
                key=f"{key_prefix}_{bill.id}",
                type="primary",
                width="stretch",
            ):
                try:
                    _, renewed = mark_bill_as_paid(bill.id)
                    st.session_state["flash_success"] = (
                        f"Paid **{bill.name}**! Next renewal scheduled for **{renewed.due_date}**."
                    )
                    st.rerun()
                except ValueError as err:
                    st.error(str(err))


def render_upcoming_payments_page(bills: list[Bill], settings: AppSettings) -> None:
    """Render overdue bills, 7-day mandatory reminders, and scheduled payments."""
    render_page_header(
        "Upcoming Payments & Reminders",
        "Automatic local-date reminders for overdue bills, seven-day urgent dues, and scheduled renewals.",
    )
    show_flash_message()

    overdue = get_overdue_bills(bills)
    due_seven = get_upcoming_bills(bills, days_window=7)
    custom_days = settings.reminder_days
    extended_upcoming = (
        [
            b
            for b in get_upcoming_bills(bills, days_window=custom_days)
            if get_days_remaining(b.due_date) > 7
        ]
        if custom_days > 7
        else []
    )
    scheduled = get_scheduled_bills(bills, after_days=max(7, custom_days))

    m1, m2, m3 = st.columns(3)
    with m1:
        render_kpi_card(
            "Overdue (Red)",
            str(len(overdue)),
            "Past due date",
            "bw-accent-error" if overdue else "bw-accent-success",
        )
    with m2:
        render_kpi_card(
            "Due Within 7 Days (Orange)",
            str(len(due_seven)),
            "Today through 7 days ahead",
            "bw-accent-warning" if due_seven else "bw-accent-success",
        )
    with m3:
        render_kpi_card(
            "Scheduled Later (Blue)",
            str(len(scheduled) + len(extended_upcoming)),
            "Beyond 7-day urgent window",
            "bw-accent-secondary",
        )

    st.markdown("### ðŸ”´ Overdue Bills")
    if not overdue:
        st.success("No overdue bills right now.")
    else:
        for bill in overdue:
            _render_reminder_card(bill, "rem_overdue")

    st.markdown("### ðŸŸ  Due in the Next 7 Days (Mandatory Reminder Window)")
    if not due_seven:
        render_empty_state(
            "Clear for the Next 7 Days",
            "You have no bills due between today and 7 days from now.",
        )
    else:
        for bill in due_seven:
            _render_reminder_card(bill, "rem_7day")

    if extended_upcoming:
        st.markdown(f"### ðŸŸ  Extended Reminder Window (Days 8 to {custom_days})")
        for bill in extended_upcoming:
            _render_reminder_card(bill, "rem_ext")

    st.markdown("### ðŸ”µ Scheduled Bills")
    if not scheduled:
        st.caption("No additional active bills scheduled beyond the reminder window.")
    else:
        for bill in scheduled:
            _render_reminder_card(bill, "rem_sched")


def render_analytics_page(bills: list[Bill], payments) -> None:
    """Render the Expense Analytics page with Plotly charts and Pandas tables."""
    render_page_header(
        "Expense Analytics",
        "Interactive charts built with Pandas and Plotly from your actual stored bills and payments.",
    )

    if not bills and not payments:
        render_empty_state(
            "Not Enough Data for Analytics",
            "Add active bills or load demonstration data to explore category charts and yearly trends.",
        )
        return

    with st.container(border=True):
        fc1, fc2 = st.columns([1.8, 1.0])
        available_categories = sorted({b.category for b in bills})
        with fc1:
            selected_categories = st.multiselect(
                "Filter Categories",
                options=available_categories,
                default=available_categories,
            )
        with fc2:
            freq_filter = st.selectbox(
                "Billing Frequency", ["All"] + BILLING_FREQUENCIES
            )

    filtered_bills = [
        b
        for b in bills
        if b.is_active
        and (not selected_categories or b.category in selected_categories)
        and (freq_filter == "All" or b.billing_frequency == freq_filter)
    ]

    if not filtered_bills:
        render_empty_state(
            "No Active Subscriptions Match Filter",
            "Select at least one category or switch billing frequency to view charts.",
        )
    else:
        df = bills_to_dataframe(filtered_bills)

        c1, c2 = st.columns(2)
        with c1:
            with st.container(border=True):
                fig = create_category_bar_chart(df)
                if fig:
                    st.plotly_chart(fig, width="stretch")
        with c2:
            with st.container(border=True):
                fig = create_expense_donut_chart(df)
                if fig:
                    st.plotly_chart(fig, width="stretch")

        c3, c4 = st.columns(2)
        with c3:
            with st.container(border=True):
                fig = create_monthly_vs_yearly_chart(df)
                if fig:
                    st.plotly_chart(fig, width="stretch")
        with c4:
            with st.container(border=True):
                fig = create_essential_vs_optional_chart(df)
                if fig:
                    st.plotly_chart(fig, width="stretch")

        with st.container(border=True):
            fig = create_individual_yearly_cost_chart(df)
            if fig:
                st.plotly_chart(fig, width="stretch")

        r4_left, r4_right = st.columns([1.2, 1.0])
        with r4_left:
            st.markdown("#### Top 5 Most Expensive Subscriptions (Yearly Cost)")
            top5 = sorted(
                filtered_bills, key=lambda b: b.yearly_equivalent(), reverse=True
            )[:5]
            top_rows = [
                {
                    "Rank": idx + 1,
                    "Subscription": b.name,
                    "Category": b.category,
                    "Frequency": b.billing_frequency,
                    "Monthly Eq.": format_inr(b.monthly_equivalent()),
                    "Yearly Cost": format_inr(b.yearly_equivalent()),
                }
                for idx, b in enumerate(top5)
            ]
            st.dataframe(pd.DataFrame(top_rows), width="stretch", hide_index=True)

        with r4_right:
            st.markdown("#### Essential vs Optional Breakdown")
            split = calculate_essential_vs_optional(filtered_bills)
            with st.container(border=True):
                st.markdown(
                    f"**Essential Expenses ({split['Essential']['count']})**<br>"
                    f"Monthly: **{format_inr(split['Essential']['monthly_total'])}** | "
                    f"Yearly: **{format_inr(split['Essential']['yearly_total'])}**",
                    unsafe_allow_html=True,
                )
                st.divider()
                st.markdown(
                    f"**Optional Subscriptions ({split['Optional']['count']})**<br>"
                    f"Monthly: **{format_inr(split['Optional']['monthly_total'])}** | "
                    f"Yearly: **{format_inr(split['Optional']['yearly_total'])}**",
                    unsafe_allow_html=True,
                )

    st.markdown("#### Payment History Trend (Actual Recorded Payments)")
    payments_df = payments_to_dataframe(payments)
    if selected_categories and not payments_df.empty:
        payments_df = payments_df[payments_df["category"].isin(selected_categories)]
    if freq_filter != "All" and not payments_df.empty:
        payments_df = payments_df[payments_df["billing_frequency"] == freq_filter]

    if payments_df.empty:
        render_empty_state(
            "No Recorded Payments Yet",
            "BillWise never fabricates payment history. Mark a bill as paid to see your actual monthly payment trend.",
        )
    else:
        with st.container(border=True):
            trend_fig = create_payment_history_trend_chart(payments_df)
            if trend_fig:
                st.plotly_chart(trend_fig, width="stretch")


def render_payment_history_page(payments) -> None:
    """Render permanent Payment History with filters, totals, and CSV export."""
    render_page_header(
        "Payment History",
        "Permanent audit log of completed payments, preserved even if a bill is later deleted or cancelled.",
    )

    if not payments:
        render_empty_state(
            "No Completed Payments Yet",
            "When you mark a bill as paid from Manage Bills or Upcoming Payments, it is permanently logged here.",
        )
        return

    df = payments_to_dataframe(payments)
    df["payment_dt"] = pd.to_datetime(df["actual_payment_date"])
    df["year"] = df["payment_dt"].dt.year
    df["month_num"] = df["payment_dt"].dt.month
    df["month_name"] = df["payment_dt"].dt.strftime("%B")

    with st.container(border=True):
        fc1, fc2, fc3, fc4 = st.columns(4)
        years = sorted(df["year"].unique().tolist(), reverse=True)
        with fc1:
            year_choice = st.selectbox("Year", ["All"] + [str(y) for y in years])
        with fc2:
            month_options = [
                "All",
                "January",
                "February",
                "March",
                "April",
                "May",
                "June",
                "July",
                "August",
                "September",
                "October",
                "November",
                "December",
            ]
            month_choice = st.selectbox("Month", month_options)
        with fc3:
            cat_options = ["All"] + sorted(df["category"].unique().tolist())
            cat_choice = st.selectbox("Category", cat_options)
        with fc4:
            name_search = st.text_input("Bill Name", placeholder="Search bill...")

        sort_choice = st.selectbox(
            "Sort Payments By",
            ["Newest First", "Oldest First", "Highest Amount", "Bill Name"],
        )

    filtered = df.copy()
    if year_choice != "All":
        filtered = filtered[filtered["year"] == int(year_choice)]
    if month_choice != "All":
        filtered = filtered[filtered["month_name"] == month_choice]
    if cat_choice != "All":
        filtered = filtered[filtered["category"] == cat_choice]
    if name_search.strip():
        filtered = filtered[
            filtered["bill_name"].str.contains(name_search.strip(), case=False, na=False)
        ]

    if sort_choice == "Newest First":
        filtered = filtered.sort_values("actual_payment_date", ascending=False)
    elif sort_choice == "Oldest First":
        filtered = filtered.sort_values("actual_payment_date", ascending=True)
    elif sort_choice == "Highest Amount":
        filtered = filtered.sort_values("amount_paid", ascending=False)
    else:
        filtered = filtered.sort_values("bill_name", ascending=True)

    period_total = round(float(filtered["amount_paid"].sum()), 2) if not filtered.empty else 0.0
    actual_year_total, actual_year_count = calculate_actual_payments_this_year(payments)

    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi_card(
            "Total Paid (Filtered Period)",
            format_inr(period_total),
            f"{len(filtered)} payment record(s) shown",
            "bw-accent-success",
        )
    with k2:
        render_kpi_card(
            f"Actual Paid in {date.today().year}",
            format_inr(actual_year_total),
            f"{actual_year_count} payment(s) this calendar year",
            "bw-accent-secondary",
        )
    with k3:
        render_kpi_card(
            "Total Records Stored",
            str(len(df)),
            "Saved in payments.json",
            "bw-accent-primary",
        )

    if filtered.empty:
        render_empty_state(
            "No Matching Payment Records",
            "Adjust the year, month, category, or search filters to view recorded payments.",
        )
        return

    display_cols = [
        "payment_id",
        "bill_id",
        "bill_name",
        "category",
        "amount_paid",
        "original_due_date",
        "actual_payment_date",
        "billing_frequency",
    ]
    export_df = filtered[display_cols].rename(
        columns={
            "payment_id": "Payment ID",
            "bill_id": "Bill ID",
            "bill_name": "Bill Name",
            "category": "Category",
            "amount_paid": "Amount Paid (INR)",
            "original_due_date": "Original Due Date",
            "actual_payment_date": "Actual Payment Date",
            "billing_frequency": "Billing Frequency",
        }
    )

    st.dataframe(export_df, width="stretch", hide_index=True)

    csv_data = export_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="â¬‡ï¸ Download Payment History as CSV",
        data=csv_data,
        file_name=f"billwise_payment_history_{date.today().isoformat()}.csv",
        mime="text/csv",
        type="primary",
    )


def render_savings_planner_page(bills: list[Bill], settings: AppSettings) -> None:
    """Render the Smart Savings Planner with rule-based recommendations."""
    render_page_header(
        "Smart Savings Planner",
        "Rule-based recommendation engine to evaluate potential savings before cancelling subscriptions.",
    )
    show_flash_message()

    active_bills = [b for b in bills if b.is_active]
    if not active_bills:
        render_empty_state(
            "No Active Subscriptions to Analyze",
            "Add active subscriptions or load demo data to plan potential monthly and yearly savings.",
        )
        return

    st.info(
        "Note: BillWise uses a deterministic **rule-based recommendation system** in Python. "
        "Selecting subscriptions below previews your savings and saves your cancellation flags without automatically cancelling any bill."
    )

    left_col, right_col = st.columns([1.25, 1.0])

    with left_col:
        st.markdown("#### Select Subscriptions You May Cancel")
        ordered_active = sorted(
            active_bills, key=lambda b: (-b.yearly_equivalent(), b.name.lower())
        )
        for bill in ordered_active:
            with st.container(border=True):
                c_chk, c_info, c_cost = st.columns([0.45, 2.0, 1.2])
                with c_chk:
                    checked = st.checkbox(
                        "Consider cancelling",
                        value=bill.cancellation_candidate,
                        key=f"planner_chk_{bill.id}",
                        label_visibility="collapsed",
                    )
                    if checked != bill.cancellation_candidate:
                        set_cancellation_candidate(bill.id, checked)
                        st.rerun()
                with c_info:
                    kind_badge = (
                        '<span class="bw-badge bw-badge-green">Essential</span>'
                        if bill.is_essential
                        else '<span class="bw-badge bw-badge-orange">Optional</span>'
                    )
                    st.markdown(
                        f"**{bill.name}** &nbsp; {kind_badge}<br>"
                        f"<span style='color:#94A3B8;font-size:0.84rem;'>{bill.category} â€¢ {bill.billing_frequency}</span>",
                        unsafe_allow_html=True,
                    )
                with c_cost:
                    st.markdown(
                        f"**{format_inr(bill.monthly_equivalent())}/mo**<br>"
                        f"<span style='color:#38BDF8;font-size:0.84rem;'>Saves {format_inr(bill.yearly_equivalent())}/yr</span>",
                        unsafe_allow_html=True,
                    )

    latest_bills = load_bills()
    savings = calculate_cancellation_savings(latest_bills)

    with right_col:
        st.markdown("#### Before vs After Spending Impact")
        s1, s2 = st.columns(2)
        with s1:
            render_kpi_card(
                "Current Monthly",
                format_inr(savings["current_monthly"]),
                f"Yearly: {format_inr(savings['current_yearly'])}",
                "bw-accent-primary",
            )
            render_kpi_card(
                "Potential Monthly Savings",
                format_inr(savings["potential_monthly_savings"]),
                f"{int(savings['selected_count'])} selected",
                "bw-accent-warning",
            )
        with s2:
            render_kpi_card(
                "Estimated After Cuts",
                format_inr(savings["projected_monthly"]),
                f"Yearly: {format_inr(savings['projected_yearly'])}",
                "bw-accent-success",
            )
            render_kpi_card(
                "Potential Yearly Savings",
                format_inr(savings["potential_yearly_savings"]),
                "Annual cash saved",
                "bw-accent-success",
            )

        with st.container(border=True):
            st.plotly_chart(
                create_savings_comparison_chart(savings), width="stretch"
            )

        st.markdown("#### Rule-Based Recommendations")
        with st.container(border=True):
            for insight in generate_rule_based_insights(latest_bills, settings):
                st.markdown(f"- {insight}")


def render_settings_page(bills: list[Bill], settings: AppSettings) -> None:
    """Render functional Settings, CSV/JSON exports, demo loader, and reset controls."""
    render_page_header(
        "Settings & Data Management",
        "Configure monthly budget alerts, reminder window, data backups, and demonstration records.",
    )
    show_flash_message()

    left, right = st.columns(2)

    with left:
        st.markdown("#### Preferences")
        with st.container(border=True):
            with st.form("settings_form"):
                budget_limit = st.number_input(
                    "Monthly Budget Limit (â‚¹) â€” set 0 to disable",
                    min_value=0.0,
                    value=float(settings.monthly_budget_limit),
                    step=500.0,
                    format="%.2f",
                )
                reminder_days = st.number_input(
                    "Extended Reminder Period (days)",
                    min_value=1,
                    max_value=90,
                    value=int(settings.reminder_days),
                    step=1,
                    help="The mandatory 7-day reminder view always remains available.",
                )
                show_insights = st.checkbox(
                    "Show Smart Rule-Based Insights on Dashboard",
                    value=settings.show_dashboard_insights,
                )
                save_btn = st.form_submit_button(
                    "ðŸ’¾ Save Preferences", type="primary", width="stretch"
                )

            if save_btn:
                updated_settings = AppSettings(
                    monthly_budget_limit=budget_limit,
                    reminder_days=int(reminder_days),
                    show_dashboard_insights=show_insights,
                )
                save_settings(updated_settings)
                st.session_state["flash_success"] = "Preferences saved to settings.json."
                st.rerun()

        if settings.monthly_budget_limit > 0:
            monthly_total = calculate_total_monthly_recurring(bills)
            render_budget_banner(monthly_total, settings)

    with right:
        st.markdown("#### Export & Backups")
        with st.container(border=True):
            bills_df = bills_to_dataframe(bills)
            bills_csv = bills_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                "ðŸ“„ Export Bills as CSV",
                data=bills_csv,
                file_name=f"billwise_bills_{date.today().isoformat()}.csv",
                mime="text/csv",
                width="stretch",
            )

            backup_json = export_full_backup_json().encode("utf-8")
            st.download_button(
                "ðŸ—„ï¸ Download Full JSON Backup",
                data=backup_json,
                file_name=f"billwise_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json",
                width="stretch",
            )

        st.markdown("#### Demonstration Data")
        with st.container(border=True):
            st.caption(
                "Loads 8 realistic sample bills relative to today's date without duplicating or overwriting your own bills."
            )
            d1, d2 = st.columns(2)
            with d1:
                if st.button("ðŸ“¦ Load Demo Data", type="primary", width="stretch"):
                    added, skipped = load_demo_data()
                    st.session_state["flash_success"] = (
                        f"Demo data check complete: added {added} bill(s), skipped {skipped} already present."
                    )
                    st.rerun()
            with d2:
                if st.button("ðŸ§¹ Clear Demo Data", width="stretch"):
                    removed = clear_demo_data()
                    st.session_state["flash_success"] = (
                        f"Removed {removed} demonstration bill(s). Your custom bills were preserved."
                    )
                    st.rerun()

        st.markdown("#### Danger Zone")
        with st.container(border=True):
            confirm_reset = st.checkbox(
                "I confirm I want to permanently reset all bills, payment history, and settings."
            )
            if st.button(
                "âš ï¸ Reset All Application Data",
                disabled=not confirm_reset,
                width="stretch",
            ):
                save_bills([])
                save_payments([])
                save_settings(AppSettings())
                st.session_state["flash_success"] = (
                    "Application data has been reset to clean defaults."
                )
                st.rerun()


def render_about_page() -> None:
    """Render the About Project page with hackathon metadata and architecture."""
    render_page_header(
        "About BillWise",
        "Project PY-026 â€¢ Subscription and Bills Reminder â€¢ Python Hackathon (Batch B-17)",
    )

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown("#### Project Details")
            st.markdown(
                """
                - **Project ID:** PY-026
                - **Official Title:** Subscription and Bills Reminder
                - **Brand Name:** BillWise
                - **Tagline:** Track Smart. Pay on Time. Save More.
                - **Domain:** Finance & Campus Services
                - **Batch:** B-17
                - **Event:** Python Hackathon (Academic Year 2026â€“27)
                - **Hackathon Date:** December 9, 2026
                """
            )
    with c2:
        with st.container(border=True):
            st.markdown("#### Technology Stack")
            st.markdown(
                """
                - **Language:** Python 3.10+
                - **UI Framework:** Streamlit + Custom Fintech CSS
                - **Storage:** Local UTF-8 JSON (`bills.json`, `payments.json`, `settings.json`)
                - **Data Processing:** Pandas
                - **Interactive Charts:** Plotly
                - **Core Libraries:** `datetime`, `calendar`, `uuid`, `pathlib`, `unittest`
                """
            )

    with st.container(border=True):
        st.markdown("#### How BillWise Works (Architecture)")
        st.markdown(
            """
            1. **Streamlit UI (`app.py`)** captures user actions and renders interactive fintech cards and Plotly visualizations.
            2. **Python Backend (`backend/`)** validates inputs, manages bills (`bill_manager.py`), checks local-date reminders (`reminders.py`), computes monthly/yearly totals and rule-based savings insights (`calculations.py`), and prepares Pandas/Plotly analytics (`analytics.py`).
            3. **Resilient JSON Storage (`storage.py`)** performs atomic UTF-8 file writes and automatically recovers from missing, empty, or corrupted JSON files.
            """
        )


def main() -> None:
    """Application entrypoint."""
    inject_custom_css()
    init_session_state()

    bills = load_bills()
    payments = load_payments()
    settings = load_settings()

    render_sidebar(bills)

    page = st.session_state["current_page"]
    if page == "Dashboard":
        render_dashboard_page(bills, payments, settings)
    elif page == "Add Bill":
        render_add_bill_page()
    elif page == "Manage Bills":
        render_manage_bills_page(bills)
    elif page == "Upcoming Payments":
        render_upcoming_payments_page(bills, settings)
    elif page == "Expense Analytics":
        render_analytics_page(bills, payments)
    elif page == "Payment History":
        render_payment_history_page(payments)
    elif page == "Savings Planner":
        render_savings_planner_page(bills, settings)
    elif page == "Settings":
        render_settings_page(bills, settings)
    elif page == "About Project":
        render_about_page()
    else:
        render_dashboard_page(bills, payments, settings)


if __name__ == "__main__":
    main()
