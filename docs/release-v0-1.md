# Release v0.1 scope

This page is *reference*. It says which {doc}`support-matrix` rows the first tagged
libdatax release ships on each board, and what must be true to tag it. The plan
behind it is milestone `V0.1` in `plan/plan.yaml` (objective O1: ship v0.1 on three
boards). Status: **proposed 2026-12-06**, pending the owner's answer to the first
weekly review (`plan/reviews/2026-12-06.md`); the target date (2027-01-31) is not
yet confirmed.

## What v0.1 is

A tagged libdatax `v0.1.0` with a changelog, a Python package and **release pins**
per board and image, after the {doc}`checklists` release checklist has run once.
v0.1 claims only what is *validated* in the support matrix on the release commit;
everything else on this page is listed so that leaving it out is a decision, not an
accident. The release procedure and tooling live in libdatax: `RELEASING.md`,
`scripts/release/` and the `release.yml` workflow.

## Rows per board

*In* rows must be re-validated by libdatax `hw-test.yml` on the release commit.
*Stretch* rows ship only if their work lands and validates before the scope freeze
(below); otherwise they move to v0.2 with no other change to the release.

### ADRV9009-ZU11EG (`tron`, the reference)

| Row | Image | v0.1 |
|---|---|---|
| immediate RX/TX streaming | stock | in |
| SDK timed control (scheduler, timed tunes, device time) | hopcap-sfp | in |
| timed GPIO | hopcap-sfp | in |
| Talise FHM hop (timed tunes, PLL readback) | hopcap-sfp | in |
| multi-chip sync (verify only; `PHASE_COHERENT` false) | hopcap-sfp | in, as verify-only |
| timed capture, timed TX start, stream gate, timestamps | timed-dma | in |
| RX mid-stream gating | timed-dma | stretch (#39) |

### ADRV9009 / ZC706 (`nemo`)

| Row | Image | v0.1 |
|---|---|---|
| immediate RX/TX streaming | stock Kuiper | in |
| SDK timed control | — | out (#11; the ZC706 is a streaming board for the SDK) |

### ADRV9361-Z7035 (`lablp`)

| Row | Image | v0.1 |
|---|---|---|
| immediate RX/TX streaming | stock Kuiper | in |
| SDK timed control | hopcap `adrv9361` image loaded at runtime (#61) | stretch; validated by the `lablp-adrv9361` leg of `hw-test.yml` (2026-12-07, run 47901867642) |
| timed GPIO through libdatax | hopcap `adrv9361` image loaded at runtime (#61) | stretch; not tested by the leg (Tick's own timed GPIO is validated by Tick CI) |
| FastLock timed tunes | hopcap `adrv9361` image loaded at runtime (#61) | stretch (design: `specs/2026-12-06-libdatax-p4-ad936x-fastlock-design.md`); validated by the `lablp-adrv9361` leg of `hw-test.yml` (2026-12-07, run 47901867642) |
| VRT timed capture and timestamps | hopcap `adrv9361` | out: validated by hopcap below the SDK, not through libdatax |

The Z7035 stretch rows are P4's exit. If they miss the freeze, v0.1 still ships on
three boards, with the Z7035 at streaming only, and P4 closes in v0.2.

## Not in v0.1

- RF-measured evidence of any kind: settle (REQ-TEST-031, #9, #12), phase coherence
  (REQ-TEST-032, #8), scope-vs-PPS staircase (#7). These wait on the RF bench.
- The network plane and RF-sample offload (P5, P6), by decision D3.
- Public builds of the private dependencies (vrt49, the libiio daqiri fork). v0.1
  builds against the libiio fork pinned in libdatax `pins.json`, which is public.

## Release criteria

1. Every *in* row green in one `hw-test.yml place=all` run on the release commit.
2. `scripts/release/release_pins.py check` clean on that run's outputs, or each gap
   recorded with its reason in the release checklist. Known gap today: the Kuiper
   legs (ZC706, Z7035) record no boot-file hashes.
3. The {doc}`checklists` release checklist completed and archived with the release,
   including the timed newcomer walkthrough on real hardware.
4. `CHANGELOG.md` section dated, tag pushed, draft release reviewed and published.

## Dates (proposed)

| Date | What |
|---|---|
| 2026-12-19 | Sprint S-2026-12-08 ends: release tooling merged, Z7035 Tick image recipe and FastLock design reviewed |
| 2027-01-15 | Scope freeze: stretch rows in or moved to v0.2 |
| 2027-01-22 | Release-candidate `hw-test.yml` run, pins built, checklist run |
| 2027-01-31 | Tag `v0.1.0` (target, to be confirmed) |
