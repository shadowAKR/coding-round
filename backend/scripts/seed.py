"""Fill an empty database with a realistic load: python -m scripts.seed --password <for demo members>

Writes straight to the database for speed, but with the same search code as the app.
"""
import argparse
import asyncio
import random
from datetime import UTC, datetime, timedelta

import asyncpg

from app.core.config import settings
from app.core.security import hash_password
from app.services.search_text import index_words

COMMON = "the please is not and we have you for hello thanks can help with our regards today".split()
TOPICS = "printer invoice laptop password meeting order delivery contract holiday server refund monitor".split()
VOCABULARY = [f"{a}{b}" for a in "ban cor del fir gam hol jun kel lom mar nor pel ros sil tur vem".split()
              for b in "ado ent ira ium ola ost ume una ard ick ean oth ylo esk".split()]


def body(rng: random.Random, number: int) -> str:
    chosen = [rng.choice(COMMON) if rng.random() < 0.5 else rng.choice(VOCABULARY) for _ in range(rng.randint(30, 120))]
    chosen.insert(5, rng.choice(TOPICS))
    text = " ".join(chosen) + f" ref{number}"
    return f"<p>Hello,</p><p>{text}</p><p><b>Regards</b></p>" if rng.random() < 0.4 else f"Hello,\n\n{text}\n\nRegards"


async def main(count: int, members: int, password: str) -> None:
    rng = random.Random(7)
    db = await asyncpg.connect(settings.database_url)
    if await db.fetchval("SELECT EXISTS (SELECT 1 FROM emails WHERE external_id LIKE 'seed-%')"):
        raise SystemExit("The test emails are already there.")
    team = await db.fetchval("SELECT id FROM teams WHERE name = $1", settings.default_team_name)
    if team is None:
        raise SystemExit("Run python -m scripts.add_team --default first.")
    now, hashed = datetime.now(UTC), hash_password(password)
    async with db.transaction():
        people = [
            await db.fetchval(
                "INSERT INTO users (email, name, password_hash, team_id) VALUES ($1, $2, $3, $4) RETURNING id",
                f"member{n}@demo.test", f"Member {n}", hashed, team,
            ) for n in range(1, members + 1)
        ]
        number = 0
        while number < count:
            emails, tasks = [], []
            first_id = await db.fetchval("SELECT nextval('tasks_id_seq')")
            task_id = first_id
            while len(emails) < 5000 and number < count:
                size = min(rng.choice([1, 1, 2, 2, 3, 4, 5, 8]), count - number)
                start = now - timedelta(minutes=rng.randint(size * 90, 60 * 24 * 365))
                sender, topic = f"customer{rng.randint(1, 4000)}@example.com", rng.choice(TOPICS)
                subject = f"{topic.capitalize()} {rng.choice(VOCABULARY)}"
                previous = None
                for n in range(size):
                    number += 1
                    text, sent = body(rng, number), start + timedelta(minutes=90 * n)
                    title = subject if n == 0 else f"Re: {subject}"
                    emails.append((team, f"seed-{number}", previous, task_id, sender, title, text, sent, index_words(sender, title, text)))
                    previous = f"seed-{number}"
                done = rng.random() < 0.7
                person = rng.choice(people) if done or rng.random() < 0.6 else None
                tasks.append((task_id, team, subject, sender, "done" if done else "open", person, 1, False, size, sent))
                task_id += 1
            await db.copy_records_to_table("tasks", records=tasks, columns=[
                "id", "team_id", "subject", "sender", "status", "assignee_id", "version", "has_new_reply", "email_count", "last_email_at"])
            await db.execute("SELECT setval('tasks_id_seq', $1)", task_id - 1)
            await db.executemany(
                "INSERT INTO emails (team_id, external_id, reply_to, task_id, from_address, subject, body, sent_at, search_vector)"
                " VALUES ($1, $2, $3, $4, $5, $6, $7, $8, array_to_tsvector($9::text[]))", emails)
    await db.execute("VACUUM ANALYZE")
    print(await db.fetchrow("SELECT (SELECT count(*) FROM emails) emails, (SELECT count(*) FROM tasks) tasks"))
    await db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--emails", type=int, default=100_000)
    parser.add_argument("--members", type=int, default=20)
    parser.add_argument("--password", required=True)
    args = parser.parse_args()
    asyncio.run(main(args.emails, args.members, args.password))
