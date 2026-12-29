---
name: round-submit
description: Prepare the coding round for submission. Use at about minute 50, or when the user asks to finish, write the README, generate prompts.txt, or push.
---

# Prepare the submission

1. **README.md**: what it does, setup from a fresh clone, how to run the app, migrations and tests, design decisions, assumptions, known gaps. Run the commands you document.
2. **prompts.txt** (required, and evaluated): every prompt sent to Claude Code, in order, word for word.
   - Generate it: `python3 .claude/skills/round-submit/scripts/export_prompts.py --since "$(cat .round-start)"`
   - Set `--since` before the first task prompt. If `.round-start` was written after it, use an earlier time.
   - It covers all sessions started in this folder. It does not cover sessions on another machine or in another folder.
   - Never reword, drop or tidy a prompt. Ask the user to compare the file with what they sent.
   - Ask whether the user edited any of Claude's output by hand. Add what changed and why at the end, in their words. Do this after the last export, because `--force` overwrites the file.
   - The repo is public. If a prompt contains a secret, stop and ask the user.
   - The guide also accepts `/export prompts.txt`, run in a terminal Claude Code session.
3. **Before you push**: show evidence for each item.
   - `prompts.txt` has all the prompts
   - `.env` is not committed: `git log --all --oneline -- .env` prints nothing
   - `README.md` says how to run the app
   - Migration files are committed: check `git ls-files`
   - Tests pass with `pytest -v`
   - The repository is public
4. Commit. Push only when the user says so, then confirm that `git status -sb` shows nothing ahead of `origin/main`.
5. Remind the user to send the repository link to the interviewer. Do not send it for them.
