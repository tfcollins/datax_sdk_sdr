# Design: libdatax P4 — AD936x FastLock timed tunes on the ADRV9361-Z7035

Date: 2026-12-06
Status: decisions confirmed by the owner 2026-12-06 (questions 1-3 below: yes, yes, hopcap's
`adrv9361` image); implementation next. Tracking: #61 (P4 item 4).
Sprint: S-2026-12-08 (S2), milestone P4 in `plan/plan.yaml`.

## Intent

Roadmap P4: "the ZU11EG and Z7035 expose the same timed API, differing only in hop mechanism
and coherence capabilities." Today libdatax refuses every timed tune on the AD936x:
`datax_device_stage_hop_table` and `datax_sched_queue_tune` return `-ENOTSUP` with "ad936x
fastlock hops arrive in P4" (`src/fhm.c`). Tick timed GPIO, device time and the scheduler
already work on any family that has Tick, so FastLock tunes are the only missing piece of the
timed API on this board. hopcap's `adrv9361` profile (hopcap
`docs/superpowers/specs/2026-11-25-adrv9361z7035-hop-design.md`, `src/hopcap/fastlock.py`)
has proven the mechanism on lablp: every hop landed 2.2 to 13.4 µs after its Tick timestamp.
This design moves that mechanism behind the existing API, without changing a public symbol.

## Mechanism (from hopcap, validated on lablp)

- Tick `gpio_out[2:0]` drives AD9361 CTRL_IN[3:1]. With Profile Pin Select (D1) and Fast Lock
  Mode Enable (D0) set in 0x25A (RX Fast Lock Setup) and 0x29A (TX Fast Lock Setup), one 3-bit
  code selects RX profile k and TX profile k together.
- Loading the bank: turn the driver's pin control off (`adi,rx-fastlock-pincontrol-enable` and
  `adi,tx-fastlock-pincontrol-enable` debug attributes = 0); for each profile k write the RX LO
  then `fastlock_store k` on `altvoltage0`, the TX LO then `fastlock_store k` on `altvoltage1`;
  `fastlock_recall 0` on both; read 0x25A and 0x29A back (mode enable, profile 0, pin select off).
- Park CTRL_IN at code 0 through Tick, then read-modify-write D1|D0 into both setup registers
  and read them back.
- After that, **nothing may write an LO or recall a profile**: the driver rewrites the setup
  registers on either and pin select is lost. The driver's cached LO is what the host last
  wrote, not what a pin recall selected, so LO readback proves nothing about a hop.

libdatax reaches all of it over libiio: the channel attributes directly, and the registers
through the PHY's `direct_reg_access` debug attribute (served by iiod, so no board shell is
needed, unlike hopcap's `PhyRegs`).

## Decisions (implementer's calls, for review)

1. **Same API, no new symbols.** `stage_hop_table(dev, freqs, n)` with `n` ≤ 8
   (`DATAX_LIMIT_HOP_TABLE_DEPTH` is already 8 on the AD936x, matching the 8 FastLock
   profiles the object model documents) stores profile k = `freqs[k]`;
   `queue_tune(when, ch, hz)` and a timed `set_frequency` look `hz` up in the table and queue one
   Tick `GPIO_WRITE` (mask 0b111, value k) at `when`. A frequency not in the table is `-EINVAL`
   naming it, as on the ZU11EG.
2. **RX and TX hop together.** Pin select moves both LOs with one code, so staging stores each
   frequency in both the RX and the TX profile, and a tune on any channel moves both. The API
   page says so. A table with different RX and TX frequencies per slot (hopcap allows it) is
   out of scope; it would need a new staging call. *Cost if wrong:* a later additive symbol.
3. **No priming edge.** FHM is one stage deep and edge-triggered, so the ZU11EG scheduler
   inserts a priming edge and keeps a frequency staged ahead. Pin select is a level, so a tune
   is just the code at its time: the first tune needs only the guard margin, and the "lands one
   behind" `DROPPED` case does not exist. The FHM-specific spacing rules (10 ms trigger pulse,
   20 ms between commits) do not apply; consecutive tunes need `DATAX_LIMIT_HOP_STAGE_US`
   apart, which `caps` reports after staging as 15 us: the bound of the hop window hopcap
   measured on lablp (every hop 2.2-13.4 us after its Tick timestamp), until #12 measures the
   RF settle.
4. **Reporting is opt-in on this board.** On lablp a reported Tick command waits for software
   to acknowledge the previous completion (tfcollins/tick#38), and over the Z7035's control
   path that held hops back by hundreds of milliseconds (hopcap `descriptors.py`). So
   `queue_tune` does **not** mark its edge reported on the AD936x; an application that wants a
   completion calls `datax_sched_report()` and the usual report-spacing rule applies. A reported
   tune's completion proves Tick executed the code on time; it is not an RF check (no LO
   readback is possible, see above). RF settle stays REQ-TEST-031 / #12.
5. **Reserved lines.** While a table is staged, `queue_gpio` refuses masks touching bits 2:0
   (`-EINVAL`, "lines 0-2 select the FastLock profile"), like the FHM trigger line on the ZU11EG.
6. **Immediate LO writes while staged are `-EBUSY`.** An immediate `set_frequency` or gain
   change that writes an LO would silently drop pin select. While a table is staged it returns
   `-EBUSY` ("a FastLock table is staged; destroy the context or restage to change LOs
   immediately"). Restaging turns pin select off, reloads the bank, parks and re-enables.
   Context destroy turns pin select off, recalls profile 0 and restores the driver's two
   pin-control debug attributes to what they were.
7. **Capability gate by board, not by probe alone.** `DATAX_CAP_FASTLOCK_HOP` is true only for
   an AD936x device with Tick present **and** a platform-table entry saying Tick's GPIO is wired
   to CTRL_IN on this carrier (`src/platform/table.c`: the ADRV9361-Z7035 on ADRV1CRR-FMC). IIO
   cannot tell us the wiring, and a Tick image without the route would hop nothing while every
   completion says OK. *Cost if wrong:* a new carrier needs a table line.

## Tests

- **Tier 1 (emulator and fake Tick, CI).** A fake AD9361 register seam next to `fake_tick.c`:
  `direct_reg_access` reads and writes against a register file, and `fastlock_store` /
  `fastlock_recall` set 0x25A/0x29A the way the driver does (including clearing D1, so test 6's
  `-EBUSY` guards a real failure). Golden traces for: stage 8, park, enable; tunes as GPIO
  codes at their ticks; reserved-line refusal; immediate LO `-EBUSY`; destroy restores the
  pin-control attributes; restage. The `ad936x+tick.xml` emulator fixture gains the PHY's
  debug attributes.
- **Tier 2 (lablp, #61's image).** `test_hw_timed.py` on the AD936x: stage 8 profiles, check
  0x25A/0x29A before and after pin select, queue 16 tunes at 1.25 s spacing with every fourth
  reported, completions `OK` at their requested ticks, and a late tune dropped unexecuted.
  hopcap's capture-based hop timing stays the RF-side proof until #12.

## Out of scope

External PPS (#14), RF-measured settle (#12), timed streams on the Z7035 (the VRT path, #13),
per-slot RX/TX frequency pairs (decision 2).

## Owner answers (2026-12-06)

1. RX and TX hop together for v0.1 (decision 2 stands).
2. Immediate LO writes return `-EBUSY` while a table is staged (decision 6 stands).
3. The libdatax Z7035 leg uses hopcap's `adrv9361` image (Tick and the VRT framer), #61 option B.
