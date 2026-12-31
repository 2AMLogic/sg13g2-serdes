# Work Log

Chronological record of merged PRs and closed issues. Maintained by the Guide role.

## Entries

## Archives

- [2026-10](work_log/WORK_LOG_2026-10.md)

### 2026-12-31

- **PR #521**: fix(tx): widen the mux first inverters to close switching at 0.400 Vpp (#520)
- **PR #315**: fix(ci): derive sim/tx decks in the fresh axis; re-run ckswing sweep
- **PR #516**: refactor(ci): share simulation deck freshness patterns
- **PR #515**: layout: share the HBT row emitter routing across predriver, FFE driver and latch
- **PR #517**: fix: keep tx_top out of the TX leaf table
- **PR #513**: refactor: share the SPICE statement reader with analog LVS
- **PR #514**: chore: remove unused RPPD regression wrapper
- **Issue #520** (closed): TX mux misses switching at 0.400 Vpp at slow-MOS cold corners with res_typ/res_bcs
- **Issue #308** (closed): Committed tx_mosck_*.sp decks are stale against design/tx/netlists/predriver.spice (DR-015 evidence predates bad094e)
- **Issue #499** (closed): Share the simulation deck patterns between Git and scratch-tree checks
- **Issue #507** (closed): Share HBT emitter routing across the predriver, FFE driver, and latch
- **Issue #500** (closed): Keep tx_top out of the TX schematic generator leaf table
- **Issue #508** (closed): Use the shared SPICE statement reader for the analog LVS reference
- **Issue #505** (closed): Remove the uncalled check_record_rppd_guard.sh wrapper

### 2026-12-30

- **PR #512**: Remove record-selection overrides from the CI freshness gate
- **PR #511**: Decouple the standalone CDR model from the statistical eye
- **PR #510**: Remove the unused Vce opt-out from the RX stress-card generator
- **PR #498**: docs(spec): record the adopted TX mux switching result at the 0.400 Vpp clock bound
- **Issue #469** (closed): Remove the unused record overrides from the CI freshness gate
- **Issue #477** (closed): Remove the statistical-eye import from the standalone CDR model
- **Issue #470** (closed): Remove the unused Vce opt-out from the RX stress-card generator
- **Issue #336** (closed): Document the adopted TX mux switching result at the 0.400 Vpp clock bound (DR-015)
- **PR #506**: sim/rx: use one width convention for both p.11 window series terms
- **PR #502**: Add the G7 whole-lane power gate for R16 and the B1 reopen condition
- **Issue #345** (closed): sim/rx: pad_ac_rppd_p11win mixes relative and absolute width conventions across its two series terms
- **Issue #501** (closed): Track the R16 whole-lane power gate and the B1 reopen condition
- **Issue #301** (closed): spec/sources: two intermediate ratios in the rppd p.11 derivation are wrong in the 6th decimal

### 2026-12-29

- **PR #247**: spec,sim/rx: committed rppd window source and RX termination corner record (G1/R9)
- **Issue #240** (closed): spec: evidence gate G1 (R9): committed source and RX run for the rppd tolerance window

### 2026-12-28

- **PR #496**: Collect the corrected R4 fleet grid and publish the 1.08 V assessment
- **PR #288**: Add R4 swing sweep bench, records and verdict for the TX pad swing shortfall
- **Issue #286** (closed): Characterize the TX pad swing shortfall against R4 at 1.08 V

### 2026-12-27

- **PR #494**: refactor(tx): read the collector-bound run summary from request-keyed reports
- **PR #493**: refactor(verification): reuse the validated trace index for the evidence map (#490)
- **PR #491**: fix(tx): adopt the 6 µm second-inverter NMOS in the mux cell (#336)
- **PR #489**: feat(sim): record the 45-corner mux comparison of the 6 µm second-inverter NMOS (#336)
- **PR #487**: feat(rx): compare the extracted CTLE AC response with the schematic record
- **PR #488**: sim: re-run the link benches and latch offset on the revised CTLE; re-pin the latch evidence (#485)
- **PR #486**: fix(rx): move the CTLE boost band to Nyquist so its codes meet R10 and lower residual ISI (#475)
- **Issue #492** (closed): Use request-level reports for the TX mux collector-bound run summary
- **Issue #490** (closed): Reuse the validated trace index for evidence-map group checks and rendering
- **Issue #484** (closed): Compare extracted and schematic F4 AC response for the merged CTLE layout
- **Issue #485** (closed): sim: re-run the records that still cite the pre-#475 CTLE (behavioural link benches, production latch offset, evidence map)
- **Issue #475** (closed): rx: the CTLE does not equalize CH-A: code 7 below 10 dB at 14 of 27 corners and no code lowers residual ISI (R10, F4 records)

### 2026-12-26

- **PR #482**: refactor(sim): count R10 passes while rendering the RX sizing table (issue #481)
- **PR #476**: sim(bench): F4 fleet records -- R10 and R5 at all 27 HBT corners, combined CH-A response (issue #460)
- **PR #480**: refactor(sim): take the R14 insertion loss from the channel model in both benches (issue #472)
- **PR #473**: fix(sim): withdraw the write-order-biased RX latch fit and restore R8 grading (#457)
- **PR #479**: refactor(sim): derive the F4 requests from the shared HBT corner grid
- **PR #471**: refactor(sim): share the per-request report capture across the sim runners
- **PR #465**: sim(bench): F4 benches -- loaded TX FFE pulse response, dense CTLE AC, grade and combined CH-A response (fleet run refused)
- **PR #467**: feat(sim): latch input-offset mismatch Monte Carlo bench and R8 sampler-offset record input (#457, bench half)
- **PR #466**: rtl: sticky lost-lock flag in STATUS for a lock lost between reads
- **Issue #481** (closed): Count R10 passes while rendering the RX sizing table
- **Issue #460** (closed): Grade all CTLE and FFE settings across PVT and their combined CH-A pulse response (EE finding F4 on #47)
- **Issue #472** (closed): Use the R14 channel model for insertion loss in both simulation benches
- **Issue #457** (closed): Measure RX latch input-offset statistics by mismatch Monte Carlo and use them in the link bench
- **Issue #474** (closed): Reuse the shared HBT corner grid in the F4 request generator
- **Issue #468** (closed): Share per-request report capture across the simulation runners
- **Issue #462** (closed): rtl: a lock lost and recovered between two reads leaves no trace (no sticky lost-lock flag)

### 2026-12-25

- **PR #464**: Remove seven unused imports from the TX core layout generator
- **Issue #461** (closed): Remove seven unused imports from the TX core layout generator
- **PR #459**: layout: clear the routed analog top DRC markers (T1 item 3 analog)
- **Issue #180** (closed): Remove scripts/klt-pin.env: derive the klt version from layout/toolchain.json in check-ci.sh
- **Issue #456** (closed): Clear the remaining DRC markers on the routed analog top (T1 item 3 analog)

### 2026-12-24

- **PR #453**: fix(rtl): flag eye-monitor points invalid on a last-word lock loss
- **Issue #451** (closed): rtl: serdes_eye_mon reports a valid point when the checker loses lock on the last counted word

### 2026-12-22

- **PR #447**: feat(layout): add analog ERC supply evidence for T1 item 11
- **Issue #29** (closed): T1 item 11 (power delivery, analog): ERC evidence for the CML supplies
- **PR #444**: chore: bump klt_signoff_install to 0.10.9 so analog LVS grades met
- **Issue #128** (closed): T1 item 4 (LVS clean), analog partition: klt lvs on serdes_analog_top with npn13G2 recognition

### 2026-12-21

- **PR #442**: docs: refresh the roadmap to 2026-12-21
- **PR #441**: refactor(sim): share the RX and TX MOS corner grid in mos_corners
- **PR #437**: test(layout): verify gen-compose via-crowding rejection at klt 0.10.0
- **PR #439**: fix(layout): clear the mux metal2 notch and re-record TX at klt 0.10.0
- **Issue #440** (closed): Share the RX and TX MOS PVT process grid and model preload definitions
- **Issue #194** (closed): Verify gen-compose via-crowding rejection at the fleet-compatible klt pin
- **Issue #427** (closed): layout: gen_tx_core.py at klt 0.10.0 composes mux2to1_cml with 2 metal2.space.1 markers
- **Issue #425** (closed): klt_install 0.9.0 is refused by the batch fleet runner (now 0.10.0): every batch submit fails batch_runner_version_mismatch
- **Issue #220** (closed): Root-cause the double record reservation seen on the 2-core CI runner (PR #216 hardened it without reproducing it)
- **Issue #411** (closed): RX resistor checker fails on assembled GDS at the first CTLE resistor

### 2026-12-17

- **PR #435**: Bump Repo Skills 0.26.1 -> 0.29.20

### 2026-12-16

- **PR #434**: refactor: select and hash the analog top GDS once in the fresh gate
- **Issue #433** (closed): Select and hash the analog top GDS once in the CI freshness gate
- **PR #431**: fix: match routed analog LVS with schematic-sized RX pad resistors

### 2026-12-15

- **PR #428**: build: bump klt_install pin to 0.10.0 to match the batch fleet runner
- **Issue #399** (closed): spec: DR-016's index gloss and title still say byte-change-only after the citation-move extension
- **PR #421**: docs: update DR-016 heading and index row for citation moves
- **Issue #278** (closed): rx: regenerate latch_cml and clk_buf_quad layout cells for the new load-return series resistors (Rsl, Rsi2, Rsq2)
- **Issue #266** (closed): rx: bring latch and clk-buffer collector nodes under R3's 1.32 V at +10% supply (operator ruling on #249)
- **PR #268**: feat(rx): return latch and clk-buffer loads through series R below the rail

### 2026-12-14

- **PR #419**: feat(sim): add the R9 RX return loss bench and 81-corner record
- **PR #397**: docs(layout): erratum for two records that lost the 2.analog citation; extend DR-016
- **Issue #396** (closed): layout/analog/top: two November records still claim the 2.analog citation they lost, with no Erratum
- **Issue #243** (closed): spec: evidence gate G4 (R9): SDD11 S-parameter record of termination plus extracted pad to 5 GHz

### 2026-12-13

- **PR #420**: feat(verification): generate the T1 item 8 evidence map
- **Issue #418** (closed): T1 item 8 — map TX and RX measurements to the proposed validation plan

### 2026-12-11

- **PR #417**: test(ci): check README analog coverage disclosure against pinned drc.json
- **PR #415**: fix(layout): enforce the single-stripe length limit on TX seam resistors
- **PR #412**: fix(layout): restore RX net labels for assembled resistor checks
- **Issue #414** (closed): pads: num=1 is still a generator literal on the TX seam, so a long schematic card skips rsil segmentation
- **Issue #410** (closed): CI does not check layout/README.md deck-coverage prose against the pinned analog drc.json
- **PR #413**: fix(layout): derive TX pad seam resistors from schematic cards
- **PR #408**: fix(layout): size RX pad resistors from their schematic targets
- **PR #407**: fix(layout): preserve assembly port names in strict foundry LVS
- **PR #406**: fix(lvs): replay analog signoff with physical core reference cards
- **PR #403**: fix(ci): axis 10 diagnostics and axis 13 stream_readable hash
- **PR #401**: docs(lvs): verify merged-label groups on rebuilt analog top
- **PR #400**: ci: bind ROADMAP T1 table to the signoff record
- **PR #395**: fix(ci): bind analog layout evidence to the newest top GDS
- **PR #392**: fix(ci): bind analog top DRC evidence to the newest routed record
- **PR #390**: docs(layout): trace merged-label groups in routed analog top LVS
- **Issue #409** (closed): tx: draw the pad_esd seam resistors from their schematic cards instead of generator literals
- **Issue #405** (closed): Preserve assembly port names under strict foundry LVS
- **Issue #404** (closed): Size the four RX pad resistors against their schematic targets
- **Issue #402** (closed): check-ci: fresh axis 13 polish — axis 10 diagnostics suppressed, stderr leak, stream_readable hash unchecked
- **Issue #394** (closed): manifests: 2.analog attests a superseded analog top record and no fresh axis binds it to the newest
- **Issue #393** (closed): manifests: nothing binds ROADMAP.md's T1 table to the signoff record it claims to transcribe
- **Issue #389** (closed): manifests: 3.analog cites a pre-routing DRC record and no fresh axis binds it to the newest analog top
- **Issue #388** (closed): Trace and correct merged supply, signal and clock nets in routed analog LVS
- **PR #391**: fix(layout): restore PMOS implants and verify all 30 routed devices
- **PR #387**: fix(layout): size and verify routed RX core resistors
- **PR #385**: test(layout): record foundry LVS on the routed analog partition
- **PR #384**: fix(sim): use extracted RX pad capacitances for R9
- **Issue #382** (closed): fix(layout): restore the PMOS implant in the routed analog partition
- **Issue #383** (closed): fix(layout): size RX core resistors from their schematic values
- **Issue #143** (closed): Re-point R9 rx-term-pad bench to the extracted RX pad model (after rx_term_pad routing)
- **Issue #127** (closed): T1 item 2 follow-up (layout, analog): route the placed analog cells so they can be LVS-checked
- **PR #381**: fix(layout): fail foundry DRC on any main-table violation
- **Issue #380** (closed): layout/analog: analog-foundry-drc.sh gates only pSD.c1/Cnt.g2, so an LU.b or offgrid regression cannot fail the script
- **PR #373**: test(layout): bind the pad probe set to the netlist nets
- **Issue #368** (closed): layout/pads: bind the drawn-metal probe set to the netlist, like assert_plan_is_netlist does
- **PR #378**: fix(layout): clear main-table latch-up and grid violations
- **Issue #363** (closed): layout/analog: routed CMOS cells still fail the foundry main table (LU.b tie distance, 3.1 offgrid)
- **PR #377**: feat(layout): route the analog top and pad seams
- **PR #379**: chore(manifests): re-attest analog item-2 streams on routed records
- **PR #376**: docs(layout): attribute pad cont.ongrid.1 markers to res_array output
- **Issue #369** (closed): layout/pads: 24 cont.ongrid.1 violations appear under a post-0.9.0 klt deck (pre-existing, blocks a pin bump)
- **PR #371**: docs(layout): record routed pad capacitance with and without bondpads
- **PR #367**: feat(layout): route the pad_esd rails and rx_term_pad nets
- **Issue #370** (closed): layout/README + pads record: carry the routed padp capacitance, retire the unrouted 70.66 fF headline

### 2026-12-10

- **PR #366**: feat(layout): route and verify all 31 RX CTLE nets
- **PR #365**: fix(layout): draw a substrate tie's pSD 0.03 um outside its Activ
- **PR #364**: fix(scripts): name digital and analog records by generation order
- **Issue #359** (closed): layout/analog: body-tie straps break two foundry rules the curated deck does not check (pSD.c1, Cnt.g2) in every routed analog cell
- **Issue #361** (closed): latest_record_dir selects by name, but five record writers still name records <date>-<sha>: a same-day regeneration can keep CI attesting the older record
- **PR #360**: feat(rx): route clk_buf_quad from an explicit plan; DRC evidence in a new RX record
- **PR #358**: feat(rx): route latch_cml from an explicit plan; DRC evidence in a new RX record
- **PR #357**: feat(tx): route mux2to1_cml from an explicit plan; DRC evidence in a new TX record

### 2026-12-08

- **PR #354**: feat(tx): route driver_ffe from an explicit plan with DRC evidence
- **PR #352**: fix(ci): stop test-digital-lvs-verdict.sh reading an exported PDK
- **Issue #351** (closed): test-digital-lvs-verdict.sh fails when PDK is exported, which scripts/env.sh does
- **PR #350**: feat(layout): route TX bias and predriver HBT cells from explicit plans
- **PR #254**: feat: add the clock-domain stage list and a latch-driven RX converter record for gate G3
- **Issue #241** (closed): spec: evidence gate G3 (R2): clock-domain list and PVT/post-layout record for CMOS stages at >= 1.25 GHz

### 2026-12-07

- **PR #348**: refactor(scripts): define the routed analog cells once for evidence, freshness and CI
- **Issue #342** (closed): Define the routed analog cells once for evidence generation and freshness checks
- **PR #344**: feat(rtl): second-order CDR loop filter with a fractional integral path (DR-011)
- **Issue #134** (closed): rtl: second-order CDR loop with fractional integral path (DR-011)
- **PR #326**: docs(spec): state that an edit to a hash-pinned input owes every citing record an Erratum (DR-016)
- **Issue #323** (closed): No written convention says a byte change to a file a record pins by hash owes that record an Erratum

### 2026-12-06

- **Issue #327** (closed): check-ci.sh decisions cannot detect a duplicate DR number: three open PRs each claim DR-016
- **PR #331**: fix(ci): fail the decision-index gate on a repeated DR number

### 2026-12-05

- **PR #341**: feat(layout): route the TX ffe_en cell from an explicit per-net plan
- **PR #340**: feat(layout): fail the route-plan gate on undrawn planned legs and record the npn13G2 terminal-landing recipe

### 2026-12-04

- **PR #339**: test: characterize TX mux collector peaks across low clock drives

### 2026-12-03

- **PR #337**: test(tx): measure the cold mux switching threshold and tail drive

### 2026-12-02

- **Issue #290** (closed): Seven committed klt reports still embed the worktree's absolute path (lvs, extract and clip writers)
- **PR #335**: fix(layout): normalize klt report host paths and gate worktree paths in CI

### 2026-12-01

- **Issue #321** (closed): mux-vc-bound record and sim/tx/README.md route the clock-swing exposure to closed #98
- **PR #330**: docs(sim): re-route the mux-vc-bound clock-swing pointers to DR-015 and #249 after the #98 close
- **Issue #333** (closed): Share sim/tools/hbt_corners.py constants with sim/tx/make_tb.py: #201 left the TX generator on its own copy
- **PR #334**: refactor(sim): share hbt_corners constants and write_request with tx make_tb
- **Issue #188** (closed): docs: README status paragraph omits the TX core layout and the DRC-clean analog-partition top assembly
- **Issue #328** (closed): Three TX records cite design/tx/netlists/predriver.spice at its pre-bad094e sha256; none carries an Erratum for it
- **PR #332**: docs(sim): append pre-bad094e predriver-netlist errata to three TX records
- **Issue #325** (closed): Six TX records cite design/tx/netlists/mux2to1_cml.spice at its pre-bad094e sha256; five carry no Erratum
- **PR #329**: docs(sim): append pre-bad094e mux-netlist errata to six TX records
- **Issue #313** (closed): Use one digital LVS report verdict in regeneration and freshness checks
- **PR #324**: fix: use one digital LVS verdict in regen and freshness check
- **Issue #272** (closed): TX mux R3 margin is 1.5 mV and rests on the unratified clock swing (#98)
- **PR #317**: sim(tx): bound the mux collector peak's numerical spread at the worst corner
- **Issue #319** (closed): ckswing record cites tx_mosck_* deck sha256s that match no committed file (comment-only rewrite in 0cb0991, no Erratum)
- **PR #322**: docs(sim): append a stale deck-hash erratum to the ckswing sweep record
- **Issue #316** (closed): make_tb.py regenerates the committed tx_mosck_* clock-swing decks with the #265 series returns
- **PR #318**: fix(tx): stop make_tb.py from regenerating the frozen tx_mosck_ decks
- **Issue #312** (closed): spec/README.md relative links are unvalidated: an orphan decision-index row is not caught
- **PR #314**: fix(ci): resolve spec/README.md relative links in check_links
- **PR #306**: docs(README): name the TX layout and DRC-clean analog top in the status paragraph
- **Issue #298** (closed): spec/README.md decision index claims completeness but omits DR-015-mux-clock-swing.md
- **PR #304**: fix(spec): list DR-015 in the decision index and check the index in CI
- **Issue #310** (closed): docs(layout): layout/README.md's analog/pads/ entry contradicts its own DRC and extraction records
- **PR #311**: docs(layout): align the analog/pads entry with record 2026-11-12-fc8a7fa and mark the DRC table partition-level
- **Issue #305** (closed): Consolidate duplicated sim-generator request/inline/write helpers
- **PR #309**: refactor(sim): share request-generator helpers in sim/tools/gen_common
- **Issue #299** (closed): sim/rx: nine committed latch records describe the ±20 mV differential stimulus as ±10 mV differential
- **PR #307**: docs(sim): append +-20 mV latch-stimulus erratum to nine RX records

### 2026-11-30

- **Issue #177** (closed): docs(README): repo-layout line calls verification/ the cocotb testbenches; they live in rtl/tests/
- **PR #303**: docs: fix rtl/ and verification/ repo-layout rows, re-attest item 10
- **Issue #297** (closed): Simplify TX record renderers: remove unused imports and share report-summary boilerplate
- **PR #300**: refactor(sim): share TX record renderer boilerplate in record_common
- **Issue #273** (closed): Erratum: TX Vce record 20261123-211956 states reverse Vbe below 0.22 V; measured max is 0.2357 V
- **Issue #265** (closed): tx: bring predriver and mux collector nodes under R3's 1.32 V at +10% supply (operator ruling on #249)
- **PR #270**: fix(tx): return predriver and mux loads through a series resistor below the rail
- **Issue #98** (closed): spec: state the mux clock swing the TX needs and re-run mux2to1_cml at it
- **PR #99**: docs(spec): state the TX mux clock swing requirement from a fleet swing sweep
- **Issue #230** (closed): docs(sim): re-quote the R6 pad limitation in sim/README.md once #160 lands
- **Issue #153** (closed): docs: status text in README, spec/README, manifests/README and sim/README no longer matches main
- **PR #160**: docs: correct stale status text in the four README files
- **Issue #295** (closed): Simplify layout/analog generators: remove dead helpers and share route-plan boilerplate
- **PR #296**: refactor(layout): share tie-block and routed-cell summary helpers, drop dead analog generator code

### 2026-11-29

- **PR #294**: chore: resync installed Loom surfaces

### 2026-11-26

- **Issue #292** (closed): Share the repeated pads, top and RX reservation tests
- **PR #293**: refactor: share the pads/top/rx record checks in one test function
- **Issue #289** (closed): Share path rewriting across the RX, TX and pad layout record generators
- **PR #291**: fix(layout): use one host-path rewrite for RX, TX and pad records
- **Issue #285** (closed): Resolve the requested Liberty timing file once across four digital-flow scripts
- **PR #287**: refactor: centralize request-routed Liberty preflight in klt-lib.sh
- **Issue #283** (closed): Remove the unusable manual dpkg-deb fallback from the OSDI build diagnostic
- **PR #284**: fix(sim/tools): drop the unusable manual dpkg-deb recipe from the OSDI diagnostic
- **Issue #281** (closed): Use one verdict for new and existing analog cell evidence in analog-lvs-regen
- **PR #282**: fix(scripts): give analog cell evidence one verdict for fresh and stored reports

### 2026-11-25

- **Issue #234** (closed): Remove the #220 record-dir race probe: investigation concluded, nothing runs it
- **PR #248**: chore(sim): remove the #220 record-dir race probe, keep the findings

### 2026-11-24

- **Issue #252** (closed): tx: ckdp/ckdn is named a 2.5 GHz clock in the bench and a 625 MHz-domain clock in design/README; Xlvl has no record at 625 MHz and ckd_cmos has no consumer
- **PR #255**: tx: name ckdp/ckdn the 625 MHz word clock (DR-014) and bench the converter there
- **Issue #276** (closed): scripts/sta-paths.sh hardcodes typ_1p20V_25C Liberty in preflight instead of reading request corner
- **PR #280**: fix(scripts): derive sta-paths Liberty preflight from the synth request
- **Issue #277** (closed): T1 item-10 hygiene inventory omits synth-regen.sh and two CI-run self-tests
- **PR #279**: chore(manifests): attest synth-regen.sh and synth self-tests in item 10
- **Issue #262** (closed): synth-regen.sh exits 127, not 3, when yosys is off PATH — the mismatch diagnostic is unreachable
- **PR #264**: fix(synth): exit 3 when yosys is off PATH in synth-regen.sh
- **Issue #271** (closed): gen_inventory.py does not validate behavioural_sources[].bench against benches.json ids
- **PR #275**: fix: validate behavioural_sources entries in gen_inventory build()
- **Issue #260** (closed): Resolve the synth Liberty preflights from the request's routed corner, as check-pnr-fresh.sh now does
- **PR #267**: fix(scripts): synth preflights require the Liberty of the routed corner
- **Issue #261** (closed): Item 10 inventory omits scripts/test-pnr-fresh-liberty.sh, a CI-gating self-test
- **PR #274**: chore(manifests): attest test-pnr-fresh-liberty.sh in item 10 hygiene

### 2026-11-23

- **Issue #155** (closed): Remove the five link_r*.py bench shims: item 9 hashes 55 lines of wrapper and none of the 668-line model
- **PR #269**: refactor(sim): inventory behavioural model sources, drop link_r*.py shims
- **Issue #258** (closed): Analog per-cell records: carry the negative control, the upstream link, and the LVS parameter-coverage caveat into the superseding record
- **PR #259**: docs: carry negative controls, #1962 link, and LVS coverage caveats into the 2026-11-23 analog per-cell records
- **Issue #236** (closed): Retire scripts/pnr-lib.sh and scripts/synth-lib.sh: four callers inherit tool/PDK checks they never run
- **PR #237**: refactor: fold pnr-lib/synth-lib into their callers and share latest_record_dir
- **Issue #168** (closed): Retire the six-deck corners.params workaround in sim/tx now that the batch worker honours it
- **Issue #242** (closed): spec: evidence gate G2 (R3): per-device Vce over PVT-full for every RX and TX device
- **PR #250**: sim: per-device Vce R3 evidence over PVT-full for every TX and RX HBT
- **Issue #256** (closed): sim/rx: CTLE large-signal (transient) node-stress bench for R3 per-device Vce/Vc/Vbe-rev
- **PR #257**: sim/rx: add ctle_tran transient node-stress bench and record
- **Issue #199** (closed): Route the smallest HBT-free analog cells with an explicit per-net route plan and get a per-cell klt lvs match (first split of #127)
- **PR #212**: feat(layout): route lvl_cml2cmos and tx_lvl_cml2cmos from explicit per-net plans with per-cell LVS matches
- **Issue #164** (closed): Remove the five link_rNN.py bench wrappers: benches.json already has the args field they emulate
- **Issue #244** (closed): Consolidate duplicate reserve_record_dir implementations (sim/tools vs scripts/klt-lib.sh)
- **PR #245**: refactor(sim): delegate record-dir reservation to klt-lib's os.mkdir primitive
- **Issue #239** (closed): Standalone-STA evidence records should disclose klt's constraint_completeness beside the clock and parasitics model
- **PR #246**: docs: disclose constraint_completeness in standalone-STA records
- **Issue #197** (closed): Digital post-route timing: one bounded closure round on the 1.6 ns word clock (near-zero miss at typ and slow 1.35 V, broad miss at slow 1.08 V)
- **PR #215**: feat(layout): close typ and slow-1.35 V post-route timing via a slow-corner implementation deck

### 2026-11-22

- **Issue #228** (closed): Four analog regen writers still use the check-then-create reservation #219 removed from the digital writers
- **PR #235**: fix: extend the exclusive record-dir reservation to the analog writers
- **Issue #232** (closed): docs(records): the R6 bench record repeats the "only the TX padp leg" exclusion-list framing #229 corrected in benches.json
- **PR #233**: docs: append dated erratum to R6 pad record and add erratum convention
- **Issue #229** (closed): Bench limitation "only the TX padp leg" reads as a model limitation; both R6 legs are loaded
- **PR #231**: fix(bench): state R6 pad-leg scope instead of "only the TX padp leg"
- **Issue #219** (closed): Share exclusive record-directory reservation across the three digital layout writers
- **PR #227**: fix: share the exclusive record-dir reservation across the digital writers
- **Issue #223** (closed): CI's harness leg runs sim/tools/test-record-dir.sh and sim/tools/record-dir.sh, but no inventory pins either by content hash
- **PR #225**: fix: pin sim/tools record-dir scripts in item 10 hygiene inventory
- **Issue #224** (closed): Remove the forced success exit from run-bench.sh --list
- **PR #226**: fix: propagate jq exit status in run-bench.sh --list
- **Issue #218** (closed): CI runs sim/bench/gen_inventory.py and sim/bench/test_link_bench.py, but no inventory pins either by content hash
- **PR #222**: fix: pin sim/bench CI python scripts in item 10 hygiene inventory
- **PR #221**: test(record-dir): root-cause the CI double reservation — uutils mkdir EEXIST rescue (issue #220)
- **Issue #207** (closed): Register sim/tools/test-record-dir.sh in a CI check so the record-reservation contract has a regression guard
- **PR #216**: ci: run the record-dir reservation self-test in the harness check

### 2026-11-21

- **Issue #213** (closed): Item 10 hygiene inventory does not hash scripts/erc-fresh-lib.sh, which check-ci.sh now sources
- **PR #217**: fix(manifests): pin scripts/erc-fresh-lib.sh in item 10 hygiene attestation
- **Issue #208** (closed): pnr-regen.sh and lvs-regen.sh reserve their record directories with a check-then-mkdir, not an exclusive mkdir
- **PR #214**: fix: reserve pnr/lvs regen record directories with an exclusive mkdir
- **Issue #198** (closed): T1 item 11 (power delivery), digital partition: klt erc supply spec on the routed digital GDS, cited as 11.digital
- **PR #209**: Add klt erc supply evidence for the digital partition (11.digital)
- **Issue #196** (closed): Probe npn13G2 recognition now: klt lvs (curated deck and klayout-runset) and klt extract on a placed HBT cell, without waiting for routing
- **PR #210**: feat(layout): record npn13G2 recognition probe, runset engine is the analog LVS path
- **Issue #200** (closed): Remove the hardcoded DR-003 collector overshoot conclusion from RX sizing records
- **PR #205**: sim/rx: stop stamping the DR-003 collector-overshoot conclusion onto every render
- **Issue #202** (closed): Deduplicate run-directory creation so simulation retries preserve append-only records
- **PR #206**: fix(sim): reserve record directories exclusively so retries cannot overwrite evidence
- **Issue #204** (closed): No CI guard that the committed sim decks and requests match their generators
- **PR #211**: ci: verify committed sim decks and requests against their generators in fresh
- **Issue #201** (closed): Share the 27-point HBT corner grid across the RX and R6/R20 bench generators
- **PR #203**: refactor: share the HBT corner grid between RX and R6/R20 benches

### 2026-11-15

- **PR #195**: ci: derive klt pin from layout/toolchain.json; drop scripts/klt-pin.env duplicate
- **Issue #191** (closed): setup-env.sh: an empty bench_install silently disables the whole bench-dependency gate
- **PR #193**: fix(provisioning): fail closed on an empty bench_install at both read sites
- **Issue #186** (closed): ROADMAP.md: Blocked table lists klayout-tools#5398 as an upstream wait, but it closed as completed on 2026-11-12
- **PR #192**: docs: drop closed klayout-tools#5398 from blocked table, note its closure
- **Issue #175** (closed): setup-env.sh cannot repair a .venv whose numpy is off-pin: the install guard tests importability, the verify tests version
- **Issue #170** (closed): link-r8-sensitivity cold_start misses its 300s attest budget on a loaded shared worker (65/66 item 9)
- **PR #190**: fix(provisioning): pin scipy in bench_install and validate bench pins per package
- **Issue #184** (closed): run-bench.sh: die() prints the exit code into the error message
- **PR #189**: fix: echo only the message argument in die() of run-bench.sh and setup-env.sh
- **Issue #176** (closed): Analog cold_start benches are graded by an unpinned host klt, not the layout/toolchain.json pin (#158 correction 9)
- **PR #181**: fix(benching): grade analog cold starts with the pinned klt, resolved from .venv by path
- **Issue #178** (closed): CI runs no Python test: sim/bench/test_link_bench.py (14 tests) is exercised by no workflow job
- **PR #187**: ci: make the harness leg run the bench self-test suite and fail the gate
- **Issue #174** (closed): scripts/env.sh: sourcing klt-lib.sh adds an undeclared jq dependency and leaks exit-on-failure helpers into the interactive shell
- **PR #183**: fix: env.sh survives a missing jq instead of exporting a truncated PDK_ROOT
- **PR #149**: docs: roadmap as of 2026-11-15
- **Issue #161** (closed): manifests: design-evidence-tiers.md is still the v0.8.0 vendoring while the klt pin is 0.9.0
- **PR #182**: fix(manifests): re-vendor design-evidence-tiers.md at v0.9.0, regenerate verdict
- **Issue #169** (closed): CI: close the netlist-vs-P&R-record hash loop with a jq-only freshness check
- **PR #179**: ci: add PDK-free evidence-record freshness gate to check-ci.sh
- **Issue #185** (closed): manifests: item 4 (analog LVS) and item 11 (power delivery) paths newly reachable under the v0.9.0 tiers doc
- **Issue #159** (closed): Consolidate the link-bench logic duplicated in link_sensitivity.py: lock rule, eye pipeline and the R12 mask belong in linkcore.py
- **PR #162**: refactor(bench): give the eye pipeline, lock rule and R12 mask one definition in linkcore
- **Issue #167** (closed): Share UI / HALF_UI / PPM_LSB through sim/bench/loop_inputs.py (the last CDR constant copy left after #154)
- **PR #173**: refactor: define the CDR loop scalars once in loop_inputs, derive PPM_LSB

### 2026-11-14

- **Issue #158** (closed): setup-env.sh does not provision numpy, so --regen and the behavioural benches stay host-conditional
- **PR #171**: fix(provisioning): pin numpy in toolchain.json and resolve bench interpreter from .venv
- **Issue #165** (closed): Consolidate the duplicated klt/PDK preflight in pnr-lib.sh and synth-lib.sh; sta-paths.sh inherits the wrong checks
- **PR #172**: refactor: one shared klt/PDK preflight library (klt-lib.sh); sta-paths.sh checks what it runs
- **Issue #152** (closed): sim/rx: latch_regen record has 6 error corners and "not reached" at low supply; produce a complete record
- **PR #156**: sim/rx: measure latch regeneration to two fixed |q| levels, no error corners
- **Issue #151** (closed): layout/digital: routed GDS, DRC and LVS describe a superseded netlist; re-run on the current one
- **PR #166**: fix(layout): re-run digital P&R, DRC and LVS on the current synthesized netlist
- **Issue #154** (closed): Stop re-typing the CDR loop parameters in scripts/cdr-loop-analysis.py: read them from the RTL and DR-007 like linkcore does
- **PR #163**: refactor(cdr): read loop params from the RTL/DR-007 and step the reference filter
- **Issue #150** (closed): signoff: items 1 and 9 are graded stale on main; re-attest and make --regen keep them fresh
- **PR #157**: fix(signoff): re-attest item 1 and make --regen refresh the manifest pins

### 2026-11-12

- **PR #148**: Bump Repo Skills 0.25.10 -> 0.26.1
- **PR #145**: feat(sim): load TX R4/R6 benches with extracted pad C and PDK ESD diodes
- **Issue #142** (closed): Re-point R4/R6/R9 benches to the extracted pad model; ratify DR-011/012/013 pad decisions
- **PR #141**: feat(sim): R19 clamp DC IV bench on extracted pad_esd devices, DR-013
- **Issue #94** (closed): T1 item 9 follow-up: pad and ESD benches for R18 and R19 need an extracted or EM pad model
- **PR #139**: fix(layout): clear analog DRC by fixing HBT overlap and HBT-net routing, cite item 3
- **PR #137**: feat(sim): R18 pad-capacitance bench on extracted pad metal plus ESD diodes
- **Issue #26** (closed): T1 item 3 (DRC clean): klt drc on both partitions' GDS, with the coverage disclosure
- **PR #136**: feat(layout): digital-partition gate-level LVS flow with a match record
- **PR #133**: docs: DR-011 compares CDR loop architectures, proposes second-order fractional-integral loop
- **Issue #125** (closed): CDR loop architecture: find a loop that closes R12/R15 with margin (DR-009 fix KP=8, KI=0 not accepted)
- **Issue #27** (closed): T1 item 4 (LVS clean): klt lvs on both partitions, with HBT recognition and power_connectivity
- **PR #132**: feat(layout): extract pad_esd diodes and bondpad via Recog.diode marker and pad-net strap
- **Issue #131** (closed): Pad cell extractability: add diode markers and bondpad coverage so R18 can be extracted
- **PR #130**: feat: add klt drc reports for both partitions (digital clean, analog unmet)
- **PR #129**: feat(sim): add pad ESD cap and clamp IV benches, DR-011 pad model source
- **Issue #24** (closed): T1 item 2 (layout, analog): GDS for the CML TX/RX cells, clock path and high-speed pads
- **Issue #105** (closed): rtl: apply DR-009 CDR loop gain (KP=8, KI=0) and regenerate synth/P&R records

### 2026-11-11

- **PR #122**: refactor(layout): share netlist parser, klt runner and um() across analog generators
- **Issue #119** (closed): Consolidate duplicated netlist parser, um() and klt runner across the three analog layout generators
- **PR #120**: feat(layout): analog top assembly of TX/RX core and pad cells with item 2 attestation
- **PR #118**: fix: run RX layout regen with the repo-local .venv python
- **PR #116**: feat(layout): pad_esd and rx_term_pad pad cells from PDK bondpad/ESD cells
- **PR #115**: feat(layout): generate RX core analog cells with a re-runnable klt generator
- **PR #114**: feat(layout): generate TX core analog cells with port-named pins
- **PR #109**: fix(bench): remove duplicated phrase in top-bench R11 limitations string
- **PR #108**: fix(sim): count nt votes in noise-free CDR loop analysis; DR-010 supersedes DR-007 numbers
- **PR #107**: feat(sim): attribute CDR dither closure and propose KP=8 KI=0 loop fix (DR-009)
- **PR #104**: feat(sim): add R6 return-loss and R20 clock-quality analog benches
- **Issue #117** (closed): layout/analog/rx: regen.sh needs klayout.db under plain python3 -I; not provided by setup-env
- **Issue #113** (closed): T1 item 2 (layout, analog): pad/ESD cells and analog top assembly with item-2 attestation
- **Issue #112** (closed): T1 item 2 (layout, analog): RX core cell layouts (CTLE, CML latch, clock buffer quad, level converter)
- **Issue #111** (closed): x
- **Issue #110** (closed): T1 item 2 (layout, analog): TX core cell layouts (bias, ffe_en, mux, predriver, driver_ffe, level converter)
- **Issue #106** (closed): scripts/cdr-loop-analysis.py counts one vote per word when noise-free (DR-007 noise-free columns wrong)
- **Issue #102** (closed): Follow-on from PR #100: 1e-12 eye closes once CDR dither is included (R12/R15)
- **Issue #101** (closed): Fix garbled limitations text for the digital top bench in sim/bench/benches.json
- **Issue #92** (closed): T1 item 9 follow-up: analog benches for R6 (TX return loss) and R20 (receiving-buffer clock quality)
- **PR #100**: feat(sim): add behavioural link benches for R8, R11, R12, R13, R15
- **Issue #93** (closed): T1 item 9 follow-up: behavioural/statistical benches for R8, R11, R12, R13 and R15

### 2026-11-10

- **PR #97**: feat(layout): digital-partition place-and-route flow and routed GDS record
- **PR #96**: docs(sim/tx): state why the 0.4 V mux clock swing is unvalidated and what closes it
- **PR #95**: sim: ship testbench registry, run-bench.sh cold start and item-9 attestation
- **PR #91**: sim: cap TX MOS request timeout_s at 75 s and record 135-unit re-run
- **Issue #80** (closed): sim/tx: add batch-fleet sizing benches for the MOS cells mux2to1_cml, ffe_en, tx_lvl_cml2cmos
- **Issue #28** (closed): T1 item 9 (testbenches shipped): one bench per simulation-graded spec row, with cold-start docs and --attest 9
- **Issue #25** (closed): T1 item 2 (layout, digital): routed GDS of the CMOS partition from a committed klt place-and-route flow
- **PR #89**: build: bump klayout-tools pin to 0.9.0 and record TX MOS-cell fleet run
- **Issue #23** (closed): T1 item 1 (design sources, digital): serializer/deserializer, PRBS, CDR loop filter RTL plus sg13g2 netlist

### 2026-11-07

- **PR #85**: Merge pull request: chore: Bump Repo Skills 0.25.1 -> 0.25.10

### 2026-11-06

- **PR #83**: refactor(sim): share record renderer boilerplate in sim/tools/record_common.py
- **PR #81**: feat(sim/tx): add batch-fleet sizing benches for the TX MOS cells
- **Issue #82** (closed): Consolidate duplicated boilerplate across the four sim make_record*.py renderers

### 2026-11-04

- **PR #75**: docs(spec): refresh clock fit table and reconcile serializer stage boundaries

### 2026-11-02

- **PR #76**: sim: record passing batch smoke grid on klt 0.8.0
- **Issue #3** (closed): PDK and simulator bring-up: pin SG13G2, build the OSDI models, smoke-simulate MOS and HBT models

### 2026-11-01

- **PR #71**: refactor(design): share xschem pin-offset table between TX and RX generators
- **Issue #69** (closed): Consolidate duplicated xschem emitters in tx/rx gen_schematics.py
- **PR #68**: feat(signoff): attest T1 item 1 for analog and digital partitions (partial increment of #23)
- **PR #35**: feat: add TX CML path schematics, netlists, PVT-edge sizing record and R3 finding
- **Issue #21** (closed): T1 item 1 (design sources, analog): TX CML final mux, pre-driver, FFE line driver and pad/ESD schematics
- **PR #64**: docs(spec): add DR-007 CDR loop delay analysis
- **PR #63**: feat(rtl): pipeline the digital partition to meet the 1.6 ns word clock pre-layout
- **Issue #62** (closed): Write the CDR loop analysis and check the 7-clock digital loop delay against it
- **Issue #36** (closed): Restructure digital partition RTL to close 625 MHz timing (DR-005)
- **PR #60**: Bump Repo Skills 0.24.7 -> 0.25.1
- **PR #37**: feat: record gate-level STA of the digital partition and route the 625 MHz miss
- **Issue #32** (closed): Digital partition: demonstrate or re-budget 625 MHz timing (no gate-level STA yet)

