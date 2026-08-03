# PI-004: Live Session Steps Require Prevalidation And Receipt-First Idempotency

Status: `GOVERNANCE_STANDARD / CURRENT`

Version: `v1.0`

Last updated: `2026-08-03`

Related modules: `mcsk_ecosystem.live_mine_world`, `mcsk_ecosystem.live_session`,
`mcsk_ecosystem.server`, `mcsk_game_ui.fixed_scene_v1`

## Hidden Coupling

The opt-in World Step engine writes `time_advanced` before the full prepare,
resolution, settlement and publication pipeline has completed. The current
reference engine does not expose a whole-step rollback transaction. A live API
therefore cannot safely rely on a late engine error to mean “nothing changed.”

At the same time, browser timeouts make exact request retries normal. If a
retry checks the caller's now-stale `expected_world_step` before consulting the
completed receipt cache, the server will reject a request that actually
succeeded and tempt the client to generate a second command.

## Required Order

Within one session lock:

1. Canonicalize the exact request and consult the completed receipt cache.
2. Return the cached receipt for the same request ID and content.
3. Reject the same request ID with different content.
4. Check `expected_world_step` against the current engine step.
5. Validate actor lifecycle, current scene, pending movement and authoritative
   movement exits before the first engine write.
6. Arm a one-shot intent, call `advance(1)` once, build and cache the receipt,
   and always clear the one-shot slot.
7. If an unexpected exception changed the journal head, mark the session
   faulted and reject continuation rather than pretending rollback succeeded.

## Evidence Boundary

- A two-second browser timer is request orchestration, not simulated time.
- A live driver's identity hash binds the allowed command-generation policy,
  not a prerecorded sequence of future player commands.
- Request and session IDs belong to the API/idempotency layer. Keeping them out
  of candidate signatures lets the same seed plus command sequence retain
  deterministic journal and state commitments.
- Stopping one tab's requests is a local auto-advance pause, not a cross-client
  server lock unless a separate authoritative pause contract is implemented.

## Regression Trigger

Re-run live session concurrency, retry, invalid-intent zero-write, replay and
two-session isolation tests whenever any of these change:

- World Step write order;
- intent driver invocation or candidate binding;
- live request schema or receipt cache;
- session locking or registry lifetime;
- browser retry, pause or replay state machines.
