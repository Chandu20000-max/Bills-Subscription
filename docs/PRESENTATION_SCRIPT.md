# BillWise Team Presentation Script (3-Member Team)

> **Note:** Below is a suggested 6-minute speaking division (~2 minutes per member) with editable placeholders for team names and roll numbers.

---

## Member 1: `[Student Name 1]` (`[Roll No 1]`) — Introduction, Problem & UI (~2 Minutes)

"Good morning respected judges and faculty. We are **Batch B-17**, presenting project **PY-026: BillWise — Subscription and Bills Reminder**, with the tagline *Track Smart. Pay on Time. Save More.*

Today, college students and households juggle numerous recurring services like Netflix, Spotify, mobile recharges, cloud storage, hostel rent, internet, and electricity bills. Because payment dates are scattered across different dates and billing cycles, people frequently miss renewals or underestimate how much small monthly subscriptions cost over an entire year.

Our objective was to build an offline-first, visually polished Python web application that tracks all recurring bills in one place, highlights bills due within the next seven days, records actual payment history, and helps users plan cancellations to save money.

I will walk you through the **Streamlit User Interface and Navigation**. Using `app.py` and custom CSS in `assets/styles.css`, we designed a dark fintech dashboard with nine dedicated pages in the sidebar: Dashboard, Add Bill, Manage Bills, Upcoming Payments, Expense Analytics, Payment History, Savings Planner, Settings, and About Project. On the Dashboard, users immediately see seven KPI summary cards—including monthly recurring commitments, yearly cost, active count, 7-day dues, overdue alerts, actual payments completed this month, and potential yearly savings—alongside interactive quick-action buttons and the next five upcoming payments. I will now hand over to `[Student Name 2]` to explain our Python backend and storage architecture."

---

## Member 2: `[Student Name 2]` (`[Roll No 2]`) — Backend, JSON Storage & Reminders (~2 Minutes)

"Thank you, `[Student Name 1]`. I will explain the **Python backend, JSON persistence, and recurring reminder logic**.

We separated all business logic from the Streamlit UI inside the `backend/` package so the code is modular, testable, and easy to understand. In `backend/models.py`, we use Python **dataclasses**—`Bill`, `PaymentRecord`, and `AppSettings`—to model our data cleanly with unique `uuid` identifiers and helper methods like `monthly_equivalent()` and `yearly_equivalent()`.

All data is persisted locally in UTF-8 JSON files inside `data/` (`bills.json`, `payments.json`, and `settings.json`) using `backend/storage.py`. Instead of writing files directly, our `save_json_data()` function writes to a temporary file and performs an atomic `os.replace()`. We also use `try-except` exception handling so that if a JSON file is missing, empty, or corrupted, BillWise backs up the damaged file with a `.bak` extension and recovers safely without crashing.

In `backend/reminders.py`, we compare each active bill's ISO due date against the local `date.today()` to classify bills as **Overdue** (red), **Due Today / Tomorrow / Upcoming within 7 days** (orange), or **Scheduled** (blue). When a user clicks **Mark as Paid**, `backend/bill_manager.py` logs the payment in `payments.json`, prevents duplicate payments for the same billing cycle, and advances the due date using `calendar.monthrange` and `preferred_billing_day`. This ensures January 31 renews to February 28 or 29 in a leap year, and returns to March 31 in March. Now `[Student Name 3]` will present financial analytics, the savings planner, and our test results."

---

## Member 3: `[Student Name 3]` (`[Roll No 3]`) — Analytics, Savings Planner & Testing (~2 Minutes)

"Thank you, `[Student Name 2]`. I will explain **financial calculations, data visualization, the Smart Savings Planner, and testing**.

In `backend/calculations.py`, we compute monthly and yearly equivalent costs across all active bills while excluding cancelled subscriptions. Importantly, we separate estimated monthly recurring commitments from actual cash payments completed during the current calendar month.

In `backend/analytics.py`, we convert our `Bill` and `PaymentRecord` objects into **Pandas** DataFrames and generate interactive **Plotly** visualizations with hover tooltips: a category spending bar chart, a percentage distribution donut chart, a monthly-versus-yearly comparison chart, individual subscription yearly costs, an essential-versus-optional breakdown, top five costliest subscriptions, and a payment history trend built strictly from real stored payments.

Our **Smart Savings Planner** uses a deterministic Python rule-based engine—not AI or machine learning—to let users toggle cancellation candidate flags on active subscriptions and immediately see before-and-after monthly and yearly spending alongside dynamic insights such as their highest-spending category and most expensive optional plan.

Finally, to ensure reliability for a live demonstration, we built 17 automated unit tests using Python's `unittest` framework across `tests/` using temporary directories so real user data is never touched. Every test—covering CRUD, validation, duplicate payment blocking, January 31 and leap-year renewals, 7-day boundaries, and JSON recovery—passes cleanly. Thank you, and we would be happy to demonstrate BillWise live and answer your questions."
