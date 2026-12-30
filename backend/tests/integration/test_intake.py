import asyncio
from itertools import permutations

import pytest


async def test_email_and_replies_become_one_task(send, make_email, sql):
    first = await send(make_email("m1"))
    second = await send(make_email("m2", "m1", 5, subject="Re: Printer is broken"))
    assert (first.status_code, second.status_code) == (201, 201)
    assert first.json()["task_id"] == second.json()["task_id"]
    assert await sql("SELECT subject, email_count FROM tasks") == [("Printer is broken", 2)]


async def test_key_is_needed(new_client, make_email, sql):
    client = new_client()
    assert (await client.post("/api/emails", json=make_email("m1"))).status_code == 401
    wrong = await client.post("/api/emails", json=make_email("m1"), headers={"X-API-Key": "no"})
    assert wrong.status_code == 401
    assert (await sql("SELECT count(*) FROM emails"))[0][0] == 0


@pytest.mark.parametrize("change", [
    {"sent_at": "2026-12-01T09:00:00"}, {"sent_at": "soon"}, {"id": ""}, {"id": 5}, {"body": None},
    {"body": "a\x00b"}, {"subject": "\ud800"},
])
async def test_bad_email_is_refused(new_client, make_email, change):
    import json
    raw = json.dumps(make_email("m1") | change)
    headers = {"X-API-Key": "test-key", "Content-Type": "application/json"}
    assert (await new_client().post("/api/emails", content=raw, headers=headers)).status_code == 422


async def test_huge_email_is_saved(send, make_email):
    body = " ".join(f"word{i}" for i in range(150_000))
    assert (await send(make_email("m1", body=body))).status_code == 201


async def test_same_email_50_times_at_once_is_saved_once(send, make_email, sql):
    answers = await asyncio.gather(*(send(make_email("m1")) for _ in range(50)))
    assert sorted(a.status_code for a in answers) == [200] * 49 + [201]
    assert await sql("SELECT count(*), (SELECT count(*) FROM tasks) FROM emails") == [(1, 1)]


async def test_same_id_with_other_content_is_not_hidden(send, make_email, sql):
    await send(make_email("m1"))
    assert (await send(make_email("m1", body="Something else"))).status_code == 409
    assert await sql("SELECT body FROM emails") == [("It does not print.",)]


async def test_email_and_reply_at_the_same_moment_100_rounds(send, make_email, sql):
    for n in range(100):
        pair = [send(make_email(f"a{n}")), send(make_email(f"b{n}", f"a{n}", 1))]
        answers = await asyncio.gather(*(pair if n % 2 else reversed(pair)))
        assert [a.status_code for a in answers] == [201, 201]
    rows = await sql("SELECT email_count, count(*) FROM tasks WHERE merged_into_id IS NULL GROUP BY 1")
    assert rows == [(2, 100)]


async def test_chain_in_every_order_and_at_once(send, make_email, sql):
    chain = [("1", None), ("2", "1"), ("3", "2"), ("4", "3")]
    for n, order in enumerate(permutations(chain)):
        emails = [make_email(f"{n}-{i}", p and f"{n}-{p}", int(i)) for i, p in order]
        for email in emails:
            assert (await send(email)).status_code == 201
        at_once = [e | {"id": "x" + e["id"], "reply_to": e["reply_to"] and "x" + e["reply_to"]} for e in emails]
        await asyncio.gather(*(send(e) for e in at_once))
    rows = await sql("SELECT email_count, count(*) FROM tasks WHERE merged_into_id IS NULL GROUP BY 1")
    assert rows == [(4, 48)]


async def test_two_replies_to_an_email_that_never_came_share_a_task(send, make_email):
    a, b = await send(make_email("r1", "lost")), await send(make_email("r2", "lost", 1))
    assert a.json()["task_id"] == b.json()["task_id"]


async def test_loops_do_not_break_threading(send, make_email, sql):
    for id, parent in [("s", "s"), ("a", "b"), ("b", "a")]:
        assert (await send(make_email(id, parent))).status_code == 201
    assert (await sql("SELECT count(*) FROM tasks"))[0][0] == 2
