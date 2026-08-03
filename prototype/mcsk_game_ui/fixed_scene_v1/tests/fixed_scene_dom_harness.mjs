import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
require("../static/app.js");

const UI = globalThis.MCSKFixedScene;
assert.ok(UI, "app.js must expose the testable MCSKFixedScene boundary");

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

function scene(
  sceneId,
  displayName,
  sceneType,
  exits,
  occupantActorIds,
  objectIds,
) {
  return {
    scene_id: sceneId,
    display_name: displayName,
    scene_type: sceneType,
    parent_scene_id: null,
    exits: exits.map(([toSceneId]) => ({
      exit_id: `${sceneId}->${toSceneId}`,
      to_scene_id: toSceneId,
      exit_kind: "movement",
      required_work_u64: 100,
      portal_object_id: null,
    })),
    occupant_actor_ids: [...occupantActorIds],
    object_ids: [...objectIds],
  };
}

function actor(actorId, displayName) {
  return {
    actor_id: actorId,
    display_name: displayName,
    alive: true,
    stage: "adult",
    body: {
      stress: 1,
      carry_capacity_u64: 4,
    },
    current_scene_id: "A",
    current_action: null,
    pending_move: null,
  };
}

function currentAction(operation, status, reason, worldStep, eventId, targetActorId = null) {
  return {
    operation,
    status,
    reason,
    world_step: worldStep,
    event_id: eventId,
    target_actor_id: targetActorId,
  };
}

function handoffToken() {
  return {
    object_id: "object:handoff-token",
    display_name: "交接信物",
    object_kind: "handoff-token",
    current_scene_id: "R1",
    holder_actor_id: null,
    custodian_actor_id: null,
    container_object_id: null,
    open: null,
    locked: null,
  };
}

function expression({
  expressionId,
  eventId,
  worldStep,
  sceneId,
  senderActorId,
  recipientActorId,
  speechAct,
  displayText,
  physicalForm,
  emoji,
  emotionHint,
}) {
  return {
    expression_id: expressionId,
    event_id: eventId,
    world_step: worldStep,
    current_scene_id: sceneId,
    sender_actor_id: senderActorId,
    recipient_actor_id: recipientActorId,
    speech_act: speechAct,
    display_text: displayText,
    physical_form: physicalForm,
    emoji,
    emotion_hint: emotionHint,
    expires_world_step: worldStep + 8,
  };
}

function snapshotFixture() {
  return {
    schema_version: "mcsk-game-read-v1",
    projection_version: "mcsk-game-projection-v1",
    run_id: "r4-acceptance-seed-20260730",
    as_of_world_step: 0,
    head_sequence: 5,
    head_event_id: "evt:initial-state",
    state_hash: "a".repeat(64),
    selected_scene_id: "A",
    scenes: [
      scene("A", "村口", "persistent", [["R1", "前往林间小路"]], ["p000", "p001"], []),
      scene(
        "R1",
        "林间小路",
        "route",
        [
          ["A", "返回村口"],
          ["B", "前往石屋"],
        ],
        [],
        ["object:handoff-token"],
      ),
      scene("B", "石屋", "persistent", [["R1", "返回林间小路"]], [], []),
    ],
    actors: [actor("p000", "阿澄"), actor("p001", "阿岚")],
    objects: [handoffToken()],
    public_expressions: [],
  };
}

function mineExit(fromSceneId, toSceneId, exitKind = "movement", portalObjectId = null) {
  return {
    exit_id: `${fromSceneId}->${toSceneId}`,
    to_scene_id: toSceneId,
    exit_kind: exitKind,
    required_work_u64: exitKind === "portal" ? 0 : 100,
    portal_object_id: portalObjectId,
  };
}

function mineActor(actorId, currentSceneId, stage = "adult") {
  const displayNumber = Number(actorId.slice(1)) + 1;
  return {
    actor_id: actorId,
    display_name: `Resident ${String(displayNumber).padStart(2, "0")}`,
    alive: true,
    stage,
    body: { stress: displayNumber % 3, carry_capacity_u64: actorId === "p007" ? 10 : 6 },
    current_scene_id: currentSceneId,
    current_action: null,
    pending_move: null,
  };
}

function mineObject({
  objectId,
  displayName,
  objectKind,
  currentSceneId,
  holderActorId = null,
  custodianActorId = null,
  containerObjectId = null,
  open = null,
  locked = null,
}) {
  return {
    object_id: objectId,
    display_name: displayName,
    object_kind: objectKind,
    current_scene_id: currentSceneId,
    holder_actor_id: holderActorId,
    custodian_actor_id: custodianActorId,
    container_object_id: containerObjectId,
    open,
    locked,
  };
}

function mineSnapshotFixture() {
  const cedarObjects = [
    "object:travelling-bag",
    "object:carved-keepsake",
    "object:cedar-key",
    "object:cedar-chest",
    "object:stored-lantern",
    "object:response-record",
    "object:keepsake-response-record",
  ];
  const mineObjects = [
    "object:mine-gate",
    "object:mine-warning-mark",
    "object:mine-bell",
  ];
  return {
    schema_version: "mcsk-game-read-v1",
    projection_version: "mcsk-game-projection-v1",
    run_id: "mcsk-mine-world-v1",
    as_of_world_step: 0,
    head_sequence: 7,
    head_event_id: "evt:mine-initial-state",
    state_hash: "b".repeat(64),
    selected_scene_id: "field",
    scenes: [
      {
        scene_id: "settlement",
        display_name: "Stone Hollow",
        scene_type: "persistent",
        parent_scene_id: null,
        exits: [
          mineExit("settlement", "field"),
          mineExit("settlement", "mine"),
          mineExit("settlement", "outpost"),
          mineExit("settlement", "space:cedar-house", "portal", "object:cedar-door"),
        ],
        occupant_actor_ids: ["p001", "p002", "p003", "p005", "p006"],
        object_ids: ["object:cedar-door", "object:entry-record"],
      },
      {
        scene_id: "field",
        display_name: "North Field",
        scene_type: "persistent",
        parent_scene_id: null,
        exits: [mineExit("field", "settlement"), mineExit("field", "river")],
        occupant_actor_ids: [],
        object_ids: [],
      },
      {
        scene_id: "mine",
        display_name: "Slate Mine",
        scene_type: "persistent",
        parent_scene_id: null,
        exits: [
          mineExit("mine", "settlement"),
          mineExit("mine", "space:mine-chamber", "portal", "object:mine-gate"),
        ],
        occupant_actor_ids: ["p004"],
        object_ids: mineObjects,
      },
      {
        scene_id: "river",
        display_name: "River Bend",
        scene_type: "persistent",
        parent_scene_id: null,
        exits: [mineExit("river", "field"), mineExit("river", "outpost")],
        occupant_actor_ids: [],
        object_ids: [],
      },
      {
        scene_id: "outpost",
        display_name: "South Outpost",
        scene_type: "persistent",
        parent_scene_id: null,
        exits: [mineExit("outpost", "settlement"), mineExit("outpost", "river")],
        occupant_actor_ids: [],
        object_ids: [],
      },
      {
        scene_id: "space:cedar-house",
        display_name: "cedar house interior",
        scene_type: "persistent",
        parent_scene_id: "settlement",
        exits: [mineExit("space:cedar-house", "settlement", "portal", "object:cedar-door")],
        occupant_actor_ids: ["p000", "p007"],
        object_ids: cedarObjects,
      },
      {
        scene_id: "space:mine-chamber",
        display_name: "worked mine chamber",
        scene_type: "persistent",
        parent_scene_id: "mine",
        exits: [mineExit("space:mine-chamber", "mine", "portal", "object:mine-gate")],
        occupant_actor_ids: [],
        object_ids: [],
      },
    ],
    actors: [
      mineActor("p000", "space:cedar-house", "child"),
      mineActor("p001", "settlement", "youth"),
      mineActor("p002", "settlement"),
      mineActor("p003", "settlement"),
      mineActor("p004", "mine"),
      mineActor("p005", "settlement"),
      mineActor("p006", "settlement"),
      mineActor("p007", "space:cedar-house"),
    ],
    objects: [
      mineObject({ objectId: "object:travelling-bag", displayName: "waxed travelling bag", objectKind: "container", currentSceneId: "space:cedar-house", holderActorId: "p007", custodianActorId: "p007", open: true, locked: false }),
      mineObject({ objectId: "object:carved-keepsake", displayName: "small carved keepsake", objectKind: "item", currentSceneId: "space:cedar-house", holderActorId: "p007", custodianActorId: "p007", containerObjectId: "object:travelling-bag" }),
      mineObject({ objectId: "object:cedar-door", displayName: "cedar house door", objectKind: "portal", currentSceneId: "settlement", open: true, locked: false }),
      mineObject({ objectId: "object:cedar-key", displayName: "iron cedar-door key", objectKind: "item", currentSceneId: "space:cedar-house", holderActorId: "p007", custodianActorId: "p007" }),
      mineObject({ objectId: "object:cedar-chest", displayName: "cedar storage chest", objectKind: "container", currentSceneId: "space:cedar-house", custodianActorId: "p007", open: false, locked: true }),
      mineObject({ objectId: "object:stored-lantern", displayName: "stored brass lantern", objectKind: "item", currentSceneId: "space:cedar-house", custodianActorId: "p007", containerObjectId: "object:cedar-chest" }),
      mineObject({ objectId: "object:entry-record", displayName: "weathered entry record", objectKind: "record", currentSceneId: "settlement" }),
      mineObject({ objectId: "object:response-record", displayName: "charcoal response marks", objectKind: "record", currentSceneId: "space:cedar-house" }),
      mineObject({ objectId: "object:keepsake-response-record", displayName: "small hand-marked keeping note", objectKind: "record", currentSceneId: "space:cedar-house" }),
      mineObject({ objectId: "object:mine-gate", displayName: "timber mine gate", objectKind: "portal", currentSceneId: "mine", open: true, locked: false }),
      mineObject({ objectId: "object:mine-warning-mark", displayName: "red scored warning post", objectKind: "marker", currentSceneId: "mine" }),
      mineObject({ objectId: "object:mine-bell", displayName: "threshold warning bell", objectKind: "fixture", currentSceneId: "mine" }),
    ],
    public_expressions: [],
  };
}

function liveSessionEnvelopeFixture({ worldStep = 0, headSequence = 7 } = {}) {
  const snapshot = mineSnapshotFixture();
  snapshot.run_id = "mcsk-live-mine:live-test-session";
  snapshot.as_of_world_step = worldStep;
  snapshot.head_sequence = headSequence;
  snapshot.head_event_id = worldStep === 0 ? "evt:mine-initial-state" : `evt:live-step-${worldStep}`;
  snapshot.state_hash = (worldStep === 0 ? "b" : "c").repeat(64);
  snapshot.selected_scene_id = "settlement";
  snapshot.actors.find((item) => item.actor_id === "p003").stage = "capable";
  return {
    schema_version: "mcsk-live-session-v1",
    session_id: "live-test-session",
    run_id: snapshot.run_id,
    player_actor_id: "p003",
    lifecycle_state: "ready",
    persistence_mode: "process_memory",
    step_interval_ms: 2000,
    world_step: worldStep,
    head_sequence: headSequence,
    head_event_id: snapshot.head_event_id,
    state_hash: snapshot.state_hash,
    available_intents: [
      { kind: "wait" },
      { kind: "move", to_scene_id: "field" },
      { kind: "move", to_scene_id: "mine" },
      { kind: "move", to_scene_id: "outpost" },
    ],
    snapshot,
  };
}

function liveStepReceiptFixture(intent = { kind: "wait" }) {
  const session = liveSessionEnvelopeFixture({ worldStep: 1, headSequence: 8 });
  const event = {
    event_id: "evt:live-step-1",
    sequence: 8,
    world_step: 1,
    phase: "time",
    kind: "time_advanced",
    actor_id: "system:clock",
    scene_id: null,
    scope: "world",
    parent_event_ids: ["evt:mine-initial-state"],
    actor: null,
    scene: null,
    payload: {
      reason: null,
      parent_events: [
        { event_id: "evt:mine-initial-state", relationship: "public_parent" },
      ],
      hidden_parent_count: 0,
      changes: [],
    },
  };
  return {
    schema_version: "mcsk-live-step-v1",
    session_id: session.session_id,
    run_id: session.run_id,
    request_id: "request-step-1",
    expected_world_step: 0,
    applied_world_step: 1,
    normalized_intent: clone(intent),
    from_head_sequence: 7,
    to_head_sequence: 8,
    state_hash: session.state_hash,
    events_page: {
      schema_version: "mcsk-game-read-v1",
      projection_version: "mcsk-game-projection-v1",
      run_id: session.run_id,
      after_sequence: 7,
      next_sequence: 8,
      head_sequence: 8,
      head_world_step: 1,
      head_state_hash: session.state_hash,
      has_more: false,
      events: [event],
    },
    session,
  };
}

function eventEnvelope({
  eventId,
  sequence,
  worldStep,
  kind,
  actorId,
  sceneId,
  reason,
  changes,
  actorRecord,
  sceneRecord,
  parentEventIds = [],
}) {
  return {
    event_id: eventId,
    sequence,
    world_step: worldStep,
    phase: "fact",
    kind,
    actor_id: actorId,
    scene_id: sceneId,
    scope: "world",
    parent_event_ids: [...parentEventIds],
    actor: actorId === null ? null : clone(actorRecord),
    scene: sceneId === null ? null : clone(sceneRecord),
    payload: {
      reason,
      parent_events: parentEventIds.map((parentEventId) => ({
        event_id: parentEventId,
        relationship: "public_parent",
      })),
      hidden_parent_count: 0,
      changes: changes.map((change) => clone(change)),
    },
  };
}

function change(entityType, entityId, before, after) {
  return {
    entity_type: entityType,
    entity_id: entityId,
    before: before === null ? null : clone(before),
    after: after === null ? null : clone(after),
  };
}

function lifecycleEvents() {
  const snapshot = snapshotFixture();
  const scenes = Object.fromEntries(snapshot.scenes.map((item) => [item.scene_id, clone(item)]));
  const actors = Object.fromEntries(snapshot.actors.map((item) => [item.actor_id, clone(item)]));
  const objects = Object.fromEntries(snapshot.objects.map((item) => [item.object_id, clone(item)]));
  const events = [];

  const beforeProgress = clone(actors.p000);
  actors.p000.current_action = currentAction(
    "move",
    "progressed",
    "slow_move",
    1,
    "evt:move-progressed",
  );
  actors.p000.pending_move = {
    edge_id: "edge:A:R1",
    from_scene_id: "A",
    to_scene_id: "R1",
    progress_work_u64: 50,
    required_work_u64: 100,
    started_at_world_step: 1,
    last_progress_world_step: 1,
  };
  events.push(
    eventEnvelope({
      eventId: "evt:move-progressed",
      sequence: 9,
      worldStep: 1,
      kind: "move_progressed",
      actorId: "p000",
      sceneId: "A",
      reason: "慢速居民在当前相邻边投入 50 工作量。",
      changes: [change("actor", "p000", beforeProgress, actors.p000)],
      actorRecord: actors.p000,
      sceneRecord: scenes.A,
      parentEventIds: ["evt:initial-state"],
    }),
  );

  const beforePause = clone(actors.p000);
  actors.p000.current_action = currentAction(
    "speak",
    "completed",
    "dialogue_pause",
    2,
    "evt:move-paused",
    "p001",
  );
  const pauseExpression = expression({
    expressionId: "expression:pause-question",
    eventId: "evt:move-paused",
    worldStep: 2,
    sceneId: "A",
    senderActorId: "p001",
    recipientActorId: "p000",
    speechAct: "question",
    displayText: "要不要在路口确认一下交接方式？",
    physicalForm: "spoken-question",
    emoji: "💬",
    emotionHint: "认真询问",
  });
  events.push(
    eventEnvelope({
      eventId: "evt:move-paused",
      sequence: 13,
      worldStep: 2,
      kind: "move_paused",
      actorId: "p000",
      sceneId: "A",
      reason: "完整对话占用主要行动，移动进度原样保留。",
      changes: [
        change("actor", "p000", beforePause, actors.p000),
        change("public_expression", pauseExpression.expression_id, null, pauseExpression),
      ],
      actorRecord: actors.p000,
      sceneRecord: scenes.A,
      parentEventIds: ["evt:move-progressed"],
    }),
  );

  const beforeArrival = clone(actors.p000);
  const beforeSceneA = clone(scenes.A);
  const beforeSceneR1 = clone(scenes.R1);
  actors.p000.current_scene_id = "R1";
  actors.p000.current_action = currentAction(
    "move",
    "completed",
    "edge_work_completed",
    3,
    "evt:arrive-r1",
  );
  actors.p000.pending_move = null;
  scenes.A.occupant_actor_ids = ["p001"];
  scenes.R1.occupant_actor_ids = ["p000"];
  events.push(
    eventEnvelope({
      eventId: "evt:arrive-r1",
      sequence: 21,
      worldStep: 3,
      kind: "actor_moved",
      actorId: "p000",
      sceneId: "R1",
      reason: "累计工作量达到 100，居民原子进入相邻场景 R1。",
      changes: [
        change("actor", "p000", beforeArrival, actors.p000),
        change("scene", "A", beforeSceneA, scenes.A),
        change("scene", "R1", beforeSceneR1, scenes.R1),
      ],
      actorRecord: actors.p000,
      sceneRecord: scenes.R1,
      parentEventIds: ["evt:move-paused"],
    }),
  );

  const beforePublicExpression = clone(actors.p000);
  actors.p000.current_action = currentAction(
    "emit_signal",
    "completed",
    "public_expression",
    4,
    "evt:public-expression",
  );
  const publicExpression = expression({
    expressionId: "expression:r1-public",
    eventId: "evt:public-expression",
    worldStep: 4,
    sceneId: "R1",
    senderActorId: "p000",
    recipientActorId: null,
    speechAct: "inform",
    displayText: "我已到达林间小路，准备拿取交接信物。",
    physicalForm: "spoken-reply",
    emoji: "📣",
    emotionHint: "公开告知",
  });
  events.push(
    eventEnvelope({
      eventId: "evt:public-expression",
      sequence: 24,
      worldStep: 4,
      kind: "signal_emitted",
      actorId: "p000",
      sceneId: "R1",
      reason: "居民发布了一条场景公开表达。",
      changes: [
        change("actor", "p000", beforePublicExpression, actors.p000),
        change("public_expression", publicExpression.expression_id, null, publicExpression),
      ],
      actorRecord: actors.p000,
      sceneRecord: scenes.R1,
      parentEventIds: ["evt:arrive-r1"],
    }),
  );

  const beforePickupActor = clone(actors.p000);
  const beforePickupObject = clone(objects["object:handoff-token"]);
  actors.p000.current_action = currentAction(
    "pick_up_object",
    "completed",
    "reachable_and_capacity_available",
    5,
    "evt:object-picked-up",
  );
  objects["object:handoff-token"].holder_actor_id = "p000";
  objects["object:handoff-token"].custodian_actor_id = "p000";
  events.push(
    eventEnvelope({
      eventId: "evt:object-picked-up",
      sequence: 31,
      worldStep: 5,
      kind: "object_picked_up",
      actorId: "p000",
      sceneId: "R1",
      reason: "可达性和携带容量校验通过，物品真实转移。",
      changes: [
        change("actor", "p000", beforePickupActor, actors.p000),
        change(
          "object",
          "object:handoff-token",
          beforePickupObject,
          objects["object:handoff-token"],
        ),
      ],
      actorRecord: actors.p000,
      sceneRecord: scenes.R1,
      parentEventIds: ["evt:public-expression"],
    }),
  );

  const beforeFinalActor = clone(actors.p000);
  const beforeFinalObject = clone(objects["object:handoff-token"]);
  const beforeFinalR1 = clone(scenes.R1);
  const beforeFinalB = clone(scenes.B);
  actors.p000.current_scene_id = "B";
  actors.p000.current_action = currentAction(
    "move",
    "completed",
    "adjacent_arrival",
    6,
    "evt:arrive-b",
  );
  objects["object:handoff-token"].current_scene_id = "B";
  scenes.R1.occupant_actor_ids = [];
  scenes.R1.object_ids = [];
  scenes.B.occupant_actor_ids = ["p000"];
  scenes.B.object_ids = ["object:handoff-token"];
  events.push(
    eventEnvelope({
      eventId: "evt:arrive-b",
      sequence: 40,
      worldStep: 6,
      kind: "actor_moved",
      actorId: "p000",
      sceneId: "B",
      reason: "居民与随身物依次从 R1 进入相邻场景 B。",
      changes: [
        change("actor", "p000", beforeFinalActor, actors.p000),
        change(
          "object",
          "object:handoff-token",
          beforeFinalObject,
          objects["object:handoff-token"],
        ),
        change("scene", "R1", beforeFinalR1, scenes.R1),
        change("scene", "B", beforeFinalB, scenes.B),
      ],
      actorRecord: actors.p000,
      sceneRecord: scenes.B,
      parentEventIds: ["evt:object-picked-up"],
    }),
  );

  return events;
}

const FINAL_HEAD_SEQUENCE = 40;
const FINAL_HEAD_STEP = 6;
const FINAL_HEAD_HASH = "f".repeat(64);

function page(afterSequence, events, hasMore, rawNextSequence = null) {
  return {
    schema_version: "mcsk-game-read-v1",
    projection_version: "mcsk-game-projection-v1",
    run_id: "r4-acceptance-seed-20260730",
    after_sequence: afterSequence,
    next_sequence:
      rawNextSequence ??
      (events.length === 0 ? afterSequence : events[events.length - 1].sequence),
    head_sequence: FINAL_HEAD_SEQUENCE,
    head_world_step: FINAL_HEAD_STEP,
    head_state_hash: FINAL_HEAD_HASH,
    has_more: hasMore,
    events: clone(events),
  };
}

function replayWithPageSize(pageSize, options = {}) {
  const events = lifecycleEvents();
  let state = UI.createClientState(snapshotFixture(), {
    pageLimit: pageSize,
    rate: options.rate ?? 1,
    playing: options.playing ?? true,
  });
  for (let index = 0; index < events.length; index += pageSize) {
    const chunk = events.slice(index, index + pageSize);
    const hasMore = index + pageSize < events.length;
    state = UI.applyEventsPage(
      state,
      page(state.transport.cursorSequence, chunk, hasMore),
    );
  }
  return state;
}

function expectContractCode(callback, code) {
  assert.throws(callback, (error) => {
    assert.equal(error.name, "ProjectionContractError");
    assert.equal(error.code, code);
    return true;
  });
}

function lifecycleDomScenario() {
  const events = lifecycleEvents();
  let state = UI.createClientState(snapshotFixture(), { pageLimit: 1 });

  state = UI.applyEventsPage(state, page(state.transport.cursorSequence, [events[0]], true));
  let markup = UI.renderMarkup(state);
  assert.match(markup, /50 \/ 100/);
  assert.equal(state.authoritative.actors.byId.p000.current_scene_id, "A");

  state = UI.applyEventsPage(state, page(state.transport.cursorSequence, [events[1]], true));
  markup = UI.renderMarkup(state);
  assert.match(markup, /完整对话占用主要行动/);
  assert.match(markup, /要不要在路口确认一下交接方式/);
  assert.match(markup, /50 \/ 100/);
  assert.equal(state.authoritative.actors.byId.p000.current_scene_id, "A");
  assert.equal(state.authoritative.actors.byId.p000.pending_move.progress_work_u64, 50);

  state = UI.applyEventsPage(state, page(state.transport.cursorSequence, [events[2]], true));
  assert.equal(state.authoritative.actors.byId.p000.current_scene_id, "R1");
  assert.equal(state.authoritative.actors.byId.p000.pending_move, null);
  state = UI.withSelectedScene(state, "R1");
  markup = UI.renderMarkup(state);
  assert.match(markup, /阿澄/);
  assert.match(markup, /无进行中的移动/);

  state = UI.applyEventsPage(state, page(state.transport.cursorSequence, [events[3]], true));
  markup = UI.renderMarkup(state);
  assert.match(markup, /我已到达林间小路/);
  assert.match(markup, /📣/u);
  assert.match(markup, /服务端情绪提示：公开告知/);

  state = UI.applyEventsPage(state, page(state.transport.cursorSequence, [events[4]], true));
  markup = UI.renderMarkup(state);
  assert.equal(
    state.authoritative.objects.byId["object:handoff-token"].holder_actor_id,
    "p000",
  );
  assert.match(markup, /持有者：阿澄 \(p000\)/);
  assert.match(markup, /可达性和携带容量校验通过/);

  state = UI.applyEventsPage(state, page(state.transport.cursorSequence, [events[5]], false));
  assert.equal(state.authoritative.actors.byId.p000.current_scene_id, "B");
  assert.equal(
    state.authoritative.objects.byId["object:handoff-token"].current_scene_id,
    "B",
  );
  state = UI.withSelectedScene(state, "B");
  markup = UI.renderMarkup(state);
  assert.match(markup, /石屋/);
  assert.match(markup, /交接信物/);
  assert.match(markup, /sequence 40/);

  const arrivals = state.authoritative.appliedEvents
    .filter((event) => event.kind === "actor_moved")
    .map((event) => event.scene_id);
  assert.deepEqual(arrivals, ["R1", "B"], "arrival playback must visit R1 before B");
  return 18;
}

function paginationScenario() {
  const one = replayWithPageSize(1);
  const two = replayWithPageSize(2);
  const all = replayWithPageSize(20);
  assert.equal(UI.authoritativeFingerprint(one), UI.authoritativeFingerprint(two));
  assert.equal(UI.authoritativeFingerprint(one), UI.authoritativeFingerprint(all));
  assert.equal(one.transport.cursorSequence, FINAL_HEAD_SEQUENCE);
  assert.equal(two.transport.seenEventIds.length, lifecycleEvents().length);

  const firstEvent = lifecycleEvents()[0];
  const hiddenTrailing = UI.applyEventsPage(
    UI.createClientState(snapshotFixture(), { pageLimit: 1 }),
    page(5, [firstEvent], true, 12),
  );
  assert.equal(hiddenTrailing.transport.cursorSequence, 12);
  assert.equal(hiddenTrailing.authoritative.appliedSequence, firstEvent.sequence);
  return 6;
}

function storyFrameScenario() {
  const events = lifecycleEvents().slice(0, 2);
  events[1].world_step = events[0].world_step;
  const state = UI.createClientState(snapshotFixture(), { pageLimit: 200 });
  const plan = UI.planEventsPage(
    state,
    page(state.transport.cursorSequence, events, true),
  );
  assert.equal(plan.frames.length, 1, "events in one World Step must share one player frame");
  assert.equal(plan.finalAuthoritative.appliedEvents.length, 2);
  assert.equal(plan.finalAuthoritative.appliedSequence, events[1].sequence);
  assert.equal(plan.frames[0].authoritative.appliedWorldStep, events[0].world_step);
  const markup = UI.renderMarkup({ ...state, authoritative: plan.frames[0].authoritative });
  assert.match(markup, /阿澄正在沿相邻道路前进/);
  assert.match(markup, /阿岚说：“要不要在路口确认一下交接方式？”/);

  const expressionChange = events[1].payload.changes.find(
    (item) => item.entity_type === "public_expression",
  );
  expressionChange.after.physical_form = "ring-threshold-bell";
  expressionChange.after.display_text = "The mine bell rings: wait by the red warning post before entering.";
  const ringPlan = UI.planEventsPage(
    state,
    page(state.transport.cursorSequence, events, true),
  );
  assert.match(
    UI.renderMarkup({ ...state, authoritative: ringPlan.frames[0].authoritative }),
    /阿岚在村口发出警铃信号：“矿门警铃响起：进入前，请在红色警示柱旁等待。”/,
  );

  expressionChange.after.physical_form = "spoken-threshold-acknowledgement";
  expressionChange.after.display_text = "I heard the warning. I will wait outside the mine gate.";
  const acknowledgementPlan = UI.planEventsPage(
    state,
    page(state.transport.cursorSequence, events, true),
  );
  assert.match(
    UI.renderMarkup({ ...state, authoritative: acknowledgementPlan.frames[0].authoritative }),
    /阿岚回应：“我听见警告了。我会在矿门外等待。”/,
  );
  return 8;
}

function presentationReplayScenario() {
  const slow = replayWithPageSize(2, { rate: 0.5 });
  const fast = replayWithPageSize(3, { rate: 4 });
  assert.equal(UI.authoritativeFingerprint(slow), UI.authoritativeFingerprint(fast));

  const before = UI.authoritativeFingerprint(slow);
  let presentationOnly = UI.withSelectedScene(slow, "A");
  presentationOnly = UI.withPlaying(presentationOnly, false);
  presentationOnly = UI.withRate(presentationOnly, 2);
  presentationOnly = UI.withCamera(presentationOnly, "detail");
  assert.equal(UI.authoritativeFingerprint(presentationOnly), before);

  const replayed = replayWithPageSize(1, { rate: 1 });
  assert.equal(UI.authoritativeFingerprint(replayed), before);
  return 3;
}

function negativePageScenario() {
  const events = lifecycleEvents();
  const base = UI.createClientState(snapshotFixture(), { pageLimit: 2 });
  let checks = 0;

  const duplicate = page(base.transport.cursorSequence, events.slice(0, 2), true);
  duplicate.events[1].event_id = duplicate.events[0].event_id;
  expectContractCode(() => UI.applyEventsPage(base, duplicate), "duplicate_event");
  checks += 1;

  const outOfOrder = page(
    base.transport.cursorSequence,
    [events[1], events[0]],
    true,
    events[1].sequence,
  );
  expectContractCode(() => UI.applyEventsPage(base, outOfOrder), "out_of_order_sequence");
  checks += 1;

  const unknownVersion = page(base.transport.cursorSequence, [events[0]], true);
  unknownVersion.projection_version = "mcsk-game-projection-v999";
  expectContractCode(
    () => UI.applyEventsPage(base, unknownVersion),
    "unknown_projection_version",
  );
  checks += 1;

  const unknownEntity = page(base.transport.cursorSequence, [events[0]], true);
  unknownEntity.events[0].payload.changes[0].entity_type = "private_memory";
  expectContractCode(() => UI.applyEventsPage(base, unknownEntity), "unknown_entity_type");
  checks += 1;

  const emptyWithMore = page(base.transport.cursorSequence, [], true);
  expectContractCode(
    () => UI.applyEventsPage(base, emptyWithMore),
    "empty_page_with_more",
  );
  checks += 1;

  const beforeMismatch = page(base.transport.cursorSequence, [events[0]], true);
  beforeMismatch.events[0].payload.changes[0].before.display_name = "错误居民";
  const beforeFailedPage = UI.authoritativeFingerprint(base);
  expectContractCode(() => UI.applyEventsPage(base, beforeMismatch), "before_mismatch");
  assert.equal(
    UI.authoritativeFingerprint(base),
    beforeFailedPage,
    "failed page validation must not partially mutate the verified projection",
  );
  checks += 1;

  const cursorMismatch = page(base.transport.cursorSequence + 1, [events[0]], true);
  expectContractCode(() => UI.applyEventsPage(base, cursorMismatch), "cursor_mismatch");
  checks += 1;

  const invalidNext = page(
    base.transport.cursorSequence,
    [],
    false,
    base.transport.cursorSequence - 1,
  );
  expectContractCode(() => UI.applyEventsPage(base, invalidNext), "invalid_next_sequence");
  checks += 1;

  const visibleBeyondCursor = page(
    base.transport.cursorSequence,
    [events[0]],
    true,
    events[0].sequence - 1,
  );
  expectContractCode(
    () => UI.applyEventsPage(base, visibleBeyondCursor),
    "event_beyond_cursor",
  );
  checks += 1;

  const runMismatch = page(base.transport.cursorSequence, [events[0]], true);
  runMismatch.run_id = "another-run";
  expectContractCode(() => UI.applyEventsPage(base, runMismatch), "run_mismatch");
  checks += 1;

  const hiddenParentCount = page(base.transport.cursorSequence, [events[0]], true);
  hiddenParentCount.events[0].payload.hidden_parent_count = -1;
  expectContractCode(() => UI.applyEventsPage(base, hiddenParentCount), "invalid_integer");
  checks += 1;

  const emptyCaughtUp = page(
    base.transport.cursorSequence,
    [],
    false,
    FINAL_HEAD_SEQUENCE,
  );
  const caughtUp = UI.applyEventsPage(base, emptyCaughtUp);
  assert.equal(caughtUp.transport.cursorSequence, FINAL_HEAD_SEQUENCE);
  assert.equal(caughtUp.transport.status, "caught_up");
  checks += 1;
  return checks;
}

function apiAndAccessibilityScenario() {
  assert.equal(UI.snapshotRequestUrl(), "/api/game/snapshot?step=0");
  assert.equal(
    UI.eventsRequestUrl(13, 3),
    "/api/game/events?after_sequence=13&limit=3",
  );
  const state = UI.applyEventsPage(
    UI.createClientState(snapshotFixture(), { pageLimit: 1 }),
    page(5, [lifecycleEvents()[0]], true),
  );
  const markup = UI.renderMarkup(state);
  assert.match(markup, /role="tablist"/);
  assert.match(markup, /role="status"/);
  assert.match(markup, /aria-live="polite"/);
  assert.match(markup, /<progress/);
  assert.match(markup, /data-action="toggle-play"/);
  assert.match(markup, /data-action="replay"/);
  assert.match(markup, /客户端不重算、覆盖或冒充核心 state hash/);
  assert.match(markup, /class="world-stage"/);
  assert.match(markup, /class="story-deck"/);
  assert.match(markup, /class="developer-view"/);
  assert.equal((markup.match(/class="place-node/g) ?? []).length, 3);
  assert.match(markup, /阿澄正在沿相邻道路前进/);
  assert.match(markup, /data-actor-id="p000"/);
  assert.match(markup, /data-object-id="object:handoff-token"/);
  assert.match(markup, /class="road-network"/);
  assert.match(markup, /class="world-edge movement-edge"/);
  assert.match(markup, /data-action="inspect-entity"/);
  assert.match(markup, /data-action="set-view"/);
  assert.match(markup, /class="world-inspector"/);
  assert.match(markup, /class="judgment-panel"/);
  assert.match(markup, /class="story-timeline"/);

  const systemEvent = {
    event_id: "evt:system-clock",
    sequence: 6,
    world_step: 1,
    phase: "time",
    kind: "time_advanced",
    actor_id: "system:clock",
    scene_id: null,
    scope: "world",
    parent_event_ids: ["evt:initial-state"],
    actor: null,
    scene: null,
    payload: {
      reason: null,
      parent_events: [
        { event_id: "evt:initial-state", relationship: "public_parent" },
      ],
      hidden_parent_count: 0,
      changes: [],
    },
  };
  const systemState = UI.applyEventsPage(
    UI.createClientState(snapshotFixture(), { pageLimit: 1 }),
    page(5, [systemEvent], true),
  );
  assert.match(UI.renderMarkup(systemState), /未提供公开原因/);
  assert.equal(systemState.transport.cursorSequence, 6);
  return 24;
}

function mineGraphScenario() {
  const state = UI.createClientState(mineSnapshotFixture(), { playing: false });
  const before = UI.authoritativeFingerprint(state);
  assert.equal(state.presentation.selectedSceneId, "settlement");
  let markup = UI.renderMarkup(state);
  assert.match(
    markup,
    /data-scene-id="settlement"[^>]*data-selected="true"/,
  );
  assert.match(markup, /data-world-kind="mine"/);
  assert.equal((markup.match(/class="place-node/g) ?? []).length, 7);
  assert.equal((markup.match(/class="world-actor entity-token"/g) ?? []).length, 8);
  const mapObjectIds = [...markup.matchAll(
    /<button\b[^>]*class="[^"]*\bmap-object\b[^"]*"[^>]*data-object-id="([^"]+)"/g,
  )].map((match) => match[1]);
  const expectedObjectIds = mineSnapshotFixture().objects
    .map((objectRecord) => objectRecord.object_id)
    .sort();
  assert.equal(mapObjectIds.length, 12, "the map must render one token per object");
  assert.equal(new Set(mapObjectIds).size, 12, "map object tokens must have unique IDs");
  assert.deepEqual([...mapObjectIds].sort(), expectedObjectIds);
  assert.equal((markup.match(/class="world-edge /g) ?? []).length, 7);
  assert.equal((markup.match(/portal-edge/g) ?? []).length, 2);
  assert.equal((markup.match(/class="contained-items"/g) ?? []).length, 2);
  assert.match(markup, /class="contained-object entity-token map-object"[^>]*data-entity-id="object:carved-keepsake"/);
  assert.doesNotMatch(markup, /class="carried-object entity-token map-object"[^>]*data-entity-id="object:carved-keepsake"/);
  assert.match(markup, /class="contained-object entity-token map-object"[^>]*data-entity-id="object:stored-lantern"/);
  assert.doesNotMatch(markup, /class="ground-object entity-token map-object"[^>]*data-entity-id="object:stored-lantern"/);
  assert.doesNotMatch(markup, /style=/);
  for (const label of [
    "石坳镇",
    "北坡农田",
    "板岩矿场",
    "河湾",
    "南方商站",
    "雪松屋内",
    "已采掘矿室",
  ]) {
    assert.match(markup, new RegExp(label));
  }
  for (const actorId of ["p000", "p001", "p002", "p003", "p004", "p005", "p006", "p007"]) {
    assert.match(markup, new RegExp(`data-actor-id="${actorId}"`));
  }
  for (const objectRecord of mineSnapshotFixture().objects) {
    assert.match(markup, new RegExp(`data-object-id="${objectRecord.object_id}"`));
  }
  assert.match(markup, /data-parent-scene="settlement"/);
  assert.match(markup, /data-parent-scene="mine"/);
  assert.match(markup, /world_presentation/);
  assert.match(markup, /世界视图/);
  assert.match(markup, /判断视图/);
  assert.match(markup, /开发者视图/);

  const actorSelected = UI.withSelectedEntity(state, "actor", "p004");
  assert.equal(actorSelected.presentation.selectedSceneId, "mine");
  markup = UI.renderMarkup(actorSelected);
  assert.match(markup, /data-entity-type="actor" aria-label="世界实体检查器"/);
  assert.match(markup, /罗克/);
  assert.match(markup, /Resident 05/);

  const objectSelected = UI.withSelectedEntity(state, "object", "object:mine-bell");
  assert.equal(objectSelected.presentation.selectedSceneId, "mine");
  markup = UI.renderMarkup(objectSelected);
  assert.match(markup, /矿门警铃/);
  assert.match(markup, /threshold warning bell/);

  const judgment = UI.withViewMode(state, "judgment");
  assert.equal(UI.authoritativeFingerprint(judgment), before);
  markup = UI.renderMarkup(judgment);
  assert.match(markup, /data-view-mode="judgment"/);
  assert.match(markup, /7 个有向出口|14 个有向出口/);
  assert.match(markup, /v1 没有公开食物、矿石库存、职业、私人关系或动机/);

  const developer = UI.withViewMode(state, "developer");
  assert.equal(UI.authoritativeFingerprint(developer), before);
  assert.match(UI.renderMarkup(developer), /class="developer-view" open/);
  expectContractCode(
    () => UI.withSelectedEntity(state, "private_memory", "hidden"),
    "unknown_inspector_entity_type",
  );
  expectContractCode(
    () => UI.withViewMode(state, "omniscient"),
    "invalid_view_mode",
  );
  const actionSnapshot = mineSnapshotFixture();
  actionSnapshot.actors[2].current_action = currentAction(
    "remain",
    "COMPLETED",
    "physical-preconditions-met",
    0,
    "evt:mine-initial-state",
  );
  assert.match(UI.renderMarkup(UI.createClientState(actionSnapshot)), /留在原地/);
  return 38;
}

function exitContractScenario() {
  const snapshot = snapshotFixture();
  const portalObject = {
    object_id: "object:portal-a-room",
    display_name: "侧室门",
    object_kind: "portal",
    current_scene_id: "A",
    holder_actor_id: null,
    custodian_actor_id: null,
    container_object_id: null,
    open: true,
    locked: false,
  };
  snapshot.objects.push(portalObject);
  snapshot.scenes[0].object_ids.push(portalObject.object_id);
  snapshot.scenes[0].exits.push({
    exit_id: "A->A-room",
    to_scene_id: "A-room",
    exit_kind: "portal",
    required_work_u64: 0,
    portal_object_id: portalObject.object_id,
  });
  snapshot.scenes.push({
    scene_id: "A-room",
    display_name: "村口侧室",
    scene_type: "persistent",
    parent_scene_id: "A",
    exits: [
      {
        exit_id: "A-room->A",
        to_scene_id: "A",
        exit_kind: "portal",
        required_work_u64: 0,
        portal_object_id: portalObject.object_id,
      },
    ],
    occupant_actor_ids: [],
    object_ids: [],
  });
  const valid = UI.createClientState(snapshot);
  assert.equal(valid.authoritative.scenes.byId["A-room"].parent_scene_id, "A");

  const invalid = clone(snapshot);
  invalid.scenes[0].exits.at(-1).required_work_u64 = 1;
  expectContractCode(() => UI.createClientState(invalid), "invalid_exit_portal");
  return 2;
}

function liveContractAndMarkupScenario() {
  const envelope = liveSessionEnvelopeFixture();
  const validated = UI.validateLiveSessionEnvelope(envelope);
  assert.equal(validated.player_actor_id, "p003");
  assert.deepEqual(
    validated.available_intents,
    UI.expectedLiveIntents(validated.snapshot, "p003"),
  );
  assert.equal(
    validated.available_intents.some(
      (intent) => intent.kind === "move" && intent.to_scene_id === "space:cedar-house",
    ),
    false,
    "portal exits must not become live player moves",
  );

  let state = UI.attachLiveRuntime(
    UI.createClientState(envelope.snapshot),
    envelope,
  );
  assert.equal(state.runtime.mode, "live");
  assert.equal(state.runtime.pendingIntent.kind, "wait");
  let markup = UI.renderMarkup(state);
  assert.match(markup, /实时会话/);
  assert.match(markup, /本会话回放/);
  assert.match(markup, /你控制 伊莱/);
  assert.match(markup, /下一步：等待/);
  assert.match(markup, /前往板岩矿场/);
  assert.match(markup, /data-action="queue-intent"/);
  assert.match(markup, /本页自动推进/);
  assert.doesNotMatch(markup, /前往雪松屋内/);

  state = UI.withPendingLiveIntent(state, { kind: "move", to_scene_id: "mine" });
  assert.equal(state.runtime.pendingIntent.to_scene_id, "mine");
  assert.match(UI.renderMarkup(state), /下一步：前往板岩矿场/);
  state = UI.withLocalLivePause(state, true);
  markup = UI.renderMarkup(state);
  assert.match(markup, /本页自动推进已暂停；其他页面仍可能推进同一会话/);
  assert.equal(UI.authoritativeFingerprint(state), UI.authoritativeFingerprint(
    UI.attachLiveRuntime(UI.createClientState(envelope.snapshot), envelope),
  ));

  const request = {
    requestId: "request-step-1",
    expectedWorldStep: 0,
    intent: { kind: "wait" },
  };
  const readyState = UI.attachLiveRuntime(
    UI.createClientState(envelope.snapshot),
    envelope,
  );
  const planned = UI.planLiveStepReceipt(
    readyState,
    liveStepReceiptFixture(),
    request,
  );
  assert.equal(planned.session.world_step, 1);
  assert.equal(planned.plan.finalAuthoritative.appliedWorldStep, 1);
  assert.equal(planned.plan.finalTransport.availableHeadStateHash, "c".repeat(64));

  const extraSnapshotField = liveSessionEnvelopeFixture();
  extraSnapshotField.snapshot.live_status = "forbidden";
  expectContractCode(
    () => UI.validateLiveSessionEnvelope(extraSnapshotField),
    "invalid_fields",
  );
  const portalIntent = liveSessionEnvelopeFixture();
  portalIntent.available_intents.push({ kind: "move", to_scene_id: "space:cedar-house" });
  expectContractCode(
    () => UI.validateLiveSessionEnvelope(portalIntent),
    "live_intents_mismatch",
  );
  const wrongReceipt = liveStepReceiptFixture();
  wrongReceipt.request_id = "another-request";
  expectContractCode(
    () => UI.planLiveStepReceipt(readyState, wrongReceipt, request),
    "request_mismatch",
  );
  return 22;
}

async function controllerApiScenario() {
  class FakeRoot {
    constructor() {
      this.innerHTML = "";
      this.attributes = {};
      this.listeners = {};
      this.ownerDocument = { activeElement: null };
    }

    addEventListener(name, callback) {
      this.listeners[name] = callback;
    }

    setAttribute(name, value) {
      this.attributes[name] = value;
    }

    querySelectorAll() {
      return [];
    }
  }

  const calls = [];
  const timerCallbacks = new Map();
  let timerId = 0;
  const timerApi = {
    setTimeout(callback, milliseconds) {
      timerId += 1;
      timerCallbacks.set(timerId, { callback, milliseconds });
      return timerId;
    },
    clearTimeout(id) {
      timerCallbacks.delete(id);
    },
  };
  const fetchImpl = async (url, options) => {
    calls.push({ url, options: clone(options) });
    const payload =
      url === "/api/game/snapshot?step=0"
        ? snapshotFixture()
        : page(5, lifecycleEvents(), false);
    return {
      ok: true,
      status: 200,
      async json() {
        return clone(payload);
      },
    };
  };
  const root = new FakeRoot();
  const controller = UI.createBrowserController({
    rootElement: root,
    fetchImpl,
    timerApi,
    mode: "replay",
    eventDelayMs: 0,
    pollIntervalMs: 50_000,
    locationLike: { hash: "#scene=R1" },
    historyLike: { replaceState() {} },
    matchMediaImpl: () => ({ matches: false }),
  });

  await controller.boot();
  let state = controller.getState();
  assert.equal(state.authoritative.appliedSequence, FINAL_HEAD_SEQUENCE);
  assert.equal(state.presentation.selectedSceneId, "R1");
  assert.deepEqual(
    calls.map((call) => call.url),
    [
      "/api/game/snapshot?step=0",
      "/api/game/events?after_sequence=5&limit=200",
    ],
  );
  calls.forEach((call) => {
    assert.equal(call.options.method, "GET");
    assert.deepEqual(call.options.headers, { Accept: "application/json" });
  });
  assert.match(root.innerHTML, /sequence 40/);

  function clickWithAttributes(attributes) {
    const target = {
      closest() {
        return target;
      },
      getAttribute(name) {
        return Object.hasOwn(attributes, name) ? attributes[name] : null;
      },
    };
    root.listeners.click({ target });
  }

  clickWithAttributes({
    "data-action": "inspect-entity",
    "data-entity-type": "actor",
    "data-entity-id": "p000",
  });
  assert.equal(controller.getState().presentation.selectedEntityType, "actor");
  assert.equal(controller.getState().presentation.selectedEntityId, "p000");
  clickWithAttributes({ "data-action": "set-view", "data-view-mode": "judgment" });
  assert.equal(controller.getState().presentation.viewMode, "judgment");

  await controller.replay();
  state = controller.getState();
  assert.equal(state.authoritative.appliedSequence, FINAL_HEAD_SEQUENCE);
  assert.deepEqual(
    calls.map((call) => call.url),
    [
      "/api/game/snapshot?step=0",
      "/api/game/events?after_sequence=5&limit=200",
      "/api/game/snapshot?step=0",
      "/api/game/events?after_sequence=5&limit=200",
    ],
  );
  assert.equal(
    calls.some((call) => /\/api\/(control|people|world|timeline)/.test(call.url)),
    false,
  );
  controller.stop();
  return 12;
}

async function controllerPauseResumeScenario() {
  class FakeRoot {
    constructor() {
      this.innerHTML = "";
      this.attributes = {};
      this.listeners = {};
      this.ownerDocument = { activeElement: null };
    }

    addEventListener(name, callback) {
      this.listeners[name] = callback;
    }

    setAttribute(name, value) {
      this.attributes[name] = value;
    }

    querySelectorAll() {
      return [];
    }
  }

  const calls = [];
  const timerCallbacks = new Map();
  let timerId = 0;
  const timerApi = {
    setTimeout(callback, milliseconds) {
      timerId += 1;
      timerCallbacks.set(timerId, { callback, milliseconds });
      return timerId;
    },
    clearTimeout(id) {
      timerCallbacks.delete(id);
    },
  };
  const fetchImpl = async (url, options) => {
    calls.push({ url, options: clone(options) });
    const payload =
      url === "/api/game/snapshot?step=0"
        ? snapshotFixture()
        : page(5, lifecycleEvents(), false);
    return {
      ok: true,
      status: 200,
      async json() {
        return clone(payload);
      },
    };
  };
  const root = new FakeRoot();
  const controller = UI.createBrowserController({
    rootElement: root,
    fetchImpl,
    timerApi,
    mode: "replay",
    eventDelayMs: 10,
    pollIntervalMs: 50_000,
    locationLike: { hash: "" },
    historyLike: { replaceState() {} },
    matchMediaImpl: () => ({ matches: false }),
  });

  function clickAction(action) {
    const target = {
      closest() {
        return target;
      },
      getAttribute(name) {
        return name === "data-action" ? action : null;
      },
    };
    root.listeners.click({ target });
  }

  async function flushMicrotasks() {
    for (let index = 0; index < 12; index += 1) {
      await Promise.resolve();
    }
  }

  const bootPromise = controller.boot();
  await flushMicrotasks();
  assert.equal(calls.length, 2, "snapshot and one event page must be in flight");
  assert.equal(controller.getState().transport.status, "playing");

  clickAction("toggle-play");
  assert.equal(controller.getState().presentation.playing, false);
  clickAction("toggle-play");
  assert.equal(controller.getState().presentation.playing, true);
  await flushMicrotasks();
  assert.equal(
    calls.length,
    2,
    "resuming a page already being played must not fetch the same cursor twice",
  );

  while (controller.getState().authoritative.appliedSequence < FINAL_HEAD_SEQUENCE) {
    const playbackTimer = [...timerCallbacks.entries()].find(
      ([, timer]) => timer.milliseconds < 50_000,
    );
    assert.ok(playbackTimer, "playback must retain one finite frame timer");
    timerCallbacks.delete(playbackTimer[0]);
    playbackTimer[1].callback();
    await flushMicrotasks();
  }
  await bootPromise;
  assert.equal(calls.length, 2);
  assert.equal(
    calls.filter((call) => call.url.startsWith("/api/game/events?")).length,
    1,
    "one multi-frame page must be fetched exactly once",
  );
  assert.equal(controller.getState().transport.status, "caught_up");
  assert.equal(controller.getState().transport.error, null);
  controller.stop();
  return 8;
}

async function liveControllerScenario() {
  class FakeRoot {
    constructor() {
      this.innerHTML = "";
      this.attributes = {};
      this.listeners = {};
      this.ownerDocument = { activeElement: null };
    }

    addEventListener(name, callback) {
      this.listeners[name] = callback;
    }

    setAttribute(name, value) {
      this.attributes[name] = value;
    }

    querySelectorAll() {
      return [];
    }
  }

  class FakeStorage {
    constructor() {
      this.values = new Map();
    }

    getItem(key) {
      return this.values.has(key) ? this.values.get(key) : null;
    }

    setItem(key, value) {
      this.values.set(key, value);
    }

    removeItem(key) {
      this.values.delete(key);
    }
  }

  const calls = [];
  const timers = new Map();
  let timerId = 0;
  let nowMs = 0;
  const timerApi = {
    setTimeout(callback, milliseconds) {
      timerId += 1;
      timers.set(timerId, { callback, milliseconds });
      return timerId;
    },
    clearTimeout(id) {
      timers.delete(id);
    },
  };
  const initialEnvelope = liveSessionEnvelopeFixture();
  const nextEnvelope = liveSessionEnvelopeFixture({ worldStep: 1, headSequence: 8 });
  const replacementEnvelope = liveSessionEnvelopeFixture();
  replacementEnvelope.session_id = "live-replacement-session";
  replacementEnvelope.run_id = "mcsk-live-mine:live-replacement-session";
  replacementEnvelope.snapshot.run_id = replacementEnvelope.run_id;
  const stepPage = liveStepReceiptFixture().events_page;
  let stepAttempts = 0;
  let createAttempts = 0;
  let expireNextStep = false;
  const fetchImpl = async (url, options) => {
    const body = options.body ? JSON.parse(options.body) : null;
    calls.push({ url, method: options.method, body, headers: clone(options.headers) });
    let payload;
    let status = 200;
    if (url === "/api/live/sessions" && options.method === "POST") {
      createAttempts += 1;
      payload = createAttempts === 1 ? initialEnvelope : replacementEnvelope;
      status = 201;
    } else if (url === "/api/live/sessions/live-test-session/steps") {
      if (expireNextStep) {
        return {
          ok: false,
          status: 404,
          async json() {
            return { error: { code: "not_found", message: "expired" }, status: 404 };
          },
        };
      }
      stepAttempts += 1;
      if (stepAttempts === 1) {
        return {
          ok: false,
          status: 503,
          async json() {
            throw new SyntaxError("simulated non-JSON proxy response");
          },
        };
      }
      nowMs += 650;
      payload = liveStepReceiptFixture(body.intent);
      payload.request_id = body.request_id;
    } else if (url === "/api/live/sessions/live-test-session") {
      payload = nextEnvelope;
    } else if (url === "/api/live/sessions/live-test-session/snapshot?step=0") {
      payload = initialEnvelope.snapshot;
    } else if (
      url ===
      "/api/live/sessions/live-test-session/events?after_sequence=7&limit=200"
    ) {
      payload = clone(stepPage);
      payload.head_sequence = 9;
      payload.head_world_step = 2;
      payload.head_state_hash = "d".repeat(64);
      payload.has_more = true;
    } else {
      throw new Error(`unexpected live URL ${url}`);
    }
    return {
      ok: true,
      status,
      async json() {
        return clone(payload);
      },
    };
  };
  const requestIds = [
    "request-create-1",
    "request-step-1",
    "request-expired-step",
    "request-create-2",
  ];
  const storage = new FakeStorage();
  const root = new FakeRoot();
  const controller = UI.createBrowserController({
    rootElement: root,
    fetchImpl,
    timerApi,
    nowImpl: () => nowMs,
    storageLike: storage,
    requestIdFactory: () => requestIds.shift(),
    eventDelayMs: 0,
    locationLike: { hash: "" },
    historyLike: { replaceState() {} },
    matchMediaImpl: () => ({ matches: false }),
  });

  async function flushMicrotasks() {
    for (let index = 0; index < 30; index += 1) {
      await Promise.resolve();
    }
  }

  function click(attributes) {
    const target = {
      closest() {
        return target;
      },
      getAttribute(name) {
        return Object.hasOwn(attributes, name) ? attributes[name] : null;
      },
    };
    root.listeners.click({ target });
  }

  await controller.boot();
  let state = controller.getState();
  assert.equal(state.runtime.mode, "live");
  assert.equal(state.runtime.worldStep, 0);
  assert.equal(calls.length, 1);
  assert.equal(calls[0].method, "POST");
  assert.deepEqual(calls[0].body, { request_id: "request-create-1" });
  assert.equal(calls[0].headers["Content-Type"], "application/json");
  const stored = JSON.parse(storage.getItem(UI.LIVE_SESSION_STORAGE_KEY));
  assert.equal(stored.session_id, "live-test-session");
  assert.equal(
    [...timers.values()].filter((timer) => timer.milliseconds === 2000).length,
    1,
  );

  click({
    "data-action": "queue-intent",
    "data-intent-kind": "move",
    "data-to-scene-id": "mine",
  });
  assert.deepEqual(controller.getState().runtime.pendingIntent, {
    kind: "move",
    to_scene_id: "mine",
  });
  const stepTimer = [...timers.entries()].find(([, timer]) => timer.milliseconds === 2000);
  assert.ok(stepTimer);
  timers.delete(stepTimer[0]);
  nowMs += stepTimer[1].milliseconds;
  stepTimer[1].callback();
  assert.equal(controller.getState().runtime.phase, "step_pending");
  const busyPauseButton = root.innerHTML.match(
    /<button[^>]+data-action="toggle-live-pause"[^>]*>/,
  )?.[0];
  assert.ok(busyPauseButton, "live pause control must remain rendered while a step is pending");
  assert.doesNotMatch(
    busyPauseButton,
    /\sdisabled(?:\s|>)/,
    "a slow authoritative step must not make local pause unreachable",
  );
  click({ "data-action": "toggle-live-pause" });
  assert.equal(controller.getState().runtime.localPaused, true);
  assert.equal(controller.getState().runtime.phase, "step_pending");
  click({ "data-action": "toggle-live-pause" });
  assert.equal(controller.getState().runtime.localPaused, false);
  assert.equal(controller.getState().runtime.phase, "step_pending");
  click({
    "data-action": "queue-intent",
    "data-intent-kind": "move",
    "data-to-scene-id": "field",
  });
  assert.deepEqual(controller.getState().runtime.pendingIntent, {
    kind: "move",
    to_scene_id: "field",
  });
  await flushMicrotasks();
  state = controller.getState();
  assert.equal(state.runtime.phase, "recovering");
  const retryTimer = [...timers.entries()].find(([, timer]) => timer.milliseconds === 1000);
  assert.ok(retryTimer, "uncertain step must schedule one retry");
  timers.delete(retryTimer[0]);
  nowMs += retryTimer[1].milliseconds;
  retryTimer[1].callback();
  await flushMicrotasks();
  state = controller.getState();
  assert.equal(state.runtime.worldStep, 1);
  assert.equal(state.authoritative.appliedWorldStep, 1);
  assert.deepEqual(
    state.runtime.pendingIntent,
    { kind: "move", to_scene_id: "field" },
    "an intent queued while the prior request is pending must survive for the next step",
  );
  assert.deepEqual(calls[1].body, {
    request_id: "request-step-1",
    expected_world_step: 0,
    intent: { kind: "move", to_scene_id: "mine" },
  });
  assert.deepEqual(
    calls[2].body,
    calls[1].body,
    "network retry must reuse the exact request ID and payload",
  );
  assert.equal(
    [...timers.values()].some((timer) => timer.milliseconds === 1350),
    true,
    "the next live request must subtract request/animation time from the 2s cadence",
  );

  click({ "data-action": "toggle-live-pause" });
  state = controller.getState();
  assert.equal(state.runtime.localPaused, true);
  assert.equal(
    [...timers.values()].some((timer) => timer.milliseconds === 1350),
    false,
  );
  assert.match(root.innerHTML, /其他页面仍可能推进同一会话/);

  const postCountBeforeReplay = calls.filter((call) => call.method === "POST").length;
  click({ "data-action": "set-runtime-mode", "data-runtime-mode": "replay" });
  await flushMicrotasks();
  state = controller.getState();
  assert.equal(state.runtime.mode, "replay");
  assert.equal(state.runtime.phase, "replay_caught_up");
  assert.equal(state.authoritative.appliedWorldStep, 1);
  assert.equal(
    calls.filter((call) => call.method === "POST").length,
    postCountBeforeReplay,
    "session replay must be GET-only",
  );
  assert.equal(
    calls.some((call) => call.url.endsWith("/snapshot?step=0")),
    true,
  );

  click({ "data-action": "toggle-play" });
  assert.equal(controller.getState().presentation.playing, false);

  click({ "data-action": "set-runtime-mode", "data-runtime-mode": "live" });
  await flushMicrotasks();
  state = controller.getState();
  assert.equal(state.runtime.mode, "live");
  assert.equal(state.runtime.localPaused, true);
  assert.equal(state.runtime.worldStep, 1);
  assert.equal(
    state.presentation.playing,
    true,
    "returning from a paused replay must not strand live receipt playback",
  );
  assert.match(root.innerHTML, /本页仍保持暂停/);

  expireNextStep = true;
  click({ "data-action": "toggle-live-pause" });
  const expiredStepTimer = [...timers.entries()].find(
    ([, timer]) => timer.milliseconds === 2000,
  );
  assert.ok(expiredStepTimer);
  timers.delete(expiredStepTimer[0]);
  nowMs += expiredStepTimer[1].milliseconds;
  expiredStepTimer[1].callback();
  await flushMicrotasks();
  state = controller.getState();
  assert.equal(state.runtime.sessionId, "live-replacement-session");
  assert.equal(state.runtime.worldStep, 0);
  assert.match(state.runtime.notice, /已创建新的独立矿场世界/);
  assert.equal(
    JSON.parse(storage.getItem(UI.LIVE_SESSION_STORAGE_KEY)).session_id,
    "live-replacement-session",
  );
  controller.stop();
  return 45;
}

const summary = {
  schema_version: "mcsk-fixed-scene-dom-harness-v1",
  lifecycle_assertions: lifecycleDomScenario(),
  pagination_assertions: paginationScenario(),
  story_frame_assertions: storyFrameScenario(),
  presentation_replay_assertions: presentationReplayScenario(),
  negative_page_assertions: negativePageScenario(),
  api_accessibility_assertions: apiAndAccessibilityScenario(),
  mine_graph_assertions: mineGraphScenario(),
  exit_contract_assertions: exitContractScenario(),
  controller_api_assertions: await controllerApiScenario(),
  controller_pause_resume_assertions: await controllerPauseResumeScenario(),
  live_contract_markup_assertions: liveContractAndMarkupScenario(),
  live_controller_assertions: await liveControllerScenario(),
};
summary.total_assertion_groups = Object.values(summary)
  .filter((value) => Number.isInteger(value))
  .reduce((sum, value) => sum + value, 0);

process.stdout.write(`${JSON.stringify(summary)}\n`);
