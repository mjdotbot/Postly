"""The protections: limits, safety headers, and files that must stay private."""
import time
from datetime import timedelta

import pytest
from sqlalchemy import select, update

from backend import security
from backend.rules import find_problems
from database.connect import new_session
from database.tables import Post, WrongLogin, now

from .conftest import POST


def log_in(api, username, password):
    return api.post("/api/login", json={"username": username, "password": password})


# --- Guessing passwords ---

@pytest.mark.parametrize("username", ["nila", "nobody"])  # a real name and an unknown one act the same
def test_five_wrong_passwords_pause_logging_in(api, join, username):
    join("nila")
    for _ in range(5):
        assert log_in(api, username, "wrong-horse").status_code == 401
    assert log_in(api, username, "correct-horse").status_code == 429


def test_the_pause_is_only_for_that_username(api, join):
    join("nila")
    join("omar")
    for _ in range(6):
        log_in(api, "nila", "wrong-horse")
    assert log_in(api, "omar", "correct-horse").status_code == 200


def test_the_pause_ends(api, join):
    join("nila")
    for _ in range(6):
        log_in(api, "nila", "wrong-horse")
    with new_session() as db:
        db.execute(update(WrongLogin).values(created_at=now() - timedelta(minutes=16)))
        db.commit()
    assert log_in(api, "nila", "correct-horse").status_code == 200


def test_the_right_password_clears_the_wrong_ones(api, join):
    join("nila")
    for _ in range(2):
        for _ in range(4):
            assert log_in(api, "nila", "wrong-horse").status_code == 401
        assert log_in(api, "nila", "correct-horse").status_code == 200


def test_an_unknown_name_gets_the_same_password_check(api, monkeypatch):
    checked = []
    real = security.password_matches
    monkeypatch.setattr(security, "password_matches", lambda *sent: checked.append(sent) or real(*sent))
    log_in(api, "nobody", "wrong-horse")
    assert len(checked) == 1


# --- Too many posts ---

def test_ten_posts_an_hour(api, join):
    nila = join("nila")
    for _ in range(10):
        assert api.post("/api/posts", json=POST, headers=nila).status_code == 201
    assert api.post("/api/posts", json=POST, headers=nila).status_code == 429
    assert api.post("/api/posts", json=POST, headers=join("omar")).status_code == 201
    with new_session() as db:
        db.scalar(select(Post).where(Post.author.has(username="nila"))).created_at = now() - timedelta(hours=2)
        db.commit()
    assert api.post("/api/posts", json=POST, headers=nila).status_code == 201


# --- What the browser may do ---

@pytest.mark.parametrize("address", ["/", "/js/main.js", "/api/posts", "/api/posts/999999"])
def test_every_answer_has_the_safety_headers(api, address):
    headers = api.get(address).headers
    assert "default-src 'self'" in headers["Content-Security-Policy"]
    assert "unsafe" not in headers["Content-Security-Policy"]
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"


def test_answers_from_the_api_are_never_kept(api):
    assert api.get("/api/posts").headers["Cache-Control"] == "no-store"


def test_other_websites_cannot_read_answers(api):
    answer = api.get("/api/posts", headers={"Origin": "https://bad.example"})
    assert "Access-Control-Allow-Origin" not in answer.headers


def test_the_docs_page_still_works(api):
    answer = api.get("/docs")
    assert answer.status_code == 200
    assert "Content-Security-Policy" not in answer.headers


@pytest.mark.parametrize("address", ["/.env", "/backend/.env", "/../backend/main.py", "/%2e%2e/backend/main.py", "/..%2fdatabase/tables.py", "/.git/config"])
def test_private_files_cannot_be_opened(api, address):
    assert api.get(address).status_code == 404


# --- Tricky text ---

@pytest.mark.parametrize("text", ["a" * 10000, "a." * 5000, "1" * 10000, "1 " * 5000, "a@" * 5000, "www." * 2500])
def test_long_strange_text_is_checked_quickly(text):
    start = time.perf_counter()
    find_problems(text)
    assert time.perf_counter() - start < 0.25


@pytest.mark.parametrize("username", ["аdmin", "ad\u200bmin", "ａdmin", "nila\n", "a" * 10000])  # the first a is Cyrillic
def test_lookalike_and_overlong_usernames_are_refused(api, username):
    answer = api.post("/api/signup", json={"username": username, "email": "a@example.com", "password": "correct-horse"})
    assert answer.status_code == 422
