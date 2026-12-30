import pytest
from sqlalchemy.exc import IntegrityError

from database.connect import new_session, set_up_database
from database.tables import Post

from .conftest import POST


# --- Writing ---

def test_write_a_post(api, join):
    answer = api.post("/api/posts", json=POST, headers=join("nila"))
    assert answer.status_code == 201
    saved = answer.json()
    assert saved["title"] == POST["title"]
    assert saved["author"] == {"username": "nila"}
    assert saved["updated_at"] is None
    assert api.get(f"/api/posts/{saved['id']}").json() == saved


def test_writing_needs_a_login(api):
    before = api.get("/api/posts").json()["total"]
    assert api.post("/api/posts", json=POST).status_code == 401
    assert api.get("/api/posts").json()["total"] == before


@pytest.mark.parametrize("field, value", [
    ("title", ""), ("title", "     "), ("title", "a" * 101),
    ("body", "too short"), ("body", "a" * 10001),
    ("topic", "Gossip"), ("picture", "dragon"), ("colour", "beige"),
])
def test_bad_posts_are_refused(api, join, field, value):
    answer = api.post("/api/posts", json={**POST, field: value}, headers=join("nila"))
    assert answer.status_code == 422
    assert answer.json()["detail"][0]["loc"] == ["body", field]


def test_missing_title_is_refused(api, join):
    post = {name: value for name, value in POST.items() if name != "title"}
    assert api.post("/api/posts", json=post, headers=join("nila")).status_code == 422


def test_extra_spaces_are_trimmed(api, join):
    answer = api.post("/api/posts", json={**POST, "title": "  Hello  "}, headers=join("nila"))
    assert answer.json()["title"] == "Hello"


def test_any_language_and_emoji(api, join):
    title = "नमस्ते, こんにちは 🎈"
    saved = api.post("/api/posts", json={**POST, "title": title}, headers=join("nila")).json()
    assert api.get(f"/api/posts/{saved['id']}").json()["title"] == title


def test_you_cannot_post_as_someone_else(api, join):
    theirs = {**POST, "author": "omar", "author_id": 1}
    saved = api.post("/api/posts", json=theirs, headers=join("nila")).json()
    assert saved["author"]["username"] == "nila"


# --- Reading and searching ---

def test_missing_post(api):
    answer = api.get("/api/posts/999999")
    assert answer.status_code == 404
    assert "no post" in answer.json()["detail"]


def test_post_number_must_be_a_number(api):
    assert api.get("/api/posts/hello").status_code == 422


def test_newest_post_comes_first(api, join):
    saved = api.post("/api/posts", json=POST, headers=join("nila")).json()
    assert api.get("/api/posts").json()["posts"][0] == saved


def test_pages(api, join):
    nila = join("nila")
    for number in range(10):
        api.post("/api/posts", json={**POST, "title": f"Post {number}"}, headers=nila)
    first = api.get("/api/posts?author=nila").json()
    second = api.get("/api/posts?author=nila&page=2").json()
    assert (first["total"], first["pages"]) == (10, 2)
    assert (len(first["posts"]), len(second["posts"])) == (9, 1)
    assert second["posts"][0]["title"] == "Post 0"


def test_page_zero_is_refused(api):
    assert api.get("/api/posts?page=0").status_code == 422


def test_search_title_and_body_in_any_case(api, join):
    nila = join("nila")
    api.post("/api/posts", json={**POST, "title": "Zanzibar"}, headers=nila)
    api.post("/api/posts", json={**POST, "body": "We sailed on to zanzibar at dawn."}, headers=nila)
    assert api.get("/api/posts?search=ZANZIBAR").json()["total"] == 2


def test_search_treats_percent_as_a_plain_character(api, join):
    api.post("/api/posts", json={**POST, "title": "100% wool"}, headers=join("nila"))
    found = api.get("/api/posts", params={"search": "0% w"}).json()
    assert found["total"] == 1
    assert api.get("/api/posts", params={"search": "%_%"}).json()["total"] == 0


def test_search_is_safe_from_sql_injection(api):
    attack = "'; DROP TABLE posts; --"
    assert api.get("/api/posts", params={"search": attack}).json()["total"] == 0
    assert api.get("/api/posts").json()["total"] > 0


def test_filter_by_topic(api):
    posts = api.get("/api/posts?topic=Food").json()["posts"]
    assert posts and all(post["topic"] == "Food" for post in posts)
    assert api.get("/api/posts?topic=Gossip").status_code == 422


# --- Editing and deleting ---

def test_edit_your_own_post(api, join):
    nila = join("nila")
    saved = api.post("/api/posts", json=POST, headers=nila).json()
    answer = api.put(f"/api/posts/{saved['id']}", json={**POST, "title": "A better title"}, headers=nila)
    assert answer.status_code == 200
    assert answer.json()["title"] == "A better title"
    assert answer.json()["updated_at"] is not None


def test_delete_your_own_post(api, join):
    nila = join("nila")
    saved = api.post("/api/posts", json=POST, headers=nila).json()
    assert api.delete(f"/api/posts/{saved['id']}", headers=nila).status_code == 204
    assert api.get(f"/api/posts/{saved['id']}").status_code == 404


def test_you_cannot_touch_other_peoples_posts(api, join):
    saved = api.post("/api/posts", json=POST, headers=join("nila")).json()
    address, omar = f"/api/posts/{saved['id']}", join("omar")
    assert api.put(address, json={**POST, "title": "Mine now"}, headers=omar).status_code == 403
    assert api.delete(address, headers=omar).status_code == 403
    assert api.get(address).json() == saved


def test_editing_and_deleting_need_a_login(api):
    assert api.put("/api/posts/1", json=POST).status_code == 401
    assert api.delete("/api/posts/1").status_code == 401


def test_editing_a_missing_post(api, join):
    assert api.put("/api/posts/999999", json=POST, headers=join("nila")).status_code == 404


# --- The database and the website ---

def test_foreign_key_refuses_a_post_without_a_real_author(api):
    with new_session() as db:
        db.add(Post(**POST, author_id=999999))
        with pytest.raises(IntegrityError):
            db.commit()


def test_sample_posts_are_added_only_once(api):
    before = api.get("/api/posts").json()["total"]
    set_up_database()
    assert api.get("/api/posts").json()["total"] == before > 0


def test_answers_never_contain_a_password_hash(api, join):
    join("nila")
    assert "password" not in api.get("/api/posts").text


def test_the_website_opens_but_other_files_do_not(api):
    assert "Postly" in api.get("/").text
    assert api.get("/../backend/main.py").status_code == 404
    assert api.get("/%2e%2e/database/postly3.db").status_code == 404
