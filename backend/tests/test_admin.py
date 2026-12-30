"""Nobody becomes the admin through the website."""
import pytest

from backend.choose_admin import choose_admin


def test_signing_up_never_makes_an_admin(api):
    for name in ["first", "second"]:
        new = {"username": name, "email": f"{name}@example.com", "password": "correct-horse", "is_admin": True}
        answer = api.post("/api/signup", json=new)
        assert answer.json()["is_admin"] is False
        header = {"Authorization": f"Bearer {answer.json()['token']}"}
        assert api.get("/api/reports", headers=header).status_code == 403


def test_choosing_the_admin(api, join):
    nila = join("nila")
    assert "only admin" in choose_admin("nila")
    assert api.get("/api/reports", headers=nila).status_code == 200
    login = api.post("/api/login", json={"username": "nila", "password": "correct-horse"})
    assert login.json()["is_admin"] is True
    choose_admin("nila")  # choosing the same person again changes nothing
    assert api.get("/api/reports", headers=nila).status_code == 200


def test_there_is_only_one_admin(api, people):
    boss, nila, _ = people
    choose_admin("nila")
    assert api.get("/api/reports", headers=boss).status_code == 403
    assert api.get("/api/reports", headers=nila).status_code == 200


@pytest.mark.parametrize("name", ["nobody", "mira", ""])  # mira is a sample writer
def test_the_admin_must_have_signed_up(api, people, name):
    assert "Nothing was changed" in choose_admin(name)
    assert api.get("/api/reports", headers=people[0]).status_code == 200


@pytest.mark.parametrize("address", ["/admin", "/admin/", "/api/admin", "/login/admin", "/database/postly3.db", "/backend/choose_admin.py"])
def test_there_is_nothing_at_admin_addresses(api, address):
    assert api.get(address).status_code == 404
