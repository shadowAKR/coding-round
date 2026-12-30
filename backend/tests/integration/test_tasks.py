import asyncio

import pytest


@pytest.fixture
def new_task(send, make_email):
    async def _new(id="m1", **changes) -> int:
        return (await send(make_email(id, **changes))).json()["task_id"]
    return _new


async def subjects(client, **params):
    answer = await client.get("/api/tasks", params=params)
    assert answer.status_code == 200, answer.text
    return [t["subject"] for t in answer.json()["items"]]


async def test_normal_day(sign_up, send, make_email, new_task):
    asha, ravi = await sign_up("Asha"), await sign_up("Ravi")
    id = await new_task()
    await send(make_email("m2", "m1", 5, body="I restarted it, same error."))
    task = (await asha.get(f"/api/tasks/{id}")).json()
    assert [e["text"] for e in task["emails"]] == ["It does not print.", "I restarted it, same error."]
    assert (await asha.post(f"/api/tasks/{id}/take")).json()["assignee_name"] == "Asha"
    assert await subjects(asha, view="mine") == ["Printer is broken"]
    assert await subjects(ravi, view="mine") == await subjects(ravi, view="unassigned") == []

    task = (await asha.get(f"/api/tasks/{id}")).json()
    given = await asha.patch(f"/api/tasks/{id}", json={"version": task["version"], "assignee_id": ravi.user_id})
    done = await ravi.patch(f"/api/tasks/{id}", json={"version": given.json()["version"], "status": "done"})
    assert (done.json()["status"], done.json()["assignee_name"]) == ("done", "Ravi")
    assert await subjects(asha, view="open") == [] and await subjects(asha, view="done") == ["Printer is broken"]
    kinds = [(e["kind"], e["actor_name"]) for e in (await asha.get(f"/api/tasks/{id}")).json()["events"]]
    assert kinds[:3] == [("done", "Ravi"), ("assigned", "Asha"), ("taken", "Asha")]


async def test_twenty_people_take_at_once_one_wins(sign_up, new_task, sql):
    people = await asyncio.gather(*(sign_up(f"P{n}") for n in range(20)))
    for n in range(5):
        id = await new_task(f"t{n}")
        answers = await asyncio.gather(*(p.post(f"/api/tasks/{id}/take") for p in people))
        winners = [a.json()["assignee_name"] for a in answers if a.status_code == 200]
        losers = [a.json()["detail"] for a in answers if a.status_code == 409]
        assert len(winners) == 1 and losers == [f"{winners[0]} already took this task."] * 19
    assert (await sql("SELECT count(*) FROM task_events WHERE kind = 'taken'"))[0][0] == 5


async def test_edits_with_the_same_version_one_saved_the_rest_told(sign_up, new_task):
    asha, ravi = await sign_up("Asha"), await sign_up("Ravi")
    id = await new_task()
    for _ in range(20):
        version = (await asha.get(f"/api/tasks/{id}")).json()["version"]
        a, r = await asyncio.gather(
            *(c.patch(f"/api/tasks/{id}", json={"version": version, "assignee_id": c.user_id}) for c in (asha, ravi))
        )
        # Whoever holds the task already changes nothing, so both can be right only then
        assert sorted([a.status_code, r.status_code]) in ([200, 409], [200, 200])
        now = (await asha.get(f"/api/tasks/{id}")).json()
        assert now["version"] <= version + 1


async def test_stale_edit_is_refused_and_says_who(sign_up, new_task):
    asha, ravi = await sign_up("Asha"), await sign_up("Ravi")
    id = await new_task()
    await asha.post(f"/api/tasks/{id}/take")
    stale = await ravi.patch(f"/api/tasks/{id}", json={"version": 1, "status": "done"})
    assert stale.status_code == 409 and "Asha changed this task" in stale.json()["detail"]
    assert stale.json()["task"]["assignee_name"] == "Asha" and stale.json()["task"]["status"] == "open"


async def test_done_is_refused_when_an_unseen_email_arrived(sign_up, send, make_email, new_task):
    asha, id = await sign_up("Asha"), await new_task()
    await send(make_email("m2", "m1", 1))
    answer = await asha.patch(f"/api/tasks/{id}", json={"version": 1, "status": "done"})
    assert answer.status_code == 409 and "new email arrived" in answer.json()["detail"]


async def test_reply_to_done_task_keeps_it_done_with_a_marker(sign_up, send, make_email, new_task):
    asha, id = await sign_up("Asha"), await new_task()
    await asha.patch(f"/api/tasks/{id}", json={"version": 1, "status": "done"})
    assert await subjects(asha, view="new_replies") == []
    await send(make_email("m2", "m1", 1))
    task = (await asha.get(f"/api/tasks/{id}")).json()
    assert (task["status"], task["has_new_reply"]) == ("done", True)
    assert await subjects(asha, view="new_replies") == ["Printer is broken"]
    seen = await asha.patch(f"/api/tasks/{id}", json={"version": task["version"], "has_new_reply": False})
    assert (seen.json()["status"], seen.json()["has_new_reply"]) == ("done", False)


async def test_late_email_joins_two_tasks_and_keeps_the_work(sign_up, send, make_email, new_task):
    ravi = await sign_up("Ravi")
    first, last = await new_task("m1"), await new_task("m3", reply_to="m2", minute=9)
    assert first != last
    await ravi.post(f"/api/tasks/{last}/take")
    await send(make_email("m2", "m1", 5))
    task = (await ravi.get(f"/api/tasks/{last}")).json()  # the old link still works
    assert (task["id"], task["assignee_name"]) == (first, "Ravi")
    assert [e["external_id"] for e in task["emails"]] == ["m1", "m2", "m3"]
    old = await ravi.patch(f"/api/tasks/{last}", json={"version": 2, "status": "done"})
    assert old.status_code == 409 and old.json()["task"]["id"] == first


async def test_take_while_tasks_are_joined_is_never_lost(sign_up, send, make_email, new_task):
    asha = await sign_up("Asha")
    for n in range(25):
        await new_task(f"a{n}")
        last = await new_task(f"c{n}", reply_to=f"b{n}", minute=9)
        taken, _ = await asyncio.gather(
            asha.post(f"/api/tasks/{last}/take"), send(make_email(f"b{n}", f"a{n}", 5))
        )
        task = (await asha.get(f"/api/tasks/{last}")).json()
        assert task["email_count"] == 3
        assert (taken.status_code, task["assignee_name"]) in [(200, "Asha"), (409, None)]


@pytest.mark.parametrize("body, status", [
    ({"version": 1}, 422), ({"status": "done"}, 422), ({"version": 1, "status": "gone"}, 422),
    ({"version": 1, "assignee_id": 999}, 422), ({"version": 1, "has_new_reply": True}, 422),
])
async def test_bad_changes_are_refused(sign_up, new_task, body, status):
    asha, id = await sign_up("Asha"), await new_task()
    assert (await asha.patch(f"/api/tasks/{id}", json=body)).status_code == status
    assert (await asha.get(f"/api/tasks/{id}")).json()["version"] == 1


async def test_missing_task(sign_up):
    asha = await sign_up("Asha")
    assert (await asha.get("/api/tasks/99")).status_code == 404
    assert (await asha.post("/api/tasks/99/take")).status_code == 404
    assert (await asha.patch("/api/tasks/99", json={"version": 1, "status": "done"})).status_code == 404
    assert (await asha.get("/api/tasks/99999999999")).status_code == 422


async def test_search(sign_up, new_task):
    asha = await sign_up("Asha")
    await new_task("a", subject="Invoice 42", body="Please pay", **{"from": "maria@shop.example"})
    await new_task("b", subject="Réunion", body="<p>Die <b>Straße</b> ist gesperrt</p><script>hidden()</script>")
    assert await subjects(asha, view="all", q="invoice") == ["Invoice 42"]
    assert await subjects(asha, view="all", q="inv PAY") == ["Invoice 42"]
    assert await subjects(asha, view="all", q="maria@shop.example") == ["Invoice 42"]
    assert await subjects(asha, view="all", q="straße") == ["Réunion"]
    assert await subjects(asha, view="done", q="invoice") == []
    for nothing in ("hidden", "zebra", "!!!", "' | '", "a' & 'b"):
        assert await subjects(asha, view="all", q=nothing) == [], nothing


async def test_pages_show_every_task_once(sign_up, new_task):
    asha = await sign_up("Asha")
    for n in range(120):
        await new_task(f"t{n}", minute=n % 3)  # many equal times
    seen, cursor = [], None
    while True:
        page = (await asha.get("/api/tasks", params={"cursor": cursor} if cursor else {})).json()
        seen += [t["id"] for t in page["items"]]
        if not (cursor := page["next_cursor"]):
            break
    assert len(seen) == len(set(seen)) == 120
    assert (await asha.get("/api/tasks", params={"cursor": "junk"})).status_code == 422


async def test_future_date_does_not_pin_a_task_to_the_top(sign_up, send, make_email, sql):
    await send(make_email("m1", sent_at="2099-01-01T00:00:00Z"))
    assert (await sql("SELECT last_email_at <= now() FROM tasks"))[0][0]
