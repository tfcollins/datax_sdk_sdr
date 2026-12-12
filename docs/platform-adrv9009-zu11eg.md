# Platform: ADRV9009-ZU11EG

ZU11EG SOM + dual ADRV9009 on the ADRV2CRR-FMC carrier. The full-featured
reference target: JESD204B, HMC7044 clocking, dedicated SFP+, and the board on
which the whole stack is proven: Tick, vrt49's Corundum 10G VITA 49.2
path, and the hopcap application.

## Board summary

- **SoC**: Xilinx Zynq UltraScale+ XCZU11EG.
- **RF**: 2× ADRV9009 — 4R4T total, up to 245.76 MSPS, JESD204B, behind
  an HMC7044 for MCS-capable clock/SYSREF distribution.
- **Carrier**: ADRV2CRR-FMC — dedicated SFP+ interface, the substrate for the
  Corundum NIC variant.
- **Timed-tune mechanism**: Talise FHM, hop-triggered by an ARM GPIO
  ({doc}`timing-synchronization`).

```{eval-rst}
.. raw:: html
   :file: _static/images/platform-zu11eg.svg
```

## What exists today

- Stock ADI HDL reference design + Linux (JESD204-FSM) support — P2
  streaming needs nothing new. **P2 streaming proven on hardware
  2026-11-05** on `tron` (12/12); matrix *validated* by libdatax `hw-test.yml` on the nemo lab runner, 2026-11-11 (stock image). The PL was **not** stock 2023_R2: it was
  the recovery bitstream (sha256 `a22f4cf6…`, `hdl_system_id` HDL `main`
  `085a6ed7`, 2026-06-09), with the stock 2023_R2 Kuiper kernel and DTB
  and stock `iiod` 0.26. On this image `axi-adrv9009-tx-hpc` names its
  scan channels `voltage0..7` (interleaved I/Q), while RX uses
  `voltage{n}_i/_q`. Digital loopback needs `bist_framer_a_loopback`=1 on
  both phys (register 0x1532 bit 7). It is bit-exact on all four channels
  with I and Q exchanged and unit gain; an RF loopback would confirm the
  TX I/Q orientation independently (REQ-TEST-030 RF part). RX streams at
  about 53 MB/s for one channel (recorded). Evidence:
  [libdatax docs/evidence/p2](https://github.com/tfcollinsinc/libdatax/tree/main/docs/evidence/p2).
- **P3a timed control proven on hardware 2026-11-06** (matrix *validated* by
  libdatax `hw-test.yml` on the nemo lab runner, 2026-11-11, hopcap-sfp image) on `tron`, on hopcap's SFP image with
  the Tick PPS selector. Through `libdatax`: a GPIO staircase on exact ticks,
  a late command dropped without executing, FHM timed tunes on chip A (hop
  schedule with the priming edge onto `fhmInitFrequency`, dense hops, exact
  PLL readback across 2.4-2.5 GHz), PPS-aligned device time with nothing on
  the external PPS input (Corundum's PTP PPS is the fallback), and MCS
  verification. The first timed tune must be at least now + 20 ms ahead on
  this board. On this image TX DMA feeds vrt49's deframer, so the P2 TX tests
  skip and P2 RX runs as the regression. Evidence:
  [libdatax docs/evidence/p3a](https://github.com/tfcollinsinc/libdatax/tree/main/docs/evidence/p3a).
- **Tick, validated on `tron`** (`hdl_2026_r1`, Vivado 2025.1):
  scheduler at PS-physical `0x8600_0000`, measured 99.9989 MHz tick
  rate, JTAG production boot with the Tick PL in place before Linux
  and the dual-Talise JESD stack healthy alongside it; timed Talise FHM
  hop validated closed-loop — 5/5 edges, 0-tick skew, exact PLL
  readback — via the internal `TAL_GPIO_0` route. Evidence:
  [ZU11EG bring-up](https://tfcollinsinc.github.io/tick-docs/adrv9009-zu11eg-bringup.html),
  [FHM hop](https://tfcollinsinc.github.io/tick-docs/adrv9009-fhm-hop.html).
- **vrt49 Corundum 10G path**: the `adrv9009zu11eg_vrt49_corundum`
  reference design places the VITA 49.2 framer between `util_cpack2`
  and `axi_dmac`, streams IF Data over UDP on the dedicated 10G SFP+ port,
  and pairs with `iiod-vrt49` on the
  target and the `vrt49://` libiio backend on the host. The software
  path runs nightly over labgrid; the Corundum image passed its 9/9
  qualification on `tron`. Evidence:
  [hardware results](https://github.com/tfcollins/vrt49/blob/main/doc/source/tutorials/hw-results-zu11eg.md),
  [project page](https://github.com/tfcollins/vrt49/blob/main/doc/source/projects/adrv9009zu11eg.md)
  (private repository).
- **libiio UDP sample mode sent from PL Ethernet**
  ([hardware runs](https://github.com/tfcollins/vrt49/blob/main/docs/iiod-udp/platforms/zu11eg.md#hardware-runs),
  private repository): validated in vrt49 CI on an opt-in `IIOD_UDP_ENABLE=1`
  image over the 10G SFP+, RX0 I/Q at 245.76 MSPS (7.86 Gb/s), DAQIRI socket
  engine, MTU 1500 (runs 47319545720 and 47409843118). Raw DPDK/ibverbs
  engines and MTU 9000 are not qualified. Known intermittent: the push run of
  the UDP image's workflow, `hdl-corundum-iiod-udp.yml`, on vrt49 main
  `b3dff12` ([48746339908](https://github.com/tfcollins/vrt49/actions/runs/48746339908))
  failed `ramp_60s` because the host ran out of free receive blocks; the
  framer dropped nothing and the cause is not established
  ([vrt49#127](https://github.com/tfcollins/vrt49/issues/127), open). The
  nightly judges this row by that workflow, so it reports the row red until a
  later main run passes.
- **hopcap, end to end**: Tick fires the FHM GPIO; `vrt49_fhm_hop_ctrl`
  closes sample admission, waits a settle delay, emits a hardware
  Context packet carrying the hop frequency and epoch, then opens a
  capture window; data leaves over the dedicated SFP+ link and the host writes
  SigMF with sample-exact VRT timestamps. Runs nightly. Evidence:
  [first tron run](https://tfcollins.github.io/hopcap/reports/2026-10-23-tron-first-run.html),
  [VRT timestamps](https://tfcollins.github.io/hopcap/reports/2026-10-25-tron-vrt-timestamps.html).
- **P3b timed streams on the `timed-dma` image (validated, P3b phase exit
  2026-12-01).** libdatax `hw-test.yml` on main (`59922ea`) passed 33 of 33 on
  three consecutive JTAG boots of `tron` (runs
  [46724171079](https://github.com/tfcollinsinc/libdatax/actions/runs/46724171079),
  [46727307456](https://github.com/tfcollinsinc/libdatax/actions/runs/46727307456),
  [46729631226](https://github.com/tfcollinsinc/libdatax/actions/runs/46729631226)).
  - **Timed capture:** block 0's hardware timestamp is exactly T + (1 + 8
    stripped frames), and Tick's edge capture equals T. Tick runs on
    `core_clk_a` (122.88 MHz), so one tick is two RX samples at 245.76 MSPS.
  - **TX and RX `start_at` from the same Tick edge:** the first-sample offset
    is identical over 10 runs within a boot. Across boots it moves by whole
    32-frame JESD multiframes, so it is 13 + n·32 (#41, ruling (a)); these
    boots measured 109.
  - **TX gated burst:** both edges land on a constant 7 frames early
    (`tx_gate_edge_offset_frames` in `images.json`), with spread 0.
  - **Chip B:** timed tunes pass.
  - The `RX_ARM`, `STREAM_GATE` and `TIMESTAMPS` rows are validated by libdatax
    on this image. Mid-stream RX gating is follow-up work (#39). The evidence
    is in
    [docs/evidence/ci/2026-12-01-tron-timed-dma](https://github.com/tfcollinsinc/libdatax/blob/main/docs/evidence/ci/2026-12-01-tron-timed-dma/README.md),
    and the image is now in the scheduled run.
- Related, in progress elsewhere: mainlining-quality `mqnic` driver work
  (netdev/NAPI/devlink/PTP) in the corundum-zcu102-fmcomms2 effort. The
  SDK plans against that driver for the NIC-as-control-plane use; the
  sample path above does not depend on it.

## Runbook

The step-by-step version, with the exact commands and the known-good versions
table, is in libdatax
[docs/hardware.md](https://github.com/tfcollinsinc/libdatax/blob/main/docs/hardware.md)
("ADRV9009-ZU11EG").

1. **Images.** This board does not run a stock Kuiper image for SDK work. It
   runs one of three boot sets (bitstream, `psu_init.tcl`, kernel `Image`,
   `system.dtb`) pinned by SHA-256 in libdatax `tests/hardware/images.json`:
   - `stock` (HDL `main` `085a6ed7` PL with the Kuiper 2023_R2 kernel and
     device tree) for streaming;
   - `hopcap-sfp` (hopcap `ac07d56`, XSA `6292e762`: Tick, the FHM trigger
     and the Tick PPS selector) for timed control;
   - `timed-dma` (hopcap `daebc81`, XSA `fca16ba7`: `hopcap-sfp` plus Tick's
     DMA gates, the RX capture tagger, chip B's FHM pin and the stock TX DMA)
     for timed streams.
   The files are kept on the lab runner and JTAG-booted through
   labgrid. **There is no public download for them yet**, so outside the lab
   this board cannot be reproduced from these docs alone.
2. **Known-good versions.** iiod is stock `0.26-5e1e9cb`. The kernel is
   `6.1.70-284114-g2e8908932dfd` (`stock`) or hopcap's build
   `6.1.70-g2e8908932dfd-dirty` (`hopcap-sfp` and `timed-dma`). Host libiio is the pinned v1
   fork (libdatax `pins.json`).
3. **Run in the lab.** Dispatch libdatax `hw-test.yml` with `place=tron`. The
   job boots each image in turn, verifies its hashes, runs the suite and powers
   the board off.
4. **Run by hand.** Boot an image, set `DATAX_HW_URI=ip:<board>` and
   `DATAX_HW_IMAGE=stock`, `hopcap-sfp` or `timed-dma`, then run
   `python -m pytest tests/hardware`.
5. **Expected result.** On `stock`, streaming passes and timed control skips.
   On `hopcap-sfp`, timed control and RX pass, and TX skips, because TX DMA
   feeds vrt49's deframer on that image. `timed-dma` runs the P2, P3a and P3b
   suites with nothing skipped. The default `image=all`, which the schedule
   also runs, boots all three images. `image=timed-dma` boots only that one.
6. **Never reprogram the PL at runtime.** It kills the JESD links; reboot with
   the other image instead.

## RX mid-stream gating (#39)

**Not supported yet.** On this board `datax_sched_queue_stream_gate()` on an RX
stream returns `-ENOTSUP` ("RX gating needs a DMA with end-of-burst (tlast) on
this image"). RX `start_at` and TX gating are validated (above). The design
record is libdatax `docs/superpowers/specs/2026-11-23-libdatax-p3b-timed-streams-design.md`,
decision 5 and spike G6.

**Reproduce today's behaviour (no board).** In a libdatax checkout built as its
README describes, against the pinned libiio fork built with
`-DWITH_EMU_BACKEND=ON -DWITH_IIOD_EMU=ON`:

```sh
ctest --test-dir build -R '^stream_timed_test_gate_rx_enotsup$' --output-on-failure
```

The test passes while RX gating is unsupported. When support lands, this is the
test whose expectation changes.

**Short-block transport status.** The transport prerequisite is merged as
[libiio#8](https://github.com/tfcollins/libiio/pull/8), commit
[`5f71e535`](https://github.com/tfcollins/libiio/commit/5f71e5351be729df7d2371868b4fd73390132f8b)
on `feature/daqiri-udp`, and libdatax pins that revision in
[libdatax#38](https://github.com/tfcollinsinc/libdatax/pull/38). Its exact-head
and post-merge CI found `iio_block_get_bytes_used()` and passed the four
short-block stream tests. This board's current image remains unsupported because
its RX DMA is still FIFO-source and cannot end a transfer on gate close.

| Layer | Status | Location |
|---|---|---|
| HDL, AXIS-source `axi_dmac` | Still required: an early-`tlast` length (`PARTIAL_XFER_LEN`) needs an AXIS-source RX DMA. This board's current DMA has a FIFO source (`DMA_TYPE_SRC 2`). | hopcap `timed-dma` profile |
| ADI Linux 6.1 IIO dmaengine buffer | Passes: `bytes_used -= residue` on the dequeued block. | — |
| libiio v1 local backend | Implemented and pinned: preserves mmap dequeue length and accepts short RX blocks. | `local-mmap.c` |
| iiod block protocol | Implemented and pinned: propagates the dequeued payload length. | `iiod/responder.c` |
| libiio v1 API | Implemented and pinned: `iio_block_get_bytes_used()`. | `include/iio/iio.h` |

**Remaining prerequisite.** Rebuild hopcap `timed-dma` with an AXIS-source RX
DMA that ends a transfer on gate close.

**Acceptance.** Run `tron` with the rebuilt image, then verify that
`queue_stream_gate` on RX closes the stream mid-stream and the block arrives
with its true `bytes_used`.


**Pass:** `queue_stream_gate` on RX closes the stream mid-stream, and the block
arrives with its true `bytes_used`.

## The release fork (resolved)

Tick's validated base on this board is `hdl_2026_r1` / Vivado 2025.1,
built stock. The one deliberate cache-coherency deviation Tick carries
is in its ZCU102 flow (`prepare_adi_hdl.py` pins `CACHE_COHERENCY`
off there), documented in Tick's README release note; the ZU11EG
project has no such pin. The regression gate that the {doc}`roadmap`
once carried is closed: Tick, the vrt49 Corundum design and hopcap's
combined bitstream all build from the same release.

## Tick hardware validation (done)

Of the acceptance ladder the SDK asked for, driver probe, timed GPIO
and the scheduler-triggered Talise FHM hop are passed; the evidence is
linked above and summarised in {doc}`support-matrix`. Timed capture
with tick-exact timestamps exists only on the VRT path (hopcap's
timestamps come from the vrt49 framer; the Tick tagger on the DMA path
is the `timed-dma` image's). The P3b DMA gate (Tick `STREAM_GATE` driving a
fabric gate in front of `util_cpack` and after `axi_tx_fifo`) and the
oneshot tagger on RX block 0 are built into that image and pass libdatax's
suite on `tron` (see above; validated at P3b phase exit). What remains is
the scope-evidence staircase against PPS (REQ-TEST-023)
that Tick's `tron` suite does not yet produce. Exposing the scheduler, FHM
hops, PPS time and MCS through `libdatax` is done (P3a)
({doc}`roadmap`).

## Network and sample plane (delivered by vrt49, exercised by hopcap)

Coexistence of Tick, the vrt49 framer and Corundum in one design is a
built, timing-clean bitstream in hopcap (`system_bd_fabric_hop.tcl`).
The packetizer this page once described as future work is vrt49's
`axi_vrt49_framer`; the block-level walk in {doc}`hdl-datapath-corundum`
still describes the datapath. What remains for P5 and P6 on this board
is the `libdatax` surface and the TX direction: the vrt49 deframer
exists in HDL but hopcap does not exercise it. The hopcap
[example page](https://tfcollins.github.io/hopcap/example.html) shows
the dataflow and the first captures.

## MCS

Dual-chip phase coherence is this platform's defining capability; the
procedure and the SDK contract (`run_mcs()`, live `PHASE_COHERENT` state,
coherence-gated streams) are specified in {doc}`timing-synchronization`.
In P3a `run_mcs()` verifies the JESD and MCS state that the kernel's
JESD204 FSM already ran at boot; it does not re-run the sequence.
`PHASE_COHERENT` stays false because the device tree enables no RF PLL
phase sync, and the cross-chip phase measurement (REQ-TEST-032) needs RF
cabling `tron` does not have yet.

## Capability profile

See the canonical matrix in {doc}`api-object-model`. Summary: streaming
at P2; `TIMED_COMMANDS`/`RX_ARM`/`TX_ARM`/`STREAM_GATE`/`TIMESTAMPS`/
`FHM_HOP`/`MCS`/`PHASE_COHERENT` at P3; `NET_OFFLOAD_NIC` at P5 (upstream
variant + coexistence); `NET_OFFLOAD_SAMPLES` at P6. `FASTLOCK_HOP` is
n/a (no AD936x). Infrastructure status per row is in
{doc}`support-matrix`: `TIMED_COMMANDS` and `FHM_HOP` are validated;
`STREAM_GATE` and `TIMESTAMPS` are validated on the VRT path through
hopcap; `RX_ARM`/`TX_ARM` on the DMA path are P3b (the DMA gate; no `data_offload`),
validated by libdatax `hw-test.yml` on `tron` at the P3b exit (2026-12-01), with
RX mid-stream gating still unsupported (see "RX mid-stream gating" above);
`PHASE_COHERENT` has no infrastructure row yet. libdatax P3a adds `timed-gpio`,
`fhm-hop`, `sdk-timed` and `mcs` rows for this board (validated by
`hw-test.yml`); `MCS` is verification only and `PHASE_COHERENT` is
unreachable on the current device tree.
