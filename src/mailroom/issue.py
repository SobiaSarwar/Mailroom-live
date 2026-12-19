def read_issue(path: str) -> str:
    with open(path, encoding="utf-8") as file:
        contents: str = file.read()
    return contents
