from mailroom_live import count_consent, count_emails, count_group, read_subscribers

text = read_subscribers("data/subscribers.csv")

# 1. Reading the file gives a string.
assert type(text) is str

# 2. There are 24 emails in total.
assert count_emails(text) == 24

# 3. The daily-drinkers group has 8 rows.
assert count_group(text, "daily-drinkers") == 8

# 4. All 24 subscribers gave consent.
assert count_consent(text) == 24

print("All checks passed")
