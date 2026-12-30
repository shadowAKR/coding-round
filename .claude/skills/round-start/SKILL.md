---
name: round-start
description: Start the 60-minute coding round. Use when the user pastes or points to the interview task, or says the round has started. Checks the environment, reads the task, and produces a short plan before any code is written.
---

# Default stack

Use this unless the task rules it out. If it does, say why in the plan.

- Backend: Python, FastAPI, SQLModel, Postgres, Alembic. Everything is installed in `.venv`.
- Frontend: Vite, React, TypeScript and Tailwind CSS, in `frontend/`. Build it only if the task needs a UI.
- Tests: pytest for the backend, Vitest for the frontend, the Playwright MCP for live checks in a browser.

The task is unknown until the round starts, so use only the parts it needs:

- API only: no `frontend/`. FastAPI's `/docs` page is enough for a demo.
- UI required: build and test the API for each must have first, then its screen.
- UI wanted but minor, such as one table or upload form: suggest Jinja2 templates (installed) as the quicker option and let the user choose.
- File import or data processing: keep the logic in plain functions, separate from the API, and decide how to handle bad rows, duplicates and repeat imports.
- Script or command-line tool: no API or UI unless asked.
- Existing code supplied: run it and its tests first, then follow its stack and conventions, not the default stack.
- External service or LLM: put it behind one small module, mock it in tests, and ask who provides the key.
- Django required: it is installed, with `pytest-django`. Use Django migrations.

Tested setup details:

- Alembic: `alembic init -t async migrations`, set `target_metadata = SQLModel.metadata` in `env.py`, and import the models there. Add `import sqlmodel` to `script.py.mako` before the first revision, or migrations with string columns fail with a `NameError`.
- Sessions: use `AsyncSession` from `sqlmodel.ext.asyncio.session` and `await session.exec(...)`.
- Frontend: `npm create vite@latest frontend -- --template react-ts --no-interactive`, then `npm install`, then `npm install -D vitest@4 jsdom @testing-library/react @testing-library/jest-dom`. Keep Vitest at 4: version 5 does not support the installed Node 20.
- Tailwind 4: `npm install tailwindcss @tailwindcss/vite`, add `tailwindcss()` from `@tailwindcss/vite` to `plugins` in `vite.config.ts`, and replace `src/index.css` with `@import "tailwindcss";`. It needs no `tailwind.config.js` or PostCSS setup.

# Code structure

Structure the code like a large production application, whatever the task size. Create each folder when its first real file is needed; leave no empty or placeholder files.

```
pytest.ini  requirements.txt  .env.example  README.md  prompts.txt
backend/
  alembic.ini
  migrations/
  app/
    main.py            creates the app, adds routers, middleware and error handlers
    api/deps.py        shared dependencies, such as the database session
    api/routes/        one router per resource: HTTP only, no business logic
    core/              config, database engine, logging, exceptions
    models/            SQLModel tables, all imported in __init__.py for Alembic
    schemas/           request and response models, separate from the tables
    services/          business logic; knows nothing about HTTP
    repositories/      database queries
  tests/unit/  tests/integration/
frontend/src/
  api/                 HTTP client and one file of calls per resource
  components/ui/       reusable pieces: button, table, input
  features/<name>/     components, hooks and types of one feature, with their tests
  pages/               one per screen, assembled from features
  hooks/  lib/  types/ shared code only
```

- Calls go one way: routes, then services, then repositories. Services raise the app's own exceptions, and handlers in `main.py` turn them into HTTP errors.
- The service owns the transaction and commits once per operation. Repositories never commit.
- Components never call `fetch` directly; they go through `api/`.
- One resource or responsibility per file, named after it.
- For a script, Django or supplied code, use the standard layout of that kind of project instead.

Tested with this layout:

- `pytest.ini` in the project root: `testpaths = backend/tests`, `pythonpath = backend`, `asyncio_mode = auto`, `asyncio_default_fixture_loop_scope = function`. Then `pytest -v` works from the root.
- Run Alembic from `backend/`: `../.venv/bin/alembic upgrade head`.
- Run the API from the root: `.venv/bin/uvicorn app.main:app --app-dir backend --reload`.
- `.env` stays in the root, so `core/config.py` loads it by a path built from `__file__`, not from the current folder.

# Start the round

Budget from the interviewer's guide: Read 0-5, Plan 5-15, Must haves 15-40, Check 40-50, Polish 50-60.

1. Record the start time with `date -Is` in `.round-start` (it is git-ignored). `round-submit` needs it.
2. Check the environment in one command. Fix only what fails:
   - `docker start coding-round-db && docker exec coding-round-db pg_isready`. The container does not restart by itself after a reboot.
   - `.venv/bin/python -m pip check`
   - `git status -sb`
3. Read the whole task and every supplied file before proposing anything. Inspect the real data: columns, types, blanks, duplicates, odd values.
4. Choose extra packages for this task, in two minutes at most. For each requirement, ask whether a well-known package makes it clearly simpler or safer than a few lines of code or what is already installed.
   - Check that it is maintained and supports Python 3.14 (`.venv/bin/python -m pip install --dry-run <name>`) or Node 20 and React 19 (`npm view <name> version engines peerDependencies`).
   - Prefer few packages, and ones the user can explain. Install them only after the plan is approved.
5. Reply with a plan that fits on one screen:
   - How it works for the user, first in the plan: the workflow as numbered steps from start to finish, with what they do, what they see, and what happens when something goes wrong. Use plain words and a real example, with no code or technical terms, so that someone who only uses the app can follow it
   - How it works in the backend: for each of those steps, the endpoint or function called, the validation and logic, what is read or written in the database, and what is returned
   - Must haves, in the order the task lists them, each with how it will be proved to work
   - Data model, including keys, constraints and indexes
   - Task type, and whether it needs a frontend, quoting the words in the task that decide it
   - Folder structure: only the folders and main files this task needs
   - Any departure from the default stack or structure, and the reason
   - Extra packages, each with the requirement it serves, or "none needed"
   - Assumptions, and questions that only the interviewer can answer
   - Bonus items, listed separately
6. Wait for the user to approve the plan. The approach is the user's decision and they must be able to explain it.

# While building

- One must have at a time, in the task's order. Finish it with a test, then commit it.
- Start no bonus item until every must have passes.
- Every schema change goes through a migration (Alembic, or Django's own), never `create_all` or manual SQL.
- Read `DATABASE_URL` from `.env`, and commit a `.env.example`.
- The URL uses the plain `postgresql://` scheme. SQLAlchemy's async engine needs `postgresql+asyncpg://`, so convert it in the settings code and leave `.env` as the guide specifies.
- Use a separate test database so tests never touch app data.
- Keep `requirements.txt` in step with what the code imports.
- If something is still failing after two attempts, say so and suggest a simpler route.
- State elapsed time against the budget when each must have is finished.
