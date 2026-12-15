# AI-assisted implementation: checked against the JRBA pricing examples and tests.
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

OPEN_HOUR = 6
CLOSE_HOUR = 22
MAX_HOURS = 3
PEAK_FROM = 18
PEAK_MULTIPLIER = 1.25
WEEKEND_EXTRA = 100
GST_PERCENT = 18


def is_peak(hour):
    """Return True when the hour begins at or after 18:00."""
    return hour >= PEAK_FROM


def is_weekend(play_date):
    """Return True when play_date (YYYY-MM-DD) is Saturday or Sunday."""
    return date.fromisoformat(play_date).weekday() >= 5


def hourly_rate(price_per_hour, play_date, hour):
    """Return the whole-rupee rate for one hour."""
    rate = int(price_per_hour * PEAK_MULTIPLIER) if is_peak(hour) else price_per_hour
    if is_weekend(play_date):
        rate += WEEKEND_EXTRA
    return rate


def check_slot(start_hour, hours):
    """Return a validation message, or None when the booking fits opening hours."""
    if not isinstance(start_hour, int) or isinstance(start_hour, bool):
        return "Start hour must be an integer"
    if not isinstance(hours, int) or isinstance(hours, bool) or hours < 1 or hours > MAX_HOURS:
        return "A booking must be 1 to 3 hours"
    if start_hour < OPEN_HOUR:
        return "Arena opens at 06:00"
    if start_hour > 21 or start_hour + hours > CLOSE_HOUR:
        return "Arena closes at 22:00"
    return None


def quote(price_per_hour, play_date, start_hour, hours):
    """Return per-hour lines and the subtotal, GST and grand total."""
    problem = check_slot(start_hour, hours)
    if problem:
        raise ValueError(problem)
    lines = []
    subtotal = 0
    for hour in range(start_hour, start_hour + hours):
        rate = hourly_rate(price_per_hour, play_date, hour)
        lines.append({"hour": hour, "rate": rate})
        subtotal += rate
    gst = int((Decimal(subtotal) * Decimal(GST_PERCENT) / Decimal(100)).quantize(
        Decimal("1"), rounding=ROUND_HALF_UP
    ))
    return {"lines": lines, "subtotal": subtotal, "gst": gst, "total": subtotal + gst}
