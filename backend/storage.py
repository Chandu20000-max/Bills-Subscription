"""JSON storage utilities for BillWise.

Handles safe reading, atomic writing, missing file creation, and
corrupted file backup and recovery using UTF-8 encoding.
"""

from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import tempfile
from typing import Any

from backend.models import AppSettings, Bill, PaymentRecord


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"


def get_data_dir(data_dir: Path | str | None = None) -> Path:
    """Resolve and ensure the data directory exists."""
    target_dir = Path(data_dir) if data_dir is not None else DEFAULT_DATA_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    return target_dir


def _backup_corrupted_file(file_path: Path) -> Path:
    """Save a copy of a corrupted JSON file before overwriting it."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup_path = file_path.with_name(f"{file_path.name}.corrupted.{timestamp}.bak")
    shutil.copy2(file_path, backup_path)
    return backup_path


def save_json_data(file_path: Path, data: Any) -> None:
    """Write JSON data atomically using UTF-8 encoding."""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        dir=str(file_path.parent),
        prefix=f".{file_path.stem}_",
        suffix=".tmp",
    )
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, file_path)
    except Exception:
        if temp_path.exists():
            temp_path.unlink(missing_ok=True)
        raise


def load_json_data(file_path: Path, default_data: Any) -> Any:
    """Load JSON data safely, recovering from missing, empty, or corrupted files."""
    file_path.parent.mkdir(parents=True, exist_ok=True)

    if not file_path.exists():
        save_json_data(file_path, default_data)
        return default_data

    try:
        raw_text = file_path.read_text(encoding="utf-8").strip()
        if not raw_text:
            save_json_data(file_path, default_data)
            return default_data

        parsed = json.loads(raw_text)
        if not isinstance(parsed, type(default_data)):
            _backup_corrupted_file(file_path)
            save_json_data(file_path, default_data)
            return default_data
        return parsed
    except (json.JSONDecodeError, OSError, ValueError):
        if file_path.exists() and file_path.stat().st_size > 0:
            _backup_corrupted_file(file_path)
        save_json_data(file_path, default_data)
        return default_data


def load_bills(data_dir: Path | str | None = None) -> list[Bill]:
    """Load all bills from bills.json as Bill objects."""
    bills_path = get_data_dir(data_dir) / "bills.json"
    raw_items = load_json_data(bills_path, [])
    bills: list[Bill] = []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        try:
            bills.append(Bill.from_dict(item))
        except (KeyError, TypeError, ValueError):
            continue
    return bills


def save_bills(bills: list[Bill], data_dir: Path | str | None = None) -> None:
    """Persist a list of Bill objects to bills.json."""
    bills_path = get_data_dir(data_dir) / "bills.json"
    serialized = [bill.to_dict() for bill in bills]
    save_json_data(bills_path, serialized)


def load_payments(data_dir: Path | str | None = None) -> list[PaymentRecord]:
    """Load all payment records from payments.json."""
    payments_path = get_data_dir(data_dir) / "payments.json"
    raw_items = load_json_data(payments_path, [])
    payments: list[PaymentRecord] = []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        try:
            payments.append(PaymentRecord.from_dict(item))
        except (KeyError, TypeError, ValueError):
            continue
    return payments


def save_payments(
    payments: list[PaymentRecord], data_dir: Path | str | None = None
) -> None:
    """Persist a list of PaymentRecord objects to payments.json."""
    payments_path = get_data_dir(data_dir) / "payments.json"
    serialized = [payment.to_dict() for payment in payments]
    save_json_data(payments_path, serialized)


def load_settings(data_dir: Path | str | None = None) -> AppSettings:
    """Load application settings from settings.json."""
    settings_path = get_data_dir(data_dir) / "settings.json"
    raw_settings = load_json_data(settings_path, AppSettings().to_dict())
    try:
        return AppSettings.from_dict(raw_settings)
    except (TypeError, ValueError):
        defaults = AppSettings()
        save_json_data(settings_path, defaults.to_dict())
        return defaults


def save_settings(
    settings: AppSettings, data_dir: Path | str | None = None
) -> None:
    """Save application settings to settings.json."""
    settings_path = get_data_dir(data_dir) / "settings.json"
    save_json_data(settings_path, settings.to_dict())


def export_full_backup_json(data_dir: Path | str | None = None) -> str:
    """Serialize bills, payments, and settings into a single JSON backup string."""
    payload = {
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "bills": [bill.to_dict() for bill in load_bills(data_dir)],
        "payments": [payment.to_dict() for payment in load_payments(data_dir)],
        "settings": load_settings(data_dir).to_dict(),
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)
