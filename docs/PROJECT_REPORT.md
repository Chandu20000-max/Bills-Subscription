# Project Report: BillWise — Subscription and Bills Reminder

- **Project ID:** PY-026
- **Project Title:** Subscription and Bills Reminder
- **Application Brand:** BillWise (*Track Smart. Pay on Time. Save More.*)
- **Domain:** Finance & Campus Services
- **Batch:** B-17
- **Academic Year:** 2026–27
- **Hackathon Date:** December 9, 2026

---

## 1. Problem Statement

Students and everyday users manage multiple recurring digital subscriptions (OTT platforms, music streaming, cloud storage, mobile recharges, software) alongside essential utility and living expenses (hostel rent, electricity, water, internet). Tracking scattered due dates manually leads to late fees, forgotten renewals, and poor visibility into total monthly and annualized spending.

**BillWise** solves this with a clean, offline-first Python web dashboard that centralizes bill tracking, highlights upcoming and overdue dues, automates recurring renewal date math, visualizes category spending, and identifies rule-based savings opportunities.

---

## 2. System Architecture

```mermaid
flowchart TD
    U["User (Browser at localhost:8501)"] --> UI["Streamlit Frontend (app.py + assets/styles.css)"]
    UI --> BM["Bill Manager (backend/bill_manager.py)"]
    UI --> REM["Reminder Engine (backend/reminders.py)"]
    UI --> CALC["Financial Calculations & Insights (backend/calculations.py)"]
    UI --> ANA["Analytics & Charts (backend/analytics.py)"]
    UI --> DEMO["Demo Data Manager (backend/demo_data.py)"]

    BM --> MOD["Data Models (backend/models.py)"]
    REM --> MOD
    CALC --> MOD
    ANA --> PD["Pandas & Plotly"]
    BM --> STO["JSON Storage Engine (backend/storage.py)"]
    DEMO --> STO

    STO --> F1["data/bills.json"]
    STO --> F2["data/payments.json"]
    STO --> F3["data/settings.json"]
```

---

## 3. Application Workflow

```mermaid
flowchart LR
    A["Open BillWise"] --> B["Load JSON Data (bills, payments, settings)"]
    B --> C["Classify Due Dates vs Local Date"]
    C --> D["Render Dashboard KPIs, Charts & 7-Day Alerts"]
    D --> E{"User Action"}
    E -->|Add / Edit Bill| F["Validate Inputs & Save Atomically to bills.json"]
    E -->|Mark as Paid| G["Log Payment in payments.json & Advance Next Due Date"]
    E -->|Flag Cancel / Planner| H["Compute Before-vs-After Yearly Savings"]
    F --> D
    G --> D
    H --> D
```

---

## 4. Python Concepts Demonstrated

| Concept | Where Used | Explanation |
| :--- | :--- | :--- |
| **Variables & Data Types** | `backend/models.py`, `backend/calculations.py` | Strings, floats, ints, booleans, ISO date strings |
| **Lists & Dictionaries** | `backend/calculations.py`, `backend/demo_data.py` | Category grouping maps, `DEMO_BILL_SPECS`, filtered lists |
| **Conditional Statements** | `backend/reminders.py`, `backend/bill_manager.py` | Status classification (`Overdue`, `Due Today`, `Upcoming`), validation |
| **For Loops** | `backend/bill_manager.py`, `app.py` | Iterating over bills, rendering cards, sidebar navigation |
| **Functions & Return Values** | All `backend/*.py` modules | Modular pure functions returning tuples, dicts, lists, and objects |
| **Classes & Objects (OOP)** | `backend/models.py` (`Bill`, `PaymentRecord`, `AppSettings`) | Dataclasses with methods like `monthly_equivalent()`, `yearly_equivalent()`, `to_dict()`, `from_dict()` |
| **List Comprehensions** | `backend/reminders.py`, `backend/calculations.py` | Filtering active, overdue, upcoming, and essential/optional bills |
| **Lambda Functions** | `backend/bill_manager.py`, `backend/reminders.py`, `backend/calculations.py` | Dynamic `sorted(..., key=lambda b: ...)` sorting keys |
| **Exception Handling (`try-except`)** | `backend/storage.py`, `app.py` | Recovering from corrupted JSON files and catching validation `ValueError` |
| **File Handling & `pathlib`/`os`** | `backend/storage.py` | Relative path resolution, `os.replace` atomic writes, `.bak` backups |
| **JSON Serialization / Deserialization** | `backend/storage.py` | `json.dump()` and `json.loads()` with UTF-8 encoding |
| **Date & Time (`datetime`, `calendar`)** | `backend/bill_manager.py`, `backend/reminders.py` | `calendar.monthrange` for Jan 31 & leap-year renewal calculation |
| **UUID Generation (`uuid`)** | `backend/models.py` | Unique IDs for every bill and payment record |
| **Automated Unit Testing (`unittest`)** | `tests/test_*.py` | Isolated temp-directory tests for storage, math, reminders, and renewals |

---

## 5. Financial & Renewal Logic Highlights

- **Monthly Equivalent:** `amount` for Monthly bills; `round(amount / 12, 2)` for Yearly bills.
- **Yearly Equivalent:** `round(amount * 12, 2)` for Monthly bills; `amount` for Yearly bills.
- **Calendar-Accurate Renewal:** Uses `preferred_billing_day` and `calendar.monthrange(year, month)[1]` so `Jan 31` becomes `Feb 28` (or `Feb 29` in a leap year) and returns to `Mar 31` the following month.
- **Cancellation Exclusion:** Inactive/cancelled subscriptions (`is_active=False`) are excluded from recurring totals, while active cancellation candidates (`cancellation_candidate=True`) remain included in current totals until actually cancelled.
- **Actual vs Estimated Cash Flow:** Dashboard separates recurring monthly commitments from actual cash payments logged in `payments.json` during the current calendar month.
