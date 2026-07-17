# Independent E5 auditor

This package reconstructs DH-PILOT-02 admission and evidence from the frozen
manifest and raw bytes. It imports only the Python standard library and files
inside `auditor`; it does not import the simulator, batch runner, engine, or
negative-gate producer.

Run the producer-independent unit and mutation suite first:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python -m unittest discover -s auditor/tests -v
```

The suite covers strict JSON, frozen SHA reconstruction, exact initial-ledger
replay, T3 cue/source purity, MEM-only ordinary recall, exact candidate-set and
selection reconstruction, downstream attempt/settlement reconstruction, all
18 negative gates, and explicit formation/recall/candidate/selection/attempt/
settlement stage separation.

The formal order is F, the independent read-only F checkpoint audit, then R.
From the repository root run:

```powershell
python experiments/mcsk_v0_pilot_02/tools/run_batch.py `
  --manifest experiments/mcsk_v0_pilot_02/frozen/dh-pilot-02-v1.json `
  --batch F

python experiments/mcsk_v0_pilot_02/tools/audit_formation.py `
  --manifest experiments/mcsk_v0_pilot_02/frozen/dh-pilot-02-v1.json

python experiments/mcsk_v0_pilot_02/tools/run_batch.py `
  --manifest experiments/mcsk_v0_pilot_02/frozen/dh-pilot-02-v1.json `
  --batch R
```

The F-only command requires exactly 32 F raw logs and only the committed F
summary. It refuses R/E4/E5 material and unresolved transaction state, writes
nothing, and exits 0 when archive validation passes even if the empirical
formation-distribution verdict is `INCONCLUSIVE`.

From `experiments/mcsk_v0_pilot_02`, run a read-only audit with:

```powershell
python -m auditor --manifest frozen/dh-pilot-02-v1.json
```

After reviewing the check-only result, commit the eight write-once E5
artifacts into `results` with:

```powershell
python -m auditor --manifest frozen/dh-pilot-02-v1.json --write
```

The writer refuses to replace any existing E5 artifact and uses an
all-or-nothing transaction marker. `archive_completion_verdict` reports
whether the exact 2,354-record evidence archive and frozen bindings were
successfully reconstructed. `mechanism_verdict` separately reports empirical
PASS/FAIL/INCONCLUSIVE, including comparison hard failures without relabeling
the evidence archive itself as incomplete.
