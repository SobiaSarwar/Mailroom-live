from datetime import date

from mailroom_live import (
    check_subject,
    count_consent,
    count_emails,
    count_group,
    count_recent,
    next_send,
    read_subscribers,
)


def test_reading_the_file_gives_a_string():
    text = read_subscribers("data/subscribers.csv")
    assert type(text) is str


def test_there_are_24_emails_in_total():
    text = read_subscribers("data/subscribers.csv")
    assert count_emails(text) == 24


def test_daily_drinkers_group_has_8_rows():
    text = read_subscribers("data/subscribers.csv")
    assert count_group(text, "daily-drinkers") == 8


def test_all_24_subscribers_gave_consent():
    text = read_subscribers("data/subscribers.csv")
    assert count_consent(text) == 24


def test_recent_count_includes_someone_who_joined_exactly_30_days_before():
    # Amara joined on 2026-10-21, exactly 30 days before the run date
    text = read_subscribers("data/subscribers.csv")
    assert count_recent(text, date(2026, 11, 20), 30) == 7


def test_next_send_is_the_first_monday_of_the_next_month():
    assert next_send(date(2026, 11, 20)) == date(2026, 12, 7)


def test_next_send_after_december_is_in_january_of_the_next_year():
    assert next_send(date(2026, 12, 7)) == date(2027, 1, 4)


def test_a_short_subject_has_no_problems():
    text = "Subject: The Steep Club opens Monday\nPreview: Hello\n"
    assert check_subject(text) == []


def test_a_subject_of_50_characters_has_no_problems():
    text = "Subject: Your Steep Club box ships on Monday with new teas.\nPreview: Hello\n"
    assert check_subject(text) == []


def test_a_subject_of_51_characters_is_too_long():
    text = "Subject: Your Steep Club box ships on Monday with fresh teas\nPreview: Hello\n"
    assert check_subject(text) == ["too long"]


def test_an_empty_subject_is_empty():
    text = "Subject: \nPreview: Hello\n"
    assert check_subject(text) == ["empty"]


def test_a_subject_of_only_spaces_is_empty():
    text = "Subject:      \nPreview: Hello\n"
    assert check_subject(text) == ["empty"]


def test_no_subject_line_is_missing():
    text = "Preview: Hello\n"
    assert check_subject(text) == ["missing"]


def test_a_lowercase_subject_line_is_missing():
    text = "subject: The Steep Club opens Monday\nPreview: Hello\n"
    assert check_subject(text) == ["missing"]


def test_a_short_subject_with_an_emoji_has_no_problems():
    text = "Subject: The Steep Club opens Monday 🍵\nPreview: Hello\n"
    assert check_subject(text) == []
