# Live Mining World Session

Status: `REFERENCE IMPLEMENTED / RAILWAY PUBLISHED / REQ ARCHIVED`

Owner request: `REQ-20260803-live-mining-world`

## Purpose

This slice turns the published seven-scene mining-world presentation from a
finite, frozen four-step playback into a per-browser live reference session.
Each accepted step request causes the Python simulator to compute exactly one
new World Step at request time. It does not select a prerecorded future frame,
loop a fixture, or let the browser submit an authoritative result.

The frozen `mcsk-mine-world-v1` and `mcsk-r4-acceptance-v1` runs remain
independent regression evidence. Live sessions use the separate zero-argument
factory `mcsk_ecosystem.live_session:create_live_mine_world_service` and fresh
run IDs; this path does not unlock either frozen factory.

## Truth Boundary

- The server-side engine, journal, reducer, state hash, parent-event graph and
  `mcsk-game-read-v1` projection are authoritative for a live session.
- The player submits only an intent. The server derives the actor, current
  location, legal exits, physical commitment and settled result.
- The player is the stable actor `p003`. The other seven actors still generate
  and select candidates during that World Step; they are not replayed NPC
  scripts.
- A two-second interval is a browser scheduling policy, not simulated time.
  The service has no background clock and never sleeps inside a step request.
- Map coordinates, friendly names, camera, animation rate, selected entity and
  local pause remain presentation state.
- This remains a Python reference implementation. It is not Godot production,
  a shared multiplayer world, an authenticated account system, or evidence for
  the unimplemented K3 72-person paper fixture.

## Session Model

Each live session owns a fresh step-zero engine, one live intent driver, one
journal, one receipt cache and one re-entrant lock. The registry owns only the
session and create-request mappings. Sessions never share an engine or state.

The registry is process memory with an explicit capacity and idle expiry. A
refresh can resume a known session while the same Railway process still owns
it. A container restart, expiry or eviction loses it. No browser snapshot or
hash is accepted as recovery truth.

The public zero-argument factory is deliberately bounded to six sessions, a
600-second idle TTL, a 0.5-second minimum interval measured from completion of
the previous accepted step, and 180 World Steps per session. At capacity it
evicts the least-recently-accessed session that has no active call; if every
session is active, creation fails closed. Create and step idempotency receipts
are stored as deterministic compressed JSON rather than duplicate expanded
snapshots. These bounds reduce public reference-service pressure; they are not
authentication, durable persistence or a production multi-tenant quota.

The random session ID is an uncredentialed bearer capability, not an account
or a security boundary. The public reference service does not claim formal
authentication, tenant isolation or durable storage.

## Player Intent Contract

The only accepted intent objects are exact:

```json
{"kind":"wait"}
```

```json
{"kind":"move","to_scene_id":"mine"}
```

The client cannot provide `actor_id`, `from_scene_id`, movement progress,
result state, hashes or map coordinates. Before any engine write, the live
service verifies the expected World Step, player lifecycle, current scene,
pending movement and that the destination is a current `movement` exit.
Portals are outside this first player-command slice.

The one-shot live driver returns a server-built directive only for `p003`.
For every other actor it returns `None`, so the ordinary candidate builder and
deterministic selector run at that step. All eight actors still pass through
the common frozen snapshot, prepare, attempt, single resolver, settlement and
fact-publication barriers.

The driver's fixed hash binds the allowed live-intent generation policy. It is
not a hash of prerecorded future choices. The selected candidate and physical
commitment record the command that actually entered the journal.

## HTTP Contract

New routes are versioned and session-scoped:

```text
POST /api/live/sessions
GET  /api/live/sessions/{session_id}
GET  /api/live/sessions/{session_id}/snapshot?scene_id=&step=
GET  /api/live/sessions/{session_id}/events?after_sequence=&limit=
POST /api/live/sessions/{session_id}/steps
```

Create accepts exact `{request_id}`. Step accepts exact
`{request_id, expected_world_step, intent}`. Snapshot and events return the
unchanged `mcsk-game-read-v1` DTOs so existing strict validators and replay
logic remain reusable. Live session and step metadata use separate exact
`mcsk-live-session-v1` and `mcsk-live-step-v1` envelopes.

The old `/api/game/snapshot`, `/api/game/events`, `/api/control` and frozen
factories do not change. Live activity cannot advance their frozen run.

## Idempotency And Failure Order

A step holds its session lock and follows this order:

1. Look up a completed receipt by request ID.
2. Return the same receipt for the same canonical request without advancing.
3. Reject the same ID with different content as a conflict.
4. Require `expected_world_step` to equal the engine's current step.
5. Enforce the configured minimum interval and validate the player and intent
   against current authoritative state.
6. Arm exactly one live directive and call `engine.advance(1)` once.
7. Build the new snapshot and event page, verify the one-step transition,
   compress and cache the complete receipt, update the last-good envelope and
   create the detached outbound response inside one post-advance fault guard.
8. Clear the one-shot directive in `finally`.

Malformed request shapes are HTTP 400, unknown sessions are 404, idempotency
or expected-step conflicts are 409, minimum-interval rejection is 429, and
structurally valid but illegal player intents are 422. All predictable failures
occur before `advance(1)` and must leave tick, journal head and state hash
unchanged.

The current reference engine does not promise whole-step rollback after an
unexpected internal exception: the step writes `time_advanced` before all
later work is complete. Any internal failure inside the guarded live-step
boundary faults the session and maps to an explicit HTTP 500; a verified
receipt cached before an outbound-copy failure remains available to an exact
same-ID retry. This slice does not claim crash-atomic World Steps.

## Browser Runtime And Replay

The browser stores only a versioned session reference in per-tab session
storage. It creates or resumes a session, keeps at most one step request in
flight, and schedules the next request with recursive `setTimeout` only after
the previous result is validated. No queued command means `wait`; a movement
button affects only the next step. If the player changes that selection while
a receipt is pending or animating, the browser retains the newer revision for
the following step without changing the already in-flight request.

Live session metadata is validated separately, then the embedded snapshot and
event page pass through the existing strict v1 validators. Run ID, step, raw
head and state hash must agree before the last verified frame is replaced.

“Pause” stops this tab's automatic step requests. Because the service has no
background clock, that pauses this tab-driven single-player run, but it is not
described as a cross-client server lock. Camera and animation speed do not
change the two-second step policy. The pause control remains usable while a
slow step is pending or animating: that one in-flight request is still
validated and applied, then this tab submits no following step.

History replay first freezes the tab's live head, then reads step zero and the
already-written session journal through session-scoped GET routes. Replay
never calls the step route. Returning to live mode resynchronizes the current
session envelope before scheduling another step.

At World Step 180, or when the player lifecycle otherwise ends, the envelope
becomes `ended` and exposes no further intents. The page offers “新建矿场世界”
to create a separate step-zero session; it does not reset or rewrite the ended
journal.

## M4 Acceptance Evidence

The implementation source commit `020868b89e5b584a827dca45167f4b4c46103e1e`
passed clean-tree `verify full` 22/22 and was accepted on Railway deployment
`0e379ecb-7c17-4cfc-969b-e92e63dd3dfa`. The durable, capability-redacted record is
[`LIVE_MINING_WORLD_20260803.json`](../../prototype/mcsk_game_ui/fixed_scene_v1/browser_receipts/LIVE_MINING_WORLD_20260803.json).

- A new session starts at World Step 0 with 7 scenes, 8 actors and 12 objects.
- Five accepted step requests cross World Step 4 and change journal head and
  state hash without loading a finite future fixture.
- A legal adjacent move settles through the normal kernel; unknown,
  non-adjacent and portal targets cause zero writes.
- All seven NPCs receive ordinary step decisions while the player's directive
  is the only live injected candidate.
- Exact request retry advances once; conflicting or stale requests fail closed.
- Two sessions remain isolated and the same command sequence produces the same
  deterministic journal/state commitments independent of session/request IDs.
- Refresh resumes within one process; replay produces no new events; local
  pause leaves the head unchanged until this tab resumes.
- Frozen mine-world, R4, legacy config-v1/v2, quick/full tests and E01-E15
  evidence remain valid after their required hash refresh.
- Desktop and mobile browser checks exercise live wait, move, pause, resume,
  replay and a real public Railway run beyond World Step 4 with no console
  errors or document-level horizontal overflow.

Implementation-focused live engine/session/server tests and the deterministic
UI DOM harness pass, including concurrency, exact retry, faulted last-good
behavior, public bounds, live/replay switching and the ended-session new-world
control. Public API acceptance reached steps 5 and 6 with an exact idempotent
retry and a settled adjacent move. Desktop acceptance crossed step 4, paused
stably at 54, replayed and returned to the same head, then refreshed to 57;
mobile acceptance moved during `applying`, reached 66, ended at 67 and created
a fresh step-zero world. Both viewports had zero console warnings/errors and no
document-level horizontal overflow. After adding the final receipt, quick was
3/3 PASS and E01-E15 rebuild/status was 15/15 PASS with code hash
`4ac3c1fec80a1fe7cca9be7844165da9644fdb367f2f8665b6dbf830db5ca00e`
and index hash
`479da19b713019c8c205835b49c7961bba25851873c2299f931db3191e1dafc3`.
The evidence closure commit `c998b99c306e7390478e7714400e4da5d1066bc3`
passed clean-tree `verify full` 22/22, fast-forwarded to GitHub `main`, and
produced successful Railway deployment
`21a4d93c-c222-4889-8b64-7e6a29e32496`. The deployed `/`, `/app.js` and
`/styles.css` endpoints returned HTTP 200. M6 is complete and the owner work
item is archived.
