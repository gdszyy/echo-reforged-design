# DH-PILOT-04 isolated execution package

This package is the Pilot04-only experimental harness. It is not imported by,
and does not import, any production system. The preregistration remains in
`experiments/mcsk_v0_pilot_04/` unchanged.

## Freeze and execution boundary

- prereg freeze A: `47fbfae07035a96c5dffc7d29df265c3c853da17`
- prereg attestation B: `cf27dd94dc950e1b33fb6a0e767c80a42ad21214`
- runner freeze C: supplied only after this package has passed every pre-run
  gate and has been committed; no file in C attempts a self-referential hash.
- formal output directory: `formal/`; its absence is part of the pre-run gate.
- a `RUN-STARTED.json` write-once marker is created before the first formal
  condition. Any subsequent invocation is rejected, including after failure.

`runner.py` executes the frozen design and calculates a runner-side result.
`verifier.py` is read-only: it does not import runner code, does not modify the
evidence directory, and independently reconstructs the raw records, results,
gate checks, and verdict. Its JSON report is created by shell redirection after
the formal run, outside verifier code.

Smoke tests use only `SMOKE-PILOT-04-NONFORMAL-v1`, reduced dimensions, and
different seeds. They never enumerate or execute the formal condition set.

## Commands

All commands must use `python -B`.

```powershell
python -B -m unittest discover -s experiments/mcsk_v0_pilot_04_execution/tests -p 'test_*.py' -v
python -B experiments/mcsk_v0_pilot_04_execution/runner.py preflight --runner-commit <C>
python -B experiments/mcsk_v0_pilot_04_execution/runner.py formal --runner-commit <C>
python -B experiments/mcsk_v0_pilot_04_execution/verifier.py experiments/mcsk_v0_pilot_04_execution/formal --require-pass
```

The verifier's `--require-pass` means archive/audit validity, not a mechanism
PASS. A valid formal batch may report mechanism `PASS`, `FAIL`, or
`INCONCLUSIVE`.
