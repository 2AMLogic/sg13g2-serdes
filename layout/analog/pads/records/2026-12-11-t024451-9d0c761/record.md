# Pad/ESD layout record, 2026-12-11 (generator commit 9d0c761)

Part of #127. This record supersedes the 2026-11-12 placement record and the
intermediate routing at PR #367 revision `bb5b956`.
Generate a fresh record with `layout/analog/pads/regen.sh`, then run
`layout/analog/pads/verify.sh <new record>`.

## Routing

- Both cells connect each `diodevdd_2kv` Metal1 VSS pin and each
  `diodevss_2kv` Metal1 VDD pin to its Metal3 rail on both differential legs.
  Each connection uses a Metal1 strap, a Via1 array, a Metal2 riser and a
  Via2 array. The opposite supply pins on the diode Metal2 spines land
  directly on the Metal3 rails through Via2.
- `pad_esd` ties each seam resistor's pad-side terminal to both diode PAD
  spines and the bondpad. `rx_term_pad` ties each termination resistor and
  series resistor to its diode PAD spines and ties the two termination
  resistors together on `vcm`. The series resistors' other terminals are
  the `inp` and `inn` ports. `Cpad_p` and `Cpad_n` are model elements.

## Verification

Generated with the SHA-verified IHP Open PDK v0.3.0, klt 0.9.0 and KLayout 0.30.14.

| Check | pad_esd | rx_term_pad |
|---|---|---|
| Hierarchical GDS box (x0, y0, x1, y1 in µm) | (−20.0, 0.0, 160.0, 137.055) | (−4.24, −2.0, 87.52, 67.05) |
| Placed blocks | 8 disjoint | 8 disjoint |
| Drawn-metal check | 6 nets on 6 components | 7 nets on 7 components |
| Curated `klt drc --deck sg13g2` | 0 violations | 0 violations |
| Extracted devices | 2 dantenna, 2 dpantenna, 2 rsil | 2 dantenna, 2 dpantenna, 4 rsil |
| Extracted dead-metal clusters | 0 | 0 |

`summary.json` gives the number of probes for each net. Each supply has five
probes per cell covering two Metal1 pin labels read from the diode hierarchy,
the two Metal2 spines and the labelled Metal3 rail. On `bb5b956` each supply's
probes fell on three components in both cells. Each supply now has one
component and the gate passes on both routed GDS files.

Extraction reports the diodes as two-terminal devices. The recognized device
terminal assignments match those in the intermediate record. The drawn-metal
gate verifies the additional labelled supply pins directly.

| GDS | SHA-256 |
|---|---|
| `pad_esd.gds` | `bfecfd34d07f50d92a382ac28bc0b0a9a7f0e19d599af08ac934a66296c2cc71` |
| `pad_esd_nobondpad.gds` | `6396f0860d59041d1672f6c1a896d200c914277b58e05973d66e9be2c85cf2b6` |
| `rx_term_pad.gds` | `1de4b89f7d26eae6be5eaa2c1c397af6d1dc27168f4c4f4243f1aac63c5973ef` |

## Limits

- LVS (#27/#128) and the IHP foundry DRC were outside this run. The curated
  DRC deck excludes `Pad.*` and `LU.*` rules.
- The extraction reports contain whole-cell interconnect parasitics. The pad
  model and 5 GHz analysis are tracked in #94.
- The `tx_top`, `rx_top` and `serdes_analog_top` interconnect, the core-to-pad
  seam and the item-2 attestations are tracked in #127.

## Erratum (2026-12-11)

The following values cover only interconnect capacitance to substrate,
extracted from the routed `pad_esd` GDS by `klt extract --parasitics`.
With the bondpad, `padp` is 67.976 fF and `padn` is 67.756 fF
([with-bondpad extract](extract-pad_esd.json)).
Without the bondpad, `padp` is 42.567 fF and `padn` is 42.347 fF
([without-bondpad extract](extract-pad_esd_nobondpad.json)).

## Erratum (2026-12-11, #369): `cont.ongrid.1` under the 0.9.2 curated deck

Running the committed GDS under `klayout-tools==0.9.2` (throwaway `uvx`
environment, curated `sg13g2` deck
`sha256:cf6dfeadf75bd95bf89beb0a64e06ed43b65f6ff782df10ae200ea200a73d8e9`)
reports 8 `cont.ongrid.1` markers on `pad_esd` and 16 on `rx_term_pad`, and
nothing else. The rule is absent from the 0.9.0 deck, so the "0 violations"
row above stays true for that deck.

**Source: `klt gen res_array` output generated at klt 0.9.0.** It is not the
placement grid and not the fixed PDK cells. Every marker is in a generated
resistor cell, 4 per resistor. Each is a far-end `Cont` (6/0) square whose
vertex is 1 nm off the 5 nm grid. Marker origins (x, y in nm, top-cell frame):

| Cell | Resistor | x | y |
|---|---|---|---|
| `pad_esd` | `Rsp` | 5121, 5281 | 3920, 4080 |
| `pad_esd` | `Rsn` | 105121, 105281 | 3920, 4080 |
| `rx_term_pad` | `Rsp` (`length_um` 4.571) | 5121, 5281 | 18920, 19080 |
| `rx_term_pad` | `Rsn` (`length_um` 4.571) | 65121, 65281 | 18920, 19080 |
| `rx_term_pad` | `Rtp` (`length_um` 7.143) | 7693, 7853 | 420, 580 |
| `rx_term_pad` | `Rtn` (`length_um` 7.143) | 67693, 67853 | 420, 580 |

The standalone resistor GDS (`pad_esd/Rsp.gds`, `pad_esd/Rsn.gds`,
`rx_term_pad/Rtp.gds`) each show the same 4 markers before any placement.
Regenerating `width_um` 8.0, `length_um` 4.571 with 0.9.2 draws the far-end
contact at x = 5120 nm instead of 5121 nm and checks clean. The 0.9.2
generator therefore already covers this, and no new upstream issue was filed.
Re-checking the pads at the version the pin-bump issue selects is out of scope.
