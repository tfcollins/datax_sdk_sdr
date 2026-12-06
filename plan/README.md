# Living plan

`plan.yaml` is the SDK's high-level plan: objectives, milestones, the
current sprint, gaps, risks, a future-ideas backlog and a decision log. It
sits above the [roadmap](../docs/roadmap.md) (what each phase must prove) and
the GitHub issues (the work itself), and it is expected to change as the
project learns.

## Commands

```bash
uv run --no-project --with-editable . datax-plan check     # validate, offline (CI runs this)
uv run --no-project --with-editable . datax-plan summary   # one-page markdown status
uv run --no-project --with-editable . datax-plan drift     # plan vs GitHub issues (needs gh)
```

`drift` reports facts the plan does not reflect yet: issues closed under a
milestone still marked open, open issues the plan never mentions, a sprint
past its end, a missed target, an overdue review. It changes nothing.

## Weekly review

Once a week an AI review session:

1. runs `datax-plan drift` and reads what merged in libdatax, tick, vrt49 and
   hopcap since `meta.last_reviewed`;
2. writes `plan/reviews/YYYY-MM-DD.md`: what moved, what drifted, what it
   would change and why, and the questions only the owner can answer;
3. opens a PR with that note and the proposed `plan.yaml` edits (including
   the next sprint when the current one has ended), and asks the owner to
   discuss it there.

The review proposes; it never merges and never closes issues. Objectives,
priorities and decisions change only when the owner agrees in the PR.
Anything agreed becomes a `decisions` entry with its date and reason.

## Editing by hand

Edit `plan.yaml` in a normal PR. Keep ids stable (other notes refer to them),
mark things `done` or `dropped` rather than deleting them, and bump
`meta.last_reviewed` when you have reviewed the whole file.
