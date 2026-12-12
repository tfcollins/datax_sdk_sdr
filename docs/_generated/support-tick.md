| Platform | Feature | Status | Tier | Evidence |
|---|---|---|---|---|
| AD9081-FMCA-EBZ / ZCU102 (`mini2`) | timed capture | validated | 2 | [evidence](https://tfcollinsinc.github.io/tick-docs/example-timed-capture.html) |
| AD9081-FMCA-EBZ / ZCU102 (`mini2`) | timed GPIO | validated | 2 | [evidence](https://tfcollinsinc.github.io/tick-docs/example-timed-gpio-staircase.html) |
| ADRV9009 / ZC706 | Talise FHM hop | planned | — | — |
| ADRV9009 / ZC706 | timed GPIO (50 MHz PL timebase; finite repeat on place nemo, bitstream loaded at runtime on stock Kuiper) | validated | 2 | [evidence](https://tfcollinsinc.github.io/tick-docs/adrv9009-zc706-hop.html) |
| ADRV9009-ZU11EG / ADRV2CRR-FMC (`tron`) | Talise FHM hop (edge timing and PLL readback; no RF settle measurement) | validated | 2 | [evidence](https://tfcollinsinc.github.io/tick-docs/adrv9009-fhm-hop.html) |
| ADRV9009-ZU11EG / ADRV2CRR-FMC (`tron`) | timed GPIO | validated | 2 | [evidence](https://tfcollinsinc.github.io/tick-docs/adrv9009-zu11eg-bringup.html) |
| ADRV9361-Z7035 (`lablp`) | AD936x fastlock hop (Tick drives the FastLock profile pins; the RF hop is validated in hopcap's adrv9361 profile) | integration artifacts | 2 | [evidence](https://tfcollinsinc.github.io/tick-docs/adrv9361z7035-tick.html) |
| ADRV9361-Z7035 (`lablp`) | timed GPIO (50 MHz PL timebase; finite repeat and CTRL_IN[3:1] readback (8/8 codes EXECUTED, zero skew) on lablp) | validated | 2 | [evidence](https://tfcollinsinc.github.io/tick-docs/adrv9361z7035-tick.html) |
| ADALM-Pluto | AD936x fastlock hop | integration artifacts | 1 | [evidence](https://tfcollinsinc.github.io/tick-docs/pluto-fastlock-hop.html) |
