# PI-005: Live player prevalidation must not replace lifecycle settlement

Status: `GOVERNANCE_STANDARD / CURRENT`

Version: `v1.1`

Last updated: `2026-08-04`

Related modules: `mcsk_ecosystem.live_mine_world`, `mcsk_ecosystem.live_session`,
`mcsk_ecosystem.engine`, `mcsk_game_ui.fixed_scene_v1`

## Hidden Coupling

The generic World Step engine evaluates lifecycle death at the start of the next
step. The current live seam first requires player `p003` to be eligible for
another exact `wait` or `move` intent. If the previous step ended with stress at
the death threshold, the actor is still recorded as `alive=true`, but
`_require_player_eligible_next_step()` rejects before `engine.advance(1)`.

The result is an alive-but-ineligible boundary: the lifecycle event that would
publish death cannot run, the other residents cannot take their next step, and
the live session stops. This is not a resident survival decision and must not be
reported as intended world behavior.

## Pitfalls

- Using the next lifecycle death predicate as a request-level rejection
  predicate.
- Assuming every world step requires a living player command even when the
  world should continue after player incapacity or death.
- Fixing the page by hiding the error while the authoritative world remains
  unable to advance.
- Removing all prevalidation despite the engine lacking whole-step rollback.

## Correct Procedure For A Future Goal

1. Keep request canonicalization, idempotency and zero-write validation before
   any step mutation.
2. Specify separately whether a player may choose an action and whether the
   world/lifecycle may advance without a player action.
3. Define the post-incapacity experience: observer continuation, deterministic
   no-intent, succession, or explicit session completion.
4. Preserve the full lifecycle attempt/settlement/fact chain; do not directly
   flip `alive`.
5. Add a fixture that reaches the exact threshold, advances the death step,
   verifies that other residents continue, and replays from snapshot.

## Evidence Boundary

Packet 3A selected observer continuation. `advance_live_mine_world()` now keeps
structural/idempotency validation before writes, but separates player action
eligibility from world continuation: an ineligible or dead player may submit
only exact `wait`; the driver remains unarmed, no player attempt is fabricated,
and the engine lifecycle plus all other residents continue. `live_session`
remains ready and exposes only observer `wait` after player death unless its
explicit world-step cap or fault state ends the session.

This fixes the config-v3 live seam and is covered by an exact
alive-at-threshold → death-step → other-resident-continuation regression. It
does not promote config-v3 `stress` to the M3A body model or prove a production
post-death UI experience.

## Regression Trigger

Re-run the threshold/death/continuation fixture whenever any of these change:

- body stress or death timing;
- live intent eligibility;
- the player actor contract;
- World Step prevalidation or write order;
- post-death read projection and UI controls.
