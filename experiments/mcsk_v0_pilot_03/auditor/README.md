# DH-PILOT-03 independent E5

This package reconstructs admission, event lineage, candidates, selection,
attempt operations, settlement status, hard accounts, counterfactual pairs,
and all 18 negative gates from frozen JSON evidence. It uses only the Python
standard library and never imports the formal runner, batch, engine, protocol
producer, or negative-injection implementation.

The counterfactual stage order is frozen as:

`trace → interpretation → candidate → selection → attempt_operation → settlement_status → hard_account`

A Q same-pair witness requires `candidate_set_changed` and at least one of
`selection_changed`, `attempt_operation_changed`, or
`settlement_status_changed`. Resource-only differences never count as an
operation difference.

The R tape uses common random numbers. All four physical-by-competition cells
for one slot and tape receive the same seven SHA draws under the
`COMMON-BLOCKS` key. The frozen inventory therefore contains exactly 4,224
named assignments backed by 1,200 unique SHA keys: F contributes 192/192 and
R contributes 4,032/1,008. The auditor independently rebuilds all 432 pairwise
attention checks across the 144 slot-tape vectors, requires zero u64 ties, and
preserves the unchanged V1 lexical-signature tie-break.

For each Q pair, the diagnostic `q_candidate_selected` value is rebuilt from
the exact candidate surface and common attention draws. The logged
`selected_signature` is not trusted; the expected winner is cross-checked
against its selected flag, the `candidate_selected` event, and the acquired
interpretation parent lineage. Ordinary neutral selection is likewise
accepted only after the maintenance/care physical source chain has passed the
independent raw audit.

Attribution requires all 12 family-by-tape groups to match one identical,
strict 2x2 pattern: ordinary candidate competition, loaded-object physical
infeasibility, or their interaction. Missing, mixed, incomplete, uncoupled, or
otherwise unmatched evidence remains
`INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS`. High-versus-low and
PB0-versus-PB1 selected-slot sets are block-level diagnostic integrity
aggregates only: they create no cross-block pair, edge, or witness. Diagnostic
Q selection never alters main `selection_changed`, the same-pair witness, a
stratum verdict, or the mechanism verdict.

Run the synthetic/tamper tests from the repository root:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python -m unittest discover `
  -s experiments/mcsk_v0_pilot_03/auditor/tests `
  -p 'test_*.py' -v
```

After the formal F batch, run the read-only formation audit through its
stdlib-first frozen bootstrap:

```powershell
python experiments/mcsk_v0_pilot_03/tools/audit_formation.py `
  --manifest experiments/mcsk_v0_pilot_03/frozen/dh-pilot-03-v1.json
```

After F, R, and E4 are committed, E5 must first rebuild in memory and then
perform the one allowed eight-artifact write:

```powershell
python experiments/mcsk_v0_pilot_03/tools/audit_results.py `
  --manifest experiments/mcsk_v0_pilot_03/frozen/dh-pilot-03-v1.json `
  --check-only

python experiments/mcsk_v0_pilot_03/tools/audit_results.py `
  --manifest experiments/mcsk_v0_pilot_03/frozen/dh-pilot-03-v1.json `
  --write
```

The final verifier re-runs the independent reconstruction and checks the exact
11-file results inventory plus the canonical report:

```powershell
python experiments/mcsk_v0_pilot_03/tools/verify_archive.py `
  --manifest experiments/mcsk_v0_pilot_03/frozen/dh-pilot-03-v1.json `
  --report docs/theory/mcsk/runs/v0-dh-pilot-03.md
```

All formal entry points perform a stdlib-only, closed-inventory bootstrap
before lazily importing any auditor module. Existing formal evidence is never
overwritten.
