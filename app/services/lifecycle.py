from datetime import date

def classify_lifecycle(support_end_date: str | None, today: date | None = None) -> str:
    if not support_end_date:
        return "Unknown"
    try:
        end = date.fromisoformat(support_end_date)
    except ValueError as exc:
        raise ValueError("Support end date must use YYYY-MM-DD.") from exc
    today = today or date.today()
    if end < today:
        return "End of Support Confirmed"
    if (end - today).days <= 180:
        return "Support Ending Soon"
    return "Supported"
