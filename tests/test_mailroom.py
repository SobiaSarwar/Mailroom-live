from datetime import date

from mailroom.checks import check_issue, check_subject
from mailroom.issue import Issue, read_issue
from mailroom.send_date import next_send
from mailroom.subscribers import (
    Subscriber,
    count_consent,
    count_emails,
    count_group,
    count_recent,
    read_subscribers,
)


def test_reading_the_file_gives_subscriber_objects() -> None:
    subscribers = read_subscribers("data/subscribers.csv").subscribers
    assert type(subscribers[0]) is Subscriber


def test_there_are_24_emails_in_total() -> None:
    subscribers = read_subscribers("data/subscribers.csv").subscribers
    assert count_emails(subscribers) == 24


def test_daily_drinkers_group_has_8_rows() -> None:
    subscribers = read_subscribers("data/subscribers.csv").subscribers
    assert count_group(subscribers, "daily-drinkers") == 8


def test_all_24_subscribers_gave_consent() -> None:
    subscribers = read_subscribers("data/subscribers.csv").subscribers
    assert count_consent(subscribers) == 24


def test_recent_count_includes_someone_who_joined_exactly_30_days_before() -> None:
    # Amara joined on 2026-10-21, exactly 30 days before the run date
    subscribers = read_subscribers("data/subscribers.csv").subscribers
    assert count_recent(subscribers, date(2026, 11, 20), 30) == 7


def test_recent_count_with_the_run_date_as_a_real_date() -> None:
    subscribers = read_subscribers("data/subscribers.csv").subscribers
    assert count_recent(subscribers, date(2026, 11, 20), 30) == 7


def test_next_send_is_the_first_monday_of_the_next_month() -> None:
    assert next_send(date(2026, 11, 20)) == date(2026, 12, 7)


def test_next_send_after_december_is_in_january_of_the_next_year() -> None:
    assert next_send(date(2026, 12, 7)) == date(2027, 1, 4)


def test_a_short_subject_has_no_problems() -> None:
    text = "Subject: The Steep Club opens Monday\nPreview: Hello\n"
    assert check_subject(Issue(text)) == []


def test_a_subject_of_50_characters_has_no_problems() -> None:
    text = "Subject: Your Steep Club box ships on Monday with new teas.\nPreview: Hello\n"
    assert check_subject(Issue(text)) == []


def test_a_subject_of_51_characters_is_too_long() -> None:
    text = "Subject: Your Steep Club box ships on Monday with fresh teas\nPreview: Hello\n"
    assert check_subject(Issue(text)) == ["too long"]


def test_an_empty_subject_is_empty() -> None:
    text = "Subject: \nPreview: Hello\n"
    assert check_subject(Issue(text)) == ["empty"]


def test_a_subject_of_only_spaces_is_empty() -> None:
    text = "Subject:      \nPreview: Hello\n"
    assert check_subject(Issue(text)) == ["empty"]


def test_no_subject_line_is_missing() -> None:
    text = "Preview: Hello\n"
    assert check_subject(Issue(text)) == ["missing"]


def test_a_lowercase_subject_line_is_missing() -> None:
    text = "subject: The Steep Club opens Monday\nPreview: Hello\n"
    assert check_subject(Issue(text)) == ["missing"]


def test_a_short_subject_with_an_emoji_has_no_problems() -> None:
    text = "Subject: The Steep Club opens Monday 🍵\nPreview: Hello\n"
    assert check_subject(Issue(text)) == []


def test_a_subject_that_looks_like_50_but_len_counts_51_is_too_long() -> None:
    # this emoji looks like 1 character, but len() counts 2 (thumb + skin tone)
    text = "Subject: 👍🏽" + "a" * 49 + "\nPreview: Hello\n"
    assert check_subject(Issue(text)) == ["too long"]



# --- check_issue: every rule, each problem with its line number ---

GOOD_ISSUE = "\n".join([
    "Subject: The Steep Club opens Monday",  # line 1
    "Preview: Hello",  # line 2
    "",  # line 3
    "Hi {{first_name}},",  # line 4
    "",  # line 5
    "[Join The Steep Club](https://kettlebird.example/steep-club)",  # line 6
    "",  # line 7
    "Steep well,",  # line 8
    "The Kettlebird Tea team",  # line 9
    "",  # line 10
    "You're getting this because you joined the waitlist.",  # line 11
    "Kettlebird Tea | Unsubscribe: {{unsubscribe_url}}",  # line 12
])


def test_the_real_first_issue_has_no_problems() -> None:
    assert check_issue(read_issue("issues/issue-01.md")) == []


def test_a_good_issue_has_no_problems() -> None:
    assert check_issue(Issue(GOOD_ISSUE)) == []


def test_a_preview_of_91_characters_is_one_problem() -> None:
    preview = "Preview: " + "a" * 91
    text = GOOD_ISSUE.replace("Preview: Hello", preview)
    assert check_issue(Issue(text)) == ["line 2: preview too long"]


def test_a_preview_of_90_characters_has_no_problems() -> None:
    preview = "Preview: " + "a" * 90
    text = GOOD_ISSUE.replace("Preview: Hello", preview)
    assert check_issue(Issue(text)) == []


def test_a_preview_that_is_the_subject_is_one_problem() -> None:
    text = GOOD_ISSUE.replace("Preview: Hello", "Preview: The Steep Club opens Monday")
    assert check_issue(Issue(text)) == ["line 2: preview repeats the subject"]


def test_a_preview_that_is_the_subject_in_other_capitals_is_one_problem() -> None:
    text = GOOD_ISSUE.replace("Preview: Hello", "Preview: the steep club opens monday")
    assert check_issue(Issue(text)) == ["line 2: preview repeats the subject"]


def test_a_preview_that_starts_with_the_subject_and_adds_more_has_no_problems() -> None:
    preview = "Preview: The Steep Club opens Monday. Your first box is free."
    text = GOOD_ISSUE.replace("Preview: Hello", preview)
    assert check_issue(Issue(text)) == []


def test_a_preview_with_the_subject_in_the_middle_has_no_problems() -> None:
    preview = "Preview: Big news: The Steep Club opens Monday!"
    text = GOOD_ISSUE.replace("Preview: Hello", preview)
    assert check_issue(Issue(text)) == []


def test_a_preview_that_shares_a_few_words_with_the_subject_has_no_problems() -> None:
    preview = "Preview: The Steep Club has a new tea box"
    text = GOOD_ISSUE.replace("Preview: Hello", preview)
    assert check_issue(Issue(text)) == []


def test_an_empty_subject_and_an_empty_preview_is_only_the_subject_problem() -> None:
    # "" matches "", but the subject rule already reports it
    text = GOOD_ISSUE.replace("Subject: The Steep Club opens Monday", "Subject:")
    text = text.replace("Preview: Hello", "Preview:")
    assert check_issue(Issue(text)) == ["line 1: subject empty"]


def test_no_subject_line_is_only_the_subject_problem() -> None:
    text = GOOD_ISSUE.replace("Subject: The Steep Club opens Monday", "Title: The Steep Club opens Monday")
    text = text.replace("Preview: Hello", "Preview: The Steep Club opens Monday")
    assert check_issue(Issue(text)) == ["line 1: subject missing"]


def test_no_first_name_in_the_body_is_one_problem() -> None:
    text = GOOD_ISSUE.replace("Hi {{first_name}},", "Hi there,")
    assert check_issue(Issue(text)) == ["line 1: no {{first_name}} greeting"]


def test_two_links_is_one_problem_at_the_second_link() -> None:
    second = "[Read more](https://kettlebird.example/more)"
    text = GOOD_ISSUE.replace("\nSteep well,", "\n" + second + "\nSteep well,")
    assert check_issue(Issue(text)) == ["line 8: too many links"]


def test_a_link_starting_http_still_counts_as_a_link() -> None:
    second = "[Read more](http://kettlebird.example/more)"
    text = GOOD_ISSUE.replace("\nSteep well,", "\n" + second + "\nSteep well,")
    assert check_issue(Issue(text)) == [
        "line 8: too many links",
        "line 8: link must start with https://",
    ]


def test_the_only_link_starting_http_is_one_problem() -> None:
    text = GOOD_ISSUE.replace(
        "https://kettlebird.example/steep-club", "http://kettlebird.example/steep-club"
    )
    assert check_issue(Issue(text)) == ["line 6: link must start with https://"]


def test_no_footer_and_no_greeting_are_two_problems() -> None:
    lines = GOOD_ISSUE.splitlines()[:9]  # lines 1 to 9: no footer
    text = "\n".join(lines).replace("Hi {{first_name}},", "Hi there,")
    assert check_issue(Issue(text)) == [
        "line 1: no {{first_name}} greeting",
        "line 9: footer missing",
    ]


def test_no_link_at_all_is_one_problem() -> None:
    link = "[Join The Steep Club](https://kettlebird.example/steep-club)"
    text = GOOD_ISSUE.replace(link, "Join us")
    assert check_issue(Issue(text)) == ["line 1: no link"]
