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
appended the three old and new deck hashes to that record. Each report lists
only its own deck in the netlist closure. The unfiltered diff from `45b710b`
to `0cb0991` changes only the swing annotation on line 3 of each deck.
The pulse sources and port declarations are identical. At the time, no rule
assigned the editor responsibility for correcting the citations.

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
2. **Check citations in CI.** For sim netlists, the committed report already
   pairs each resolved path with its raw sha256 in `environment.netlist_closure`.
   At `8d08374`, 38 of the 99 `sim/*/records/*/*.report.json` files directly
   inside a record directory list two or three files. A check can use those
   paths immediately, just as the `fresh` gate in `scripts/check-ci.sh` already
   uses structured report hashes for layout evidence. For prose-only pins,
   it can search for each changed file's pre-edit hash (decision item 4),
   even when the citation gives only a basename. A historical raw hash should still match
   the as-run revision. Drift at the proposed revision needs an Erratum for
   that particular path and hash transition. An unrelated Erratum in the same
   record cannot cover it. This decision assigns the obligation now and leaves
   implementing a CI check to separate work.
3. **Pin only a comment-stripped digest for `.sp` inputs**, so a comment edit
   cannot invalidate a citation. Rejected: it changes what an existing citation
   means (it stops pinning the literal artifact), and it does not generalize to
   the `.json` requests and `.py` scripts that records also pin.
4. **Nothing; staleness surfaces by inspection.** Rejected on the measurement
   above.
5. **Freeze the run inputs with the record.** This repo already keeps layout
   artifacts such as GDS files in record directories. The sibling gf180-pll
   project commits a netlist snapshot per run. Archiving the full deck and its
   includes would preserve the as-run bytes for future simulations, at the cost
   of storing repeated inputs. Existing citations to mutable paths would still
   need reconciliation. [gf180-pll sim guide](https://github.com/2AMLogic/gf180-pll/blob/0221efb98ed5803ba36472a3dd51efa7df1ec6f7/sim/README.md)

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
2. **Comment-only edit.** The Erratum is still owed. To say the circuit is
   unchanged, start with the as-run report. List the deck and its resolved
   includes with `jq '.environment.netlist_closure' "$report"`. Verify each
   member's path and raw sha256 at the cited revision, then compare with the
   proposed revision. With klayout-tools v0.10.0, run
   `klt sim --check "$report" --root .` from the repo root to compare the raw
   hashes and normalized netlist identity with the checkout.
   For example, the RX `pad_ac.report.json` at record
   `20261027-015751-ace29de` pins `pad_ac.sp`, `rx_term_pad.spice` and
   `ctle.spice`. An unchanged top-level deck establishes only the first match.
   For each changed member, cite `git diff "$as_run" "$proposed" -- "$path"`
   and show that its only changes are prose. Check that includes still resolve
   to the same files and that port declarations such as `*.iopin` agree.
   Deleting all `*` lines before hashing hides those declarations. Even the
   checker's `cosmetic` diagnosis means only that raw bytes changed while
   `environment.netlist_identity` still matched. If the as-run inputs cannot be
   recovered or the comparison leaves a change unexplained, record that limit
   and use item 3 for any figure still relied on.
3. **Substantive edit.** The record's figures describe the cited, old bytes, and
   the Erratum says so. A figure still relied on is re-run and recorded as a new
   append-only record at the new bytes; the old record is not re-pointed.
4. **Finding the citing records.** Hash the Git blob from before the edit.
   For an uncommitted edit use `HEAD`. For a committed edit use the parent of
   the first change to that path in the PR. This example finds the ckswing
   citations even after the edit has landed (run in Bash at the repo root).

   ```bash
   before=0cb0991^
   path=sim/tx/tx_mosck_mux2to1_cml_sw100.sp
   set -o pipefail
   old_hash=$(git show "$before:$path" | sha256sum | cut -d' ' -f1) &&
     git grep -l -F "$old_hash" -- '*/record.md' '*records/*.json'
   ```

   A report hit belongs to its enclosing record. Check each hit against its
   named input, since distinct paths can contain identical bytes. Also search
   the records for the path and basename (including a former name on rename)
   to find citations that already pinned an older revision. Read any Errata
   for that file to trace its earlier hashes.
5. **Existing drift.** At `cc01665`, six TX records cited the pre-`bad094e`
   hash of `design/tx/netlists/mux2to1_cml.spice`. The ckswing Erratum in
   #322 covered only the decks, so all six netlist citations still needed
   their own correction. PR #329 appended those Errata for issue #325.

### Citation moves (added 2026-12-11, issue #396)

When an **evidence key is repointed**, the PR that moves it must append a dated
`Erratum` to each earlier record whose claim of current coverage the move
invalidates, even if the old artifact's bytes are unchanged. Leave the original
text intact. Name the key, the new target, and the moving commit or PR in the
Erratum body, and cite the correcting commit or PR using the convention above.

Search `record.md` files for both the literal key and its envelope path. Include
the previous envelope path if the manifest binding changed. For example, run

```bash
git grep -nF -e '2.analog' -e 'manifests/evidence/item2.analog-top.json' -- '*/record.md'
```

Inspect each match for a claim that the key cites that record, including claims
made only in an Attestation row. Read any dated Errata for that claim, then
resolve the current target through the manifest and the envelope's `source`.
Append an Erratum only if the key points elsewhere and the claim of current
coverage remains uncorrected. PR #397 appended the two November
`layout/analog/top` Errata for moves in #139 and #379 (issue #396).

## Consequences

- `sim/README.md` carries the same rule in one paragraph and links here.
- `CLAUDE.md` is not edited (agent instructions); a human may fold the sentence
  in after this record ratifies.
- The editor checks each affected record until CI enforces this rule.
  Separating a comment fix from a circuit change makes it easier to show
  which recorded figures still apply.
