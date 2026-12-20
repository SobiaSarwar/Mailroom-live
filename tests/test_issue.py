from mailroom.issue import read_issue


def test_the_first_issue_has_one_link() -> None:
    issue = read_issue("issues/issue-01.md")
    assert issue.links == ["https://kettlebird.example/steep-club"]


def test_personalize_fills_in_the_name_and_leaves_the_unsubscribe_url() -> None:
    issue = read_issue("issues/issue-01.md")
    personal = issue.personalize("Ayesha")
    assert "Hi Ayesha," in personal.body
    assert "{{first_name}}" not in personal.body
    assert "{{unsubscribe_url}}" in personal.body


def test_personalizing_for_two_readers_gives_each_their_own_name() -> None:
    issue = read_issue("issues/issue-01.md")
    for_ayesha = issue.personalize("Ayesha")
    for_tom = issue.personalize("Tom")
    assert "Hi Ayesha," in for_ayesha.body
    assert "Hi Tom," in for_tom.body
