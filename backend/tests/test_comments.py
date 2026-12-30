from datetime import timedelta

import pytest
from sqlalchemy import select, update

from database.connect import new_session
from database.tables import Comment, now

from .conftest import POST

HELLO = {"body": "What a lovely post."}


@pytest.fixture
def place(api, people):
    """The address of the comments on a new post by nila."""
    post = api.post("/api/posts", json=POST, headers=people[1]).json()
    return f"/api/posts/{post['id']}/comments"


def test_write_and_read_comments(api, people, place):
    _, nila, omar = people
    first = api.post(place, json=HELLO, headers=omar)
    assert first.status_code == 201
    assert first.json()["author"] == {"username": "omar"}
    second = api.post(place, json={"body": "  Thank you!  "}, headers=nila)
    assert second.json()["body"] == "Thank you!"
    assert api.get(place).json() == [second.json(), first.json()]  # newest first, no login needed


def test_comments_stay_with_their_own_post(api, people, place):
    api.post(place, json=HELLO, headers=people[1])
    assert HELLO["body"] not in api.get("/api/posts/1/comments").text


def test_commenting_needs_a_login(api, place):
    assert api.post(place, json=HELLO).status_code == 401


def test_missing_post_or_comment(api, people):
    assert api.get("/api/posts/999999/comments").status_code == 404
    assert api.post("/api/posts/999999/comments", json=HELLO, headers=people[1]).status_code == 404
    assert api.delete("/api/comments/999999", headers=people[1]).status_code == 404


@pytest.mark.parametrize("body", ["", "   ", "a", "a" * 1001, "Ring me on 98765 43210", "free crypto for you", "Write to me@example.com"])
def test_refused_comments(api, people, place, body):
    assert api.post(place, json={"body": body}, headers=people[1]).status_code == 422
    assert api.get(place).json() == []


def test_who_can_delete_a_comment(api, people, place):
    boss, nila, omar = people
    ids = [api.post(place, json=HELLO, headers=omar).json()["id"] for _ in range(2)]
    assert api.delete(f"/api/comments/{ids[0]}").status_code == 401
    assert api.delete(f"/api/comments/{ids[0]}", headers=nila).status_code == 403  # not even the post's writer
    assert api.delete(f"/api/comments/{ids[0]}", headers=omar).status_code == 204
    assert api.delete(f"/api/comments/{ids[1]}", headers=boss).status_code == 204
    assert api.get(place).json() == []


def test_deleting_a_post_deletes_its_comments(api, people, place):
    api.post(place, json=HELLO, headers=people[2])
    assert api.delete(place.removesuffix("/comments"), headers=people[1]).status_code == 204
    with new_session() as db:
        assert db.scalar(select(Comment).where(Comment.body == HELLO["body"])) is None


def test_thirty_comments_an_hour(api, people, place):
    _, nila, omar = people
    for _ in range(30):
        assert api.post(place, json=HELLO, headers=nila).status_code == 201
    assert api.post(place, json=HELLO, headers=nila).status_code == 429
    assert api.post(place, json=HELLO, headers=omar).status_code == 201
    with new_session() as db:
        db.execute(update(Comment).values(created_at=now() - timedelta(hours=2)))
        db.commit()
    assert api.post(place, json=HELLO, headers=nila).status_code == 201


def test_the_sample_posts_have_comments(api):
    assert [comment["author"]["username"] for comment in api.get("/api/posts/1/comments").json()] == ["theo", "june"]
