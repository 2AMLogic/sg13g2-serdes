# DR-016: An edit to a hash-pinned input owes every citing record an Erratum

- **Status**: proposed
- **Date**: 2026-12-01
- **Decided by**: builder (issue #323); ratification is an operator step

Records are append-only. This record states the converse of the rule in
`CLAUDE.md` ("Verification is the product") and changes no spec value and no
existing record. It is a written convention only: nothing in CI enforces it.

## Context

`CLAUDE.md` makes recorded results append-only evidence and names the correction
mechanism: a dated `Erratum` paragraph appended at the end of the record, never
an edit of the original text, citing the correcting commit or PR. The rule is
written from the record's side. It says nothing about the other direction: a
record that cites a file by sha256 pins that file's bytes, so **editing the
cited file invalidates the citation**, and whoever edits a cited input is not
touching a record at all, so the obligation is invisible to them.

This happened. Commit `0cb0991` (2026-11-26, *Correct the mux clock interface
comparison and swing sweep settings*) rewrote one `*` comment line in each of the
three `sim/tx/tx_mosck_mux2to1_cml_sw{100,200,300}.sp` decks, correcting a wrong
swing annotation. The fix to the decks was right. It also silently invalidated
the three sha256 values under "Pins and inputs" in
`sim/tx/records/20261110-232100-f7361f7-ckswing/record.md`: the cited values are
the `45b710b` revisions of those decks. Both commits rode PR #99 (merge
`f6b425a`, 2026-11-30), so the record and the rewrite landed on `main` together,
already inconsistent, and no Erratum followed. The record dated from 2026-11-10;
the Erratum landed 2026-12-01, three weeks later and only because issue #319
found the drift by hand while judging PR #318, which changes no deck. PR #322
discharged that
one record (the as-run netlist was unchanged: the comment-stripped digests are
identical at both revisions). No script compares a record's cited hashes with the
tree, and nothing in the written rules assigned the Erratum to anyone.

Measurement (`origin/main` @ `325ba20`, 2026-12-01; the same at `cc01665`):

```
git ls-tree -r --name-only origin/main | grep -E 'records/.*record.md$' | wc -l   -> 42
git grep -lE 'sha256' origin/main -- '*record.md' | wc -l                          -> 33
```

33 of 42 is what those two commands print. One of the 33 is
`.loom/docs/lease-record.md`, a Loom doc that the `'*record.md'` glob also
matches and that is not an evidence record, so **32 of the 42 records pin an
input by sha256**. Re-derived at `205971d`, the `main` tip this record was
written up against (PR #317 had added one pinning record): 43, 34 and 33. On
any of these counts the set is too large for "inspection suffices" (option 4):
the drift above surfaced incidentally, not by any check.

## Options considered

1. **A written convention (chosen).** This record plus one paragraph in
   `sim/README.md` stating who owes the Erratum. Cheap, no tooling, relies on
   discipline.
2. **A CI check** that extracts every `sha256 \`<64 hex>\`` citation from the
   records and verifies it against the committed file. Not adopted here: the
   cited paths are not uniformly repo-relative (the ckswing record cites
   `tx_mosck_mux2to1_cml_sw100.sp` bare, under `sim/tx/`), and the check needs an
   Erratum-aware exemption or it fails on every record a dated Erratum has
   already reconciled, #322's first. It is worth filing separately once this
   rule exists.
3. **Pin only a comment-stripped digest for `.sp` inputs**, so a comment edit
   cannot invalidate a citation. Rejected: it changes what an existing citation
   means (it stops pinning the literal artifact), and it does not generalize to
   the `.json` requests and `.py` scripts that records also pin.
4. **Nothing; staleness surfaces by inspection.** Rejected on the measurement
   above.

## Decision

**Any byte change to a file that a record cites by sha256, a comment-only edit
included, requires a dated `Erratum` paragraph, in the same PR, appended to the
end of every record that cites it.** The Erratum names the file, the cited (old)
hash, the new hash measured at a named revision, and the correcting commit or
PR, under the heading the records already use,
`## Erratum (YYYY-MM-DD, issue #N, PR #M)`. The obligation belongs to whoever
edits the cited file, not to the author of the record, and it is not discharged
by the edit being correct or by the netlist being unchanged.

1. The rule covers every input type a record pins by hash, in every
   `records/**/record.md` in the tree (`sim/` and `layout/` today): decks and
   netlists (`.sp`, `.spice`), `klt sim` requests (`.json`), scripts (`.py`),
   RTL (`.v`) and layouts (`.gds`). The hash creates the obligation, not the
   file type.
2. **Comment-only edit.** The Erratum is still owed. It may state that the
   as-run netlist is unchanged, and it supports that with evidence, for a deck
   the comment-stripped digest at both revisions as PR #322 did, not with the
   assertion.
3. **Substantive edit.** The record's figures describe the cited, old bytes, and
   the Erratum says so. A figure still relied on is re-run and recorded as a new
   append-only record at the new bytes; the old record is not re-pointed.
4. **Finding the citing records.** Before editing a pinned file, search for its
   current hash, not its name: `git grep -l "$(sha256sum <file> | cut -d' ' -f1)"
   -- '*record.md'`. Records cite inputs by bare filename as often as by
   repo-relative path, so a hash search is the reliable one.
5. An already-drifted citation other than the one #322 reconciled is not
   reconciled by this record. One more is known: six TX records cite
   `design/tx/netlists/mux2to1_cml.spice` at its pre-`bad094e` hash and five of
   them carry no Erratum (#325). Reconciling those, and any others, is separate
   work.

## Consequences

- `sim/README.md` carries the same rule in one paragraph and links here.
- `CLAUDE.md` is not edited (agent instructions); a human may fold the sentence
  in after this record ratifies.
- Nothing enforces the rule. The CI hash check (option 2) stays open and would
  need a repo-relative path convention in the records plus an Erratum-aware
  exemption.
- A file cited by many records costs many Errata: `design/tx/netlists/`
  `mux2to1_cml.spice` is cited by seven records, six of them at a hash the
  committed file no longer has (#325). That cost is the point of the rule, and
  a reason to land a comment fix separately from a netlist change.
