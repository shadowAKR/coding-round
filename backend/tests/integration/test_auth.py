import asyncio

import pytest

NEW = {"name": "Asha", "email": "Asha@Team.test", "password": "correct horse", "team_code": "test-code"}


async def test_sign_up_signs_in_and_login_works_later(new_client):
    first, second = new_client(), new_client()
    assert (await first.post("/api/auth/signup", json=NEW)).status_code == 201
    assert (await first.get("/api/auth/me")).json()["name"] == "Asha"
    login = {"email": "asha@team.test ", "password": "correct horse"}
    answer = await second.post("/api/auth/login", json=login)
    assert answer.status_code == 200
    assert "httponly" in answer.headers["set-cookie"].lower()
    assert (await second.get("/api/auth/me")).status_code == 200


@pytest.mark.parametrize("change, status", [
    ({"team_code": "guess"}, 403), ({"password": "short"}, 422), ({"email": "nope"}, 422), ({"name": "  "}, 422),
])
async def test_refused_sign_up_creates_no_account(new_client, sql, change, status):
    client = new_client()
    assert (await client.post("/api/auth/signup", json=NEW | change)).status_code == status
    assert (await sql("SELECT count(*) FROM users"))[0][0] == 0
    assert (await client.get("/api/auth/me")).status_code == 401


async def test_missing_team_code_is_refused(new_client):
    body = {k: v for k, v in NEW.items() if k != "team_code"}
    assert (await new_client().post("/api/auth/signup", json=body)).status_code == 422


async def test_same_email_signing_up_twice_at_once_makes_one_account(new_client, sql):
    answers = await asyncio.gather(*(new_client().post("/api/auth/signup", json=NEW) for _ in range(5)))
    assert sorted(a.status_code for a in answers) == [201, 409, 409, 409, 409]
    assert (await sql("SELECT count(*) FROM users"))[0][0] == 1


async def test_wrong_password_and_logout(new_client, sign_up):
    asha = await sign_up("Asha")
    wrong = {"email": "asha@team.test", "password": "wrong"}
    assert (await new_client().post("/api/auth/login", json=wrong)).status_code == 401
    token = dict(asha.cookies)
    assert (await asha.post("/api/auth/logout")).status_code == 204
    # The session is gone on the server, not only in the browser
    stolen = new_client()
    stolen.cookies.update(token)
    assert (await stolen.get("/api/auth/me")).status_code == 401


async def test_errors_name_the_field_and_never_repeat_the_password(new_client):
    answer = await new_client().post("/api/auth/signup", json=NEW | {"email": "nope", "password": "secret"})
    assert answer.json()["errors"] == [
        {"field": "email", "message": "Enter a valid email address."},
        {"field": "password", "message": "Use 8 to 200 characters for the password."},
    ]
    assert "secret" not in answer.text
