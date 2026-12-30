import asyncio
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

TODAY = datetime.now(ZoneInfo("Asia/Kolkata")).date()


def entry(minutes=45, days_ago=0, note="Replaced the cable"):
    return {"work_date": str(TODAY - timedelta(days=days_ago)), "minutes": minutes, "note": note}


@pytest.fixture
def held_task(send, make_email):
    async def _held(person, id="m1", **changes) -> int:
        task = (await send(make_email(id, **changes))).json()["task_id"]
        assert (await person.post(f"/api/tasks/{task}/take")).status_code == 200
        return task
    return _held


async def test_time_per_task_and_per_day(sign_up, held_task, sql):
    asha, ravi = await sign_up("Asha"), await sign_up("Ravi")
    one, two = await held_task(asha, "a", subject="Printer"), await held_task(asha, "b", subject="Invoice")
    for task, data in ((one, entry(45)), (two, entry(30)), (one, entry(60, 1))):
        assert (await asha.post(f"/api/tasks/{task}/time-logs", json=data)).status_code == 201
    seen_by_ravi = (await ravi.get(f"/api/tasks/{one}/time-logs")).json()
    assert seen_by_ravi["total_minutes"] == 105 and seen_by_ravi["items"][0]["user_name"] == "Asha"
    days = (await asha.get("/api/time-logs/mine")).json()["days"]
    assert [(d["work_date"], d["total_minutes"]) for d in days] == [
        (str(day), total) for day, total in await sql(
            "SELECT work_date, sum(minutes) FROM time_logs GROUP BY 1 ORDER BY 1 DESC")]
    assert [d["total_minutes"] for d in days] == [75, 60]
    assert (await ravi.get("/api/time-logs/mine")).json() == {"days": []}


async def test_only_the_tasks_person_logs_and_only_the_author_changes(sign_up, held_task):
    asha, ravi = await sign_up("Asha"), await sign_up("Ravi")
    task = await held_task(asha)
    assert (await ravi.post(f"/api/tasks/{task}/time-logs", json=entry())).status_code == 403
    log = (await asha.post(f"/api/tasks/{task}/time-logs", json=entry())).json()["id"]
    assert (await ravi.patch(f"/api/time-logs/{log}", json={"minutes": 1})).status_code == 404
    assert (await ravi.delete(f"/api/time-logs/{log}")).status_code == 404
    # Asha's entry stays hers, and stays editable, after the task is given to Ravi and done
    version = (await asha.get(f"/api/tasks/{task}")).json()["version"]
    await asha.patch(f"/api/tasks/{task}", json={"version": version, "assignee_id": ravi.user_id, "status": "done"})
    assert (await asha.patch(f"/api/time-logs/{log}", json={"minutes": 50})).json()["minutes"] == 50
    assert (await asha.delete(f"/api/time-logs/{log}")).status_code == 204
    assert (await asha.get(f"/api/tasks/{task}/time-logs")).json() == {"total_minutes": 0, "items": []}


@pytest.mark.parametrize("data", [
    entry(0), entry(-5), entry(1441), entry(1.5), entry(days_ago=-1), entry(note="x" * 501), entry() | {"work_date": "30/12"},
])
async def test_bad_entries_are_refused(sign_up, held_task, data):
    asha = await sign_up("Asha")
    task = await held_task(asha)
    assert (await asha.post(f"/api/tasks/{task}/time-logs", json=data)).status_code == 422
    assert (await asha.get(f"/api/tasks/{task}/time-logs")).json()["items"] == []


async def test_a_day_never_has_more_than_24_hours_even_at_once(sign_up, held_task, sql):
    asha = await sign_up("Asha")
    tasks = [await held_task(asha, f"t{n}") for n in range(6)]
    answers = await asyncio.gather(*(asha.post(f"/api/tasks/{t}/time-logs", json=entry(400)) for t in tasks))
    assert sorted(a.status_code for a in answers) == [201] * 3 + [422] * 3
    assert await sql("SELECT sum(minutes) FROM time_logs") == [(1200,)]


async def test_time_survives_when_two_tasks_are_joined(sign_up, held_task, send, make_email):
    asha = await sign_up("Asha")
    first, last = await held_task(asha, "m1"), await held_task(asha, "m3", reply_to="m2", minute=9)
    for task in (first, last):
        await asha.post(f"/api/tasks/{task}/time-logs", json=entry(20))
    await send(make_email("m2", "m1", 5))
    assert (await asha.get(f"/api/tasks/{last}/time-logs")).json()["total_minutes"] == 40


async def test_logging_time_does_not_get_in_the_way_of_other_changes(sign_up, held_task):
    asha = await sign_up("Asha")
    task = await held_task(asha)
    version = (await asha.get(f"/api/tasks/{task}")).json()["version"]
    await asha.post(f"/api/tasks/{task}/time-logs", json=entry())
    assert (await asha.patch(f"/api/tasks/{task}", json={"version": version, "status": "done"})).status_code == 200


async def test_another_team_cannot_see_time(sign_up, held_task):
    from app.core.database import SessionFactory
    from app.services import team_service
    async with SessionFactory() as db:
        await team_service.add_team(db, "Support", "5678")
    asha, sam = await sign_up("Asha"), await sign_up("Sam", "5678")
    task = await held_task(asha)
    assert (await sam.get(f"/api/tasks/{task}/time-logs")).status_code == 404
    assert (await sam.post(f"/api/tasks/{task}/time-logs", json=entry())).status_code == 404
