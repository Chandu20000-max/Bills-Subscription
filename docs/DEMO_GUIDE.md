# BillWise Live Demonstration Guide (5 Minutes)

Follow this step-by-step sequence during the live hackathon evaluation.

---

## 5-Minute Demo Sequence

1. **Launch the Application (0:00 – 0:20)**
   - Run `run.bat` or execute `.venv\Scripts\python.exe -m streamlit run app.py`.
   - Open `http://localhost:8501` in the browser.
   - Point out the dark fintech theme, sidebar branding (`BillWise` — *Track Smart. Pay on Time. Save More.*), and today's date.

2. **Load Sample Data (0:20 – 0:45)**
   - Go to **Settings** -> click **Load Demo Data** (or click **Load Demo Data** from the empty Dashboard).
   - Explain that 8 sample bills are generated dynamically relative to today's date (overdue, due today, due tomorrow, 7-day boundary, yearly plan, and cancellation candidates) without duplicating on repeat clicks.

3. **Explain Dashboard Statistics (0:45 – 1:20)**
   - Return to **Dashboard**.
   - Walk through the summary cards: Monthly Recurring, Yearly Recurring, Active Subscriptions, Due in Next 7 Days, Overdue Bills, Paid This Month, and Potential Yearly Savings.
   - Hover over the Plotly **Category Bar Chart** and **Expense Donut Chart** to show interactive tooltips.

4. **Add a New Subscription (1:20 – 1:55)**
   - Click **Add New Bill** (Quick Action or sidebar).
   - Enter e.g. `Canva Pro`, `499`, Category `Software`, Due Date `tomorrow`, Frequency `Monthly`, Classification `Optional`.
   - Click **Save Bill / Subscription** and point out the validation & instant confirmation.

5. **Show the Saved JSON Record (1:55 – 2:15)**
   - Open `data/bills.json` in VS Code to show the newly added UTF-8 JSON object with its `uuid`, `preferred_billing_day`, and timestamps.

6. **Display Upcoming and Overdue Payments (2:15 – 2:45)**
   - Open **Upcoming Payments**.
   - Highlight the color-coded sections: **Overdue** (Red), **Due in the Next 7 Days** (Orange), and **Scheduled** (Blue), plus natural-language alerts (`"Your Netflix (Demo) payment is due tomorrow."`).

7. **Mark a Bill as Paid (2:45 – 3:10)**
   - Click **Mark as Paid** on an overdue or due-today bill right inside **Upcoming Payments**.

8. **Show the Updated Renewal Date (3:10 – 3:25)**
   - Open **Manage Bills** and show that the paid bill's due date automatically advanced by one calendar month (preserving `preferred_billing_day`).

9. **Display Payment History (3:25 – 3:45)**
   - Open **Payment History** to show the permanently recorded payment, total paid metric, month/category filters, and CSV export button.

10. **Open Expense Analytics (3:45 – 4:10)**
    - Open **Expense Analytics** and briefly scroll through the 7 views: category bar, donut, monthly vs yearly comparison, individual yearly cost, top 5 expensive, essential vs optional split, and the actual payment history trend chart.

11. **Mark a Cancellation Candidate & Show Yearly Savings (4:10 – 4:40)**
    - Open **Savings Planner**.
    - Toggle a subscription checkbox (e.g., `Canva Pro` or `Spotify`) and show the **Before vs After Spending** chart, **Potential Yearly Savings**, and dynamic **Rule-Based Recommendations**.

12. **Explain the Python Backend (4:40 – 5:00)**
    - Briefly show VS Code folder structure: `app.py` (UI) separated from `backend/` (`models.py`, `storage.py`, `bill_manager.py`, `reminders.py`, `calculations.py`, `analytics.py`) and `tests/` passing `unittest`.

---

## Troubleshooting Common Issues

| Issue | Fix |
| :--- | :--- |
| **`streamlit` is not recognized** | Always run via `.venv\Scripts\python.exe -m streamlit run app.py` instead of global `streamlit`. |
| **Virtual environment missing** | Run `python -m venv .venv` and `.venv\Scripts\python.exe -m pip install -r requirements.txt`. |
| **Port 8501 already in use** | Close previous terminal or run `.venv\Scripts\python.exe -m streamlit run app.py --server.port 8502`. |
| **Corrupted JSON file during demo** | Do not worry—`backend/storage.py` automatically backs up corrupted JSON to `*.corrupted.<timestamp>.bak` and recovers cleanly. |
| **Charts look empty** | Load Demo Data from **Settings** or add at least one active bill; Payment History Trend requires at least one recorded payment. |
