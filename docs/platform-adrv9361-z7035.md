# Platform: ADRV9361-Z7035

Zynq-7035 + AD9361 SOM. The smaller target. Tick, a FastLock hop
controller and a 1G VITA 49.2 path run on it in CI; the remaining work is RF
qualification and the SDK's timed surface. Full parity with the ZU11EG is a
committed goal (roadmap P4/P5/P6), and this page is honest about what
that costs.

## Board summary

- **SoC**: Xilinx Zynq XC7Z035 (Kintex-class fabric, GTX transceivers).
- **RF**: AD9361 — 2R2T, 70 MHz–6 GHz, up to 61.44 MSPS, LVDS CMOS
  interface (no JESD204).
- **Carriers**: ADRV1CRR-BOB (breakout) and ADRV1CRR-FMC (FMC carrier;
  the FMC route exposes GTX lanes — relevant to the offload item below).
- **Timed-tune mechanism**: AD9361 fastlock — 8 stored PLL profiles
  selected by CTRL_IN pins ({doc}`timing-synchronization`).

```{eval-rst}
.. raw:: html
   :file: _static/images/platform-z7035.svg
```

## What exists today

- Stock ADI HDL reference design (`adrv9361z7035`) and Linux support:
  libdatax streaming needs nothing new. **Immediate RX/TX streaming
  validated 2026-11-23** by the `kuiper` leg of libdatax `hw-test.yml` on
  `lablp`. labgrid boots the stock Kuiper 2023_R2_P1 image
  (`adrv9361z7035_ccfmc`, LVDS, `hdl_2023_r2`). The hardware suite passes 10
  tests and skips 15 (the timed-control tests; current main skips 21, because
  the 6 P3b tests skip too). Digital loopback
  (`ad9361-phy` debug `loopback`=1) is bit-exact as TX >> 4 on both
  channels. RX throughput over `ip:` and DMA overflows (read from the RX
  core's status register) are recorded, not asserted: about 34 MB/s with
  overflows in that run, 41–47 MB/s in the controller-run P2 sessions of
  2026-11-05. Evidence:
  [libdatax docs/evidence/ci/2026-11-23-lablp](https://github.com/tfcollinsinc/libdatax/blob/main/docs/evidence/ci/2026-11-23-lablp/README.md)
  and [docs/evidence/p2](https://github.com/tfcollinsinc/libdatax/tree/main/docs/evidence/p2).
- **Tick in the vrt49 1G SFP design** (`adrv9361z7035_vrt49_sfp`): the
  vendored `axi_timed_command_scheduler`, and `vrt49_ad9361_hop_ctrl`
  at `0x44AB0000` driving the AD9361 `fastlock_select` pins from
  `gpio_out` and gating the framer's sample admission, with hop
  metadata (frequency, epoch) carried in Context packets.
  `adrv9361_tick_hop.py` preloads a fastlock bank of at most eight
  frequencies and submits absolute-time GPIO events. In that design `pps_in` is
  tied low, so Tick time is reset-relative only. See the vrt49
  [Tick hop tutorial](https://github.com/tfcollins/vrt49/blob/main/doc/source/tutorials/adrv9361-tick-examples.md)
  (private repository).
- **Evidence boundary, stated by vrt49**: control and Context/IQ
  transport passed qualification on hardware; an independent
  RF-measured hop settle has **not** been established. That vrt49 row stays
  *integration artifacts*; hopcap's rows below are *validated*.
- **Tick timed GPIO (validated).** Tick's scheduler is built into ADI's
  `projects/adrv9361z7035/ccfmc_lvds` (`hdl_2026_r1`) on a 50 MHz PL timebase
  (100 MHz does not close timing on this 7-series part). Tick's
  `lablp-repeat-hil.yml` loads the bitstream at runtime on the stock Kuiper
  card on place `lablp`, checks finite repeats and reads back `CTRL_IN[3:1]`
  (8 of 8 codes executed, zero skew). See Tick's
  [ADRV9361-Z7035 page](https://tfcollinsinc.github.io/tick-docs/adrv9361z7035-tick.html).
- **Tick-timed FastLock hop, hop-gated VRT capture, VRT timestamps
  (validated 2026-11-26 and 2026-11-30).** hopcap's `adrv9361` profile hops RX
  and TX together through the AD9361 FastLock pin select, with the same
  runtime load on the stock Kuiper card. `hw-test-adrv9361.yml` boots `lablp`
  three times: every hop landed 2.2-13.4 µs after its Tick timestamp (window
  1-15 µs, 1.25 s period), 16 of 16 capture windows per boot carried the slot's
  tone, and the VRT timestamps inside the gated windows were sample-exact
  (3,936 steps per boot, 0 errors; the gapless post-PPS short step is tracked
  in hopcap #20). Evidence: hopcap's
  [hop-timing report](https://tfcollins.github.io/hopcap/reports/2026-11-26-lablp-hop-timing.html)
  (CI [run 45842846376](https://github.com/tfcollins/hopcap/actions/runs/45842846376))
  and [timestamps report](https://tfcollins.github.io/hopcap/reports/2026-11-30-lablp-vrt-timestamps.html)
  (CI [run 46372757213](https://github.com/tfcollins/hopcap/actions/runs/46372757213)).
  The hop latency is a Tick-to-RF-tone timing measurement, not the
  RF-measured settle of REQ-TEST-031.
- **libdatax timed control and FastLock timed tunes (validated
  2026-12-07).** The stock image has no Tick, so libdatax's `lablp-adrv9361`
  leg of `hw-test.yml` boots `lablp` and loads hopcap's `adrv9361` image at
  runtime (libdatax #41). Its first run on `main` passed the FastLock suite 8/8
  ([run 47901867642](https://github.com/tfcollinsinc/libdatax/actions/runs/47901867642)). Staged tables, 8 timed tunes 1 ms apart with the
  reporting tune executed on its requested tick, `late_count` unchanged, and
  immediate LO writes refused while staged. The `fastlock-hop` and `sdk-timed`
  rows are *validated* (libdatax #42,
  [evidence](https://github.com/tfcollinsinc/libdatax/blob/main/docs/evidence/ci/2026-12-07-lablp-adrv9361/README.md)).
  Timed GPIO through libdatax is not claimed on this board, because the leg
  does not test it. Tick's own timed GPIO is validated by `lablp-repeat-hil.yml`.
- **libiio UDP sample mode sent from PL Ethernet** ([libiio UDP sample mode from PL Ethernet](https://github.com/tfcollins/vrt49/blob/main/docs/iiod-udp/platforms/z7035.md#hardware-runs), private
  repository): validated in vrt49 CI on an opt-in `IIOD_UDP_ENABLE=1` image
  over the 1G SFP, RX1 I/Q at 20 MSPS, DAQIRI socket engine, MTU 1500
  (run 47398217063). Raw DPDK/ibverbs engines, larger MTUs and higher rates
  are not qualified.
- **1G SFP network path** (1000BASE-X; at 61.44 MSPS the
  `vrt49_frame_throttle` forwards one frame in three, about 0.68 Gb/s
  on the wire; GPSDO 1PPS timestamping) and a CCFMC LVDS variant
  to host DMA. There is no Corundum port for this board and no 10G
  path. See the vrt49
  [project page](https://github.com/tfcollins/vrt49/blob/main/doc/source/projects/adrv9361z7035_sfp.md)
  (private repository).

## Runbook

This section covers SDK streaming on the stock image. The step-by-step version,
with the exact commands and the known-good versions table, is in libdatax
[docs/hardware.md](https://github.com/tfcollinsinc/libdatax/blob/main/docs/hardware.md)
("ADRV9361-Z7035 on ADRV1CRR-FMC"). The vrt49 SFP image is covered by
vrt49's [Tick hop tutorial](https://github.com/tfcollins/vrt49/blob/main/doc/source/tutorials/adrv9361-tick-examples.md)
(private repository).

1. **Image.** Kuiper 2023_R2_P1 on the SOM's SD card. Set up its boot
   partition: copy `BOOT.BIN` and `devicetree.dtb` from the
   `zynq-adrv9361-z7035-fmc` folder and `uImage` from `zynq-common` to the
   partition's root. The board autoboots
   from SD on power-on, which takes about 3 minutes.
2. **Known-good versions** (from the validating run): PL `hdl_2023_r2`
   (`2156ac7e`, `adrv9361z7035_ccfmc`, LVDS), kernel
   `6.1.70-284114-g2e8908932dfd`, stock iiod `0.26-5e1e9cb`, and host libiio
   the pinned v1 fork (libdatax `pins.json`). The fork talks to the stock v0
   iiod unchanged.
3. **Boot and run in the lab.** Dispatch libdatax `hw-test.yml` with
   `place=lablp`. Or run
   `scripts/hw/kuiper-run.sh lablp adrv9361z7035 adrv1crr-fmc <out>`, which
   asks labgrid for part `adrv9361z7035` on carrier `adrv1crr-fmc`.
4. **Run by hand.** Boot the board, set `DATAX_HW_URI=ip:<board>` and
   `DATAX_HW_IMAGE=stock`, then run `python -m pytest tests/hardware`.
5. **Expected result.** 10 passed and 21 skipped (the 15 P3a and 6 P3b tests).
6. **Known quirk.** The ADRV1CRR-FMC's USB console (CP2103) is powered by the
   board, so it appears only a few seconds after power-on. labgrid-plugins
   `ec8bf30` and later reconnect a console that drops then; libdatax pins it.
   An older pin fails the first boot with "Broken pipe".
7. **Known quirk: JTAG boot needs labgrid-plugins `ea0962d` or later.** Since
   lablp's microSD was reseated on 2026-12-06, the board boots the card on
   power-up. A JTAG bootstrap through `BootFPGASoCTFTP` with an older pin then
   fails before Linux. `ps7_init` stops at `0xF8007080` with
   `MMU section translation fault`, as in vrt49
   [run 48274364475](https://github.com/tfcollins/vrt49/actions/runs/48274364475)
   with `ec8bf30`. labgrid-plugins #212 (`ea0962d`) halts the core and forces
   physical memory accesses before `ps7_init`. With it, the vrt49 `adrv9361z7035`
   leg passed
   ([run 48494157563](https://github.com/tfcollins/vrt49/actions/runs/48494157563)).
   libdatax, hopcap #26, vrt49 `hw-test.yml`, vrt49 `hdl-adrv9361-sfp.yml`
   (vrt49 #126) and Tick's `labgrid-plugins.lock` (tick #61) all pin `ea0962d`.
   Both lablp legs of `hdl-adrv9361-sfp.yml` passed on vrt49 `ff19882`
   ([run 48820108110](https://github.com/tfcollins/vrt49/actions/runs/48820108110),
   [run 48820108177](https://github.com/tfcollins/vrt49/actions/runs/48820108177)),
   and Tick's Z7035 repeat HIL passed on `d9415e7`
   ([run 48797830768](https://github.com/tfcollinsinc/tick/actions/runs/48797830768)).

### Runbook: Tick and hopcap (bitstream loaded at runtime)

Tick's timed GPIO and hopcap's FastLock hop with gated VRT capture use their
own bitstreams. Neither writes the SD card: the board boots stock Kuiper, and
the session loads the PL at runtime through the FPGA manager. The AD9361 has
no JESD link, so a runtime load is safe on this board (unlike the ZU11EG).
`adi-lg --power-down` afterwards returns the board to stock Kuiper.

1. **Known-good versions.**
   - ADI HDL `hdl_2026_r1`, Vivado 2025.1 (both workflows build on the lab
     runner).
   - Tick runs at 50 MHz in the PL: 100 MHz does not close timing on this
     part with retained-slot repeats.
   - Kernel `6.1.70-284114-g2e8908932dfd`, the stock Kuiper 2023_R2_P1
     kernel. Modules are cross-built against an ADI Linux `2023_r2_p1`
     checkout with the committed Kuiper config
     (`ci/lablp/kuiper-2023_r2_p1-zynq-adrv9361-z7035.config.gz` in tick).
     A vermagic mismatch is refused at load.
   - The `.bin` the FPGA manager loads is the bootgen byte-swapped image of
     the bitstream.
2. **Tick alone** (`lablp-repeat-hil.yml`). It loads the bitstream with
   `scripts/lablp_tick_runtime_load.sh`, then runs the finite-repeat test and
   the `CTRL_IN[3:1]` readback (`scripts/lablp_ctrl_in_check.py`). Steps and
   pin mapping:
   [Tick on the ADRV9361-Z7035](https://tfcollinsinc.github.io/tick-docs/adrv9361z7035-tick.html).
3. **hopcap** (`hw-test-adrv9361.yml`, three cold boots by default). It sets
   AD9517 OUT4 to 125 MHz, loads the PL, applies the overlay, loads the Tick
   and vrt49 modules, and restarts `iiod`. It then runs the FastLock plan and
   checks every hop against its Tick timestamp and the VRT timestamps. Steps:
   [Run on the ADRV9361-Z7035](https://tfcollins.github.io/hopcap/how-to/adrv9361-lablp.html).
4. **Expected result.**
   - Tick: the repeat test and 8/8 `CTRL_IN` codes executed with zero skew.
   - hopcap: every hop lands 1–15 µs after its Tick timestamp (2.2–13.4 µs
     measured), and gated VRT timestamps are sample-exact.
   - The gapless post-PPS short step is report-only
     ([hopcap#20](https://github.com/tfcollins/hopcap/issues/20)).
5. **Evidence.**
   - [hop timing report](https://tfcollins.github.io/hopcap/reports/2026-11-26-lablp-hop-timing.html)
   - [VRT timestamps report](https://tfcollins.github.io/hopcap/reports/2026-11-30-lablp-vrt-timestamps.html)
   - the passing runs listed on {doc}`platform-parity` and in tick's and
     hopcap's CI on `main`.

## Reproduce

All three run on place `lablp` through the lab's self-hosted runner and labgrid.
The commands are also on {doc}`platform-parity`.

```sh
gh workflow run hw-test-adrv9361.yml -R tfcollins/hopcap           # inputs: boots (default 3), plan
gh workflow run lablp-repeat-hil.yml -R tfcollinsinc/tick             # collaborators only
gh workflow run hw-test.yml -R tfcollinsinc/libdatax -f place=lablp   # owner dispatch on main
```

`hw-test-adrv9361.yml` builds the bitstream and ARMv7 modules on the runner
first (Vivado 2025.1 and an ADI Linux `2023_r2_p1` checkout, per hopcap's
[how-to](https://tfcollins.github.io/hopcap/how-to/adrv9361-lablp.html)), so a
run takes hours, not minutes.

## Remaining work (roadmap P4)

What is still open (tracked as #12-#14):

1. RF-measured fastlock settle (REQ-TEST-031) with scope or spectrum
   evidence (#12).
2. **Decided 2026-12-01 (#13): the VRT framer path is the SDK's timed-streaming
   path on this board.** `STREAM_GATE` and `TIMESTAMPS` are already validated
   there (hopcap #16, #19), so no DMA-path timestamp tagger or Tick-driven DMA
   gate (the ZU11EG's P3b mechanism) is built for the Z7035. Untimed streaming
   stays on the DMA path. Timed streams are limited to what the 1G SFP VRT link
   carries (see the 10G offload path below). What is left is item 4's
   libdatax leg on a Tick+VRT image. Reversible: the DMA-path tagger remains
   possible later.
3. An external PPS route for `pps_in` (#14). The hopcap image times the VRT
   stream from a PPS generated in the fabric.
4. A libdatax image and `hw-test.yml` leg with Tick on this board: **done
   2026-12-07 (#61).** The `lablp-adrv9361` leg boots `lablp`, loads hopcap's
   `adrv9361` image at runtime and runs the FastLock suite; its first run on
   `main` passed 8/8 ([run 47901867642](https://github.com/tfcollinsinc/libdatax/actions/runs/47901867642)). Booting it over JTAG needed
   labgrid-plugins #212 and removing the place's FSBL step. The tier-2 packet
   gap seen on the bench (about 6% and 20% of board-sent VRT packets missing at
   the host) is explained, not loss. The framer is enabled before the host
   receiver binds its port, so the first packets go to a closed port. The
   window is fixed, so short runs lose a larger share. hopcap #24 now records
   the framer counters at the moment the receiver starts.
5. Runbook (REQ-DOC-004): done. See [Runbook](#runbook) above, which covers both
   the stock-image SDK flow and the runtime-loaded Tick and hopcap images.

Acceptance criteria (traced in {doc}`requirements-test`):

- driver probes; measured tick rate reported and sane;
- timed-GPIO staircase example passes with scope evidence;
- timed capture (`start_at`) delivers tick-exact first-sample timestamps;
- fastlock hop scan: settling within AD9361 fastlock spec, hops confirmed
  on-time through the completion path.

## 10G offload path (roadmap P5, still highest-risk)

The honest hard part. The 1G SFP path is shipped and forwards one
frame in three at 61.44 MSPS (about 0.68 Gb/s on the wire); 10G on the
FMC carrier's GTX lanes is the unshipped part. Z7035 GTX lanes can carry 10GBASE-R, but a Corundum
port for this board means a new ethernet wrapper (PHY on GTX), a board
top-level integration, carrier pinout for SFP/FMC-mounted cages, and
resource-fit work in a fabric much smaller than the ZU11EG's. It is
scheduled as its own phase gate and explicitly allowed to slip without
dragging P4 parity ({doc}`roadmap`).

**MVP fallback, stated plainly:** PS GigE carries control and telemetry
(`NET_OFFLOAD_NIC` absent); streaming stays on the DMA path. Every SDK
feature except the two `NET_OFFLOAD_*` capabilities works over the
fallback.

## Capability profile

See the canonical matrix in {doc}`api-object-model`. Summary: streaming
at P2 (validated); `TIMED_COMMANDS`/`RX_ARM`/`TX_ARM`/`STREAM_GATE`/`TIMESTAMPS`/
`FASTLOCK_HOP` at P4; `NET_OFFLOAD_NIC` at P5 (new wrapper);
`NET_OFFLOAD_SAMPLES` at P6, channel/rate subsets only. `FHM_HOP`, `MCS`,
`PHASE_COHERENT` are structurally n/a (single chip). Infrastructure
status per row is in {doc}`support-matrix`: `TIMED_COMMANDS`,
`FASTLOCK_HOP`, `STREAM_GATE` and `TIMESTAMPS` infrastructure is *validated*
(Tick and hopcap; the gate and timestamps on the VRT path, which is this
board's timed-streaming path, #13); no DMA-path gate or timestamp tagger is
planned.
