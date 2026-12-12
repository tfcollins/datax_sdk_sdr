| Capability | ADRV9009-ZU11EG / ADRV2CRR-FMC | ADRV9009 / ZC706 | ADRV9361-Z7035 |
|---|---|---|---|
| `Streaming (immediate)` | reference | validated | validated |
| `TIMED_COMMANDS` | reference | validated | validated |
| `RX_ARM` | reference | deferred [1] | in progress [2] |
| `TX_ARM` | reference | deferred [3] | in progress [4] |
| `STREAM_GATE` | reference | deferred [5] | validated |
| `TIMESTAMPS` | reference | deferred [6] | validated |
| `FHM_HOP` | reference | deferred [7] | validated as `FASTLOCK_HOP` [8] |
| `MCS` | reference | n/a [9] | n/a [10] |
| `NET_OFFLOAD_NIC` | reference | deferred [11] | deferred [12] |
| `NET_OFFLOAD_SAMPLES` | reference | deferred [13] | validated |

1. ADRV9009 / ZC706, `RX_ARM`: no vrt49 or hopcap design targets this board; the ZC706 is a streaming board for the SDK (platform page) (<https://tfcollins.github.io/datax_sdk_sdr/platform-adrv9009-zc706.html>)
2. ADRV9361-Z7035, `RX_ARM`: timed capture on this board is the VRT framer path (#13): Tick-gated, sample-exact VRT captures are validated by hopcap, and the libdatax leg on a Tick+VRT image that claims RX_ARM is open (<https://github.com/tfcollins/datax_sdk_sdr/issues/13>)
3. ADRV9009 / ZC706, `TX_ARM`: no vrt49 or hopcap design targets this board; the ZC706 is a streaming board for the SDK (platform page) (<https://tfcollins.github.io/datax_sdk_sdr/platform-adrv9009-zc706.html>)
4. ADRV9361-Z7035, `TX_ARM`: timed streaming on this board is the VRT framer path (#13); the libdatax leg on a Tick+VRT image that claims TX_ARM is open (<https://github.com/tfcollins/datax_sdk_sdr/issues/13>)
5. ADRV9009 / ZC706, `STREAM_GATE`: no vrt49 or hopcap design targets this board; the ZC706 is a streaming board for the SDK (platform page) (<https://tfcollins.github.io/datax_sdk_sdr/platform-adrv9009-zc706.html>)
6. ADRV9009 / ZC706, `TIMESTAMPS`: no vrt49 or hopcap design targets this board; the ZC706 is a streaming board for the SDK (platform page) (<https://tfcollins.github.io/datax_sdk_sdr/platform-adrv9009-zc706.html>)
7. ADRV9009 / ZC706, `FHM_HOP`: the Talise FHM trigger still has to be routed from Tick to an ADRV9009 GPIO on FMC and RF-validated (Tick's ZC706 page lists the steps) (<https://tfcollinsinc.github.io/tick-docs/adrv9009-zc706-hop.html>)
8. ADRV9361-Z7035, `FHM_HOP`: the AD9361 hops through FastLock profile pin select, not Talise FHM; P4 allows a different hop mechanism
9. ADRV9009 / ZC706, `MCS`: one ADRV9009: there is no second transceiver to synchronize
10. ADRV9361-Z7035, `MCS`: one AD9361: there is no second transceiver to synchronize
11. ADRV9009 / ZC706, `NET_OFFLOAD_NIC`: no Corundum or vrt49 network design targets this board; streaming stays on the DMA path (<https://tfcollins.github.io/datax_sdk_sdr/platform-adrv9009-zc706.html>)
12. ADRV9361-Z7035, `NET_OFFLOAD_NIC`: a 10G Corundum NIC on the Zynq-7035 GTX lanes is roadmap P5, allowed to slip without blocking P4; samples already leave over the 1G SFP framer (<https://tfcollins.github.io/datax_sdk_sdr/roadmap.html>)
13. ADRV9009 / ZC706, `NET_OFFLOAD_SAMPLES`: no Corundum or vrt49 network design targets this board; streaming stays on the DMA path (<https://tfcollins.github.io/datax_sdk_sdr/platform-adrv9009-zc706.html>)

Not parity targets (their validated capabilities still appear in the matrix):

- **AD9081-FMCA-EBZ / ZCU102**: Tick's original development target and a vrt49 10G design; not an SDK board. Validated: `TIMED_COMMANDS`, `RX_ARM`.
- **ADRV9002 / ZCU102**: a vrt49 10G receive design only; not an SDK board.
- **AD-FMCOMMS2 / ZCU102**: a vrt49 DMA framing design only; not an SDK board.
- **VCU118 + FMCDAQ3**: vrt49's 100G network design; no RF transceiver control, so not an SDK board. Validated: `NET_OFFLOAD_SAMPLES`.
- **ADALM-Pluto**: a Tick FastLock bring-up target for the AD936x; not an SDK board.
- **host**: software only: the host receive backends and the SDK core, validated without a board.
