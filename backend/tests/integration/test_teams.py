"""Two teams use the same app and never see each other's emails."""
import pytest_asyncio

from app.core.database import SessionFactory
from app.core.exceptions import Conflict
from app.services import team_service


@pytest_asyncio.fixture
async def other_key():
    async with SessionFactory() as db:
        return (await team_service.add_team(db, "Support", "5678"))[1]


async def test_the_code_and_the_key_decide_the_team(other_key, sign_up, send, make_email):
    asha, sam = await sign_up("Asha"), await sign_up("Sam", "5678")
    await send(make_email("m1", subject="For the default team"))
    answer = await send(make_email("m1", subject="For support"), other_key)
    assert answer.status_code == 201  # the same id in another team is another email
    for person, subject in ((asha, "For the default team"), (sam, "For support")):
        for params in ({"view": "all"}, {"view": "all", "q": "for"}):
            items = (await person.get("/api/tasks", params=params)).json()["items"]
            assert [t["subject"] for t in items] == [subject]
    assert (await sam.get("/api/auth/me")).json()["team"] == "Support"
    assert [u["name"] for u in (await sam.get("/api/users")).json()] == ["Sam"]


async def test_another_teams_task_does_not_exist_for_you(other_key, sign_up, send, make_email):
    asha, sam = await sign_up("Asha"), await sign_up("Sam", "5678")
    id = (await send(make_email("m1"))).json()["task_id"]
    change = {"version": 1, "status": "done"}
    assert (await sam.get(f"/api/tasks/{id}")).status_code == 404
    assert (await sam.post(f"/api/tasks/{id}/take")).status_code == 404
    assert (await sam.patch(f"/api/tasks/{id}", json=change)).status_code == 404
    given = await asha.patch(f"/api/tasks/{id}", json={"version": 1, "assignee_id": sam.user_id})
    assert given.status_code == 422


async def test_a_reply_never_joins_another_teams_conversation(other_key, send, make_email, sql):
    await send(make_email("m1"))
    await send(make_email("m2", "m1", 1), other_key)
    assert (await sql("SELECT count(DISTINCT team_id), count(*) FROM tasks"))[0] == (2, 2)


async def test_a_code_belongs_to_one_team(other_key):
    async with SessionFactory() as db:
        for name, code in (("Third", "5678"), ("Support", "9999")):
            try:
                await team_service.add_team(db, name, code)
            except Conflict:
                continue
            raise AssertionError("accepted twice")


async def test_changing_the_default_code_in_the_settings_takes_effect(new_client):
    async with SessionFactory() as db:
        for code, status in (("changed", 403), ("test-code", 201)):
            await team_service.ensure_default_team(db, "Default team", code, "test-key")
            answer = await new_client().post("/api/auth/signup", json={
                "name": "A", "email": f"{code}@team.test", "password": "correct horse", "team_code": "test-code"})
            assert answer.status_code == status
