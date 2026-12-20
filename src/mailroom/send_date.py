from datetime import date, timedelta


def next_send(run_date: date) -> date:
    # the first Monday of the month after run_date's month
    if run_date.month == 12:
        first = date(run_date.year + 1, 1, 1)
    else:
        first = date(run_date.year, run_date.month + 1, 1)
    days_to_monday = (7 - first.weekday()) % 7  # Monday is weekday 0
    return first + timedelta(days=days_to_monday)
