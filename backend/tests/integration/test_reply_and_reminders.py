import asyncio
import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.core.database import SessionFactory
from app.services import reminder_service


def soon(**delta) -> str:
    return (datetime.now(UTC) + timedelta(**delta)).isoformat()


async def remind() -> int:
    async with SessionFactory() as db:
        return await reminder_service.remind(db)


@pytest.fixture
def due_task(send, make_email):
    """A task that the person has, with a due date."""
    async def _due(person, id="m1", **delta) -> int:
        task = (await send(make_email(id))).json()["task_id"]
        version = (await person.post(f"/api/tasks/{task}/take")).json()["version"]
        answer = await person.patch(f"/api/tasks/{task}", json={"version": version, "due_at": soon(**delta)})
        assert answer.status_code == 200, answer.text
        return task
    return _due


async def test_reply_shows_in_the_conversation_and_the_answer_joins_it(sign_up, send, make_email):
    asha = await sign_up("Asha")
    task = (await send(make_email("m1", sent_at=soon(days=2)))).json()["task_id"]  # a clock that is ahead
    reply = await asha.post(f"/api/tasks/{task}/reply", json={"id": str(uuid.uuid4()), "body": "<b>Try</b> now"})
    assert reply.status_code == 201
    await send(make_email("m3", reply.json()["id"], body="It works", sent_at=soon(days=3)))
    emails = (await asha.get(f"/api/tasks/{task}")).json()["emails"]
    assert [e["text"] for e in emails] == ["It does not print.", "<b>Try</b> now", "It works"]
    assert emails[1]["from_address"] == "Asha <asha@team.test>" and emails[1]["author_id"] == asha.user_id


async def test_send_pressed_many_times_saves_one_reply(sign_up, send, make_email, sql):
    asha, ravi = await sign_up("Asha"), await sign_up("Ravi")
    task = (await send(make_email("m1"))).json()["task_id"]
    body = {"id": str(uuid.uuid4()), "body": "On my way"}
    answers = await asyncio.gather(*(asha.post(f"/api/tasks/{task}/reply", json=body) for _ in range(10)))
    assert sorted(a.status_code for a in answers) == [200] * 9 + [201]
    assert (await sql("SELECT count(*) FROM emails"))[0][0] == 2
    # The same id with other text, or from someone else, is not taken for the same reply
    assert (await asha.post(f"/api/tasks/{task}/reply", json=body | {"body": "Other"})).status_code == 409
    assert (await ravi.post(f"/api/tasks/{task}/reply", json=body)).status_code == 409


async def test_own_reply_to_a_done_task_is_not_a_new_reply(sign_up, send, make_email):
    asha = await sign_up("Asha")
    task = (await send(make_email("m1"))).json()["task_id"]
    await asha.patch(f"/api/tasks/{task}", json={"version": 1, "status": "done"})
    await asha.post(f"/api/tasks/{task}/reply", json={"id": str(uuid.uuid4()), "body": "Fixed"})
    now = (await asha.get(f"/api/tasks/{task}")).json()
    assert (now["status"], now["has_new_reply"], now["email_count"]) == ("done", False, 2)


@pytest.mark.parametrize("body", [{"id": "x", "body": "a"}, {"id": str(uuid.uuid4()), "body": "  "}, {"body": "a"}])
async def test_bad_replies_are_refused(sign_up, send, make_email, body):
    asha = await sign_up("Asha")
    await send(make_email("m1"))
    assert (await asha.post("/api/tasks/1/reply", json=body)).status_code == 422
    assert (await asha.post("/api/tasks/99/reply", json={"id": str(uuid.uuid4()), "body": "a"})).status_code == 404


async def test_the_person_is_reminded_once_even_by_many_processes(sign_up, due_task):
    asha, ravi = await sign_up("Asha"), await sign_up("Ravi")
    task = await due_task(asha, hours=23)
    await due_task(asha, "later", hours=25)
    assert sum(await asyncio.gather(*(remind() for _ in range(8)))) == 1
    reminders = (await asha.get("/api/notifications")).json()
    assert [r["task_id"] for r in reminders] == [task]
    assert (await ravi.get("/api/notifications")).json() == []
    url = f"/api/notifications/{reminders[0]['id']}/seen"
    assert (await ravi.post(url)).status_code == 404
    assert (await asha.post(url)).status_code == 204
    assert await remind() == 0 and (await asha.get("/api/notifications")).json() == []


@pytest.mark.parametrize("change", [{"status": "done"}, {"assignee_id": None}, {"due_at": None}, {"due_at": "later"}])
async def test_a_reminder_goes_away_when_it_no_longer_applies(sign_up, due_task, change):
    asha = await sign_up("Asha")
    task = await due_task(asha, hours=1)
    await remind()
    if change.get("due_at"):
        change = {"due_at": soon(days=5)}
    version = (await asha.get(f"/api/tasks/{task}")).json()["version"]
    assert (await asha.patch(f"/api/tasks/{task}", json={"version": version, **change})).status_code == 200
    assert await remind() == 0 and (await asha.get("/api/notifications")).json() == []


async def test_the_new_person_is_reminded_too(sign_up, due_task):
    asha, ravi = await sign_up("Asha"), await sign_up("Ravi")
    task = await due_task(asha, hours=1)
    await remind()
    version = (await asha.get(f"/api/tasks/{task}")).json()["version"]
    await asha.patch(f"/api/tasks/{task}", json={"version": version, "assignee_id": ravi.user_id})
    assert await remind() == 1 and len((await ravi.get("/api/notifications")).json()) == 1


@pytest.mark.parametrize("due_at", [soon(minutes=-5), "2099-01-01T10:00:00", "soon"])
async def test_bad_due_dates_are_refused(sign_up, send, make_email, due_at):
    asha = await sign_up("Asha")
    await send(make_email("m1"))
    assert (await asha.patch("/api/tasks/1", json={"version": 1, "due_at": due_at})).status_code == 422


async def test_joined_tasks_keep_the_earlier_due_date(sign_up, due_task, send, make_email, sql):
    asha = await sign_up("Asha")
    first = await due_task(asha, "m1", days=9)
    last = (await send(make_email("m3", "m2", 9))).json()["task_id"]
    earlier = soon(days=3)
    await asha.patch(f"/api/tasks/{last}", json={"version": 1, "due_at": earlier})
    await send(make_email("m2", "m1", 5))
    kept = (await asha.get(f"/api/tasks/{first}")).json()["due_at"]
    assert datetime.fromisoformat(kept) == datetime.fromisoformat(earlier)
