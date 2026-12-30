from datetime import timedelta

import pytest
from sqlalchemy import select

from database.connect import new_session
from database.tables import Login, User, now

from .conftest import POST

NILA = {"username": "nila", "password": "correct-horse"}
NEW = {**NILA, "email": "nila@example.com"}  # signing up needs an email too


def test_sign_up_gives_a_token(api):
    answer = api.post("/api/signup", json=NEW)
    assert answer.status_code == 201
    assert answer.json()["username"] == "nila"
    assert len(answer.json()["token"]) > 30


def test_username_can_only_be_used_once(api, join):
    join("nila")
    answer = api.post("/api/signup", json={**NEW, "email": "other@example.com"})
    assert answer.status_code == 409


def test_email_can_only_be_used_once(api, join):
    join("nila")
    answer = api.post("/api/signup", json={**NEW, "username": "nila2", "email": "NILA@Example.com"})
    assert answer.status_code == 409


@pytest.mark.parametrize("email", ["", "nila", "nila@", "@example.com", "nila@example", "a b@example.com"])
def test_bad_emails_are_refused(api, email):
    answer = api.post("/api/signup", json={**NEW, "email": email})
    assert answer.status_code == 422
    assert answer.json()["detail"][0]["loc"] == ["body", "email"]


def test_signing_up_needs_an_email(api):
    assert api.post("/api/signup", json=NILA).status_code == 422


def test_email_is_never_in_an_answer(api, join):
    signed_up = api.post("/api/signup", json=NEW)
    header = {"Authorization": f"Bearer {signed_up.json()['token']}"}
    written = api.post("/api/posts", json=POST, headers=header)
    for answer in [signed_up, written, api.get("/api/posts"), api.post("/api/login", json=NILA)]:
        assert answer.status_code < 300
        assert "@example.com" not in answer.text


@pytest.mark.parametrize("username", ["ab", "a" * 21, "Nila", "nila k", "nila!", ""])
def test_bad_usernames_are_refused(api, username):
    assert api.post("/api/signup", json={**NEW, "username": username}).status_code == 422


def test_short_password_is_refused(api):
    answer = api.post("/api/signup", json={**NEW, "password": "short"})
    assert answer.status_code == 422
    assert answer.json()["detail"][0]["loc"] == ["body", "password"]


def test_password_is_never_stored(api, join):
    join("nila")
    with new_session() as db:
        saved = db.scalar(select(User).where(User.username == "nila"))
    assert "correct-horse" not in saved.password_hash


def test_same_password_gets_different_hashes(api, join):
    join("nila")
    join("omar")
    with new_session() as db:
        people = db.scalars(select(User).where(User.username.in_(["nila", "omar"]))).all()
    assert people[0].password_hash != people[1].password_hash


def test_log_in(api, join):
    join("nila")
    answer = api.post("/api/login", json=NILA)
    assert answer.status_code == 200
    header = {"Authorization": f"Bearer {answer.json()['token']}"}
    assert api.post("/api/posts", json=POST, headers=header).status_code == 201


def test_wrong_password_and_unknown_name_get_the_same_answer(api, join):
    join("nila")
    wrong = api.post("/api/login", json={**NILA, "password": "wrong-horse"})
    unknown = api.post("/api/login", json={**NILA, "username": "nobody"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_nobody_can_log_in_as_a_sample_writer(api):
    writer = api.get("/api/posts").json()["posts"][0]["author"]["username"]
    for password in ["", "no password"]:
        assert api.post("/api/login", json={"username": writer, "password": password}).status_code == 401


def test_log_out_stops_the_token(api, join):
    nila = join("nila")
    assert api.post("/api/logout", headers=nila).status_code == 204
    assert api.post("/api/posts", json=POST, headers=nila).status_code == 401


def test_logging_out_needs_a_login(api):
    assert api.post("/api/logout").status_code == 401


def test_made_up_token_is_refused(api):
    header = {"Authorization": "Bearer made-up"}
    assert api.post("/api/posts", json=POST, headers=header).status_code == 401


def test_login_runs_out(api, join):
    nila = join("nila")
    with new_session() as db:
        db.scalar(select(Login)).expires_at = now() - timedelta(minutes=1)
        db.commit()
    assert api.post("/api/posts", json=POST, headers=nila).status_code == 401
