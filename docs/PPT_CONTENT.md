# BillWise — Hackathon Presentation Content (20 Slides)

> **Note:** No college `.pptx` template was present in the workspace, so this document provides clean, structured content for all 20 required slides ready to paste into PowerPoint or Google Slides. Replace team member placeholders before presenting.

---

## Slide 1: Title Slide
- **Title:** BillWise — Subscription and Bills Reminder
- **Tagline:** *Track Smart. Pay on Time. Save More.*
- **Project ID:** PY-026
- **Domain:** Finance & Campus Services
- **Batch:** B-17 | **Academic Year:** 2026–27
- **Event:** First-Year Engineering Python Hackathon (December 9, 2026)

---

## Slide 2: Team Member Details
- **Team Batch:** B-17 | **Project ID:** PY-026
- **Member 1:** `[Student Name 1]` — Roll No: `[Roll No 1]` *(UI/UX & Navigation)*
- **Member 2:** `[Student Name 2]` — Roll No: `[Roll No 2]` *(Backend, Storage & Reminders)*
- **Member 3:** `[Student Name 3]` — Roll No: `[Roll No 3]` *(Calculations, Analytics & Testing)*
- **Guide / Faculty Mentor:** `[Faculty Name]`

---

## Slide 3: Introduction
- Recurring digital subscriptions (OTT, music, cloud, mobile recharges, software) and regular bills (rent, electricity, water, internet) are now part of everyday student and household life.
- Remembering multiple due dates across different apps and estimating true yearly spending is difficult.
- **BillWise** is an offline-first Python web application built with **Streamlit**, **Pandas**, **Plotly**, and **JSON** to track bills, alert users ahead of due dates, and uncover savings.

---

## Slide 4: Problem Statement
- Users forget upcoming renewal dates and miss bill deadlines, risking penalties or service interruptions.
- Small monthly subscriptions (₹130–₹499) look harmless individually, masking large annual outflows.
- Spreadsheets require manual date math and do not offer automated reminders, payment logs, or what-if savings previews.

---

## Slide 5: Project Objectives
1. Provide a clean, dark-themed financial dashboard to track monthly and yearly bills in one place.
2. Persist all bills, payments, and settings safely in local UTF-8 JSON files without external databases.
3. Automatically detect **Overdue** bills and bills **Due Within 7 Days**.
4. Advance recurring due dates accurately across month-ends and leap years when marked as paid.
5. Visualize spending patterns using Pandas & Plotly and calculate potential savings via a rule-based Savings Planner.

---

## Slide 6: Existing Problem vs Proposed Solution
| Aspect | Manual Tracking / Notes | BillWise Solution |
| :--- | :--- | :--- |
| **Due Date Tracking** | Static text; easy to miss | Dynamic local-date 7-day & overdue reminders |
| **Renewal Updates** | Manual editing every month | One-click **Mark as Paid** + calendar-accurate next due date |
| **Spending Visibility** | No annualized view | Automatic Monthly & Yearly equivalents + Plotly charts |
| **Cancellation Planning** | Guesswork | Rule-based Smart Savings Planner with before/after comparison |
| **Privacy & Setup** | Cloud sign-ups or paid tools | 100% local, offline Python + JSON storage |

---

## Slide 7: Technology Stack
- **Language:** Python 3.10+
- **Frontend UI:** Streamlit + Custom Fintech CSS (`assets/styles.css`)
- **Data Storage:** Local JSON (`bills.json`, `payments.json`, `settings.json`)
- **Data Analysis:** Pandas
- **Interactive Charts:** Plotly
- **Standard Libraries:** `datetime`, `calendar`, `uuid`, `pathlib`, `os`, `json`, `unittest`

---

## Slide 8: System Architecture
```mermaid
flowchart TD
    U["User Browser"] --> UI["Streamlit UI (app.py)"]
    UI --> BM["Bill Manager & Reminders (backend/)"]
    UI --> ANA["Pandas & Plotly Analytics (analytics.py)"]
    BM --> STO["Atomic JSON Storage (storage.py)"]
    STO --> J["data/bills.json, payments.json, settings.json"]
```
- Clean separation of concerns: UI (`app.py`) calls modular Python backend modules (`backend/`) which read and write local JSON files (`data/`).

---

## Slide 9: Project Workflow
```mermaid
flowchart LR
    S["Start App"] --> L["Load JSON Files"]
    L --> R["Compute Reminders & Totals"]
    R --> A{"User Action"}
    A -->|Add/Edit| V["Validate & Save Bill"]
    A -->|Mark Paid| P["Log Payment & Advance Due Date"]
    A -->|Savings Planner| C["Simulate Cancellation Savings"]
    V --> R
    P --> R
    C --> R
```

---

## Slide 10: Python Concepts Used
- **OOP & Dataclasses:** `Bill`, `PaymentRecord`, `AppSettings` in `backend/models.py`
- **Functions & Validation:** Pure backend functions with `ValueError` checks
- **List Comprehensions & Lambdas:** Filtering active/overdue bills and multi-criteria sorting
- **Exception Handling (`try-except`):** Recovering corrupted JSON files into `.bak` backups
- **Calendar & Date Math:** `datetime.date` and `calendar.monthrange`
- **Unit Testing:** Automated verification using Python's `unittest` and `tempfile`

---

## Slide 11: Main Application Features
- **9 Functional Pages:** Dashboard, Add Bill, Manage Bills, Upcoming Payments, Expense Analytics, Payment History, Savings Planner, Settings, About Project.
- **Mandatory 7-Day Reminders:** Color-coded Overdue (Red), Urgent ≤7 Days (Orange), Scheduled (Blue).
- **Permanent Payment History:** Preserved even after deleting/cancelling a subscription + CSV export.
- **Budget Alerts & Demo Loader:** Optional monthly budget tracking and 1-click non-duplicating sample data.

---

## Slide 12: JSON Data Storage
- Three structured UTF-8 files inside `BillWise/data/`:
  - `bills.json`: Stores `id`, `name`, `amount`, `category`, `due_date`, `billing_frequency`, `preferred_billing_day`, `auto_renew`, `is_essential`, `cancellation_candidate`, `is_active`, `notes`, `created_at`, `updated_at`.
  - `payments.json`: Permanent audit log of `payment_id`, `bill_id`, `amount_paid`, `original_due_date`, `actual_payment_date`.
  - `settings.json`: User budget limit, reminder window, and insight visibility.
- Atomic writes via `tempfile` + `os.replace()` prevent partial writes on crash.

---

## Slide 13: Important Code Snippets
**Calendar-Accurate Renewal (`backend/bill_manager.py`):**
```python
def calculate_next_due_date(current_due_date: date, billing_frequency: str, preferred_billing_day: int | None = None) -> date:
    target_day = preferred_billing_day or current_due_date.day
    if billing_frequency == "Monthly":
        next_month = current_due_date.month + 1
        next_year = current_due_date.year + (1 if next_month > 12 else 0)
        next_month = 1 if next_month > 12 else next_month
        max_day = calendar.monthrange(next_year, next_month)[1]
        return date(next_year, next_month, min(target_day, max_day))
    next_year = current_due_date.year + 1
    max_day = calendar.monthrange(next_year, current_due_date.month)[1]
    return date(next_year, current_due_date.month, min(target_day, max_day))
```

---

## Slide 14: Dashboard and Application Screenshots
> **[Screenshot Capture Instructions]**
> 1. Run `.venv\Scripts\python.exe -m streamlit run app.py` and click **Load Demo Data**.
> 2. Capture full-window screenshots (`Win + Shift + S`) of:
>    - `[Placeholder 1: Financial Dashboard with KPI cards, Category Bar Chart, and Donut Chart]`
>    - `[Placeholder 2: Upcoming Payments showing Red Overdue and Orange 7-Day Alerts]`
>    - `[Placeholder 3: Smart Savings Planner showing Before-vs-After Comparison Chart]`
>    - `[Placeholder 4: Expense Analytics & Payment History CSV View]`

---

## Slide 15: Testing and Results
- Executed `python -m unittest discover -s tests -v` across 4 test modules (`test_storage.py`, `test_calculations.py`, `test_reminders.py`, `test_bill_manager.py`).
- **Verified Scenarios:**
  - Add, edit, delete bills & preserve payment history
  - Duplicate payment prevention per billing cycle
  - Jan 31 -> Feb 28/29 -> Mar 31 and leap-year Feb 29 renewals
  - 7-day reminder boundaries & overdue detection
  - Missing & corrupted JSON recovery with `.bak` backup creation
  - Cancellation savings math & demo data deduplication

---

## Slide 16: Advantages
- 100% offline-ready after initial package setup (no cloud database, no API keys, no privacy risk).
- Calendar-accurate renewal dates instead of naive `+30` or `+365` day offsets.
- Clear distinction between estimated monthly recurring costs and actual cash paid this month.
- Beginner-friendly modular Python codebase that first-year students can easily maintain and extend.

---

## Slide 17: Limitations
- Single-user local JSON storage (not designed for concurrent multi-user cloud access).
- Reminders are displayed inside the application when opened/refreshed (no background OS/SMS/email push daemon).
- Currently supports INR (`₹`) currency formatting and Monthly/Yearly billing frequencies.

---

## Slide 18: Future Enhancements
- Optional local desktop toast notifications or scheduled email summaries.
- Support for weekly/quarterly billing frequencies and multi-currency conversion.
- Shared hostel/roommate bill-splitting tracker.
- PDF monthly expense statement export.

---

## Slide 19: Conclusion
- **BillWise (PY-026)** fulfills all hackathon requirements using clean Python engineering, resilient JSON persistence, and an interactive Streamlit + Plotly fintech interface.
- Users gain immediate visibility into upcoming dues, annualized subscription costs, and actionable ways to save money.

---

## Slide 20: Thank You
- **Thank You!**
- **Project:** BillWise — *Track Smart. Pay on Time. Save More.*
- **Ready for Live Demonstration & Q&A.**
