import sys

from mailroom_live import count_consent, count_emails, count_group, read_subscribers


def show_subscribers(path: str) -> None:
    text = read_subscribers(path)
    print("subscribers:", count_emails(text))

    groups = []  # each group name, once
    for line in text.splitlines()[1:]:
        group = line.split(",")[3]
        if group not in groups:
            groups.append(group)

    print("groups:", len(groups))
    for group in groups:
        print(group, count_group(text, group))

    print("gave consent:", count_consent(text))


# sys.argv holds the words typed after "python": file name, command, path
if len(sys.argv) > 1 and sys.argv[1] == "subscribers":
    if len(sys.argv) > 2:
        show_subscribers(sys.argv[2])
    else:
        show_subscribers("data/subscribers.csv")
else:
    print("Usage: uv run mailroom.py subscribers [file]")
