---
name: round-check
description: Verify the coding-round work against the task. Use at about minute 40, or when the user asks whether the must haves are done or the results are right.
---

# Check the work

1. Reread the original task text, not the plan. List each requirement as met, partly met or missing, with evidence: a test name, or a command and its output.
2. Run the tests and report the actual counts. Never delete, skip or loosen a test to get a pass.
   - Backend, from the root: `.venv/bin/python -m pytest -v`
   - Frontend, if there is one, from `frontend/`: `npx vitest run`, then `npm run build`, which also catches type errors. If a must have screen has no test, add one for its main action and one for its error state.
3. Check that the results are right, not just that the code runs. Work out a few expected values independently from the source data (direct SQL or by hand) and compare them with the app's output.
4. Try the failure cases that apply: empty input, bad types, duplicates, missing records, the same request or import twice, boundary dates and amounts, rounding.
5. Apply all migrations to a new, empty database to prove a fresh clone works. Create a separate database for this; do not reset `app`.
6. Start the app and exercise each must have once through its real interface. If there is a UI, use the Playwright MCP (`mcp__playwright__*`) and check the browser console for errors.
7. Fix wrong results first, then missing must haves, then everything else. Report what remains broken plainly.
