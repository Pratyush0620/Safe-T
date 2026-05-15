from datetime import datetime, timedelta


def get_period_status(last_period_date: str, cycle_length: int = 28, period_duration: int = 7):
    today = datetime.now().date()
    last_period_start = datetime.strptime(last_period_date, "%Y-%m-%d").date()

    next_period_start = last_period_start + timedelta(days=cycle_length)

    if last_period_start <= today < (last_period_start + timedelta(days=period_duration)):
        return 2  # Red - Actual period
    elif (next_period_start - timedelta(days=3)) <= today < next_period_start:
        return 1  # Yellow - Approaching period
    else:
        return 0  # Green - Safe