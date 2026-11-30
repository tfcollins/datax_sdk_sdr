# Platform Parity

This page is *reference*. It answers one question per board: does it do what the
reference board does? The reference is the **ADRV9009-ZU11EG** (place `tron`), and
the contract is roadmap P4's: every SDK board exposes the same timed API, differing
only in hop mechanism and coherence capabilities ({doc}`roadmap`).

Like the {doc}`support-matrix`, both tables below are **rendered, not written**. They
come from the same pinned `support.json` manifests plus two data files in the
`datax-support` package:

- `data/parity.json` names an exception, with its reason, for every reference
  capability a board does not claim as validated;
- `data/reproduce.json` gives the command that re-runs the workflow behind every
  validated row.

`tools/tests/test_parity.py` fails while either table shows `UNEXPLAINED` (a
reference capability a board neither claims nor explains), `STALE-EXCEPTION` (an
exception a validated claim has overtaken), or `NO-REPRODUCE` (a validated row with
no command). The CI job that checks the committed fragments are current re-renders
them from the pinned manifests on every pull request, so a claim dropped upstream or a
new reference capability fails CI here.

## Parity with the reference

Each row is a capability validated on the reference board ({doc}`api-object-model`
lists what each capability means). Cells say *validated*, *validated as* another
capability (a different mechanism for the same API), or the kind of exception with
its numbered reason. The exception kinds are:

- **n/a**: the board cannot have it (one transceiver has nothing to synchronize);
- **deferred**: scheduled work, with a pointer to where it is planned;
- **in progress**: open work that will claim it, with a pointer to it.

```{include} _generated/platform-parity.md
```

## Reproduce a validated row

Every *validated* row of the {doc}`support-matrix`, with the command that re-runs its
workflow. `gh workflow run` needs write access to the repository; *collaborators only*
marks a private one. Hardware workflows run on the lab's self-hosted runners and book
their board through labgrid, so they queue behind other jobs on the same board. Rows
that say *runs locally* need no lab at all.

```{include} _generated/reproduce.md
```
