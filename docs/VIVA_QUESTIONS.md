# BillWise Viva Questions & Answers (32 Questions)

All answers below correspond directly to the actual implemented codebase in `BillWise/`.

---

### 1. What is Streamlit, and why did you use it?
**Answer:** Streamlit is an open-source Python framework that turns Python scripts into interactive web applications without writing separate HTML/JavaScript frontend code. We used it in `app.py` with custom CSS (`assets/styles.css`) so all UI and backend logic stays in Python.

### 2. Why did you choose Python for this project?
**Answer:** Python has clean readable syntax, strong built-in standard libraries (`datetime`, `calendar`, `json`, `uuid`, `pathlib`, `unittest`), and seamless integration with Streamlit, Pandas, and Plotly.

### 3. Why did you use JSON files instead of MySQL or MongoDB?
**Answer:** JSON is lightweight, human-readable, requires zero database server installation, works 100% offline, and is ideal for a single-user local desktop web application.

### 4. What is JSON serialization and deserialization?
**Answer:** Serialization converts Python dictionaries/lists into a JSON text string (`json.dump` in `save_json_data`), while deserialization parses JSON text back into Python objects (`json.loads` in `load_json_data` and `Bill.from_dict`).

### 5. How are bills, payments, and settings stored on disk?
**Answer:** They are stored in three UTF-8 JSON files inside `data/`: `bills.json`, `payments.json`, and `settings.json`, managed by `backend/storage.py`.

### 6. How do you avoid hardcoded absolute file paths?
**Answer:** In `backend/storage.py`, we use `Path(__file__).resolve().parent.parent / "data"` with Python's `pathlib`, so the app works from any folder or drive on Windows.

### 7. What happens if a JSON file is missing, empty, or corrupted?
**Answer:** `load_json_data()` in `backend/storage.py` automatically creates missing directories/files, resets empty files to safe defaults, and if `json.JSONDecodeError` occurs, saves a timestamped `.corrupted.<timestamp>.bak` backup before restoring a clean JSON structure.

### 8. What is an atomic file write, and how did you implement it?
**Answer:** An atomic write prevents partial/corrupted files if the program stops mid-write. In `save_json_data()`, we write to a temporary file via `tempfile.mkstemp()`, flush and `os.fsync()`, and then atomically swap it into place with `os.replace()`.

### 9. Where are classes and objects (OOP) used in BillWise?
**Answer:** In `backend/models.py`, we define three dataclasses: `Bill`, `PaymentRecord`, and `AppSettings`. Each `Bill` object encapsulates data and methods like `monthly_equivalent()`, `yearly_equivalent()`, `to_dict()`, and `from_dict()`.

### 10. Why did you separate `backend/` from `app.py`?
**Answer:** Separating business logic (`backend/`) from the Streamlit UI (`app.py`) makes the code cleaner, easier to explain, and allows us to run automated `unittest` tests directly against backend functions without launching a browser.

### 11. How are unique IDs generated for bills and payments?
**Answer:** Using Python's standard `uuid` module (`str(uuid.uuid4())`) in `backend/models.py`.

### 12. How does the reminder system classify bills?
**Answer:** `classify_bill_status()` in `backend/reminders.py` computes `(due_date - today).days`: `< 0` is **Overdue**, `0` is **Due Today**, `1` is **Due Tomorrow**, `2–7` is **Upcoming**, and `> 7` is **Scheduled** (inactive bills are **Cancelled**).

### 13. How does BillWise detect overdue bills?
**Answer:** `get_overdue_bills()` checks all active bills where `get_days_remaining(bill.due_date) < 0` (meaning the due date is strictly before today's local date).

### 14. Does the reminder system send SMS or emails when the app is closed?
**Answer:** No. BillWise runs locally without external servers or background daemons; reminders are computed automatically whenever the app is opened or refreshed.

### 15. How are monthly and yearly equivalent costs calculated?
**Answer:** In `Bill.monthly_equivalent()` and `Bill.yearly_equivalent()`: for a Monthly bill, monthly = `amount` and yearly = `amount * 12`; for a Yearly bill, monthly = `round(amount / 12, 2)` and yearly = `amount`.

### 16. What happens when a user marks a bill as paid?
**Answer:** `mark_bill_as_paid()` in `backend/bill_manager.py` creates a `PaymentRecord` in `payments.json` (storing payment date, amount paid, and original due date), computes the next renewal due date, updates the bill in `bills.json`, and refreshes dashboard metrics.

### 17. How do you prevent duplicate payments for the same billing cycle?
**Answer:** Before recording a payment, `mark_bill_as_paid()` checks `payments.json` for an existing record matching both `bill_id` and `original_due_date`. If found, it raises a `ValueError`.

### 18. Why don't you just add 30 days for monthly or 365 days for yearly renewals?
**Answer:** Adding 30 or 365 days causes due dates to drift over months of 28, 30, or 31 days and fails on leap years. Instead, `calculate_next_due_date()` uses `calendar.monthrange(year, month)[1]` and `preferred_billing_day`.

### 19. How does BillWise handle January 31 and leap-year renewals?
**Answer:** Using `preferred_billing_day=31`, `Jan 31` advances to `min(31, monthrange(year, 2)[1])` -> `Feb 28` (or `Feb 29` in a leap year like 2024). Next month, `min(31, 31)` restores the due date to `Mar 31`. Similarly, `Feb 29, 2024` yearly advances to `Feb 28, 2025` and returns to `Feb 29, 2028`.

### 20. What happens if an overdue recurring bill is marked as paid?
**Answer:** It records one payment for that overdue cycle and advances the due date by one billing cycle (`Monthly` or `Yearly`), rather than silently skipping or auto-paying missed cycles.

### 21. What is the difference between Monthly Recurring Cost and Paid This Month on the Dashboard?
**Answer:** Monthly Recurring Cost is the estimated monthly commitment of all active bills, whereas **Paid This Month** sums only actual completed payments in `payments.json` whose `actual_payment_date` falls in the current calendar month and year.

### 22. How are cancelled subscriptions vs cancellation candidates treated in calculations?
**Answer:** Cancelled subscriptions (`is_active=False`) are excluded from future recurring totals. Subscriptions only flagged as `cancellation_candidate=True` are still active, so they remain included in current totals until actually cancelled.

### 23. If a user deletes a bill, is its payment history lost?
**Answer:** No. `delete_bill()` only removes the record from `bills.json`; past entries in `payments.json` remain permanently available in Payment History.

### 24. How does the Smart Savings Planner work? Does it use AI/ML?
**Answer:** No, it does not use AI or machine learning. It is a deterministic **rule-based recommendation system** (`calculate_cancellation_savings` and `generate_rule_based_insights` in `backend/calculations.py`) that computes exact before-and-after savings and highlights top categories and expensive optional subscriptions.

### 25. What is Pandas, and how is it used here?
**Answer:** Pandas is a Python data analysis library. In `backend/analytics.py` and `app.py`, we convert `Bill` and `PaymentRecord` lists into `pd.DataFrame` tables to group expenses by category, filter payment history, and export CSV files.

### 26. What is Plotly, and why did you choose it?
**Answer:** Plotly is a Python charting library that builds interactive, hoverable charts. We use `plotly.express` and `plotly.graph_objects` for bar charts, donut charts, comparison charts, and payment history trend lines.

### 27. How do you prevent fake data in charts?
**Answer:** All charts read directly from `bills.json` and `payments.json`. When no payments exist, the Payment History Trend chart displays an explicit empty state instead of generating synthetic points.

### 28. How does Load Demo Data avoid overwriting or duplicating user bills?
**Answer:** `load_demo_data()` in `backend/demo_data.py` uses fixed `demo-bill-*` IDs and `is_demo=True`, skipping any demo bill already present and leaving user-created bills untouched. `clear_demo_data()` removes only `is_demo` records.

### 29. Where is exception handling (`try-except`) used?
**Answer:** In `backend/storage.py` (catching `json.JSONDecodeError`, `OSError`, `ValueError`), `backend/bill_manager.py` (input validation), and `app.py` (catching `ValueError` from forms/actions to display clean `st.error` alerts).

### 30. Where are list comprehensions and lambda functions used?
**Answer:** List comprehensions filter active, overdue, upcoming, and essential bills in `reminders.py` and `calculations.py`. Lambda functions define dynamic sort keys in `filter_and_sort_bills()` (`bill_manager.py`).

### 31. How did you test the application?
**Answer:** We wrote 17 automated unit tests using Python's `unittest` in `tests/` (`test_storage.py`, `test_calculations.py`, `test_reminders.py`, `test_bill_manager.py`), using `tempfile.TemporaryDirectory()` so tests never modify real user data.

### 32. What are the limitations and future enhancements of BillWise?
**Answer:** Currently it is single-user local storage without background push notifications and uses INR (`₹`) with Monthly/Yearly cycles. Future enhancements include desktop/email reminders, roommate bill splitting, multi-currency support, and PDF statement exports.
