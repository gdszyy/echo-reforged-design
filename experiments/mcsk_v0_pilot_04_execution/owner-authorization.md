# Owner authorization bound into runner freeze C

Source: current `/goal`, received 2026-07-17 in the local Codex task.

Authorized after prereg freeze A and attestation B:

- create a local Pilot04 execution branch;
- implement and locally commit an isolated Pilot04 runner only after all
  pre-run compliance tests pass;
- after runner freeze C, execute exactly one formal Pilot04 batch and create
  raw/results evidence;
- retain formal results and audit reports as an uncommitted candidate until the
  Owner decides whether to commit them.

Not authorized:

- push, tag, pull request, release, or remote branch overwrite;
- a second formal batch, selective rerun, result preview, or post-C change to
  runner/protocol/seed/tape/matrix/threshold/endpoint/stop rules;
- production integration or a claim that one Pilot04 run validates MCSK/V0 as a
  whole.

If the formal runner is defective after start, all evidence must remain and the
batch becomes `INVALID`; a versioned fix and new Owner authorization are needed
before any new formal execution.
