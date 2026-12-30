from .conftest import POST

SPAM = {"reason": "Spam"}


def test_the_admin_sees_a_report_but_not_who_sent_it(api, people):
    admin, nila, _ = people
    assert api.post("/api/posts/1/report", json=SPAM, headers=nila).status_code == 204
    answer = api.get("/api/reports", headers=admin)
    assert [(report["reason"], report["post"]["id"]) for report in answer.json()] == [("Spam", 1)]
    assert "nila" not in answer.text


def test_reports_are_only_for_the_admin(api, people):
    _, nila, _ = people
    for call in [api.get, api.delete]:
        address = "/api/reports" if call == api.get else "/api/reports/1"
        assert call(address).status_code == 401
        assert call(address, headers=nila).status_code == 403


def test_refused_reports(api, people):
    _, nila, omar = people
    address = "/api/posts/1/report"
    assert api.post(address, json=SPAM).status_code == 401
    assert api.post(address, json={"reason": "I'm bored"}, headers=nila).status_code == 422
    assert api.post("/api/posts/999999/report", json=SPAM, headers=nila).status_code == 404
    assert api.post(address, json=SPAM, headers=nila).status_code == 204
    assert api.post(address, json=SPAM, headers=nila).status_code == 409  # only once each
    assert api.post(address, json=SPAM, headers=omar).status_code == 204


def test_dismissing_a_report_keeps_the_post(api, people):
    admin, nila, _ = people
    api.post("/api/posts/1/report", json=SPAM, headers=nila)
    report = api.get("/api/reports", headers=admin).json()[0]
    assert api.delete(f"/api/reports/{report['id']}", headers=admin).status_code == 204
    assert api.get("/api/reports", headers=admin).json() == []
    assert api.get("/api/posts/1").status_code == 200


def test_the_admin_can_delete_any_post_and_its_reports(api, people):
    admin, nila, omar = people
    post = api.post("/api/posts", json=POST, headers=omar).json()
    api.post(f"/api/posts/{post['id']}/report", json=SPAM, headers=nila)
    assert api.delete(f"/api/posts/{post['id']}", headers=admin).status_code == 204
    assert api.get("/api/reports", headers=admin).json() == []


def test_the_admin_cannot_rewrite_other_peoples_posts(api, people):
    admin, nila, _ = people
    post = api.post("/api/posts", json=POST, headers=nila).json()
    assert api.put(f"/api/posts/{post['id']}", json=POST, headers=admin).status_code == 403
