import pytest

from app.main import app

PUBLIC = {"/api/auth/login", "/api/auth/signup", "/api/auth/logout", "/api/emails", "/api/health"}


def _api_paths():
    for path, methods in app.openapi()["paths"].items():
        if path not in PUBLIC:
            for method in methods:
                yield method, path


async def test_every_other_endpoint_needs_a_session(new_client, send, make_email):
    await send(make_email("m1", body="top secret"))
    checked = 0
    for method, path in _api_paths():  # taken from the app, so a new endpoint is covered too
        url = path.replace("{task_id}", "1").replace("{log_id}", "1")
        answer = await new_client().request(method, url, json={} if method != "get" else None)
        assert answer.status_code == 401, (method, path)
        assert "secret" not in answer.text
        checked += 1
    assert checked >= 6


async def test_intake_key_does_not_open_the_emails(new_client):
    assert (await new_client().get("/api/tasks", headers={"X-API-Key": "test-key"})).status_code == 401


async def test_other_sites_cannot_make_changes(sign_up, send, make_email):
    asha = await sign_up("Asha")
    await send(make_email("m1"))
    answer = await asha.post("/api/tasks/1/take", headers={"Origin": "https://evil.example"})
    assert answer.status_code == 403


@pytest.mark.parametrize("attack", [
    "<script>alert(1)</script>", "<img src=x onerror=alert(1)>", "<a href='javascript:alert(1)'>x</a>",
    "<svg onload=alert(1)>", "<iframe src='javascript:alert(1)'></iframe>", "<p onclick=alert(1)>x</p>",
    "<p style='background:url(javascript:alert(1))'>x</p>", "<a href='data:text/html,<script>alert(1)</script>'>x</a>",
    "<math><mtext><table><mglyph><style><img src=x onerror=alert(1)></style></mglyph></table></mtext></math>",
    "<form action='https://evil.example'><input name=password><button>Go</button></form>", "<meta http-equiv=refresh>",
])
async def test_html_is_cleaned(sign_up, send, make_email, attack):
    asha = await sign_up("Asha")
    id = (await send(make_email("m1", body=f"<p>Hello <b>you</b></p>{attack}"))).json()["task_id"]
    html = (await asha.get(f"/api/tasks/{id}")).json()["emails"][0]["html"].lower()
    assert "<p>hello <b>you</b></p>" in html
    for bad in ("<script", "onerror=", "onload=", "onclick=", "javascript:", "data:", "<iframe", "<img", "<svg",
                "<form", "<input", "<meta", "style="):
        assert bad not in html, html


async def test_plain_text_is_left_exactly_as_sent(sign_up, send, make_email):
    asha = await sign_up("Asha")
    text = "if a < b and c > d:\n  see <jonas@example.com>"
    id = (await send(make_email("m1", body=text))).json()["task_id"]
    email = (await asha.get(f"/api/tasks/{id}")).json()["emails"][0]
    assert (email["text"], email["html"]) == (text, None)
