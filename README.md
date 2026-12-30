# Team Inbox

A web app that turns incoming emails into tasks for a team. An email and its replies are one conversation, and each conversation is one task that somebody takes, works on and finishes.

Backend: FastAPI, SQLModel, Alembic, PostgreSQL 16. Frontend: React, TypeScript, Tailwind CSS.

## Contents

1. [First-time setup](#first-time-setup)
2. [How it works, step by step](#how-it-works-step-by-step)
3. [Proof of the six criteria](#proof-of-the-six-criteria)
4. [Step 3: the weakness I chose, and why](#step-3-the-weakness-i-chose-and-why)
5. [Scripts](#scripts)
6. [Tests](#tests)
7. [Decisions](#decisions)
8. [Known gaps](#known-gaps)
9. [Develop without Docker](#develop-without-docker)

## First-time setup

You need Docker with Compose. Run these from the project folder.

**1. Start the app and its database.** The first build takes about two minutes. It also runs the migrations and creates the default team.

```bash
docker compose up --build
```

**2. Create your account.** Open <http://localhost:8000>, press **Create account** and enter the team code **`1234`**.

**3. Send some emails.** There is no mail server, so a script plays its part and sends five ready-made conversations to `POST /api/emails`. Watch them appear in the open page.

```bash
docker compose exec app python -m scripts.send_emails
```

To see two people work together, create a second account in a private browser window.

To change the team code and keys, copy `.env.example` to `.env` and start again. **`1234` is for testing: use a long code before anyone else can reach the app.**

## How it works, step by step

Jonas writes that the scanner is broken. Asha and Ravi are on the team.

**1. Join the team.** A new person needs the team code. Each field says what is wrong with it, and the API applies the same rules.

![Sign-up with a message under each wrong field](docs/screenshots/01-sign-up-validation.png)

**2. An email arrives and becomes a task.** It appears in everyone's list without a reload. The dashed box means nobody has it yet. Jonas's second email joins the same task ("2 emails").

![Task list](docs/screenshots/02-task-list.png)

**3. Open the task to read the conversation.**

![Conversation](docs/screenshots/03-conversation.png)

**4. Take it.** Asha and Ravi press **Take** at the same moment. Ravi gets it and Asha is told.

![Two screens: one person got the task, the other is told](docs/screenshots/04-both-pressed-take.png)

**5. Log the time you worked on it.** Only the task's person can add time. The history shows who did what.

![Time entries and history](docs/screenshots/05-time-and-history.png)

**6. Mark it as done, or give it to someone else** with the **Person** list. The others see the change straight away.

![Two screens: done on one, seen on the other](docs/screenshots/06-done-seen-live.png)

**7. Jonas replies to the finished task.** It stays done, but gets a "New reply" marker and shows under **New replies**. Press **Reopen** to work on it again, or **Seen** if nothing is left to do.

![New reply on a done task](docs/screenshots/07-new-reply-after-done.png)

**8. Search** looks through all emails, open and done. The start of each word is enough.

![Search](docs/screenshots/08-search.png)

**9. HTML emails keep their formatting**, inside a locked frame.

![HTML email with a table](docs/screenshots/09-html-email.png)

**10. My time** adds up your entries for each day.

![My time](docs/screenshots/11-my-time.png)

**11. Reply in the app.** The reply joins the conversation, for everyone to see. It is saved but not emailed, because there is no mail server. Pressing the button twice saves it once.

![A reply in the conversation](docs/screenshots/13-reply.png)

**12. Set a due date.** The task's person gets a reminder at the top of every page, from 24 hours before the due date (`REMINDER_HOURS`). It goes away when they dismiss it, finish the task or give it away, or when the date changes.

![Reminder above the task list](docs/screenshots/14-reminder.png)

**If the connection drops**, the page says that it may be out of date. It reconnects and loads what changed by itself. Here the server was restarted:

![Connection lost](docs/screenshots/15-connection-lost.png)

**It also works on a phone.**

<img src="docs/screenshots/12-phone.png" alt="A task on a phone" width="300">

## Proof of the six criteria

Measured on 30 December 2026 on one laptop (12 CPU threads, 14 GB memory), with the app, the database and the test programs all on it. The app ran as `docker compose up` starts it, with 4 server processes.

| Criterion | Target | Result |
|---|---|---|
| Fast | under 200 ms | slowest of 577 lists and searches: **84 ms** |
| Nothing lost | every accepted email is still there | 1,747 accepted, 6 crashes, **0 missing** |
| Live | within 2 s | slowest of 266 changes: **25 ms** to the other person's connection; about 0.3 s until visible in the browser |
| Concurrent people | one gets it, the other is told | 20 people at once, 5 times: **1 winner, 19 told**, every time |
| Concurrent emails | saved once, one task | same email 50 times at once: **1 saved**; email and reply together, 100 times: **100 tasks** |
| Safe | members only, no code runs | every reading address refuses strangers; **no attack ran** in a real browser |

### Fast

- **What:** the task list with four filters, and eight kinds of search: rare, common, two words, first letter, no match and more.
- **How:** 100,000 emails in 30,610 conversations. 20 signed-in people read lists and open tasks for 30 seconds, about one click a second each, while 10 emails a second arrive and a task keeps changing. Times include the network and are measured by the client. `scripts/load_test.py`
- **Result:** slowest 84.3 ms, no errors. When nobody pauses between clicks: 1,622 answers, slowest 121.1 ms.
- **What I corrected:** the first run missed the target: 5 of 297 answers took over 200 ms, up to 291 ms. The queries took at most 14 ms, so I looked elsewhere: connections to the database were opened only when people arrived. Each server process now opens them before it starts serving. The next run had none over 200 ms (slowest 194 ms). The final run also spreads people's first clicks over a second instead of all in the same millisecond, which is part of the lower maximum.

![Load test output](docs/screenshots/result-fast.png)

### Nothing lost

- **What:** emails that got a 201 answer, while the app and the database are killed.
- **How:** 8 senders send without pause. The app and the database each get `SIGKILL` three times. Afterwards every accepted id is looked up in PostgreSQL. `scripts/crash_test.py`
- **Result:** 1,747 accepted, 0 missing. Emails sent while something was down got an error, not a false "saved", so a mail server would send them again.

![Crash test output](docs/screenshots/result-nothing-lost.png)

### Live

- **What:** the time from one person's click until another person sees it.
- **How:** during the load test, one person changes a task and another person's WebSocket waits for it. Then the same in two real browser windows, without a reload.
- **Result:** 266 changes, median 11.3 ms, slowest 24.8 ms. In the browser, "done" was visible to the other person after 310 ms, a new email after 206 ms, and a reply after 109 ms. The page waits up to 200 ms to combine changes that arrive together.

![Two browser windows](docs/screenshots/06-done-seen-live.png)

### Concurrent people

- **What:** taking the same task, and changing the same task.
- **How:** 20 signed-in people send *take* together, for 5 tasks. Two people save a change based on the same version, 20 times. Someone takes a task while it is being joined with another, 25 times. `test_tasks.py`, and two real browser windows pressing **Take** together.
- **Result:** always exactly one winner. All others get "… already took this task." A change based on an old version is refused with a message that says who changed the task.

![Two people pressed Take](docs/screenshots/04-both-pressed-take.png)

### Concurrent emails

- **What:** the same email many times at once, and an email and its reply at the same moment.
- **How:** `test_intake.py` sends them in parallel to a real PostgreSQL. It also sends a chain of four emails in all 24 orders, one by one and all at once.
- **Result:** 50 copies: one 201, 49 answers "already saved", 1 row. 100 pairs: 100 tasks with 2 emails each. 48 chains: 48 tasks with 4 emails each.

![Test output](docs/screenshots/result-concurrent-emails.png)

### Safe

- **What:** who can read emails, and whether an email can run code.
- **How:** a test takes every address from the app's own API description and calls it without signing in, so new addresses are covered too. More tests cover the WebSocket, other teams, other websites, wrong team codes and signing out. 11 kinds of hostile HTML are sent, and a hostile email is opened, and its link clicked, in a real browser.
- **Result:** strangers get 401 everywhere, and another team's task does not exist for you (404). In the browser no script ran: no dialog, and the page title was unchanged. With the cleaning step left out on purpose, the locked frame alone also blocked the script.

![A hostile email, shown as harmless text](docs/screenshots/10-hostile-email.png)

## Step 3: the weakness I chose, and why

**The app showed who has a task and when it was done, but nothing about the work in between.** The team could not see how much effort a conversation took, or where a person's day went. So the person who has a task can log time on it by day (minutes and a note). The task shows the total, and **My time** shows each day.

- Only the task's person can add time, and only the author can change or delete an entry. Entries stay when the task changes hands, is done, or is joined with another task.
- No future days (in the team's time zone), and no more than 24 hours per person per day, even when entries are saved at the same moment.
- The tests compare the daily totals with direct SQL.

## Scripts

Run them with `docker compose exec app python -m scripts.<name>`, unless it says otherwise.

| Script | What it does |
|---|---|
| `send_emails` | Plays the mail server: sends five conversations, including replies out of order, a duplicate and a hostile email |
| `send_emails --from jonas@example.com --subject "Printer is broken" --body "Help!"` | Sends your own email and prints its id |
| `send_emails --reply-to <id> --body "Same error"` | Answers an email, in the same conversation |
| `send_emails --key <intake key>` | Sends to another team |
| `add_team "Support" --code 5678` | Adds a team with its own code, and prints the intake key for its emails |
| `add_team --default` | Creates or updates the default team from the settings. Runs at every start |
| `seed --password <password>` | Loads 100,000 emails and 20 members (`member1@demo.test` and so on) into the default team |
| `load_test --password <password>` | Measures *Fast* and *Live*. Run `seed` first |
| `crash_test` | Measures *Nothing lost*. It controls Docker, so run it on your computer: `cd backend && ../.venv/bin/python -m scripts.crash_test` |

You can also call the API directly. The key is `demo-intake-key`, unless `.env` sets another `INGEST_API_KEY`:

```bash
curl localhost:8000/api/emails -H 'X-API-Key: demo-intake-key' -H 'Content-Type: application/json' -d '{"id":"m1","reply_to":null,"from":"jonas@example.com","subject":"Printer is broken","body":"Help!","sent_at":"2026-12-30T09:40:00+05:30"}'
```

All API addresses are described at <http://localhost:8000/docs>.

## Tests

186 tests: 134 for the backend and 52 for the screens. All pass. The full lists are in [all-tests.txt](docs/results/all-tests.txt) and [frontend-tests.txt](docs/results/frontend-tests.txt).

```bash
.venv/bin/python -m pytest -v
```

```bash
cd frontend && npx vitest run
```

The backend tests take about 30 seconds. To run groups side by side, give each its own database, for example `TEST_DB_SUFFIX=a .venv/bin/python -m pytest backend/tests/unit`.

| Backend, in `backend/tests/` | What it checks |
|---|---|
| `integration/test_auth.py` | Sign-up, sign-in, sign-out, wrong team code, the same sign-up five times at once |
| `integration/test_intake.py` | Threading in every order, duplicates, races, missing first emails, loops, bad input, very large emails |
| `integration/test_tasks.py` | A normal day, taking and changing at the same time, joined tasks, done with a new reply, search, pages |
| `integration/test_live.py` | Changes over a real WebSocket, and who may not connect |
| `integration/test_safety.py` | Every address without signing in, other websites, 11 kinds of hostile HTML, plain text left as it is |
| `integration/test_teams.py` | Teams never see each other's emails, tasks or people |
| `integration/test_time_logs.py` | Totals against SQL, who may add and change, 24 hours a day, joined tasks |
| `integration/test_reply_and_reminders.py` | Replies, sending twice, one reminder even with eight checks at once, when a reminder goes away, bad due dates |
| `unit/test_search_text.py` | Word splitting, and that a search cannot inject query syntax |
| `unit/test_validation.py` | The shared validation cases, on the API's side |

| Screens, in `frontend/src/` | What it checks |
|---|---|
| `App.test.tsx` | Signing out shows the sign-in screen and forgets the emails |
| `pages/AuthPage.test.tsx` | Sign-up and sign-in forms, and errors from the API next to their field |
| `features/tasks/TaskView.test.tsx` | "Already took this task", the version sent with a change, the locked frame, replies, due dates |
| `features/reminders/Reminders.test.tsx` | A reminder opens its task and can be dismissed |
| `features/time-logs/TimeLogs.test.tsx` | Adding time, refused entries, and what others may do |
| `lib/validation.test.ts` | The same shared validation cases, on the screens' side |

## Decisions

- **Threading uses `reply_to` only**, never similar subjects. An email joins the task that holds its parent, a reply that was waiting for it, or another reply to the same missing parent. If it connects two tasks, they are joined: the older task stays, with all emails, history and logged time, and the old link still works.
- **A reply whose first email never arrived still becomes a task.** If the first email comes later, it joins that task.
- **Emails of a team are filed one at a time**, using a PostgreSQL advisory lock. That removes every ordering race with little code. The price is a limit on emails per second for one team.
- **The answer is sent only after the commit.** 201 means saved, 200 means it was already saved, 409 means another email has this id, and 503 means the database is down: send it again.
- **Taking a task is a single conditional `UPDATE`**, so PostgreSQL picks the winner. Every other change names the version the person saw. If the task has changed since, the change is refused and the person is told who changed it. A new email counts as a change, so nobody finishes a task without knowing about it.
- **A reply to a done task leaves it done**, with a "New reply" marker and its own filter.
- **Live updates** use PostgreSQL `NOTIFY` inside the same transaction, passed to browsers over a WebSocket. This works across several server processes without another service. After a lost connection the page reloads its data.
- **Search** looks at the start of words in sender, subject and text, using a GIN index. All words must be in the same email. Only the first 50,000 characters of an email are searchable.
- **Emails cannot run code**, in three layers: the server cleans the HTML (`nh3`), it is shown in a sandboxed frame without scripts, and the page has a Content-Security-Policy. Remote images are removed, because they can tell the sender that an email was read.
- **A reply is an email like any other.** It goes through the same code as incoming emails, so an answer to it joins the same task. The browser makes the reply's id, so sending it again after an error does not save it twice.
- **Reminders are rows in the database.** Every server process checks for due tasks every 30 seconds, and a unique key allows one reminder per person and due date. A restart cannot lose or repeat one.
- **Teams are separate.** The team code decides which team a person joins, and the intake key decides whose inbox an email lands in. Codes and keys are stored as hashes.
- **Validation is written once**, in `shared/validation.json`. The API and the forms both read its limits and messages, and both run its test cases. The API always has the last word.
- **Code structure:** `backend/app` goes from `api/routes` to `services` to `repositories`. `frontend/src` has `api`, `features` and `pages`.

## Known gaps

- **Password and team-code guessing is not limited.** This is what I would fix next, before the app is reachable from the internet.
- "Crash" here means the process dies. If the disk is lost, only a backup or a replica helps, and neither is set up.
- Conversations show up to 1,000 emails.
- Reminders show in the app only, so somebody who does not open it does not see them.

## Develop without Docker

You need Python 3.14, Node 20 and a PostgreSQL server. The tests use this setup too.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && cp .env.example .env
```

Create the database named in `DATABASE_URL` in `.env` (`team_inbox`). The tests create their own, `team_inbox_test`. Then:

```bash
cd backend && ../.venv/bin/alembic upgrade head && ../.venv/bin/python -m scripts.add_team --default
```

Start the API from the project folder:

```bash
.venv/bin/uvicorn app.main:app --app-dir backend --reload
```

Start the screens in a second terminal, then open <http://localhost:5173>:

```bash
cd frontend && npm install && npm run dev
```
