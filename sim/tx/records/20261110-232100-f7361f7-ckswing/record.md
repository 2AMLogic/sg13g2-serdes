# mux2to1_cml clock-swing sweep record 20261110-232100-f7361f7-ckswing

**Sizing evidence, not a spec result and not a measurement.** Per-side clock swing swept at a fixed 0.6 V centre; no `spec/` row is graded here.

## Pins and inputs
- PDK: IHP-GmbH/IHP-Open-PDK v0.3.0 (sim/pdk.json), tarball sha256 `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`
- klt: `5dbbad05ff42265c92a6f3d2f20d1bbcd2957d49`
- `design/tx/netlists/mux2to1_cml.spice` sha256 `612cb14e2bb4526e87ed79c5799034d8993f7c936f58c00f38fc622c92a22adc`
- `tx_mosck_mux2to1_cml_sw100.sp` sha256 `a6f1e66dded70d6f8e2fe2e10d05df5226ef7d077ff8dc328d555ac71543af2f`, request sha256 `f7943d0a0475ee08982706e641d4ba65c68fbb0f957e28b3599df5d5307b4cec`
- `tx_mosck_mux2to1_cml_sw200.sp` sha256 `70f3416e09be656d00b92b59cf9b4ab6c34f0d04f1f0d9236180e97aa88387c4`, request sha256 `1017f82c9d1919dfc1db2fa77ed92a459f8dc647d2b0659d370cfae4ae467f66`
- `tx_mosck_mux2to1_cml_sw300.sp` sha256 `e0e7c4a82ab276652d4548ca149d12229c88c78f4241798af54954d5a69ca8ca`, request sha256 `3fc0758a9dcb4d0025bb0625048e7cdfe8215cde212ea9f601c711b24881c9ec`

## Run
- tx_mosck_mux2to1_cml_sw100 exit=4; tx_mosck_mux2to1_cml_sw200 exit=4; tx_mosck_mux2to1_cml_sw300 exit=4

## Output differential swing per corner (V, min of out_diff_min / max of out_diff_max)

- swing 0.1 V per side: **error**, 20/45 pass, 9 fail, 16 error, job `klt-sim-3ebc9d1113dc`
- swing 0.2 V per side: **error**, 23/45 pass, 11 fail, 11 error, job `klt-sim-d1f1f6380255`
- swing 0.3 V per side: **error**, 30/45 pass, 9 fail, 6 error, job `klt-sim-3bd40ab2c9b0`

### 0.1 V per side (0.2 V differential peak-to-peak)

| corner | status | out max (V) | out min (V) | peak-peak (V) |
|---|---|---|---|---|
| ff_bcs/1.080V/-40C | error | 0.01693 | -0.01712 | 0.03405 |
| ff_bcs/1.080V/125C | pass | 0.07866 | -0.07857 | 0.1572 |
| ff_bcs/1.080V/27C | pass | 0.03743 | -0.03738 | 0.07482 |
| ff_bcs/1.200V/-40C | pass | 0.05868 | -0.0587 | 0.1174 |
| ff_bcs/1.200V/125C | pass | 0.1414 | -0.1414 | 0.2828 |
| ff_bcs/1.200V/27C | pass | 0.09278 | -0.0928 | 0.1856 |
| ff_bcs/1.320V/-40C | fail | 0.1309 | -0.1309 | 0.2618 |
| ff_bcs/1.320V/125C | pass | 0.217 | -0.217 | 0.4339 |
| ff_bcs/1.320V/27C | fail | 0.1729 | -0.1729 | 0.3459 |
| fs_typ/1.080V/-40C | error | 0.003037 | -0.002548 | 0.005585 |
| fs_typ/1.080V/125C | pass | 0.03555 | -0.03581 | 0.07136 |
| fs_typ/1.080V/27C | error | 0.01083 | -0.01057 | 0.02139 |
| fs_typ/1.200V/-40C | error | 0.01986 | -0.02043 | 0.04029 |
| fs_typ/1.200V/125C | pass | 0.07919 | -0.07906 | 0.1583 |
| fs_typ/1.200V/27C | pass | 0.04011 | -0.04057 | 0.08068 |
| fs_typ/1.320V/-40C | fail | 0.06568 | -0.0657 | 0.1314 |
| fs_typ/1.320V/125C | pass | 0.1403 | -0.1403 | 0.2806 |
| fs_typ/1.320V/27C | fail | 0.09698 | -0.09699 | 0.194 |
| sf_typ/1.080V/-40C | error | 0.002398 | -0.002154 | 0.004552 |
| sf_typ/1.080V/125C | pass | 0.03604 | -0.03661 | 0.07264 |
| sf_typ/1.080V/27C | error | 0.009755 | -0.01001 | 0.01977 |
| sf_typ/1.200V/-40C | error | 0.01959 | -0.01998 | 0.03958 |
| sf_typ/1.200V/125C | pass | 0.08069 | -0.08077 | 0.1615 |
| sf_typ/1.200V/27C | pass | 0.04037 | -0.04054 | 0.08091 |
| sf_typ/1.320V/-40C | fail | 0.0661 | -0.06613 | 0.1322 |
| sf_typ/1.320V/125C | pass | 0.1424 | -0.1424 | 0.2848 |
| sf_typ/1.320V/27C | fail | 0.09788 | -0.09787 | 0.1957 |
| ss_wcs/1.080V/-40C | error | 9.198e-05 | -4.024e-05 | 0.0001322 |
| ss_wcs/1.080V/125C | error | 0.01192 | -0.01029 | 0.02221 |
| ss_wcs/1.080V/27C | error | 0.001149 | -0.001204 | 0.002353 |
| ss_wcs/1.200V/-40C | error | 0.002698 | -0.002363 | 0.005062 |
| ss_wcs/1.200V/125C | pass | 0.03365 | -0.03443 | 0.06808 |
| ss_wcs/1.200V/27C | error | 0.009639 | -0.01005 | 0.01969 |
| ss_wcs/1.320V/-40C | error | 0.02234 | -0.02282 | 0.04517 |
| ss_wcs/1.320V/125C | pass | 0.07535 | -0.07573 | 0.1511 |
| ss_wcs/1.320V/27C | fail | 0.04096 | -0.04146 | 0.08243 |
| tt_typ/1.080V/-40C | error | 0.002819 | -0.00244 | 0.005259 |
| tt_typ/1.080V/125C | pass | 0.03628 | -0.03672 | 0.073 |
| tt_typ/1.080V/27C | error | 0.01068 | -0.01055 | 0.02124 |
| tt_typ/1.200V/-40C | error | 0.01972 | -0.02023 | 0.03995 |
| tt_typ/1.200V/125C | pass | 0.08039 | -0.08029 | 0.1607 |
| tt_typ/1.200V/27C | pass | 0.04056 | -0.04075 | 0.08131 |
| tt_typ/1.320V/-40C | fail | 0.0652 | -0.06521 | 0.1304 |
| tt_typ/1.320V/125C | pass | 0.1417 | -0.1417 | 0.2834 |
| tt_typ/1.320V/27C | fail | 0.0972 | -0.0972 | 0.1944 |

### 0.2 V per side (0.4 V differential peak-to-peak)

| corner | status | out max (V) | out min (V) | peak-peak (V) |
|---|---|---|---|---|
| ff_bcs/1.080V/-40C | pass | 0.04595 | -0.04608 | 0.09203 |
| ff_bcs/1.080V/125C | pass | 0.1584 | -0.1584 | 0.3168 |
| ff_bcs/1.080V/27C | pass | 0.09019 | -0.09004 | 0.1802 |
| ff_bcs/1.200V/-40C | pass | 0.1451 | -0.1451 | 0.2903 |
| ff_bcs/1.200V/125C | pass | 0.2609 | -0.2608 | 0.5217 |
| ff_bcs/1.200V/27C | pass | 0.2021 | -0.2021 | 0.4042 |
| ff_bcs/1.320V/-40C | fail | 0.2654 | -0.2654 | 0.5308 |
| ff_bcs/1.320V/125C | pass | 0.3607 | -0.3606 | 0.7213 |
| ff_bcs/1.320V/27C | fail | 0.3159 | -0.3159 | 0.6318 |
| fs_typ/1.080V/-40C | error | 0.006644 | -0.005946 | 0.01259 |
| fs_typ/1.080V/125C | pass | 0.07819 | -0.0784 | 0.1566 |
| fs_typ/1.080V/27C | error | 0.02653 | -0.02689 | 0.05342 |
| fs_typ/1.200V/-40C | pass | 0.05728 | -0.05833 | 0.1156 |
| fs_typ/1.200V/125C | pass | 0.1747 | -0.1745 | 0.3492 |
| fs_typ/1.200V/27C | pass | 0.1037 | -0.1037 | 0.2074 |
| fs_typ/1.320V/-40C | fail | 0.1799 | -0.1799 | 0.3598 |
| fs_typ/1.320V/125C | pass | 0.2953 | -0.2953 | 0.5907 |
| fs_typ/1.320V/27C | fail | 0.2395 | -0.2394 | 0.4789 |
| sf_typ/1.080V/-40C | error | 0.006572 | -0.006199 | 0.01277 |
| sf_typ/1.080V/125C | pass | 0.08063 | -0.08119 | 0.1618 |
| sf_typ/1.080V/27C | error | 0.02713 | -0.02775 | 0.05488 |
| sf_typ/1.200V/-40C | pass | 0.05986 | -0.06092 | 0.1208 |
| sf_typ/1.200V/125C | pass | 0.1761 | -0.1761 | 0.3522 |
| sf_typ/1.200V/27C | pass | 0.1072 | -0.1073 | 0.2144 |
| sf_typ/1.320V/-40C | fail | 0.1821 | -0.1821 | 0.3641 |
| sf_typ/1.320V/125C | pass | 0.2893 | -0.2893 | 0.5786 |
| sf_typ/1.320V/27C | fail | 0.2387 | -0.2387 | 0.4775 |
| ss_wcs/1.080V/-40C | error | 3.218e-05 | -0.0001103 | 0.0001425 |
| ss_wcs/1.080V/125C | error | 0.02477 | -0.02328 | 0.04805 |
| ss_wcs/1.080V/27C | error | 0.002939 | -0.002573 | 0.005513 |
| ss_wcs/1.200V/-40C | error | 0.008574 | -0.007646 | 0.01622 |
| ss_wcs/1.200V/125C | pass | 0.07662 | -0.07804 | 0.1547 |
| ss_wcs/1.200V/27C | error | 0.02872 | -0.02941 | 0.05813 |
| ss_wcs/1.320V/-40C | fail | 0.07131 | -0.07274 | 0.144 |
| ss_wcs/1.320V/125C | fail | 0.1714 | -0.1718 | 0.3431 |
| ss_wcs/1.320V/27C | fail | 0.1125 | -0.1137 | 0.2262 |
| tt_typ/1.080V/-40C | error | 0.006653 | -0.006104 | 0.01276 |
| tt_typ/1.080V/125C | pass | 0.08012 | -0.08048 | 0.1606 |
| tt_typ/1.080V/27C | error | 0.02713 | -0.02762 | 0.05475 |
| tt_typ/1.200V/-40C | pass | 0.0578 | -0.05898 | 0.1168 |
| tt_typ/1.200V/125C | pass | 0.1762 | -0.1761 | 0.3524 |
| tt_typ/1.200V/27C | pass | 0.1053 | -0.1054 | 0.2107 |
| tt_typ/1.320V/-40C | fail | 0.179 | -0.179 | 0.358 |
| tt_typ/1.320V/125C | pass | 0.2933 | -0.2933 | 0.5866 |
| tt_typ/1.320V/27C | fail | 0.2386 | -0.2386 | 0.4772 |

### 0.3 V per side (0.6 V differential peak-to-peak)

| corner | status | out max (V) | out min (V) | peak-peak (V) |
|---|---|---|---|---|
| ff_bcs/1.080V/-40C | pass | 0.08463 | -0.08448 | 0.1691 |
| ff_bcs/1.080V/125C | pass | 0.2115 | -0.2114 | 0.423 |
| ff_bcs/1.080V/27C | pass | 0.1435 | -0.1435 | 0.287 |
| ff_bcs/1.200V/-40C | pass | 0.2022 | -0.2021 | 0.4044 |
| ff_bcs/1.200V/125C | pass | 0.3104 | -0.3103 | 0.6207 |
| ff_bcs/1.200V/27C | pass | 0.2539 | -0.2538 | 0.5077 |
| ff_bcs/1.320V/-40C | fail | 0.301 | -0.3009 | 0.6018 |
| ff_bcs/1.320V/125C | pass | 0.4069 | -0.4068 | 0.8136 |
| ff_bcs/1.320V/27C | pass | 0.353 | -0.3529 | 0.706 |
| fs_typ/1.080V/-40C | error | 0.01449 | -0.01437 | 0.02886 |
| fs_typ/1.080V/125C | pass | 0.1353 | -0.1351 | 0.2704 |
| fs_typ/1.080V/27C | pass | 0.05428 | -0.05498 | 0.1093 |
| fs_typ/1.200V/-40C | pass | 0.1182 | -0.1181 | 0.2362 |
| fs_typ/1.200V/125C | pass | 0.267 | -0.2669 | 0.5338 |
| fs_typ/1.200V/27C | pass | 0.19 | -0.1898 | 0.3797 |
| fs_typ/1.320V/-40C | fail | 0.2781 | -0.278 | 0.5561 |
| fs_typ/1.320V/125C | pass | 0.3857 | -0.3856 | 0.7713 |
| fs_typ/1.320V/27C | fail | 0.3348 | -0.3347 | 0.6695 |
| sf_typ/1.080V/-40C | error | 0.01621 | -0.01645 | 0.03266 |
| sf_typ/1.080V/125C | pass | 0.1382 | -0.1382 | 0.2765 |
| sf_typ/1.080V/27C | pass | 0.05777 | -0.05856 | 0.1163 |
| sf_typ/1.200V/-40C | pass | 0.1233 | -0.1235 | 0.2467 |
| sf_typ/1.200V/125C | pass | 0.2601 | -0.26 | 0.5202 |
| sf_typ/1.200V/27C | pass | 0.1921 | -0.1919 | 0.384 |
| sf_typ/1.320V/-40C | fail | 0.2728 | -0.2728 | 0.5456 |
| sf_typ/1.320V/125C | pass | 0.3686 | -0.3685 | 0.7371 |
| sf_typ/1.320V/27C | fail | 0.3239 | -0.3239 | 0.6478 |
| ss_wcs/1.080V/-40C | error | 0.0002201 | -0.0002471 | 0.0004672 |
| ss_wcs/1.080V/125C | pass | 0.04394 | -0.04347 | 0.08742 |
| ss_wcs/1.080V/27C | error | 0.006991 | -0.005692 | 0.01268 |
| ss_wcs/1.200V/-40C | error | 0.02181 | -0.02134 | 0.04315 |
| ss_wcs/1.200V/125C | pass | 0.1405 | -0.1417 | 0.2822 |
| ss_wcs/1.200V/27C | pass | 0.06278 | -0.06422 | 0.127 |
| ss_wcs/1.320V/-40C | fail | 0.1536 | -0.1552 | 0.3087 |
| ss_wcs/1.320V/125C | pass | 0.2884 | -0.2883 | 0.5767 |
| ss_wcs/1.320V/27C | fail | 0.2211 | -0.2211 | 0.4422 |
| tt_typ/1.080V/-40C | error | 0.01509 | -0.01517 | 0.03026 |
| tt_typ/1.080V/125C | pass | 0.1378 | -0.1377 | 0.2754 |
| tt_typ/1.080V/27C | pass | 0.05618 | -0.05694 | 0.1131 |
| tt_typ/1.200V/-40C | pass | 0.1193 | -0.1194 | 0.2387 |
| tt_typ/1.200V/125C | pass | 0.2648 | -0.2647 | 0.5294 |
| tt_typ/1.200V/27C | pass | 0.191 | -0.1908 | 0.3818 |
| tt_typ/1.320V/-40C | fail | 0.2746 | -0.2745 | 0.5491 |
| tt_typ/1.320V/125C | pass | 0.3781 | -0.3781 | 0.7562 |
| tt_typ/1.320V/27C | fail | 0.3296 | -0.3295 | 0.6591 |

## Erratum (2026-12-01, issue #319, PR #322)

The three `tx_mosck_mux2to1_cml_sw{100,200,300}.sp` sha256 values under
"Pins and inputs" above are the **`45b710b` revisions** of those decks (the
2026-11-10 commit that archived this record), not the decks committed on
`main`. Commit `0cb0991` (2026-11-26, *Correct the mux clock interface
comparison and swing sweep settings*; the only commit to touch these decks
since `45b710b`) rewrote each deck's header comment, so hashing the committed
decks and comparing against the values above gives three mismatches. Both
commits are on PR #99 (merge `f6b425a`), so the record and the comment rewrite
landed on `main` together, already inconsistent. The cited (`45b710b`) ->
committed (`main`, measured at `325ba20`) pairs, in full:

- `tx_mosck_mux2to1_cml_sw100.sp`: `a6f1e66dded70d6f8e2fe2e10d05df5226ef7d077ff8dc328d555ac71543af2f` -> `698261abd16084303df9445cd1ca738758b361fd08459f94e2c237a634b0cc8a`
- `tx_mosck_mux2to1_cml_sw200.sp`: `70f3416e09be656d00b92b59cf9b4ab6c34f0d04f1f0d9236180e97aa88387c4` -> `2b2284b9642f6b89eeb2a521145ef0a135b6ee1ba966bc44501aa10006d007ed`
- `tx_mosck_mux2to1_cml_sw300.sp`: `e0e7c4a82ab276652d4548ca149d12229c88c78f4241798af54954d5a69ca8ca` -> `8adc255092b1931d7a46bf06499f033b27a9b60545e2a0cce236871c84828cf0`

`git diff --stat 45b710b main -- 'sim/tx/tx_mosck_*'` is `3 files changed,
3 insertions(+), 3 deletions(-)`: the only changed line in each deck is the
header comment's stated clock swing on line 3, `* Clock: ideal complementary
5 GHz source, 0.4 V swing` -> `0.1 V` / `0.2 V` / `0.3 V`, a correction of a
wrong annotation (the `Vckp`/`Vckn` pulse sources, e.g. `pulse(0.55 0.65
...)` for 0.1 V per side in `sw100`, are byte-identical at both revisions).
**The as-run netlist is unchanged.** Stripping the `*` comment lines
(`git show <rev>:<deck> | grep -v '^\*' | sha256sum`) gives one digest per
deck, the same at `45b710b` and at `main`:

- `tx_mosck_mux2to1_cml_sw100.sp`: `b531d1df43a695bc6a012fb7874daf4d20dc650aef5c1fb18c549fda19a5004a` at both revisions
- `tx_mosck_mux2to1_cml_sw200.sp`: `624430a90549f0c48cad691b91748b1aa6c49048186e539bc3cf5c44ef2aca60` at both revisions
- `tx_mosck_mux2to1_cml_sw300.sp`: `63eb84ebc7b97d7f20bcc548091dc01ddd92b3c119d07c5933421befd01c5a3b` at both revisions

so the committed decks are electrically the as-run decks. The three
`.request.json` sha256 values above are unaffected (identical at `45b710b`
and on `main`). Nothing was re-simulated and no number in this record
changes; DR-015's conclusion is not in question. To reconcile this record
the documented way, hash the decks at `45b710b`, or the committed decks with
the `*` comment lines stripped. The original text above is unchanged.

## Erratum (2026-12-01, issue #325, PR #329)

This Erratum is about the netlist citation. The #322 Erratum above is about
the three deck hashes and is not edited by this one.

The `design/tx/netlists/mux2to1_cml.spice` sha256 under "Pins and inputs"
above, `612cb14e2bb4526e87ed79c5799034d8993f7c936f58c00f38fc622c92a22adc`,
is the **pre-`bad094e`** revision of that netlist. Commit `bad094e`
(2026-11-23, *fix(tx): return predriver and mux loads through a series
resistor below the rail*; PR #270, merge `deee856`, 2026-11-30) changed the
mux output load, and the change is substantive, not a comment edit: `XRLp` and
`XRLn` (`w=8u l=114.3u`) returned straight to `vdd`; they now return through a
shared series resistor `XRSm` (`w=8u l=9.143u`) to a new node `vlm` below the
rail. The only other changed line is the `** sch_path:` header comment.

    -XRLp vdd outp vss rsil w=8u l=114.3u m=1 b=0
    -XRLn vdd outn vss rsil w=8u l=114.3u m=1 b=0
    +XRSm vdd vlm vss rsil w=8u l=9.143u m=1 b=0
    +XRLp vlm outp vss rsil w=8u l=114.3u m=1 b=0
    +XRLn vlm outn vss rsil w=8u l=114.3u m=1 b=0

Cited -> committed (`main` at `6c9a956`):

- `design/tx/netlists/mux2to1_cml.spice`: `612cb14e2bb4526e87ed79c5799034d8993f7c936f58c00f38fc622c92a22adc` -> `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f`

`bad094e` is the last commit to touch the netlist. The only record at the
committed hash is `records/20261123-211956-ee22e3c-vce/` (committed in
`bad094e` itself). The citation above is left as recorded.

The output differential swing tables above (0.1 / 0.2 / 0.3 V per side; 20/45,
23/45 and 30/45 corners pass) describe the **old mux load**: in this run
`XRLp` and `XRLn` returned straight to `vdd`, with no `XRSm`. This record
reports output swing only and no collector-node figure.
`records/20261123-211956-ee22e3c-vce/` is a per-device Vce record at the
bench's single assumed clock swing and reports no output swing, so **the
swing figures here are not superseded by it**: they remain the only recorded
clock-swing sweep, and they describe a load the committed netlist no longer
has. No record at the committed netlist reports mux output swing at any
clock swing.

Two facts for whoever owns DR-015, stated without judging the conclusion:

- The clock-swing table in `spec/decisions/DR-015-mux-clock-swing.md` takes
  its 0.1 / 0.2 / 0.3 V per-side columns from this record. Its 0.4 V column,
  and the figures the "at least 0.4 V per side" lower bound cites as
  not-switched, come from `records/20261110-224611-4092fc2-mos/`, which
  carries the same Erratum. All of them describe the old load.
- The committed `tx_mosck_mux2to1_cml_sw{100,200,300}.sp` decks inline the
  mux with that same old load (`XRLp vdd outp ...`; they do not `.include`
  the netlist), so re-running the committed decks would reproduce the old
  circuit, not the committed one. The decks' staleness against
  `predriver.spice` is #308.

Nothing was re-simulated and no number in this record changes. The original
text above, including the #322 Erratum, is unchanged.

## Erratum (2026-12-01, issue #308)

The decks this record ran predate the series load-return resistors that
`bad094e` (2026-11-23) added to the TX cells, so the circuit tabulated above is
not the committed `design/tx/netlists/`.

- As run (the staged deck hashes pinned above): `mux2to1_cml.spice` sha256
  `612cb14e2bb4526e87ed79c5799034d8993f7c936f58c00f38fc622c92a22adc`
  (`XRLp/XRLn vdd outp/outn`, no `XRSm`) and `predriver.spice` sha256
  `0108584d4e4bbe0272aecca85ad475ad71d4db36d445283a6c98549d3efe1f6d`
  (`XRL1/XRL2 vdd outp/outn`, no `XRS`), as inlined from the netlists at
  `0cb0991`. Engine ngspice-46; klt 0.9.0 client and runner.
- Committed from `0cb0991` to `addc0c5`: `tx_mosck_mux2to1_cml_sw100.sp`
  `698261abd16084303df9445cd1ca738758b361fd08459f94e2c237a634b0cc8a`, `_sw200.sp`
  `2b2284b9642f6b89eeb2a521145ef0a135b6ee1ba966bc44501aa10006d007ed`, `_sw300.sp`
  `8adc255092b1931d7a46bf06499f033b27a9b60545e2a0cce236871c84828cf0`. Each
  differs from its as-run deck by one header comment line only (`0cb0991`
  wrote the deck's own swing into the comment); the circuit body is the as-run,
  pre-`bad094e` one.
- Current, since `bad094e`: `mux2to1_cml.spice` sha256
  `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f`
  (`XRSm vdd vlm` 9.143u in series with `XRLp/XRLn vlm`) and `predriver.spice` sha256
  `7560c58c40f02776081d1eb27b67d3373c5750c9abd18d81932261b45b32f331`
  (`XRS vdd vl` 11.43u in series with `XRL1/XRL2 vl`).
- Re-run on the decks regenerated at `9bc1cb0` (deck hashes in the new
  record's header; the three `.request.json` files are unchanged), batch
  fleet, klt 0.9.0 client and runner, engine ngspice-47: record
  [`20261201-004324-4bdf179-ckswing`](../20261201-004324-4bdf179-ckswing/record.md).
  The record id carries the short SHA of that deck commit before its rebase
  (`4bdf179`); it is the same three decks as `9bc1cb0`.

The series resistors move the output differential peak-to-peak by less than
1 % at every one of the 135 points (re-run / as-run 0.9922 to 1.0006, median
0.9996; the largest change is -1.6 mV, at the largest swings), and the output
still rises with clock swing at all 45 corners, so nothing saturates it.
**DR-015's result holds**: 0.4 V per side is a lower bound, not a sufficient
swing, and the slow corner is still at millivolts. The five DR-015 rows, in
mV, as run -> re-run:

| corner | 0.1 V/side | 0.2 | 0.3 |
|---|---|---|---|
| tt_typ 1.20 V 27 C | 81.31 -> 81.25 | 210.7 -> 210.6 | 381.8 -> 381.8 |
| ff_bcs 1.32 V -40 C | 261.8 -> 261.8 | 530.8 -> 530.5 | 601.8 -> 601.3 |
| ss_wcs 1.20 V -40 C | 5.062 -> 5.061 | 16.22 -> 16.21 | 43.15 -> 43.14 |
| ss_wcs 1.08 V 27 C | 2.353 -> 2.352 | 5.513 -> 5.512 | 12.68 -> 12.68 |
| ss_wcs 1.08 V -40 C | 0.1322 -> 0.1323 | 0.1425 -> 0.1424 | 0.4672 -> 0.4672 |

What the series return does change is the collector ceiling, not the swing.
Pass / fail / error per swing went from 20/9/16, 23/11/11 and 30/9/6 to
29/0/16, 34/0/11 and 38/1/6. Every `fail` in this record was
`vc_max_mux_outp/outn` over 1.32 V at 1.32 V supply (peaks 1.3224, 1.3239 and
1.3245 V); with the 8 ohm return the peaks are 1.3192, 1.3199 and 1.3203 V,
28 of those 29 corners pass, and `ss_wcs/1.320V/-40C` at 0.3 V per side stays
0.32 mV over (1.32032 V). The 16 / 11 / 6 `error` corners are the same corners
in both runs (the fixed +-30 mV crossings missing at low swing). The 0.4 V
per-side column of DR-015 comes from record `20261110-224611-4092fc2-mos`,
which predates `bad094e` as well; its post-`bad094e` counterpart is the mux
bench of `records/20261123-211956-ee22e3c-vce/`, not re-run here. Sizing
evidence, not a spec result and not a measurement, as above. Appended per the
append-only rule; the original text above is unchanged.

## 2026-12-04 erratum on the re-run’s R3 pass count

The 28 passes above are simulator statuses at sampled points. Six have
only 0.13–0.76 mV of collector headroom and remain unresolved. The
0.300 Vpp failure is 0.32 mV above R3. The sweep bounds neither the
peaks between sampled drives nor the 90 untested PVT-full corners per
drive. [Re-run margins and coverage](../20261201-004324-4bdf179-ckswing/record.md) · [R3 follow-up #338](https://github.com/2AMLogic/sg13g2-serdes/issues/338)

## 2026-12-04 erratum on the count of collector exceedances

The 29 above is the number of corners with overall status `fail`. Counted
from the collector measurements (larger of `vc_max_mux_outp` and
`vc_max_mux_outn` over all 135 samples), this run holds **30** points
above 1.320 V. The extra point is 0.100 Vpp per input at
`ss_wcs/1.320V/-40C`: overall status `error` (both timing crossings
missed), collectors 1.32018 and 1.32020 V. Three sampled points here have
0 to under 1 mV of headroom. [Re-run accounting](../20261201-004324-4bdf179-ckswing/record.md) · [R3 follow-up #338](https://github.com/2AMLogic/sg13g2-serdes/issues/338)

## 2026-12-06 update on the re-run’s marginal samples

The follow-up on the regenerated decks checked all seven marginal
samples at their original drives. Each stayed below R3 at all three
solver settings. Both collectors still exceeded the 1.320 V ceiling at
`ss_wcs`, 1.320 V, −40 °C and 0.300 Vpp/input, reaching 1.32028 V on the
finest setting. The December 1 record gives the updated disposition.
[Re-run correction](../20261201-004324-4bdf179-ckswing/record.md#2026-12-06-correction-following-the-lower-drive-study)

## 2026-12-06 correction on output swing and collector peaks

The November 10 sweep used direct load returns and ngspice-46. The December 1
re-run used series returns in both the mux and predriver and ngspice-47.
Differential output swing differed by less than 1% at all 135 paired samples,
and the worst collector-to-ground voltage fell at each of the three drives.
Because both the topology and simulator version changed, these sweeps cannot
isolate the contribution of the series resistors to either observation.
[DR-015 provenance correction](../../../../spec/decisions/DR-015-mux-clock-swing.md#erratum-2026-12-05-pr-315-review-collector-peak-figures-and-engine-confound) · [Correcting PR #315](https://github.com/2AMLogic/sg13g2-serdes/pull/315)

## Erratum (2026-12-07, PR #315) — same-engine check at the failing point

At 0.300 Vpp per input, `ss_wcs`, 1.320 V and −40 °C, ngspice 47 reproduced
the larger collector peak of 1.32401 V with the November deck and 1.32032 V
with the December deck. Changing both load returns accounts for the 3.69 mV
reduction at this point. The December result still exceeds R3 by 0.32 mV.
The historical comparison at the other 134 points still combines the load
and engine changes. [Controlled runs](../20261207-090439-4c11c0e-mux-load-return/record.md)

## Erratum (2026-12-27, issue #336, PR #491, commit 5689840b)

The `design/tx/netlists/mux2to1_cml.spice` sha256 `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` cited in this record are the **8 µm** revisions: both second-inverter NMOS devices of `mux2to1_cml` were `w=8u`. Commit `5689840b` (2026-12-27, *fix(tx): adopt the 6 µm second-inverter NMOS in the mux cell*; issue #336, the operator ruling of 2026-12-03 on DR-015) narrows `XMN2a` and `XMN2b` to 6 µm. The change is substantive, not a comment edit; no other device changes. The only other changed lines are header comments (a new `** klt-netlist-inputs:` line and the `** sch_path:` / `** sym_path:` paths).

    -XMN2a sqa mida vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2a sqa mida vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1
    -XMN2b sqb midb vss vss sg13_lv_nmos w=8u l=0.13u ng=2 m=1
    +XMN2b sqb midb vss vss sg13_lv_nmos w=6u l=0.13u ng=2 m=1

Cited -> committed (`5689840b`):

- `design/tx/netlists/mux2to1_cml.spice`: `44e54544e7b6712b608eebe4b77624f738d3e981a5b634043e0198379e9f0f7f` -> `3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e`

This record's clock-swing sweep (0.1, 0.2 and 0.3 Vpp per side) was taken on the 8 µm cell with the pre-`bad094e` load, on the frozen decks it names; those decks are not regenerated (#316). The 6 µm cell has no recorded sweep below 0.400 Vpp per side, so the sweep is not re-pointed. Its 0.400 Vpp result is `records/20261227-162959-0ad7e272-mux-w6-pvt/`: 20 of 20 settled cycles at ±33 mV at all 45 corners.

Nothing in this record was re-simulated and no number in it changes. The original text is left as recorded.

## 2026-12-28 input note (PR #315)

The generated `tx_mosck_*` decks now use the adopted 6 µm mux for new runs.
The November run retains the original inputs described in its errata above.
The [December 1 re-run](../20261201-004324-4bdf179-ckswing/record.md) pins
the 8 µm decks at `9bc1cb0`.

## Erratum (2026-12-30, PR #315) — clock-swing deck hashes

Replay the November 10 sweep with the decks at `45b710b`. They inline the
8 µm mux and return the predriver and mux loads directly to VDD. PR #315
regenerated the same three paths with series-returned loads and the 6 µm
mux. Recover those replacement decks at `e173a537`. The cell adoption commit
(`5689840b`) still carries 8 µm clock-swing decks at these paths.

| Deck under `sim/tx/` | As-run SHA-256 (`45b710b`) | Replacement SHA-256 (`e173a537`) |
|---|---|---|
| `tx_mosck_mux2to1_cml_sw100.sp` | `a6f1e66dded70d6f8e2fe2e10d05df5226ef7d077ff8dc328d555ac71543af2f` | `d5ed7a99c6485d40620872a32b9bcf37389b4fedd240678dc0594eec88ba7ab5` |
| `tx_mosck_mux2to1_cml_sw200.sp` | `70f3416e09be656d00b92b59cf9b4ab6c34f0d04f1f0d9236180e97aa88387c4` | `0dc257bc27a2f927f122eb1a523ccad2ec06421918c0277c6a2967f424446864` |
| `tx_mosck_mux2to1_cml_sw300.sp` | `e0e7c4a82ab276652d4548ca149d12229c88c78f4241798af54954d5a69ca8ca` | `514fb74f95200648b3db7eda642d81f17a2bcd76f53b830f3546dad531b9cc58` |

## Erratum (2026-12-31, issue #520)

Issue #520 widens the first squarer inverter of `mux2to1_cml` (`XMP1a`/`XMP1b` 8 to 12 µm, `XMN1a`/`XMN1b` 4 to 6 µm), so the following pinned inputs changed. The change is substantive.

- `design/tx/netlists/mux2to1_cml.spice`: `3086fc3d18fdcf8fa09bb2b35304fe4a7d45d29120b23113d71149c630eddd5e` -> `b3642d0421fc2cd406e0d3da4fb4b4382678f87d8e8e5e651afb8fa7eee55da6`

The figures in this record describe the cell and files as they were at its cited hashes. Nothing here was re-simulated and the original text is unchanged. Evidence for the current cell at 0.400 Vpp is in `sim/tx/records/20261231-074500-30b4148a-mux-inv1/`.

## Erratum (2026-12-31, issue #520), further inputs

Issue #520 widens the first squarer inverter of `mux2to1_cml` (`XMP1a`/`XMP1b` 8 to 12 µm, `XMN1a`/`XMN1b` 4 to 6 µm), so these pinned inputs changed:

- `sim/tx/tx_mosck_mux2to1_cml_sw100.sp`: `d5ed7a99c6485d40620872a32b9bcf37389b4fedd240678dc0594eec88ba7ab5` -> `90b03fa8b2da84b12d0e79822a21f2d82757439ce9148dc4ee1de7e6dd450c61`
- `sim/tx/tx_mosck_mux2to1_cml_sw200.sp`: `0dc257bc27a2f927f122eb1a523ccad2ec06421918c0277c6a2967f424446864` -> `a1ea65a14f6dc50eb06394720ab57b9dda7b7a54a746c7952455557eca8fa906`
- `sim/tx/tx_mosck_mux2to1_cml_sw300.sp`: `514fb74f95200648b3db7eda642d81f17a2bcd76f53b830f3546dad531b9cc58` -> `f87c3a9219b2654b86cd46d43bb9ea8962b34219e2ede0b758105e81752c0e8b`

Nothing here was re-simulated and no figure changes. Current-cell evidence at 0.400 Vpp is in `sim/tx/records/20261231-074500-30b4148a-mux-inv1/`.

## Erratum (2027-01-01, issue #338, PR #524)

- `sim/tx/tx_mosck_mux2to1_cml_sw100.request.json`
  - Cited SHA-256 at `470a7178`
    `f7943d0a0475ee08982706e641d4ba65c68fbb0f957e28b3599df5d5307b4cec`
  - SHA-256 at `8e788157`
    `7c66ca7f1a57fb173374fe850b1ad7c390119a8a828f5c7375b57df0f1f11785`

- `sim/tx/tx_mosck_mux2to1_cml_sw200.request.json`
  - Cited SHA-256 at `470a7178`
    `1017f82c9d1919dfc1db2fa77ed92a459f8dc647d2b0659d370cfae4ae467f66`
  - SHA-256 at `8e788157`
    `dd3b27bce6a5d4b5931cdae1a2d91cfb10f02fd10a6f9ba4fd022202fd2215ad`

- `sim/tx/tx_mosck_mux2to1_cml_sw300.request.json`
  - Cited SHA-256 at `470a7178`
    `3fc0758a9dcb4d0025bb0625048e7cdfe8215cde212ea9f601c711b24881c9ec`
  - SHA-256 at `8e788157`
    `79b0db4ed70ff141de12bb2fcc2b7fd12d846c9fd1dae343382e4df40a9fe427`

The statement in the #319 erratum that the request hashes matched
`main` applied at `325ba20`. The same request bytes are available at
`45b710b` with the original decks and at `470a7178` before PR #524.
All three archived klt reports list `limits: null` for the four
`vce_max_mux_*` measurements.

With PR #524, klt enforces a 1.4 V maximum Vce on each mux HBT over
6–10 ns. The archived results and statuses still describe the cited inputs.
The [range study](../20270101-054000-470a7178-mux-r3-range/record.md)
reports the new runs.
