"""What may not be posted. The API checks every post before it's saved or changed.

This is a simple check. It will miss some bad posts, and now and then it will refuse a harmless one.
"""
import json
import re
import unicodedata
from pathlib import Path

from fastapi import HTTPException

MAX_LINKS = 3
BLOCKED = json.loads((Path(__file__).parent / "blocked_words.json").read_text(encoding="utf-8"))
LOOKALIKES = str.maketrans("013457@$", "oieastas")  # so "p0rn" is read as "porn"

LINK = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
EMAIL = re.compile(r"[\w.+-]@[\w-]{1,63}\.\w")  # short on purpose: a looser pattern was slow on long, strange text
LONG_NUMBER = re.compile(r"(?<!\w)\+?\(?\d[\d ().-]{8,}\d(?!\w)")
YEAR = re.compile(r"(?:19|20)\d\d")


def simplify(text):
    """Small letters, no accents or apostrophes, one space between words."""
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(letter for letter in text if not unicodedata.combining(letter))
    text = re.sub(r"['’]", "", text).translate(LOOKALIKES)
    return " ".join(re.findall(r"\w+", text))


def find_blocked_words(text):
    """Look for whole words only, so "Scunthorpe" and "spice" are fine."""
    text = simplify(text)
    found = []
    for kind, words in BLOCKED.items():
        for word in words:
            if re.search(rf"\b{word}s?\b", text):
                found.append(f'{kind} ("{word}")')
                break
    return found


def has_phone_or_card_number(text):
    """10 to 19 digits in a row, with or without spaces. A list of years doesn't count."""
    for number in LONG_NUMBER.findall(text):
        groups = re.findall(r"\d+", number)
        if 10 <= len("".join(groups)) <= 19 and not all(YEAR.fullmatch(group) for group in groups):
            return True
    return False


def find_problems(text):
    """Return everything in the text that breaks a rule, in words people understand."""
    problems = find_blocked_words(text)
    links = LINK.findall(text)
    if len(links) > MAX_LINKS:
        problems.append(f"{len(links)} links (the most is {MAX_LINKS})")
    text = LINK.sub(" ", text)  # numbers inside a link aren't phone numbers
    if EMAIL.search(text):
        problems.append("an email address")
    if has_phone_or_card_number(text):
        problems.append("a phone or card number")
    return problems


def check_rules(text):
    """Stop with 422 if the text breaks a rule."""
    problems = find_problems(text)
    if problems:
        raise HTTPException(422, f"This breaks the posting rules. We found: {', '.join(problems)}. Change that and try again.")
