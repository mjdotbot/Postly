import json

import pytest

from backend.rules import BLOCKED, find_problems
from database.connect import HERE

from .conftest import POST

REFUSED = {
    "phone": "Ring me on +91 98765 43210 after six.",
    "phone with dashes": "Ring me on (555) 010-0199 after six.",
    "card": "My card is 4111 1111 1111 1111, please don't use it.",
    "email": "Write to someone@example.com for details.",
    "links": "See www.a.com www.b.com https://c.com and http://d.com now.",
    "threat": "Listen carefully. I'll kill you!",
    "lookalikes": "This is a site with free p0rn on it.",
    "accents": "This is a site with free pörn on it.",
    "spam": "Read on to get rich quick with my course.",
}
ALLOWED = [
    "I lived in Scunthorpe in 2019, 2020 and 2021, and put spice in everything.",
    "Between 2019 2020 2021 and 2022 we moved four times.",
    "The mountain is 8849 metres high, and the trip cost 125000 rupees in total.",
    "The heat will kill you if you forget your water. The jokes will too.",
    "Two links: https://example.com/post/12345678901234 and www.example.com.",
    "I killed my plants by watering them. I'm dying to hear how you do it.",
]


@pytest.mark.parametrize("body", REFUSED.values(), ids=REFUSED.keys())
def test_posts_that_break_a_rule_are_refused(api, join, body):
    before = api.get("/api/posts").json()["total"]
    answer = api.post("/api/posts", json={**POST, "body": body}, headers=join("nila"))
    assert answer.status_code == 422
    assert "posting rules" in answer.json()["detail"]
    assert api.get("/api/posts").json()["total"] == before


@pytest.mark.parametrize("kind", BLOCKED)
def test_every_blocked_word_is_found_in_any_case(kind):
    for word in BLOCKED[kind]:
        assert kind in find_problems(f"Some words, {word.upper()}! More words.")[0]


@pytest.mark.parametrize("body", ALLOWED)
def test_harmless_posts_get_through(api, join, body):
    assert api.post("/api/posts", json={**POST, "body": body}, headers=join("nila")).status_code == 201


def test_the_title_is_checked_too(api, join):
    title = "Call 555 010 0199 now"
    assert api.post("/api/posts", json={**POST, "title": title}, headers=join("nila")).status_code == 422


def test_a_post_cannot_be_edited_to_break_a_rule(api, join):
    nila = join("nila")
    saved = api.post("/api/posts", json=POST, headers=nila).json()
    address = f"/api/posts/{saved['id']}"
    assert api.put(address, json={**POST, "body": REFUSED["phone"]}, headers=nila).status_code == 422
    assert api.get(address).json() == saved


def test_every_problem_is_named():
    problems = find_problems("Mail someone@example.com or ring 98765 43210.")
    assert problems == ["an email address", "a phone or card number"]


def test_usernames_are_checked(api):
    word = BLOCKED["sexual content"][0]
    new = {"username": f"{word}_fan", "email": "a@example.com", "password": "correct-horse"}
    assert api.post("/api/signup", json=new).status_code == 422


def test_the_sample_posts_follow_the_rules():
    for post in json.loads((HERE / "sample_posts.json").read_text(encoding="utf-8")):
        assert find_problems(f"{post['title']}\n{post['body']}") == []
