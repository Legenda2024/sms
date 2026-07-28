import re

DIGIT_GROUP_RE = re.compile(r"\d{4,8}")


def redact_sensitive(text: str) -> str:
    return DIGIT_GROUP_RE.sub("****", text)
