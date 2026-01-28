import datetime as dt
from typing import Any

from .sheets import SheetsClient, today_iso


SHEETS = SheetsClient()


def _normalize_kind(kind: str | None) -> str:
    if not kind:
        return "expense"
    value = kind.strip().lower()
    if value in {"despesa", "gasto", "saida", "expense"}:
        return "expense"
    if value in {"receita", "ganho", "entrada", "income"}:
        return "income"
    return value


def record_transaction(
    amount: float,
    kind: str,
    description: str,
    category: str | None = None,
    currency: str = "BRL",
    date: str | None = None,
    source: str | None = None,
    user_id: str | None = None,
    raw_text: str | None = None,
    receipt_url: str | None = None,
    receipt_text: str | None = None,
) -> dict:
    """Append a transaction row to Google Sheets."""
    normalized_kind = _normalize_kind(kind)
    row = {
        "date": date or today_iso(),
        "type": normalized_kind,
        "amount": amount,
        "currency": currency,
        "category": category or "",
        "description": description,
        "source": source or "",
        "user_id": user_id or "",
        "raw_text": raw_text or "",
        "receipt_url": receipt_url or "",
        "receipt_text": receipt_text or "",
        "created_at": dt.datetime.utcnow().isoformat(),
    }
    SHEETS.append_transaction(row)
    return {"ok": True, "saved": row}


def query_transactions(
    query: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    kind: str | None = None,
    user_id: str | None = None,
    limit: int = 200,
) -> dict:
    """Query transactions and return a summary."""
    rows = SHEETS.read_transactions()
    normalized_kind = _normalize_kind(kind) if kind else None

    def in_date_range(item: dict) -> bool:
        if not start_date and not end_date:
            return True
        item_date = item.get("date")
        if not item_date:
            return False
        if start_date and item_date < start_date:
            return False
        if end_date and item_date > end_date:
            return False
        return True

    filtered: list[dict] = []
    for item in rows:
        if user_id and str(item.get("user_id")) != str(user_id):
            continue
        if normalized_kind and item.get("type") != normalized_kind:
            continue
        if query:
            hay = " ".join(
                str(item.get(k, "")) for k in ["category", "description", "raw_text"]
            ).lower()
            if query.lower() not in hay:
                continue
        if not in_date_range(item):
            continue
        filtered.append(item)

    total_income = 0.0
    total_expense = 0.0
    for item in filtered:
        try:
            amount = float(item.get("amount", 0))
        except (TypeError, ValueError):
            amount = 0.0
        if item.get("type") == "income":
            total_income += amount
        else:
            total_expense += amount

    summary = {
        "count": len(filtered),
        "total_income": total_income,
        "total_expense": total_expense,
        "balance": total_income - total_expense,
        "items": filtered[:limit],
    }
    return summary


def record_receipt(
    receipt_text: str,
    amount: float | None = None,
    date: str | None = None,
    merchant: str | None = None,
    user_id: str | None = None,
    raw_text: str | None = None,
) -> dict[str, Any]:
    """Record a receipt as an expense (agent can override fields)."""
    description = merchant or "nota fiscal"
    return record_transaction(
        amount=amount or 0.0,
        kind="expense",
        description=description,
        category="nota fiscal",
        date=date,
        user_id=user_id,
        raw_text=raw_text,
        receipt_text=receipt_text,
    )
