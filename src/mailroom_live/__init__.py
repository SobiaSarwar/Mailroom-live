def main() -> None:
    print("Hello from mailroom-live!")


def read_subscribers(path: str) -> str:
    with open(path) as file:
        contents: str = file.read()
    return contents


def count_emails(text: str) -> int:
    lines = text.splitlines()
    return len(lines) - 1  # the first line is the header


def count_group(text: str, group: str) -> int:
    count = 0
    for line in text.splitlines()[1:]:  # [1:] skips the header
        fields = line.split(",")
        if fields[3] == group:  # group is the 4th column
            count = count + 1
    return count


def count_consent(text: str) -> int:
    count = 0
    for line in text.splitlines()[1:]:  # [1:] skips the header
        fields = line.split(",")
        if fields[5] != "":  # consent is the 6th column; empty means no consent
            count = count + 1
    return count
