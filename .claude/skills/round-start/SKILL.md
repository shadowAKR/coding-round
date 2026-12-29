---
name: round-start
description: Start the 60-minute coding round. Use when the user pastes or points to the interview task, or says the round has started. Checks the environment, reads the task, and produces a short plan before any code is written.
---

# Start the round

Budget from the interviewer's guide: Read 0-5, Plan 5-15, Must haves 15-40, Check 40-50, Polish 50-60.

1. Record the start time with `date -Is` in `.round-start` (it is git-ignored). `round-submit` needs it.
2. Check the environment in one command. Fix only what fails:
   - `docker start coding-round-db && docker exec coding-round-db pg_isready`. The container does not restart by itself after a reboot.
   - `.venv/bin/python -m pip check`
   - `git status -sb`
3. Read the whole task and every supplied file before proposing anything. Inspect the real data: columns, types, blanks, duplicates, odd values.
4. Reply with a plan that fits on one screen:
   - Must haves, in the order the task lists them, each with how it will be proved to work
   - Data model, including keys, constraints and indexes
   - Framework choice (FastAPI or Django) and the reason
   - Assumptions, and questions that only the interviewer can answer
   - Bonus items, listed separately
5. Wait for the user to approve the plan. The approach is the user's decision and they must be able to explain it.

# While building

- One must have at a time, in the task's order. Finish it with a test, then commit it.
- Start no bonus item until every must have passes.
- Every schema change goes through a migration (Alembic or Django), never `create_all` or manual SQL.
- Read `DATABASE_URL` from `.env`, and commit a `.env.example`.
- The URL uses the plain `postgresql://` scheme. SQLAlchemy's async engine needs `postgresql+asyncpg://`, so convert it in the settings code and leave `.env` as the guide specifies.
- Use a separate test database so tests never touch app data.
- Keep `requirements.txt` in step with what the code imports.
- If something is still failing after two attempts, say so and suggest a simpler route.
- State elapsed time against the budget when each must have is finished.
