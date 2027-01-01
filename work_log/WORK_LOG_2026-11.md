# Work Log Archive — 2026-11

Sections moved byte-for-byte from [WORK_LOG.md](../WORK_LOG.md) by `loom-daemon work-docs archive`.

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
