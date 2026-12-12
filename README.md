# DataX SDR SDK

**A streaming-radiohead SDK for ADI SDR platforms.**

DataX SDR SDK provides a simplified API for timed SDR control and streaming
above the existing ADI IIO drivers and HDL reference designs. It combines:

- **libiio** as the transport and control substrate,
- **[Tick](https://tfcollinsinc.github.io/tick-docs/)** — an FPGA-resident timed-command
  scheduler — for hard-timed control (timed tuning, gated streaming, TDD,
  multi-device alignment),
- **[Corundum](https://github.com/corundum/corundum)** FPGA NIC designs for the
  high-speed network plane, with a roadmap path to direct RF-sample offload.

The radio is treated as a *streaming radiohead*: a stream endpoint with a small
set of well-defined, software-controlled functions (tune, gain, stream on/off,
timed actions) — not a register playground.

First targets: **ADRV9361-Z7035** and **ADRV9009-ZU11EG**, with the
ADRV9009 on ZC706 as a third streaming board. Check the
[support matrix](docs/support-matrix.md) for what has actually been tested on
each platform; targeting a board does not imply feature parity.
[Platform parity](docs/platform-parity.md) compares each board with the
ZU11EG reference and lists the command that re-runs every validated row.

Where the SDK stands (2026-12-07, detail in the [roadmap](docs/roadmap.md)
and the [living plan](plan/plan.yaml)):

- libdatax immediate streaming (P2) is validated on all three boards.
- On the ZU11EG, libdatax timed control (P3a) and timed streams (P3b:
  `start_at`, TX stream gating, RX block timestamps) are validated in CI;
  P3b exited on 2026-12-01.
- On the Z7035 (P4), libdatax timed control (FastLock timed tunes, the
  scheduler and Tick device time) is validated in CI by the `lablp-adrv9361`
  leg of libdatax's `hw-test.yml` (run 47901867642, 2026-12-07). Timed
  streams on the Z7035 (the VRT path, #13) are still open. libdatax timed
  control has not run on the ZC706.
- Below the SDK, Tick timed GPIO is validated on all three boards. The ZU11EG
  (`tron`) and the Z7035 (`lablp`) both have VITA 49.2 framing in the FPGA
  with Tick-timed hopping and gated capture (hopcap CI), and both have libiio
  UDP sample mode sent from PL Ethernet validated in vrt49 CI (10G on the
  ZU11EG, 1G on the Z7035).

## Integration hub

Start here for the [SDK architecture](docs/architecture-proposal.md), API
specification, [requirements](docs/requirements-test.md), and
[cross-project roadmap](docs/roadmap.md). This repo owns those contracts and the
published support matrix; the code, build recipes, and test evidence live with
the projects that produce them.

| Project | Owns |
|---|---|
| [libdatax](https://github.com/tfcollinsinc/libdatax) | SDK implementation: C library and Python bindings. |
| [Tick](https://tfcollinsinc.github.io/tick-docs/) | FPGA timed-command scheduler and its software interfaces. |
| [vrt49](https://github.com/tfcollins/vrt49) (private) | VITA 49.2 streaming stack, including host software and FPGA data-path components. |
| [libiio DAQIRI fork](https://github.com/tfcollins/libiio/tree/feature/daqiri-udp) | DAQIRI UDP transport integration. |
| [hopcap](https://tfcollins.github.io/hopcap/) | Composed ZU11EG example: Tick-timed tuning and VRT49 capture, with its own hardware evidence. |
| [datax-manifests](https://github.com/tfcollins/datax-manifests) | CIM workspace recipes for ADI HDL, Linux, and boot firmware. |
| [labgrid-plugins](https://github.com/tfcollins/labgrid-plugins) | Board control, boot and FPGA programming strategies, and reusable hardware CI. |

### Support evidence and release pins

The [support matrix](docs/support-matrix.md) is generated from each project's
support manifest. [`sources.json`](sources.json) pins the inputs to that
render; those revisions are **not** a tested whole-SDK build or release lock.

For example, the
[November 11 libdatax hardware run](https://github.com/tfcollinsinc/libdatax/blob/main/docs/evidence/ci/2026-11-11-tron/README.md)
records ZU11EG streaming on the stock image and timed control on a separate
hopcap SFP image. Those results do not establish one all-features image or RF
phase coherence. Z7035 parity is tracked row by row on
[platform parity](docs/platform-parity.md).

Record release pins separately, per validated platform and image, after the
[release checklist](docs/requirements-process.md#every-release) has been run.
Include the exact source revisions, toolchain and boot artifact hashes, and
link the hardware evidence for that combination.

## Documentation

The rendered site: <https://tfcollins.github.io/datax_sdk_sdr/>

Build locally:

```bash
pip install -r docs/requirements.txt
cd docs && python -m sphinx -W -b html . _build/html   # what CI runs; warnings are errors
python -m http.server -d _build/html
```

The support tables under `docs/_generated/` are rendered from
[`sources.json`](sources.json) by `tools/datax_support` and checked in CI. Do
not edit them by hand. Run the tool's tests with
`uv run --no-project --with-editable . --with pytest pytest -q tools/tests`.

## License

MIT — see [LICENSE](LICENSE).
