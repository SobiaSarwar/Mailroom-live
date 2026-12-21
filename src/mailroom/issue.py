import os


def links_in(line: str) -> list[str]:
    # the address of every [text](http://...) or [text](https://...) in the line
    links: list[str] = []
    for piece in line.split("](")[1:]:  # each piece starts where an address starts
        if piece.startswith("http://") or piece.startswith("https://"):
            links.append(piece.split(")")[0])
    return links


class Issue:
    def __init__(self, text: str, name: str = "") -> None:
        self.name: str = name  # the file name without .md, like "issue-01"; part of each email's key
        self.lines: list[str] = text.splitlines()  # the checks need line numbers

        # None means the header line is missing; "" means it is there but empty
        self.subject: str | None = None
        if len(self.lines) > 0 and self.lines[0].startswith("Subject:"):
            self.subject = self.lines[0][len("Subject:"):].strip()

        self.preview: str | None = None
        if len(self.lines) > 1 and self.lines[1].startswith("Preview:"):
            self.preview = self.lines[1][len("Preview:"):].strip()

        self.body: str = "\n".join(self.lines[2:])  # after the two header lines

        self.links: list[str] = []
        for line in self.lines:
            self.links = self.links + links_in(line)

    def personalize(self, first_name: str) -> "Issue":
        # a new Issue for one reader; this one keeps its {{first_name}}
        text = "\n".join(self.lines)
        return Issue(text.replace("{{first_name}}", first_name), self.name)


def read_issue(path: str) -> Issue:
    with open(path, encoding="utf-8") as file:
        contents: str = file.read()
    name = os.path.basename(path).removesuffix(".md")  # "issues/issue-01.md" becomes "issue-01"
    return Issue(contents, name)
