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
uv run --no-project --with-editable . datax-plan project --dry-run  # what the board sync would change
```

`drift` reports facts the plan does not reflect yet: issues closed under a
milestone still marked open, open issues the plan never mentions, a sprint
past its end, a missed target, an overdue review. It changes nothing.

## The board

[DataX SDR project](https://github.com/users/tfcollins/projects/4) is a
read-only view of this file, kept in step by `datax-plan project` (the
`plan-project.yml` workflow runs it on every merge that touches the plan and
once a day). Edit the plan, not the board; the next run puts plan fields
back.

- Every issue the plan names, in any repo, is on the board with
  **Objective** and **Deliverable** (the plan milestone) set.
- Sprint issues also get **Cycle** (the sprint id), **Start**/**Target**
  (the sprint dates) and **Status** (todo, doing, done).
- Each milestone, and each sprint item without an issue, is a draft item
  titled `[ID] title`, so milestones appear on the roadmap.
- Views, created once if missing: **Sprint board** (`has:cycle`, columns by
  Status), **Roadmap** (`has:target`, grouped by Objective), **Plan by
  deliverable** (table grouped by Deliverable).

Status of issues outside the sprint, and all other fields (Codebase,
Platform, Phase, Priority, Sprint), are not touched. The workflow needs the
`PLAN_PROJECT_TOKEN` secret: a classic token with the `project` and `repo`
scopes, because GitHub does not let fine-grained tokens or the Actions token
write a user-owned project.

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
