from datetime import datetime, timedelta, timezone

FAILURE_THRESHOLD = 3


def service_status(previous: str, failures: int, healthy: bool, elapsed_ms: int):
    if healthy:
        return ("Degraded" if elapsed_ms >= 1000 else "Operational"), 0
    failures += 1
    if previous == "Unavailable" or failures >= FAILURE_THRESHOLD:
        return "Unavailable", failures
    return "Degraded", failures


def current_status(status: str, checked: datetime | None, now: datetime, interval: int) -> str:
    if checked and checked.tzinfo is None:
        checked = checked.replace(tzinfo=timezone.utc)
    stale_before = now - timedelta(seconds=2 * interval + 30)
    return status if checked and checked >= stale_before else "Unknown"
