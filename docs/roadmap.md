# Roadmap

Seven phases. Each exits on acceptance criteria traced to
{doc}`requirements-test` IDs; capabilities flip in the
{doc}`api-object-model` matrix only at phase exit (REQ-TEST-042).
The operating rhythm that runs these gates — per change, nightly,
per phase, per release — is {doc}`requirements-process`.

```{mermaid}
graph TD
    P0[P0 — documentation site<br/>this site, published] --> P1[P1 — SDK skeleton<br/>context/device over libiio]
    P1 --> P2[P2 — streaming MVP<br/>both boards, stock designs]
    P2 --> P3[P3 — timed control ZU11EG]
    P2 --> P4[P4 — Tick port Z7035<br/>= full API parity]
    P3 --> P4
    P3 --> P5[P5 — Corundum integration]
    P4 --> P5
    P5 --> P6[P6 — VITA-49 RF-sample offload]

    I[infrastructure delivered:<br/>tick · vrt49 · hopcap on ZU11EG] -.-> P3
    I -.-> P5
    I -.-> P6
    G3{{gate: Z7035 10G GTX wrapper<br/>feasibility — may slip alone}} -.-> P5
```

## P0 — Documentation site

**Status: done.** This site, published and green. **Exit**:
REQ-TEST-040 live (CI `-W` + linkcheck + Pages deploy).

## P1 — SDK skeleton

**Status: done (2026-11-04).** First code task. `libdatax` context/device
over libiio + Python bindings + capability framework. Runs against
*any* IIO device — no Tick, no target hardware needed. **Exit**:
REQ-TEST-001/002 passing; API matches {doc}`api-c-core` or the doc is
amended first (REQ-DOC-001).

## P2 — Streaming MVP

**Status: done (2026-11-05).** libdatax streams (RX/TX, one-shot and cyclic, zero-copy) validated on both labgrid places: `lablp` 10/10 and `tron` 12/12, digital loopback bit-exact on every channel. tron ran an HDL `main` PL, not stock 2023_R2 ({doc}`platform-adrv9009-zu11eg`). On 2026-11-11 libdatax `hw-test.yml` ran green on `tron` through a lab runner, so the ZU11EG rows are *validated*. On 2026-11-23 its `kuiper` leg (labgrid boots the catalog Kuiper image) ran green on `lablp` and on the ADRV9009/ZC706 (place `nemo`), so the Z7035 and ZC706 streaming rows are *validated* too (REQ-TEST-041/042).

Stream objects over AXI-DMAC on both boards, stock reference designs.
Immediate start/stop, RX/TX, cyclic TX, zero-copy paths. The transport is
libiio v1 blocks over the stock DMA devices, reached from the host
through the boards' stock `iiod`; vrt49's `vrt49://` backend needs
libiio v0 and its network-sample surface is P6 (design:
`specs/2026-11-05-libdatax-p2-streaming-design.md`). **Exit**:
REQ-TEST-021 smoke green on both labgrid places; REQ-TEST-030's digital
loopback part on both.

## P3 — Timed control, ADRV9009-ZU11EG

**Status: P3a done (2026-11-06); P3b done (phase exit 2026-12-01).** P3 is split in two (design:
libdatax `docs/superpowers/specs/2026-11-05-libdatax-p3a-timed-control-design.md`).
**P3a** exposes what tron's existing fabric already does: the scheduler (timed
GPIO, completions, events), FHM timed tunes on chip A, device time with a PPS
fallback (hopcap's Tick PPS selector uses Corundum's PTP PPS when nothing drives
the external input) and MCS verification. Hardware-proven on `tron`; the
matrix rows are *validated* by libdatax `hw-test.yml` (first green run
2026-11-11, REQ-TEST-041/042). `PHASE_COHERENT` stays false: the device tree has
no RF PLL phase sync. **P3b** adds the HDL for timed DMA streams on this board
(a fabric gate on the RX and TX DMA paths driven by Tick's `STREAM_GATE`
level, not a `data_offload`; a oneshot timestamp tagger on RX block 0; a
chip-B FHM trigger) and then
`stream_start_at`, stream gating and DMA timestamps; REQ-TEST-022's timed-capture
and gated-burst items move there. Open for either half: REQ-TEST-031 settle and
REQ-TEST-032 phase-coherence measurements need RF cabling on `tron`.

P3b state on 2026-12-01 (stages are issues under #28):

- **S3, libdatax on a fake Tick: merged** (libdatax #24, 2026-11-24).
  `start_at` for RX and TX, block-0 hardware timestamps with derived later
  blocks, TX stream gating and chip-B timed tunes, tested without a board.
- **S4, hardware suite on `tron`: merged** (libdatax #25 and #26,
  2026-11-24). The `timed-dma` boot set is hopcap's `p3b-timed-dma` profile.
  The first image clocked Tick from the PS clock, and the converter clock
  drifted against it by about 7–11 ppm (#40). The owner took option 1: #26
  rebuilt the image with Tick on `core_clk_a` (HMC7044 channel 6, 122.88 MHz).
  The drift is gone, and gated-burst edges land a constant 7 frames early,
  which the suite pins as `tx_gate_edge_offset_frames`. On `tron` the suite
  passed 33 of 33 on the second boot of that image (libdatax #26, comment of
  2026-11-24).
- **S5, phase exit: done** (libdatax #28 and #29, 2026-12-01).
  - The loopback offset moving by one JESD multiframe between boots (#41)
    was ruled fixed per boot, quantized to 32 frames, and the suite asserts
    that.
  - Three consecutive `hw-test.yml` runs on main, each a fresh boot of
    `tron`, passed 33 of 33.
  - `timed-dma` is in the scheduled set, and the ZU11EG `RX_ARM`,
    `STREAM_GATE` and `TIMESTAMPS` rows are validated by libdatax.
  - Open follow-up: RX mid-stream gating (#39).

The timed API surface (`start_at`, scheduler, FHM hops, MCS) on `tron`.
Both gates this phase once carried are satisfied: Tick is validated on
`tron` and the `hdl_2026_r1` regression is resolved
({doc}`platform-adrv9009-zu11eg`). P3 is now the phase that exposes
through `libdatax` what tick and hopcap already prove.

**Exit**: REQ-TEST-022 timed suite + REQ-TEST-031/032 with evidence
artifacts (REQ-TEST-023); ZU11EG matrix row flips to P3 capabilities.

## P4 — Tick on ADRV9361-Z7035 · full parity milestone

Tick and a fastlock hop controller already ship inside vrt49's 1G SFP
design for this board. Since 2026-11-26 the Tick-timed FastLock hop, the
hop-gated VRT capture and (2026-11-30) sample-exact VRT timestamps are
*validated* on `lablp` by hopcap's `hw-test-adrv9361.yml`, and Tick's own
timed GPIO by `lablp-repeat-hil.yml`. Since 2026-12-07 libdatax timed
control and FastLock timed tunes are *validated* on `lablp` by the
`lablp-adrv9361` leg of libdatax `hw-test.yml` (run 47901867642, 8/8). What
remains is listed on {doc}`platform-adrv9361-z7035`: RF-measured settle, a libdatax leg on the VRT path (the board's timed-streaming
path, #13), PPS route, runbook.
**Exit**: REQ-TEST-022 + REQ-TEST-031
on the Z7035 — at which point **both boards expose the same timed
API**, differing only in hop mechanism and coherence capabilities.

## P5 — Network plane through vrt49

ZU11EG: delivered infrastructure — Tick, the vrt49 framer and Corundum
coexist in hopcap's bitstream, with the NIC also available as
control/telemetry plane ({doc}`platform-adrv9009-zu11eg`). Z7035: the
1G SFP design is the shipped path; the **10G GTX wrapper** stays
flagged highest-risk and may slip independently without dragging the
rest of P5 (the Z7035 fallback stays PS GigE). **Exit**: REQ-TEST-033
NIC tier on ZU11EG (and Z7035 if the wrapper lands); `NET_OFFLOAD_NIC`
flips accordingly.

## P6 — RF-sample offload

The VITA 49.2 packetizer ({doc}`streaming-model`) is vrt49's framer,
delivered on the ZU11EG and exercised by hopcap. Remaining: the
`libdatax` surface, TX via the vrt49 deframer, Z7035 channel/rate
subsets, and the 100G VCU118 + DAQ3 tier with the libiio `daqiri:`
backend as receiver. **Exit**: REQ-TEST-033 packetizer integrity at
rated load; `NET_OFFLOAD_SAMPLES` flips.

## External dependencies, named

| Dependency | Owner | Phases |
|---|---|---|
| Tick kernel fast path (bulk submit / IRQ completions) | Tick project | improves P3+, API-neutral by design ({doc}`api-c-core`) |
| hopcap upstream PRs: `VRT_FABRIC_HOP_ENABLE` to vrt49, `--system-top` to Tick | hopcap | P3 |
| `mqnic` mainline-quality driver | corundum-zcu102-fmcomms2 effort | P5 |
| Corundum upstream pin refresh | Corundum / ADI HDL | P5 |
| libiio `feature/daqiri-udp` upstreaming | libiio fork | P6 |
| VCU118 + DAQ3 UDP bitstream for the DAQIRI path | vrt49 | P6 |
| labgrid place for the 100G host NIC | lab infrastructure | P6 |
