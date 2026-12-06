from datetime import date

from mailroom_live import (
    count_consent,
    count_emails,
    count_group,
    count_recent,
    next_send,
    read_subscribers,
)

text = read_subscribers("data/subscribers.csv")

# 1. Reading the file gives a string.
assert type(text) is str

# 2. There are 24 emails in total.
assert count_emails(text) == 24

# 3. The daily-drinkers group has 8 rows.
assert count_group(text, "daily-drinkers") == 8

# 4. All 24 subscribers gave consent.
assert count_consent(text) == 24

# 5. With the run date 2026-11-20, 7 subscribers joined in the last 30 days.
#    Amara joined on 2026-10-21, exactly 30 days before, and counts.
assert count_recent(text, date(2026, 11, 20), 30) == 7

# 6. The next send is the first Monday of the next month.
assert next_send(date(2026, 11, 20)) == date(2026, 12, 7)
assert next_send(date(2026, 12, 7)) == date(2027, 1, 4)

print("All checks passed")
