# BillWise — Subscription & Bills Reminder

> **Track Smart. Pay on Time. Save More.**

**Project ID:** PY-026 | **Batch:** B-17 | **Domain:** Finance & Campus Services | **Event:** Python Hackathon (2026–27)

BillWise is a modern, offline-first Python web application built with **Streamlit**, **Pandas**, **Plotly**, and **JSON** storage to help students and households track recurring subscriptions and regular bills, catch upcoming and overdue payments, analyze spending patterns, and plan savings.

---

## Key Features

- **Financial Overview Dashboard:** Monthly & yearly recurring totals, active subscription count, 7-day due count, overdue count, actual payments completed this month, potential yearly savings, budget tracker, interactive charts, and next 5 upcoming payments.
- **Add Bill & Validation:** Add monthly or yearly bills in INR (`₹`) with category, due date, auto-renewal, essential/optional tag, notes, duplicate protection, and past-due warnings.
- **Manage Bills:** Search, filter, sort, inline edit, delete (with confirmation), flag cancellation candidates, cancel or reactivate subscriptions, and mark bills as paid.
- **Automated 7-Day & Overdue Reminders:** Local-date classification into **Overdue** (red), **Due Today / Tomorrow / Upcoming 2–7 days** (orange), and **Scheduled** (blue) with one-click **Mark as Paid**.
- **Calendar-Accurate Recurring Renewals:** Uses Python's `calendar.monthrange` and `preferred_billing_day` so `Jan 31` renews to `Feb 28/29` and returns to `Mar 31`, and leap-year `Feb 29` renewals are handled accurately.
- **Expense Analytics:** Interactive Plotly bar charts, donut distributions, monthly-vs-yearly comparisons, individual yearly cost bars, top 5 expensive subscriptions, essential vs optional split, and real payment history trends.
- **Payment History:** Permanent audit log preserved even if a bill is deleted or cancelled, with month/year/category/name filters and CSV export.
- **Smart Savings Planner:** Deterministic Python rule-based recommendation system showing before-and-after monthly and yearly spending if selected subscriptions are cancelled.
- **Resilient Local JSON Storage:** Atomic UTF-8 file writes in `data/` with automatic creation and corrupted-file `.bak` recovery.

---

## Project Structure

```text
BillWise/
├── app.py
├── requirements.txt
├── README.md
├── run.bat
├── .gitignore
├── .streamlit/
│   └── config.toml
├── assets/
│   └── styles.css
├── backend/
│   ├── __init__.py
│   ├── models.py
│   ├── storage.py
│   ├── bill_manager.py
│   ├── calculations.py
│   ├── reminders.py
│   ├── analytics.py
│   └── demo_data.py
├── data/
│   ├── bills.json
│   ├── payments.json
│   └── settings.json
├── tests/
│   ├── __init__.py
│   ├── test_calculations.py
│   ├── test_reminders.py
│   ├── test_storage.py
│   └── test_bill_manager.py
└── docs/
    ├── PROJECT_REPORT.md
    ├── PPT_CONTENT.md
    ├── PRESENTATION_SCRIPT.md
    ├── VIVA_QUESTIONS.md
    └── DEMO_GUIDE.md
```

---

## Windows Installation & Execution

Open a terminal inside the project folder:

1. **Create a virtual environment:**
   ```bat
   python -m venv .venv
   ```

2. **Install dependencies:**
   ```bat
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. **Run the application:**
   ```bat
   .venv\Scripts\python.exe -m streamlit run app.py
   ```
   Or double-click **`run.bat`**.

4. **Open in browser:**
   Navigate to `http://localhost:8501`

Once dependencies are installed, BillWise works **100% offline** with no external databases or API keys required.

---

## Running Automated Tests

```bat
.venv\Scripts\python.exe -m unittest discover -s tests -v
```
