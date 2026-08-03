(function attachMCSKFixedScene(globalScope) {
  "use strict";

  // @section:contract_constants_and_scalar_guards

  const SCHEMA_VERSION = "mcsk-game-read-v1";
  const PROJECTION_VERSION = "mcsk-game-projection-v1";
  const DEFAULT_START_STEP = 0;
  const DEFAULT_PAGE_LIMIT = 200;
  const DEFAULT_EVENT_DELAY_MS = 720;
  const DEFAULT_POLL_INTERVAL_MS = 2_000;
  const LIVE_SESSION_SCHEMA_VERSION = "mcsk-live-session-v1";
  const LIVE_STEP_SCHEMA_VERSION = "mcsk-live-step-v1";
  const LIVE_SESSION_REFERENCE_VERSION = "mcsk-live-session-ref-v1";
  const LIVE_SESSION_STORAGE_KEY = "echo-reforged.live-session.v1";
  const LIVE_LIFECYCLE_STATES = new Set(["ready", "ended", "faulted"]);
  const LIVE_PERSISTENCE_MODE = "process_memory";
  const ALLOWED_ENTITY_TYPES = new Set([
    "scene",
    "actor",
    "object",
    "public_expression",
  ]);
  const ALLOWED_RATES = new Set([0.5, 1, 2, 4]);
  const PRESENTATION_VIEW_MODES = new Set(["world", "judgment", "developer"]);
  const INSPECTABLE_ENTITY_TYPES = new Set(["scene", "actor", "object"]);
  const ENTITY_COLLECTIONS = {
    scene: "scenes",
    actor: "actors",
    object: "objects",
    public_expression: "publicExpressions",
  };
  const ENTITY_ID_FIELDS = {
    scene: "scene_id",
    actor: "actor_id",
    object: "object_id",
    public_expression: "expression_id",
  };

  const SNAPSHOT_KEYS = [
    "schema_version",
    "projection_version",
    "run_id",
    "as_of_world_step",
    "head_sequence",
    "head_event_id",
    "state_hash",
    "selected_scene_id",
    "scenes",
    "actors",
    "objects",
    "public_expressions",
  ];
  const SCENE_KEYS = [
    "scene_id",
    "display_name",
    "scene_type",
    "parent_scene_id",
    "exits",
    "occupant_actor_ids",
    "object_ids",
  ];
  const ACTOR_KEYS = [
    "actor_id",
    "display_name",
    "alive",
    "stage",
    "body",
    "current_scene_id",
    "current_action",
    "pending_move",
  ];
  const OBJECT_KEYS = [
    "object_id",
    "display_name",
    "object_kind",
    "current_scene_id",
    "holder_actor_id",
    "custodian_actor_id",
    "container_object_id",
    "open",
    "locked",
  ];
  const EXPRESSION_KEYS = [
    "expression_id",
    "event_id",
    "world_step",
    "current_scene_id",
    "sender_actor_id",
    "recipient_actor_id",
    "speech_act",
    "display_text",
    "physical_form",
    "emoji",
    "emotion_hint",
    "expires_world_step",
  ];
  const EVENTS_PAGE_KEYS = [
    "schema_version",
    "projection_version",
    "run_id",
    "after_sequence",
    "next_sequence",
    "head_sequence",
    "head_world_step",
    "head_state_hash",
    "has_more",
    "events",
  ];
  const EVENT_KEYS = [
    "event_id",
    "sequence",
    "world_step",
    "phase",
    "kind",
    "actor_id",
    "scene_id",
    "scope",
    "parent_event_ids",
    "actor",
    "scene",
    "payload",
  ];
  const PAYLOAD_KEYS = [
    "reason",
    "parent_events",
    "hidden_parent_count",
    "changes",
  ];
  const CHANGE_KEYS = ["entity_type", "entity_id", "before", "after"];
  const EXIT_KEYS = [
    "exit_id",
    "to_scene_id",
    "exit_kind",
    "required_work_u64",
    "portal_object_id",
  ];
  const BODY_KEYS = ["stress", "carry_capacity_u64"];
  const CURRENT_ACTION_KEYS = [
    "operation",
    "status",
    "reason",
    "world_step",
    "event_id",
    "target_actor_id",
  ];
  const PENDING_MOVE_KEYS = [
    "edge_id",
    "from_scene_id",
    "to_scene_id",
    "progress_work_u64",
    "required_work_u64",
    "started_at_world_step",
    "last_progress_world_step",
  ];
  const LIVE_SESSION_KEYS = [
    "schema_version",
    "session_id",
    "run_id",
    "player_actor_id",
    "lifecycle_state",
    "persistence_mode",
    "step_interval_ms",
    "world_step",
    "head_sequence",
    "head_event_id",
    "state_hash",
    "available_intents",
    "snapshot",
  ];
  const LIVE_STEP_KEYS = [
    "schema_version",
    "session_id",
    "run_id",
    "request_id",
    "expected_world_step",
    "applied_world_step",
    "normalized_intent",
    "from_head_sequence",
    "to_head_sequence",
    "state_hash",
    "events_page",
    "session",
  ];
  const LIVE_SESSION_REFERENCE_KEYS = ["schema_version", "session_id"];
  const WAIT_INTENT_KEYS = ["kind"];
  const MOVE_INTENT_KEYS = ["kind", "to_scene_id"];

  class ProjectionContractError extends Error {
    constructor(message, code = "projection_contract_error") {
      super(message);
      this.name = "ProjectionContractError";
      this.code = code;
    }
  }

  function contract(condition, message, code) {
    if (!condition) {
      throw new ProjectionContractError(message, code);
    }
  }

  function isRecord(value) {
    return (
      value !== null &&
      typeof value === "object" &&
      !Array.isArray(value) &&
      Object.getPrototypeOf(value) === Object.prototype
    );
  }

  function requireRecord(value, label) {
    contract(isRecord(value), `${label} 必须是 JSON object。`, "invalid_object");
    return value;
  }

  function requireExactKeys(value, expectedKeys, label) {
    requireRecord(value, label);
    const expected = new Set(expectedKeys);
    const actual = Object.keys(value);
    const missing = expectedKeys.filter((key) => !Object.hasOwn(value, key));
    const extra = actual.filter((key) => !expected.has(key));
    contract(
      missing.length === 0 && extra.length === 0,
      `${label} 字段不符合冻结契约；missing=${missing.join(",") || "-"} extra=${
        extra.join(",") || "-"
      }。`,
      "invalid_fields",
    );
  }

  function requireString(value, label) {
    contract(
      typeof value === "string" && value.length > 0,
      `${label} 必须是非空字符串。`,
      "invalid_string",
    );
    return value;
  }

  function requireNullableString(value, label) {
    if (value !== null) {
      requireString(value, label);
    }
    return value;
  }

  function requireBoolean(value, label) {
    contract(typeof value === "boolean", `${label} 必须是 boolean。`, "invalid_boolean");
    return value;
  }

  function requireNullableBoolean(value, label) {
    if (value !== null) {
      requireBoolean(value, label);
    }
    return value;
  }

  function requireNonNegativeInteger(value, label) {
    contract(
      Number.isSafeInteger(value) && value >= 0,
      `${label} 必须是非负安全整数。`,
      "invalid_integer",
    );
    return value;
  }

  function requirePositiveInteger(value, label) {
    contract(
      Number.isSafeInteger(value) && value > 0,
      `${label} 必须是正安全整数。`,
      "invalid_integer",
    );
    return value;
  }

  function requireStringArray(value, label) {
    contract(Array.isArray(value), `${label} 必须是 array。`, "invalid_array");
    const seen = new Set();
    value.forEach((item, index) => {
      requireString(item, `${label}[${index}]`);
      contract(!seen.has(item), `${label} 包含重复 ID：${item}。`, "duplicate_id");
      seen.add(item);
    });
    return value;
  }

  function cloneJson(value) {
    return JSON.parse(JSON.stringify(value));
  }

  function stableJson(value) {
    if (Array.isArray(value)) {
      return `[${value.map((item) => stableJson(item)).join(",")}]`;
    }
    if (isRecord(value)) {
      return `{${Object.keys(value)
        .sort()
        .map((key) => `${JSON.stringify(key)}:${stableJson(value[key])}`)
        .join(",")}}`;
    }
    return JSON.stringify(value);
  }

  function jsonEqual(left, right) {
    return stableJson(left) === stableJson(right);
  }

  // @section:frozen_record_validation

  function validateExit(exit, label) {
    requireExactKeys(exit, EXIT_KEYS, label);
    requireString(exit.exit_id, `${label}.exit_id`);
    requireString(exit.to_scene_id, `${label}.to_scene_id`);
    contract(
      exit.exit_kind === "movement" || exit.exit_kind === "portal",
      `${label}.exit_kind 必须是 movement 或 portal。`,
      "invalid_exit_kind",
    );
    requireNonNegativeInteger(exit.required_work_u64, `${label}.required_work_u64`);
    requireNullableString(exit.portal_object_id, `${label}.portal_object_id`);
    contract(
      (exit.exit_kind === "portal" &&
        exit.required_work_u64 === 0 &&
        exit.portal_object_id !== null) ||
        (exit.exit_kind === "movement" &&
          exit.required_work_u64 > 0 &&
          exit.portal_object_id === null),
      `${label} 的 required_work_u64 / portal_object_id 与 exit_kind 冲突。`,
      "invalid_exit_portal",
    );
    return exit;
  }

  function validateBody(body, label) {
    requireExactKeys(body, BODY_KEYS, label);
    requireNonNegativeInteger(body.stress, `${label}.stress`);
    requireNonNegativeInteger(
      body.carry_capacity_u64,
      `${label}.carry_capacity_u64`,
    );
    return body;
  }

  function validateCurrentAction(action, label) {
    if (action === null) {
      return action;
    }
    requireExactKeys(action, CURRENT_ACTION_KEYS, label);
    requireString(action.operation, `${label}.operation`);
    requireString(action.status, `${label}.status`);
    requireString(action.reason, `${label}.reason`);
    requireNonNegativeInteger(action.world_step, `${label}.world_step`);
    requireString(action.event_id, `${label}.event_id`);
    requireNullableString(action.target_actor_id, `${label}.target_actor_id`);
    return action;
  }

  function validatePendingMove(value, label) {
    if (value === null) {
      return value;
    }
    requireExactKeys(value, PENDING_MOVE_KEYS, label);
    requireString(value.edge_id, `${label}.edge_id`);
    requireString(value.from_scene_id, `${label}.from_scene_id`);
    requireString(value.to_scene_id, `${label}.to_scene_id`);
    requireNonNegativeInteger(value.progress_work_u64, `${label}.progress_work_u64`);
    requirePositiveInteger(value.required_work_u64, `${label}.required_work_u64`);
    requireNonNegativeInteger(
      value.started_at_world_step,
      `${label}.started_at_world_step`,
    );
    requireNonNegativeInteger(
      value.last_progress_world_step,
      `${label}.last_progress_world_step`,
    );
    contract(
      value.progress_work_u64 < value.required_work_u64,
      `${label} 只能表示未完成移动，progress 必须小于 required。`,
      "invalid_pending_move",
    );
    contract(
      value.last_progress_world_step >= value.started_at_world_step,
      `${label} 的 last_progress_world_step 不能早于 started_at_world_step。`,
      "invalid_pending_move",
    );
    return value;
  }

  function validateScene(scene, label = "scene") {
    requireExactKeys(scene, SCENE_KEYS, label);
    requireString(scene.scene_id, `${label}.scene_id`);
    requireString(scene.display_name, `${label}.display_name`);
    contract(
      scene.scene_type === "persistent" || scene.scene_type === "route",
      `${label}.scene_type 必须是 persistent 或 route。`,
      "invalid_scene_type",
    );
    requireNullableString(scene.parent_scene_id, `${label}.parent_scene_id`);
    contract(Array.isArray(scene.exits), `${label}.exits 必须是 array。`, "invalid_array");
    scene.exits.forEach((exit, index) => validateExit(exit, `${label}.exits[${index}]`));
    requireStringArray(scene.occupant_actor_ids, `${label}.occupant_actor_ids`);
    requireStringArray(scene.object_ids, `${label}.object_ids`);
    return scene;
  }

  function validateActor(actor, label = "actor") {
    requireExactKeys(actor, ACTOR_KEYS, label);
    requireString(actor.actor_id, `${label}.actor_id`);
    requireString(actor.display_name, `${label}.display_name`);
    requireBoolean(actor.alive, `${label}.alive`);
    requireString(actor.stage, `${label}.stage`);
    validateBody(actor.body, `${label}.body`);
    requireString(actor.current_scene_id, `${label}.current_scene_id`);
    validateCurrentAction(actor.current_action, `${label}.current_action`);
    validatePendingMove(actor.pending_move, `${label}.pending_move`);
    return actor;
  }

  function validateObjectRecord(objectRecord, label = "object") {
    requireExactKeys(objectRecord, OBJECT_KEYS, label);
    requireString(objectRecord.object_id, `${label}.object_id`);
    requireString(objectRecord.display_name, `${label}.display_name`);
    requireString(objectRecord.object_kind, `${label}.object_kind`);
    requireString(objectRecord.current_scene_id, `${label}.current_scene_id`);
    requireNullableString(objectRecord.holder_actor_id, `${label}.holder_actor_id`);
    requireNullableString(objectRecord.custodian_actor_id, `${label}.custodian_actor_id`);
    requireNullableString(objectRecord.container_object_id, `${label}.container_object_id`);
    requireNullableBoolean(objectRecord.open, `${label}.open`);
    requireNullableBoolean(objectRecord.locked, `${label}.locked`);
    return objectRecord;
  }

  function validateExpression(expression, label = "public_expression") {
    requireExactKeys(expression, EXPRESSION_KEYS, label);
    requireString(expression.expression_id, `${label}.expression_id`);
    requireString(expression.event_id, `${label}.event_id`);
    requireNonNegativeInteger(expression.world_step, `${label}.world_step`);
    requireString(expression.current_scene_id, `${label}.current_scene_id`);
    requireNullableString(expression.sender_actor_id, `${label}.sender_actor_id`);
    requireNullableString(expression.recipient_actor_id, `${label}.recipient_actor_id`);
    requireString(expression.speech_act, `${label}.speech_act`);
    requireString(expression.display_text, `${label}.display_text`);
    requireString(expression.physical_form, `${label}.physical_form`);
    requireString(expression.emoji, `${label}.emoji`);
    requireString(expression.emotion_hint, `${label}.emotion_hint`);
    requireNonNegativeInteger(
      expression.expires_world_step,
      `${label}.expires_world_step`,
    );
    contract(
      expression.expires_world_step >= expression.world_step,
      `${label}.expires_world_step 不能早于 world_step。`,
      "invalid_expression_lifetime",
    );
    return expression;
  }

  function validateEntity(entityType, value, label) {
    if (entityType === "scene") {
      return validateScene(value, label);
    }
    if (entityType === "actor") {
      return validateActor(value, label);
    }
    if (entityType === "object") {
      return validateObjectRecord(value, label);
    }
    if (entityType === "public_expression") {
      return validateExpression(value, label);
    }
    throw new ProjectionContractError(
      `${label} 使用未知 entity_type：${entityType}。`,
      "unknown_entity_type",
    );
  }

  function collectionFromRecords(records, idField, label) {
    contract(Array.isArray(records), `${label} 必须是 array。`, "invalid_array");
    const order = [];
    const byId = {};
    records.forEach((record, index) => {
      const id = record[idField];
      contract(!Object.hasOwn(byId, id), `${label} 包含重复 ID：${id}。`, "duplicate_id");
      order.push(id);
      byId[id] = cloneJson(record);
    });
    return { order, byId };
  }

  function validateSnapshot(snapshot) {
    requireExactKeys(snapshot, SNAPSHOT_KEYS, "snapshot");
    contract(
      snapshot.schema_version === SCHEMA_VERSION,
      `snapshot.schema_version 必须是 ${SCHEMA_VERSION}。`,
      "unknown_schema_version",
    );
    contract(
      snapshot.projection_version === PROJECTION_VERSION,
      `snapshot.projection_version 必须是 ${PROJECTION_VERSION}。`,
      "unknown_projection_version",
    );
    requireString(snapshot.run_id, "snapshot.run_id");
    requireNonNegativeInteger(snapshot.as_of_world_step, "snapshot.as_of_world_step");
    requireNonNegativeInteger(snapshot.head_sequence, "snapshot.head_sequence");
    requireNullableString(snapshot.head_event_id, "snapshot.head_event_id");
    requireString(snapshot.state_hash, "snapshot.state_hash");
    requireString(snapshot.selected_scene_id, "snapshot.selected_scene_id");
    contract(Array.isArray(snapshot.scenes), "snapshot.scenes 必须是 array。", "invalid_array");
    contract(Array.isArray(snapshot.actors), "snapshot.actors 必须是 array。", "invalid_array");
    contract(Array.isArray(snapshot.objects), "snapshot.objects 必须是 array。", "invalid_array");
    contract(
      Array.isArray(snapshot.public_expressions),
      "snapshot.public_expressions 必须是 array。",
      "invalid_array",
    );

    snapshot.scenes.forEach((scene, index) => validateScene(scene, `snapshot.scenes[${index}]`));
    snapshot.actors.forEach((actor, index) => validateActor(actor, `snapshot.actors[${index}]`));
    snapshot.objects.forEach((item, index) =>
      validateObjectRecord(item, `snapshot.objects[${index}]`),
    );
    snapshot.public_expressions.forEach((expression, index) =>
      validateExpression(expression, `snapshot.public_expressions[${index}]`),
    );

    contract(snapshot.scenes.length > 0, "snapshot 至少需要一个 scene。", "empty_scenes");
    return snapshot;
  }

  // @section:live_session_contract_and_validation

  function requireSessionId(value, label = "session_id") {
    requireString(value, label);
    contract(
      /^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$/u.test(value),
      `${label} 必须以字母或数字开头，且总长度不能超过 128。`,
      "invalid_session_id",
    );
    return value;
  }

  function validateLiveIntent(intent, label = "intent") {
    requireRecord(intent, label);
    if (intent.kind === "wait") {
      requireExactKeys(intent, WAIT_INTENT_KEYS, label);
      return intent;
    }
    if (intent.kind === "move") {
      requireExactKeys(intent, MOVE_INTENT_KEYS, label);
      requireString(intent.to_scene_id, `${label}.to_scene_id`);
      return intent;
    }
    throw new ProjectionContractError(
      `${label}.kind 必须是 wait 或 move。`,
      "invalid_live_intent",
    );
  }

  function liveIntentKey(intent) {
    validateLiveIntent(intent);
    return intent.kind === "wait" ? "wait" : `move:${intent.to_scene_id}`;
  }

  function expectedLiveIntents(snapshot, playerActorId) {
    validateSnapshot(snapshot);
    requireString(playerActorId, "player_actor_id");
    const actor = snapshot.actors.find((item) => item.actor_id === playerActorId);
    contract(Boolean(actor), "player_actor_id 不存在于 snapshot.actors。", "unknown_player_actor");
    if (!actor.alive) {
      return [];
    }
    if (actor.stage !== "capable") {
      return [{ kind: "wait" }];
    }
    const scene = snapshot.scenes.find(
      (item) => item.scene_id === actor.current_scene_id,
    );
    contract(Boolean(scene), "玩家 current_scene_id 不存在。", "dangling_actor_scene");
    const moveTargets = actor.pending_move === null
      ? scene.exits
          .filter((exit) => exit.exit_kind === "movement")
          .map((exit) => exit.to_scene_id)
      : [actor.pending_move.to_scene_id];
    return [
      { kind: "wait" },
      ...[...new Set(moveTargets)]
        .sort()
        .map((toSceneId) => ({ kind: "move", to_scene_id: toSceneId })),
    ];
  }

  function validateLiveSessionEnvelope(rawEnvelope, label = "live_session") {
    const envelope = cloneJson(rawEnvelope);
    requireExactKeys(envelope, LIVE_SESSION_KEYS, label);
    contract(
      envelope.schema_version === LIVE_SESSION_SCHEMA_VERSION,
      `${label}.schema_version 必须是 ${LIVE_SESSION_SCHEMA_VERSION}。`,
      "unknown_live_session_version",
    );
    requireSessionId(envelope.session_id, `${label}.session_id`);
    requireString(envelope.run_id, `${label}.run_id`);
    requireString(envelope.player_actor_id, `${label}.player_actor_id`);
    contract(
      LIVE_LIFECYCLE_STATES.has(envelope.lifecycle_state),
      `${label}.lifecycle_state 未知：${envelope.lifecycle_state}。`,
      "invalid_live_lifecycle",
    );
    contract(
      envelope.persistence_mode === LIVE_PERSISTENCE_MODE,
      `${label}.persistence_mode 必须是 ${LIVE_PERSISTENCE_MODE}。`,
      "invalid_live_persistence",
    );
    requirePositiveInteger(envelope.step_interval_ms, `${label}.step_interval_ms`);
    requireNonNegativeInteger(envelope.world_step, `${label}.world_step`);
    requireNonNegativeInteger(envelope.head_sequence, `${label}.head_sequence`);
    requireNullableString(envelope.head_event_id, `${label}.head_event_id`);
    requireString(envelope.state_hash, `${label}.state_hash`);
    contract(
      Array.isArray(envelope.available_intents),
      `${label}.available_intents 必须是 array。`,
      "invalid_array",
    );
    const intentKeys = new Set();
    envelope.available_intents.forEach((intent, index) => {
      validateLiveIntent(intent, `${label}.available_intents[${index}]`);
      const key = liveIntentKey(intent);
      contract(!intentKeys.has(key), `${label}.available_intents 包含重复意图 ${key}。`, "duplicate_intent");
      intentKeys.add(key);
    });
    validateSnapshot(envelope.snapshot);
    contract(envelope.snapshot.run_id === envelope.run_id, `${label}.run_id 与 snapshot 不一致。`, "run_mismatch");
    contract(
      envelope.snapshot.as_of_world_step === envelope.world_step,
      `${label}.world_step 与 snapshot 不一致。`,
      "live_world_step_mismatch",
    );
    contract(
      envelope.snapshot.head_sequence === envelope.head_sequence &&
        envelope.snapshot.head_event_id === envelope.head_event_id &&
        envelope.snapshot.state_hash === envelope.state_hash,
      `${label} 的 head/hash 与 snapshot 不一致。`,
      "live_head_mismatch",
    );
    const expectedIntents = envelope.lifecycle_state === "ready"
      ? expectedLiveIntents(envelope.snapshot, envelope.player_actor_id)
      : [];
    contract(
      jsonEqual(envelope.available_intents, expectedIntents),
      `${label}.available_intents 与权威玩家位置/移动状态不一致。`,
      "live_intents_mismatch",
    );
    return envelope;
  }

  function validateLiveSessionReference(rawReference) {
    const reference = cloneJson(rawReference);
    requireExactKeys(reference, LIVE_SESSION_REFERENCE_KEYS, "live_session_reference");
    contract(
      reference.schema_version === LIVE_SESSION_REFERENCE_VERSION,
      "live session reference 版本未知。",
      "unknown_live_session_reference_version",
    );
    requireSessionId(reference.session_id, "live_session_reference.session_id");
    return reference;
  }

  // @section:authoritative_projection_and_consistency

  function authoritativeFromSnapshot(snapshot) {
    validateSnapshot(snapshot);
    const authoritative = {
      schemaVersion: snapshot.schema_version,
      projectionVersion: snapshot.projection_version,
      runId: snapshot.run_id,
      anchorWorldStep: snapshot.as_of_world_step,
      anchorHeadSequence: snapshot.head_sequence,
      anchorHeadEventId: snapshot.head_event_id,
      anchorStateHash: snapshot.state_hash,
      appliedWorldStep: snapshot.as_of_world_step,
      appliedSequence: snapshot.head_sequence,
      scenes: collectionFromRecords(snapshot.scenes, "scene_id", "snapshot.scenes"),
      actors: collectionFromRecords(snapshot.actors, "actor_id", "snapshot.actors"),
      objects: collectionFromRecords(snapshot.objects, "object_id", "snapshot.objects"),
      publicExpressions: collectionFromRecords(
        snapshot.public_expressions,
        "expression_id",
        "snapshot.public_expressions",
      ),
      appliedEvents: [],
    };
    validateAuthoritativeProjection(authoritative);
    return authoritative;
  }

  function setOf(values) {
    return new Set(values);
  }

  function sameSet(left, right) {
    if (left.size !== right.size) {
      return false;
    }
    for (const item of left) {
      if (!right.has(item)) {
        return false;
      }
    }
    return true;
  }

  function validateAuthoritativeProjection(authoritative) {
    const scenes = authoritative.scenes.byId;
    const actors = authoritative.actors.byId;
    const objects = authoritative.objects.byId;
    const expressions = authoritative.publicExpressions.byId;

    contract(
      authoritative.scenes.order.length > 0,
      "权威投影至少需要一个 scene。",
      "empty_scenes",
    );

    for (const sceneId of authoritative.scenes.order) {
      const scene = scenes[sceneId];
      validateScene(scene, `scene:${sceneId}`);
      contract(
        scene.scene_id === sceneId,
        `scene collection key 与 scene_id 冲突：${sceneId}。`,
        "entity_id_mismatch",
      );
      if (scene.parent_scene_id !== null) {
        contract(
          Object.hasOwn(scenes, scene.parent_scene_id),
          `scene ${sceneId} 的 parent_scene_id 悬空。`,
          "dangling_scene_parent",
        );
      }
      scene.exits.forEach((exit) => {
        contract(
          Object.hasOwn(scenes, exit.to_scene_id),
          `scene ${sceneId} 的 exit 指向未知 scene ${exit.to_scene_id}。`,
          "dangling_scene_exit",
        );
      });
    }

    const expectedOccupants = {};
    const expectedObjects = {};
    authoritative.scenes.order.forEach((sceneId) => {
      expectedOccupants[sceneId] = new Set();
      expectedObjects[sceneId] = new Set();
    });

    for (const actorId of authoritative.actors.order) {
      const actor = actors[actorId];
      validateActor(actor, `actor:${actorId}`);
      contract(
        actor.actor_id === actorId,
        `actor collection key 与 actor_id 冲突：${actorId}。`,
        "entity_id_mismatch",
      );
      contract(
        Object.hasOwn(scenes, actor.current_scene_id),
        `actor ${actorId} 的 current_scene_id 悬空。`,
        "dangling_actor_scene",
      );
      if (actor.alive) {
        expectedOccupants[actor.current_scene_id].add(actorId);
      }
      if (actor.pending_move !== null) {
        contract(
          actor.pending_move.from_scene_id === actor.current_scene_id,
          `actor ${actorId} 的 pending_move.from_scene_id 与 current_scene_id 冲突。`,
          "conflicting_actor_scene",
        );
        contract(
          Object.hasOwn(scenes, actor.pending_move.to_scene_id),
          `actor ${actorId} 的 pending_move.to_scene_id 悬空。`,
          "dangling_move_scene",
        );
      }
    }

    for (const objectId of authoritative.objects.order) {
      const objectRecord = objects[objectId];
      validateObjectRecord(objectRecord, `object:${objectId}`);
      contract(
        objectRecord.object_id === objectId,
        `object collection key 与 object_id 冲突：${objectId}。`,
        "entity_id_mismatch",
      );
      contract(
        Object.hasOwn(scenes, objectRecord.current_scene_id),
        `object ${objectId} 的 current_scene_id 悬空。`,
        "dangling_object_scene",
      );
      expectedObjects[objectRecord.current_scene_id].add(objectId);
      for (const actorField of ["holder_actor_id", "custodian_actor_id"]) {
        const actorId = objectRecord[actorField];
        if (actorId !== null) {
          contract(
            Object.hasOwn(actors, actorId),
            `object ${objectId} 的 ${actorField} 悬空。`,
            "dangling_object_actor",
          );
        }
      }
      if (objectRecord.holder_actor_id !== null) {
        const holder = actors[objectRecord.holder_actor_id];
        contract(
          holder.current_scene_id === objectRecord.current_scene_id,
          `object ${objectId} 与 holder 的 current_scene_id 冲突。`,
          "conflicting_object_scene",
        );
      }
      if (objectRecord.container_object_id !== null) {
        contract(
          Object.hasOwn(objects, objectRecord.container_object_id),
          `object ${objectId} 的 container_object_id 悬空。`,
          "dangling_container",
        );
        contract(
          objects[objectRecord.container_object_id].current_scene_id ===
            objectRecord.current_scene_id,
          `object ${objectId} 与 container 的 current_scene_id 冲突。`,
          "conflicting_object_scene",
        );
      }
    }

    for (const sceneId of authoritative.scenes.order) {
      const scene = scenes[sceneId];
      contract(
        sameSet(setOf(scene.occupant_actor_ids), expectedOccupants[sceneId]),
        `scene ${sceneId} 的 occupant_actor_ids 与 actor.current_scene_id 冲突。`,
        "conflicting_scene_occupants",
      );
      contract(
        sameSet(setOf(scene.object_ids), expectedObjects[sceneId]),
        `scene ${sceneId} 的 object_ids 与 object.current_scene_id 冲突。`,
        "conflicting_scene_objects",
      );
    }

    for (const expressionId of authoritative.publicExpressions.order) {
      const expression = expressions[expressionId];
      validateExpression(expression, `public_expression:${expressionId}`);
      contract(
        expression.expression_id === expressionId,
        `expression collection key 与 expression_id 冲突：${expressionId}。`,
        "entity_id_mismatch",
      );
      contract(
        Object.hasOwn(scenes, expression.current_scene_id),
        `expression ${expressionId} 的 current_scene_id 悬空。`,
        "dangling_expression_scene",
      );
      for (const actorField of ["sender_actor_id", "recipient_actor_id"]) {
        const actorId = expression[actorField];
        if (actorId !== null) {
          contract(
            Object.hasOwn(actors, actorId),
            `expression ${expressionId} 的 ${actorField} 悬空。`,
            "dangling_expression_actor",
          );
        }
      }
    }
    return authoritative;
  }

  function createClientState(snapshot, options = {}) {
    const authoritative = authoritativeFromSnapshot(snapshot);
    const defaultSceneId = MINE_SCENE_IDS.every((sceneId) =>
      Object.hasOwn(authoritative.scenes.byId, sceneId),
    )
      ? "settlement"
      : snapshot.selected_scene_id;
    const requestedSceneId =
      typeof options.selectedSceneId === "string"
        ? options.selectedSceneId
        : defaultSceneId;
    const selectedSceneId = Object.hasOwn(authoritative.scenes.byId, requestedSceneId)
      ? requestedSceneId
      : defaultSceneId;
    contract(
      Object.hasOwn(authoritative.scenes.byId, selectedSceneId),
      "snapshot.selected_scene_id 不存在于 scenes。",
      "unknown_selected_scene",
    );
    const reducedMotion = options.reducedMotion === true;
    const playing = options.playing === undefined ? true : options.playing === true;
    const rate = options.rate === undefined ? 1 : Number(options.rate);
    contract(ALLOWED_RATES.has(rate), `不支持的播放速度：${rate}。`, "invalid_rate");

    return {
      authoritative,
      transport: {
        status: "ready",
        cursorSequence: snapshot.head_sequence,
        availableHeadSequence: snapshot.head_sequence,
        availableHeadWorldStep: snapshot.as_of_world_step,
        availableHeadStateHash: snapshot.state_hash,
        hasMore: null,
        pageLimit:
          options.pageLimit === undefined
            ? DEFAULT_PAGE_LIMIT
            : requirePositiveInteger(options.pageLimit, "pageLimit"),
        seenEventIds: [],
        error: null,
      },
      presentation: {
        selectedSceneId,
        selectedEntityType: "scene",
        selectedEntityId: selectedSceneId,
        playing,
        rate,
        camera: options.camera === "detail" ? "detail" : "overview",
        viewMode: PRESENTATION_VIEW_MODES.has(options.viewMode)
          ? options.viewMode
          : "world",
        reducedMotion,
      },
    };
  }

  // @section:events_page_transactional_application

  function validateChange(change, label) {
    requireExactKeys(change, CHANGE_KEYS, label);
    contract(
      ALLOWED_ENTITY_TYPES.has(change.entity_type),
      `${label}.entity_type 未知：${change.entity_type}。`,
      "unknown_entity_type",
    );
    requireString(change.entity_id, `${label}.entity_id`);
    contract(
      change.before !== null || change.after !== null,
      `${label} 的 before/after 不能同时为 null。`,
      "empty_change",
    );
    if (change.before !== null) {
      validateEntity(change.entity_type, change.before, `${label}.before`);
      contract(
        change.before[ENTITY_ID_FIELDS[change.entity_type]] === change.entity_id,
        `${label}.before 的实体 ID 与 entity_id 冲突。`,
        "entity_id_mismatch",
      );
    }
    if (change.after !== null) {
      validateEntity(change.entity_type, change.after, `${label}.after`);
      contract(
        change.after[ENTITY_ID_FIELDS[change.entity_type]] === change.entity_id,
        `${label}.after 的实体 ID 与 entity_id 冲突。`,
        "entity_id_mismatch",
      );
    }
    return change;
  }

  function validateEvent(event, label) {
    requireExactKeys(event, EVENT_KEYS, label);
    requireString(event.event_id, `${label}.event_id`);
    requireNonNegativeInteger(event.sequence, `${label}.sequence`);
    requireNonNegativeInteger(event.world_step, `${label}.world_step`);
    requireString(event.phase, `${label}.phase`);
    requireString(event.kind, `${label}.kind`);
    requireNullableString(event.actor_id, `${label}.actor_id`);
    requireNullableString(event.scene_id, `${label}.scene_id`);
    contract(event.scope === "world", `${label}.scope 必须是 world。`, "invalid_scope");
    requireStringArray(event.parent_event_ids, `${label}.parent_event_ids`);
    if (event.actor !== null) {
      contract(
        event.actor_id !== null,
        `${label}.actor 非 null 时 actor_id 也必须非 null。`,
        "invalid_event_actor",
      );
      validateActor(event.actor, `${label}.actor`);
      contract(
        event.actor.actor_id === event.actor_id,
        `${label}.actor 与 actor_id 冲突。`,
        "entity_id_mismatch",
      );
    }
    if (event.scene_id === null) {
      contract(event.scene === null, `${label}.scene_id 为 null 时 scene 必须为 null。`);
    } else {
      validateScene(event.scene, `${label}.scene`);
      contract(
        event.scene.scene_id === event.scene_id,
        `${label}.scene 与 scene_id 冲突。`,
        "entity_id_mismatch",
      );
    }
    requireExactKeys(event.payload, PAYLOAD_KEYS, `${label}.payload`);
    requireNullableString(event.payload.reason, `${label}.payload.reason`);
    contract(
      Array.isArray(event.payload.parent_events),
      `${label}.payload.parent_events 必须是 array。`,
      "invalid_parent_events",
    );
    event.payload.parent_events.forEach((parent, index) =>
      requireRecord(parent, `${label}.payload.parent_events[${index}]`),
    );
    requireNonNegativeInteger(
      event.payload.hidden_parent_count,
      `${label}.payload.hidden_parent_count`,
    );
    contract(
      Array.isArray(event.payload.changes),
      `${label}.payload.changes 必须是 array。`,
      "invalid_changes",
    );
    event.payload.changes.forEach((change, index) =>
      validateChange(change, `${label}.payload.changes[${index}]`),
    );
    return event;
  }

  function validateEventsPage(state, page) {
    requireExactKeys(page, EVENTS_PAGE_KEYS, "events_page");
    contract(
      page.schema_version === SCHEMA_VERSION,
      `events_page.schema_version 必须是 ${SCHEMA_VERSION}。`,
      "unknown_schema_version",
    );
    contract(
      page.projection_version === PROJECTION_VERSION,
      `events_page.projection_version 必须是 ${PROJECTION_VERSION}。`,
      "unknown_projection_version",
    );
    contract(
      page.run_id === state.authoritative.runId,
      "events_page.run_id 与 snapshot 不一致。",
      "run_mismatch",
    );
    requireNonNegativeInteger(page.after_sequence, "events_page.after_sequence");
    requireNonNegativeInteger(page.next_sequence, "events_page.next_sequence");
    requireNonNegativeInteger(page.head_sequence, "events_page.head_sequence");
    requireNonNegativeInteger(page.head_world_step, "events_page.head_world_step");
    requireString(page.head_state_hash, "events_page.head_state_hash");
    requireBoolean(page.has_more, "events_page.has_more");
    contract(Array.isArray(page.events), "events_page.events 必须是 array。", "invalid_array");
    contract(
      page.after_sequence === state.transport.cursorSequence,
      "events_page.after_sequence 与客户端 cursor 不一致。",
      "cursor_mismatch",
    );
    contract(
      page.next_sequence >= page.after_sequence,
      "events_page.next_sequence 不能小于 after_sequence。",
      "invalid_next_sequence",
    );
    contract(
      page.head_sequence >= page.next_sequence,
      "events_page.head_sequence 不能小于 next_sequence。",
      "invalid_head_sequence",
    );
    contract(
      page.events.length > 0 || page.has_more === false,
      "空 events page 只能 has_more=false。",
      "empty_page_with_more",
    );

    let previousSequence = page.after_sequence;
    let previousWorldStep = state.authoritative.appliedWorldStep;
    const pageEventIds = new Set();
    const priorEventIds = new Set(state.transport.seenEventIds);
    page.events.forEach((event, index) => {
      validateEvent(event, `events_page.events[${index}]`);
      contract(
        event.sequence > previousSequence,
        "events page 的 sequence 必须严格递增；允许有间隔但不允许重复或倒序。",
        "out_of_order_sequence",
      );
      contract(
        event.sequence <= page.next_sequence,
        `event ${event.event_id} 超出 page next_sequence。`,
        "event_beyond_cursor",
      );
      contract(
        event.world_step >= previousWorldStep,
        `event ${event.event_id} 的 world_step 倒退。`,
        "out_of_order_world_step",
      );
      contract(
        !pageEventIds.has(event.event_id) && !priorEventIds.has(event.event_id),
        `重复 event_id：${event.event_id}。`,
        "duplicate_event",
      );
      previousSequence = event.sequence;
      previousWorldStep = event.world_step;
      pageEventIds.add(event.event_id);
    });

    if (page.events.length > 0) {
      contract(
        page.next_sequence >= page.events[page.events.length - 1].sequence,
        "非空 events page 的 next_sequence 不能早于最后一个可见 event.sequence。",
        "invalid_next_sequence",
      );
    }
    contract(
      page.has_more === (page.next_sequence < page.head_sequence),
      "has_more 必须精确表示 next_sequence 是否早于 head_sequence。",
      "invalid_has_more",
    );
    contract(
      page.head_world_step >= previousWorldStep,
      "events_page.head_world_step 不能早于返回事件。",
      "invalid_head_world_step",
    );
    return page;
  }

  function collectionForEntity(authoritative, entityType) {
    const collectionName = ENTITY_COLLECTIONS[entityType];
    contract(Boolean(collectionName), `未知 entity_type：${entityType}。`, "unknown_entity_type");
    return authoritative[collectionName];
  }

  function applyChange(authoritative, change, label) {
    const collection = collectionForEntity(authoritative, change.entity_type);
    const current = Object.hasOwn(collection.byId, change.entity_id)
      ? collection.byId[change.entity_id]
      : null;
    contract(
      jsonEqual(current, change.before),
      `${label} 的 before 与当前权威投影不匹配。`,
      "before_mismatch",
    );

    if (change.after === null) {
      delete collection.byId[change.entity_id];
      collection.order = collection.order.filter((id) => id !== change.entity_id);
      return;
    }

    const existed = Object.hasOwn(collection.byId, change.entity_id);
    collection.byId[change.entity_id] = cloneJson(change.after);
    if (!existed) {
      collection.order.push(change.entity_id);
    }
  }

  function planEventsPage(state, rawPage) {
    const page = cloneJson(rawPage);
    validateEventsPage(state, page);
    let candidate = cloneJson(state.authoritative);
    const frames = [];
    const newEventIds = [];
    let representativeEvent = null;

    page.events.forEach((event, eventIndex) => {
      event.payload.changes.forEach((change, changeIndex) => {
        applyChange(
          candidate,
          change,
          `events_page.events[${eventIndex}].payload.changes[${changeIndex}]`,
        );
      });
      candidate.appliedSequence = event.sequence;
      candidate.appliedWorldStep = event.world_step;
      candidate.appliedEvents.push(cloneJson(event));
      validateAuthoritativeProjection(candidate);
      newEventIds.push(event.event_id);
      if (
        representativeEvent === null ||
        event.payload.changes.length > 0 ||
        event.kind === "actor_moved" ||
        event.kind.includes("expression")
      ) {
        representativeEvent = event;
      }
      const nextEvent = page.events[eventIndex + 1] ?? null;
      if (nextEvent === null || nextEvent.world_step !== event.world_step) {
        frames.push({
          event: cloneJson(representativeEvent ?? event),
          authoritative: cloneJson(candidate),
        });
        representativeEvent = null;
      }
    });

    const finalTransport = {
      ...cloneJson(state.transport),
      status: page.has_more ? "ready" : "caught_up",
      cursorSequence: page.next_sequence,
      availableHeadSequence: page.head_sequence,
      availableHeadWorldStep: page.head_world_step,
      availableHeadStateHash: page.head_state_hash,
      hasMore: page.has_more,
      seenEventIds: [...state.transport.seenEventIds, ...newEventIds],
      error: null,
    };
    return {
      page,
      frames,
      finalAuthoritative: candidate,
      finalTransport,
    };
  }

  function applyEventsPage(state, page) {
    const plan = planEventsPage(state, page);
    return {
      authoritative: cloneJson(plan.finalAuthoritative),
      transport: cloneJson(plan.finalTransport),
      presentation: cloneJson(state.presentation),
    };
  }

  function authoritativeFingerprint(state) {
    return stableJson(state.authoritative);
  }

  function settledProjectionFingerprint(authoritative) {
    return stableJson({
      appliedWorldStep: authoritative.appliedWorldStep,
      scenes: authoritative.scenes,
      actors: authoritative.actors,
      objects: authoritative.objects,
      publicExpressions: authoritative.publicExpressions,
    });
  }

  function createLiveRuntime(envelope, options = {}) {
    const session = validateLiveSessionEnvelope(envelope);
    const localPaused = options.localPaused === true;
    const mode = options.mode === "replay" ? "replay" : "live";
    const requestedIntent = options.pendingIntent ?? { kind: "wait" };
    const pendingIntent = session.available_intents.some(
      (intent) => jsonEqual(intent, requestedIntent),
    )
      ? cloneJson(requestedIntent)
      : session.available_intents[0]
        ? cloneJson(session.available_intents[0])
        : null;
    return {
      mode,
      phase:
        session.lifecycle_state === "ready"
          ? mode === "replay"
            ? "replay_loading"
            : localPaused
              ? "paused"
              : "ready"
          : session.lifecycle_state,
      sessionId: session.session_id,
      runId: session.run_id,
      playerActorId: session.player_actor_id,
      lifecycleState: session.lifecycle_state,
      persistenceMode: session.persistence_mode,
      stepIntervalMs: session.step_interval_ms,
      worldStep: session.world_step,
      headSequence: session.head_sequence,
      headEventId: session.head_event_id,
      stateHash: session.state_hash,
      availableIntents: cloneJson(session.available_intents),
      localPaused,
      pendingIntent,
      intentRevision:
        options.intentRevision === undefined
          ? 0
          : requireNonNegativeInteger(options.intentRevision, "intentRevision"),
      inFlightRequestId: null,
      replayAnchorSequence:
        options.replayAnchorSequence ?? session.head_sequence,
      replayAnchorWorldStep:
        options.replayAnchorWorldStep ?? session.world_step,
      replayAnchorStateHash:
        options.replayAnchorStateHash ?? session.state_hash,
      replayAnchorProjectionFingerprint:
        options.replayAnchorProjectionFingerprint ??
        settledProjectionFingerprint(createClientState(session.snapshot).authoritative),
      notice: options.notice ?? null,
      error: null,
    };
  }

  function attachLiveRuntime(clientState, envelope, options = {}) {
    const next = cloneJson(clientState);
    next.runtime = createLiveRuntime(envelope, options);
    next.transport.status = "caught_up";
    next.transport.cursorSequence = envelope.head_sequence;
    next.transport.availableHeadSequence = envelope.head_sequence;
    next.transport.availableHeadWorldStep = envelope.world_step;
    next.transport.availableHeadStateHash = envelope.state_hash;
    next.transport.hasMore = false;
    return next;
  }

  function withPendingLiveIntent(state, intent) {
    contract(state.runtime && state.runtime.mode === "live", "当前不是实时会话。", "not_live_mode");
    validateLiveIntent(intent);
    contract(
      state.runtime.availableIntents.some((available) => jsonEqual(available, intent)),
      "选择的玩家意图不在服务端 available_intents 中。",
      "unavailable_live_intent",
    );
    const next = cloneJson(state);
    next.runtime.pendingIntent = cloneJson(intent);
    next.runtime.intentRevision += 1;
    return next;
  }

  function withLocalLivePause(state, paused) {
    requireBoolean(paused, "paused");
    contract(state.runtime && state.runtime.mode === "live", "当前不是实时会话。", "not_live_mode");
    const next = cloneJson(state);
    next.runtime.localPaused = paused;
    const inFlightPhase = ["step_pending", "applying"].includes(next.runtime.phase);
    if (next.runtime.lifecycleState === "ready" && !inFlightPhase) {
      next.runtime.phase = paused ? "paused" : "ready";
    }
    return next;
  }

  function planLiveStepReceipt(state, rawReceipt, request) {
    contract(state.runtime && state.runtime.mode === "live", "当前不是实时会话。", "not_live_mode");
    validateLiveIntent(request.intent, "step_request.intent");
    requireString(request.requestId, "step_request.request_id");
    requireNonNegativeInteger(request.expectedWorldStep, "step_request.expected_world_step");
    const receipt = cloneJson(rawReceipt);
    requireExactKeys(receipt, LIVE_STEP_KEYS, "live_step");
    contract(
      receipt.schema_version === LIVE_STEP_SCHEMA_VERSION,
      `live_step.schema_version 必须是 ${LIVE_STEP_SCHEMA_VERSION}。`,
      "unknown_live_step_version",
    );
    requireSessionId(receipt.session_id, "live_step.session_id");
    requireString(receipt.run_id, "live_step.run_id");
    requireString(receipt.request_id, "live_step.request_id");
    requireNonNegativeInteger(receipt.expected_world_step, "live_step.expected_world_step");
    requireNonNegativeInteger(receipt.applied_world_step, "live_step.applied_world_step");
    validateLiveIntent(receipt.normalized_intent, "live_step.normalized_intent");
    requireNonNegativeInteger(receipt.from_head_sequence, "live_step.from_head_sequence");
    requireNonNegativeInteger(receipt.to_head_sequence, "live_step.to_head_sequence");
    requireString(receipt.state_hash, "live_step.state_hash");
    contract(receipt.session_id === state.runtime.sessionId, "live_step session 不匹配。", "session_mismatch");
    contract(receipt.run_id === state.runtime.runId, "live_step run 不匹配。", "run_mismatch");
    contract(receipt.request_id === request.requestId, "live_step request_id 不匹配。", "request_mismatch");
    contract(
      receipt.expected_world_step === request.expectedWorldStep &&
        receipt.expected_world_step === state.runtime.worldStep,
      "live_step expected_world_step 不匹配。",
      "expected_world_step_mismatch",
    );
    contract(
      receipt.applied_world_step === receipt.expected_world_step + 1,
      "成功 step 必须只推进一个 World Step。",
      "invalid_applied_world_step",
    );
    contract(jsonEqual(receipt.normalized_intent, request.intent), "服务端 normalized_intent 与请求不一致。", "intent_mismatch");
    contract(
      receipt.from_head_sequence === state.runtime.headSequence &&
        receipt.to_head_sequence >= receipt.from_head_sequence,
      "live_step head sequence 不连续。",
      "live_head_mismatch",
    );
    const session = validateLiveSessionEnvelope(receipt.session, "live_step.session");
    contract(
      session.session_id === receipt.session_id && session.run_id === receipt.run_id,
      "live_step.session 身份不一致。",
      "session_mismatch",
    );
    contract(
      session.world_step === receipt.applied_world_step &&
        session.head_sequence === receipt.to_head_sequence &&
        session.state_hash === receipt.state_hash,
      "live_step receipt 与 session head 不一致。",
      "live_head_mismatch",
    );
    const plan = planEventsPage(state, receipt.events_page);
    contract(
      receipt.events_page.head_sequence === receipt.to_head_sequence &&
        receipt.events_page.head_world_step === receipt.applied_world_step &&
        receipt.events_page.head_state_hash === receipt.state_hash,
      "live_step events_page 与 receipt head 不一致。",
      "live_head_mismatch",
    );
    const snapshotProjection = authoritativeFromSnapshot(session.snapshot);
    contract(
      settledProjectionFingerprint(plan.finalAuthoritative) ===
        settledProjectionFingerprint(snapshotProjection),
      "live_step events_page 应用结果与 session snapshot 不一致。",
      "live_projection_mismatch",
    );
    return { receipt, session, plan };
  }

  // @section:presentation_only_transitions

  function withSelectedScene(state, sceneId) {
    requireString(sceneId, "sceneId");
    contract(
      Object.hasOwn(state.authoritative.scenes.byId, sceneId),
      `未知 scene：${sceneId}。`,
      "unknown_selected_scene",
    );
    const next = cloneJson(state);
    next.presentation.selectedSceneId = sceneId;
    next.presentation.selectedEntityType = "scene";
    next.presentation.selectedEntityId = sceneId;
    return next;
  }

  function withSelectedEntity(state, entityType, entityId) {
    contract(
      INSPECTABLE_ENTITY_TYPES.has(entityType),
      `不支持检查实体类型：${entityType}。`,
      "unknown_inspector_entity_type",
    );
    requireString(entityId, "entityId");
    const collection = collectionForEntity(state.authoritative, entityType);
    contract(
      Object.hasOwn(collection.byId, entityId),
      `未知 ${entityType}：${entityId}。`,
      "unknown_inspector_entity",
    );
    const next = cloneJson(state);
    const entity = collection.byId[entityId];
    next.presentation.selectedEntityType = entityType;
    next.presentation.selectedEntityId = entityId;
    next.presentation.selectedSceneId =
      entityType === "scene" ? entityId : entity.current_scene_id;
    return next;
  }

  function withPlaying(state, playing) {
    requireBoolean(playing, "playing");
    const next = cloneJson(state);
    next.presentation.playing = playing;
    return next;
  }

  function withRate(state, rate) {
    const numeric = Number(rate);
    contract(ALLOWED_RATES.has(numeric), `不支持的播放速度：${rate}。`, "invalid_rate");
    const next = cloneJson(state);
    next.presentation.rate = numeric;
    return next;
  }

  function withCamera(state, camera) {
    contract(
      camera === "overview" || camera === "detail",
      `不支持的镜头：${camera}。`,
      "invalid_camera",
    );
    const next = cloneJson(state);
    next.presentation.camera = camera;
    return next;
  }

  function withViewMode(state, viewMode) {
    contract(
      PRESENTATION_VIEW_MODES.has(viewMode),
      `不支持的视图：${viewMode}。`,
      "invalid_view_mode",
    );
    const next = cloneJson(state);
    next.presentation.viewMode = viewMode;
    return next;
  }

  function snapshotRequestUrl(step = DEFAULT_START_STEP) {
    requireNonNegativeInteger(step, "step");
    return `/api/game/snapshot?step=${encodeURIComponent(String(step))}`;
  }

  function eventsRequestUrl(afterSequence, limit = DEFAULT_PAGE_LIMIT) {
    requireNonNegativeInteger(afterSequence, "afterSequence");
    requirePositiveInteger(limit, "limit");
    return `/api/game/events?after_sequence=${encodeURIComponent(
      String(afterSequence),
    )}&limit=${encodeURIComponent(String(limit))}`;
  }

  // @section:live_session_urls_and_storage

  function liveSessionsRequestUrl() {
    return "/api/live/sessions";
  }

  function liveSessionRequestUrl(sessionId) {
    requireSessionId(sessionId);
    return `/api/live/sessions/${encodeURIComponent(sessionId)}`;
  }

  function liveStepRequestUrl(sessionId) {
    return `${liveSessionRequestUrl(sessionId)}/steps`;
  }

  function liveSnapshotRequestUrl(sessionId, step = DEFAULT_START_STEP) {
    requireNonNegativeInteger(step, "step");
    return `${liveSessionRequestUrl(sessionId)}/snapshot?step=${encodeURIComponent(
      String(step),
    )}`;
  }

  function liveEventsRequestUrl(
    sessionId,
    afterSequence,
    limit = DEFAULT_PAGE_LIMIT,
  ) {
    requireNonNegativeInteger(afterSequence, "afterSequence");
    requirePositiveInteger(limit, "limit");
    return `${liveSessionRequestUrl(
      sessionId,
    )}/events?after_sequence=${encodeURIComponent(
      String(afterSequence),
    )}&limit=${encodeURIComponent(String(limit))}`;
  }

  function readLiveSessionReference(storageLike) {
    if (!storageLike || typeof storageLike.getItem !== "function") {
      return null;
    }
    let raw;
    try {
      raw = storageLike.getItem(LIVE_SESSION_STORAGE_KEY);
    } catch (_error) {
      return null;
    }
    if (raw === null) {
      return null;
    }
    try {
      return validateLiveSessionReference(JSON.parse(raw));
    } catch (_error) {
      try {
        storageLike.removeItem(LIVE_SESSION_STORAGE_KEY);
      } catch (_removeError) {
        // Storage may be unavailable; the invalid reference is ignored in memory.
      }
      return null;
    }
  }

  function writeLiveSessionReference(storageLike, sessionId) {
    if (!storageLike || typeof storageLike.setItem !== "function") {
      return false;
    }
    requireSessionId(sessionId);
    try {
      storageLike.setItem(
        LIVE_SESSION_STORAGE_KEY,
        JSON.stringify({
          schema_version: LIVE_SESSION_REFERENCE_VERSION,
          session_id: sessionId,
        }),
      );
      return true;
    } catch (_error) {
      return false;
    }
  }

  function clearLiveSessionReference(storageLike) {
    if (!storageLike || typeof storageLike.removeItem !== "function") {
      return;
    }
    try {
      storageLike.removeItem(LIVE_SESSION_STORAGE_KEY);
    } catch (_error) {
      // A disabled storage implementation is an explicit no-resume boundary.
    }
  }

  // @section:safe_fixed_scene_markup

  function escapeHtml(value) {
    return String(value)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  function labelForActor(authoritative, actorId) {
    if (actorId === null) {
      return "无";
    }
    const actor = authoritative.actors.byId[actorId];
    return actor ? `${actor.display_name} (${actorId})` : actorId;
  }

  function actionLabel(action) {
    if (action === null) {
      return "空闲";
    }
    for (const key of ["display_text", "operation", "kind", "status", "reason"]) {
      if (typeof action[key] === "string" && action[key]) {
        return action[key];
      }
    }
    return "已结算行动";
  }

  function bodyLabel(body) {
    return `压力 ${body.stress} · 携带容量 ${body.carry_capacity_u64}`;
  }

  function renderMovement(actor, authoritative) {
    if (actor.pending_move === null) {
      return `
        <div class="movement" data-testid="movement-${escapeHtml(actor.actor_id)}">
          <span class="actor-meta">无进行中的移动</span>
        </div>
      `;
    }
    const pending = actor.pending_move;
    const fromName =
      authoritative.scenes.byId[pending.from_scene_id]?.display_name ??
      pending.from_scene_id;
    const toName =
      authoritative.scenes.byId[pending.to_scene_id]?.display_name ?? pending.to_scene_id;
    return `
      <div class="movement" data-testid="movement-${escapeHtml(actor.actor_id)}">
        <strong>移动进度</strong>
        <p class="actor-meta">${escapeHtml(fromName)} → ${escapeHtml(toName)}</p>
        <progress
          value="${pending.progress_work_u64}"
          max="${pending.required_work_u64}"
          aria-label="${escapeHtml(
            `${actor.display_name} 从 ${fromName} 前往 ${toName} 的移动进度`,
          )}"
        ></progress>
        <span class="movement-value">${pending.progress_work_u64} / ${
          pending.required_work_u64
        }</span>
        <span class="actor-meta">最后推进：世界步 ${
          pending.last_progress_world_step
        }</span>
      </div>
    `;
  }

  function renderActorCard(actor, authoritative) {
    return `
      <article class="actor-card" data-actor-id="${escapeHtml(actor.actor_id)}">
        <h3>${escapeHtml(actor.display_name)}</h3>
        <p class="actor-meta">
          <code>${escapeHtml(actor.actor_id)}</code> · ${escapeHtml(actor.stage)} ·
          ${actor.alive ? "存活" : "非存活"}
        </p>
        <p>${escapeHtml(bodyLabel(actor.body))}</p>
        <span class="action-badge" data-testid="action-${escapeHtml(actor.actor_id)}">
          ${escapeHtml(actionLabel(actor.current_action))}
        </span>
        ${renderMovement(actor, authoritative)}
      </article>
    `;
  }

  function renderObjectCard(objectRecord, authoritative) {
    const container =
      objectRecord.container_object_id === null
        ? "无"
        : `${
            authoritative.objects.byId[objectRecord.container_object_id]?.display_name ??
            objectRecord.container_object_id
          } (${objectRecord.container_object_id})`;
    const openness =
      objectRecord.open === null ? "不适用" : objectRecord.open ? "开启" : "关闭";
    const locking =
      objectRecord.locked === null ? "不适用" : objectRecord.locked ? "上锁" : "未上锁";
    return `
      <article class="object-card" data-object-id="${escapeHtml(objectRecord.object_id)}">
        <h3>${escapeHtml(objectRecord.display_name)}</h3>
        <p class="object-meta">
          <code>${escapeHtml(objectRecord.object_id)}</code> ·
          ${escapeHtml(objectRecord.object_kind)}
        </p>
        <p>持有者：${escapeHtml(
          labelForActor(authoritative, objectRecord.holder_actor_id),
        )}</p>
        <p>保管者：${escapeHtml(
          labelForActor(authoritative, objectRecord.custodian_actor_id),
        )}</p>
        <p>容器：${escapeHtml(container)}</p>
        <p class="object-meta">开合：${openness} · 锁定：${locking}</p>
      </article>
    `;
  }

  function renderExpression(expression, authoritative) {
    const sender = labelForActor(authoritative, expression.sender_actor_id);
    const recipient =
      expression.recipient_actor_id === null
        ? "场景公开"
        : labelForActor(authoritative, expression.recipient_actor_id);
    const emoji = `<span class="emoji" aria-hidden="true">${escapeHtml(
      expression.emoji,
    )}</span>`;
    const hint = `<p class="server-hint">服务端情绪提示：${escapeHtml(
      expression.emotion_hint,
    )}</p>`;
    const hiddenEmojiLabel = `<span class="visually-hidden">服务端 emoji 提示：${escapeHtml(
      expression.emotion_hint,
    )}</span>`;
    return `
      <article
        class="dialogue-card"
        data-expression-id="${escapeHtml(expression.expression_id)}"
      >
        <h3>${emoji}${escapeHtml(sender)}</h3>
        ${hiddenEmojiLabel}
        <p class="dialogue-text">“${escapeHtml(expression.display_text)}”</p>
        <p class="server-hint">
          ${escapeHtml(expression.speech_act)} · ${escapeHtml(
            expression.physical_form,
          )} · ${escapeHtml(recipient)}
        </p>
        ${hint}
        <p class="server-hint">
          世界步 ${expression.world_step} · 有效至 ${expression.expires_world_step}
        </p>
      </article>
    `;
  }

  function renderEventCard(event, latest) {
    const actorLabel =
      event.actor && typeof event.actor.display_name === "string"
        ? event.actor.display_name
        : event.actor_id ?? "世界";
    const sceneLabel =
      event.scene && typeof event.scene.display_name === "string"
        ? event.scene.display_name
        : event.scene_id ?? "全局";
    return `
      <li>
        <article
          class="event-card"
          data-event-id="${escapeHtml(event.event_id)}"
          data-latest="${latest ? "true" : "false"}"
        >
          <p class="event-meta">
            #${event.sequence} · 世界步 ${event.world_step} ·
            ${escapeHtml(event.phase)}
          </p>
          <p><strong>${escapeHtml(event.kind)}</strong></p>
          <p>${escapeHtml(event.payload.reason ?? "未提供公开原因")}</p>
          <p class="event-meta">${escapeHtml(actorLabel)} · ${escapeHtml(sceneLabel)}</p>
        </article>
      </li>
    `;
  }

  function renderExit(exit, authoritative) {
    const target = authoritative.scenes.byId[exit.to_scene_id];
    const label = target?.display_name ?? exit.to_scene_id;
    return `
      <li>
        <button
          type="button"
          data-action="select-scene"
          data-scene-id="${escapeHtml(exit.to_scene_id)}"
          data-focus-key="exit-${escapeHtml(exit.to_scene_id)}"
        >
          出口：${escapeHtml(label)} · ${escapeHtml(exit.exit_kind)} ·
          ${exit.required_work_u64} work
        </button>
      </li>
    `;
  }

  function renderTechnicalMarkup(state) {
    if (!state || !state.authoritative) {
      return `
        <section class="loading-card" aria-live="polite">
          <h2>正在读取权威快照</h2>
          <p>随后将按 sequence 分页播放已结算事件。</p>
        </section>
      `;
    }
    if (state.transport.error !== null) {
      return `
        <section class="error-card" role="alert" data-testid="fatal-error">
          <p class="section-kicker">播放已安全停止</p>
          <h2>只读投影未通过校验</h2>
          <p>${escapeHtml(state.transport.error.message)}</p>
          <button
            type="button"
            data-action="replay"
            data-focus-key="replay-error"
          >重新读取 snapshot</button>
        </section>
      `;
    }

    const authoritative = state.authoritative;
    const selectedScene =
      authoritative.scenes.byId[state.presentation.selectedSceneId];
    contract(Boolean(selectedScene), "presentation.selectedSceneId 不存在。");
    const actors = selectedScene.occupant_actor_ids.map(
      (actorId) => authoritative.actors.byId[actorId],
    );
    const objects = selectedScene.object_ids.map(
      (objectId) => authoritative.objects.byId[objectId],
    );
    const expressions = authoritative.publicExpressions.order
      .map((expressionId) => authoritative.publicExpressions.byId[expressionId])
      .filter((expression) => expression.current_scene_id === selectedScene.scene_id);
    const events = authoritative.appliedEvents.slice(-30);
    const statusLabel = {
      ready: "准备读取事件",
      fetching: "正在读取事件页",
      playing: "正在播放已验证事件",
      caught_up: "已播放至当前可用事件",
      error: "播放已停止",
    }[state.transport.status] ?? state.transport.status;
    const parentName =
      selectedScene.parent_scene_id === null
        ? "无"
        : authoritative.scenes.byId[selectedScene.parent_scene_id]?.display_name ??
          selectedScene.parent_scene_id;
    const sceneType = selectedScene.scene_type === "route" ? "路线场景" : "常驻场景";

    const tabs = authoritative.scenes.order
      .map((sceneId) => {
        const scene = authoritative.scenes.byId[sceneId];
        const selected = sceneId === selectedScene.scene_id;
        return `
          <button
            type="button"
            role="tab"
            class="scene-tab"
            aria-selected="${selected ? "true" : "false"}"
            aria-controls="selected-scene-panel"
            data-action="select-scene"
            data-scene-id="${escapeHtml(sceneId)}"
            data-focus-key="scene-${escapeHtml(sceneId)}"
          >
            ${escapeHtml(scene.display_name)}
            <small>${scene.scene_type === "route" ? "路线" : "常驻"}</small>
          </button>
        `;
      })
      .join("");

    return `
      <section class="playback-bar" aria-label="回放控制">
        <div class="playback-status">
          <p class="section-kicker">只读播放状态</p>
          <p
            class="status-line"
            role="status"
            aria-live="polite"
            data-testid="transport-status"
          >
            <strong>${escapeHtml(statusLabel)}</strong> ·
            sequence ${authoritative.appliedSequence} ·
            世界步 ${authoritative.appliedWorldStep}
          </p>
          <p class="status-line">
            run <code>${escapeHtml(authoritative.runId)}</code>
          </p>
        </div>
        <div class="control-group">
          <button
            type="button"
            data-action="toggle-play"
            data-focus-key="toggle-play"
            aria-pressed="${state.presentation.playing ? "true" : "false"}"
          >
            ${state.presentation.playing ? "暂停播放" : "继续播放"}
          </button>
          <button type="button" data-action="replay" data-focus-key="replay">
            从 snapshot 重播
          </button>
          <button
            type="button"
            data-action="toggle-camera"
            data-focus-key="camera"
            aria-pressed="${state.presentation.camera === "detail" ? "true" : "false"}"
          >
            镜头：${state.presentation.camera === "detail" ? "细节" : "全景"}
          </button>
          <label>
            播放速度
            <select data-action="rate" data-focus-key="rate">
              ${[0.5, 1, 2, 4]
                .map(
                  (rate) =>
                    `<option value="${rate}" ${
                      state.presentation.rate === rate ? "selected" : ""
                    }>${rate}×</option>`,
                )
                .join("")}
            </select>
          </label>
        </div>
      </section>

      <nav class="scene-nav" aria-label="场景选择">
        <p class="section-kicker">场景只读视口</p>
        <div class="scene-tabs" role="tablist" aria-label="可用场景">
          ${tabs}
        </div>
      </nav>

      <div class="workspace">
        <div class="main-stack">
          <section
            id="selected-scene-panel"
            class="panel"
            role="tabpanel"
            aria-labelledby="scene-title"
          >
            <div class="scene-heading">
              <div>
                <p class="section-kicker">当前镜头 · 非世界位置</p>
                <h2 id="scene-title">${escapeHtml(selectedScene.display_name)}</h2>
                <p class="actor-meta">
                  <code>${escapeHtml(selectedScene.scene_id)}</code> ·
                  父场景 ${escapeHtml(parentName)}
                </p>
              </div>
              <span class="scene-type">${sceneType}</span>
            </div>

            <ul class="exit-list" aria-label="已结算场景出口">
              ${
                selectedScene.exits.length > 0
                  ? selectedScene.exits
                      .map((exit) => renderExit(exit, authoritative))
                      .join("")
                  : '<li class="empty-state">没有公开出口</li>'
              }
            </ul>

            <div
              class="scene-stage"
              data-camera="${escapeHtml(state.presentation.camera)}"
              data-testid="scene-stage"
            >
              ${
                actors.length > 0
                  ? actors
                      .map((actor) => renderActorCard(actor, authoritative))
                      .join("")
                  : '<p class="empty-state">该场景没有存活居民</p>'
              }
            </div>
          </section>

          <section class="panel" aria-labelledby="objects-title">
            <p class="section-kicker">权威物品状态</p>
            <h2 id="objects-title">场景物品</h2>
            <div class="stack-list" data-testid="object-list">
              ${
                objects.length > 0
                  ? objects
                      .map((objectRecord) =>
                        renderObjectCard(objectRecord, authoritative),
                      )
                      .join("")
                  : '<p class="empty-state">该场景没有物品</p>'
              }
            </div>
          </section>
        </div>

        <aside class="side-stack" aria-label="表达与事件">
          <section class="panel" aria-labelledby="dialogue-title">
            <p class="section-kicker">公开表达</p>
            <h2 id="dialogue-title">对话与提示</h2>
            <div class="stack-list" data-testid="expression-list">
              ${
                expressions.length > 0
                  ? expressions
                      .map((expression) =>
                        renderExpression(expression, authoritative),
                      )
                      .join("")
                  : '<p class="empty-state">当前没有公开表达</p>'
              }
            </div>
          </section>

          <section class="panel" aria-labelledby="events-title">
            <p class="section-kicker">Settled journal projection</p>
            <h2 id="events-title">已播放事件</h2>
            <ol class="stack-list event-log" data-testid="event-log">
              ${
                events.length > 0
                  ? events
                      .map((event, index) =>
                        renderEventCard(event, index === events.length - 1),
                      )
                      .join("")
                  : '<li class="empty-state">snapshot 之后尚未播放事件</li>'
              }
            </ol>
            <div class="hash-box">
              <p>
                <span class="meta-label">Snapshot anchor hash</span><br>
                <code>${escapeHtml(authoritative.anchorStateHash)}</code>
              </p>
              <p>
                <span class="meta-label">Server available-head hash</span><br>
                <code>${escapeHtml(state.transport.availableHeadStateHash)}</code>
              </p>
              <p class="server-hint">
                客户端不重算、覆盖或冒充核心 state hash。
              </p>
            </div>
          </section>
        </aside>
      </div>
    `;
  }

  // @section:world_presentation_manifest_and_graph

  const WORLD_PRESENTATION = Object.freeze({
    schema_version: "mcsk-world-presentation-v1",
    scenes: Object.freeze({
      settlement: { displayName: "石坳镇", description: "山谷聚落与三条道路的交会处。", icon: "🏘", biome: "town", worldPlace: "stone-hollow", x: 44, y: 50, scale: 1.08 },
      field: { displayName: "北坡农田", description: "位于镇北，连接聚落与河湾的耕作地点。", icon: "🌾", biome: "field", worldPlace: "north-field", x: 19, y: 27, scale: 0.92 },
      mine: { displayName: "板岩矿场", description: "矿门、红色警示柱与警铃所在的矿场入口。", icon: "⛏", biome: "mine", worldPlace: "slate-mine", x: 75, y: 27, scale: 1.04 },
      river: { displayName: "河湾", description: "连接北坡农田与南方商站的河畔地点。", icon: "≈", biome: "river", worldPlace: "river-bend", x: 17, y: 73, scale: 0.88 },
      outpost: { displayName: "南方商站", description: "聚落南侧、靠近河湾的外部接驳点。", icon: "⛺", biome: "outpost", worldPlace: "south-outpost", x: 76, y: 74, scale: 0.94 },
      "space:cedar-house": { displayName: "雪松屋内", description: "石坳镇中的室内空间，经雪松屋门进出。", icon: "⌂", biome: "house", worldPlace: "cedar-house", x: 48, y: 70, scale: 0.72 },
      "space:mine-chamber": { displayName: "已采掘矿室", description: "板岩矿场内部，经木制矿门进出。", icon: "▰", biome: "mine", worldPlace: "mine-chamber", x: 87, y: 39, scale: 0.72 },
    }),
    actors: Object.freeze({
      p000: { displayName: "艾拉", descriptor: "雪松屋里的孩子" },
      p001: { displayName: "托比", descriptor: "镇中少年" },
      p002: { displayName: "诺恩", descriptor: "镇中居民" },
      p003: { displayName: "伊莱", descriptor: "来访者" },
      p004: { displayName: "罗克", descriptor: "矿门附近的居民" },
      p005: { displayName: "米拉", descriptor: "警示信号学习者" },
      p006: { displayName: "萨姆", descriptor: "镇中居民" },
      p007: { displayName: "玛拉", descriptor: "雪松屋与箱柜保管者" },
    }),
    objects: Object.freeze({
      "object:travelling-bag": { displayName: "防水旅行袋", icon: "▣" },
      "object:carved-keepsake": { displayName: "雕刻小纪念物", icon: "◆" },
      "object:cedar-door": { displayName: "雪松屋门", icon: "▥" },
      "object:cedar-key": { displayName: "铁制屋门钥匙", icon: "⚿" },
      "object:cedar-chest": { displayName: "雪松储物箱", icon: "▤" },
      "object:stored-lantern": { displayName: "黄铜提灯", icon: "◉" },
      "object:entry-record": { displayName: "风化的进门记录", icon: "▧" },
      "object:response-record": { displayName: "木炭回应标记", icon: "▧" },
      "object:keepsake-response-record": { displayName: "手写保管便笺", icon: "▧" },
      "object:mine-gate": { displayName: "木制矿门", icon: "▥" },
      "object:mine-warning-mark": { displayName: "红刻警示柱", icon: "!" },
      "object:mine-bell": { displayName: "矿门警铃", icon: "◒" },
    }),
  });

  const MINE_SCENE_IDS = Object.freeze(Object.keys(WORLD_PRESENTATION.scenes));

  function scenePresentation(scene, index, total) {
    const configured = WORLD_PRESENTATION.scenes[scene.scene_id];
    if (configured) {
      return configured;
    }
    if (total === 3) {
      return { displayName: scene.display_name, description: "服务端公开场景。", icon: "•", biome: scene.scene_type, worldPlace: `generic-${index + 1}`, x: [18, 50, 82][index], y: 52, scale: 1 };
    }
    const angle = -Math.PI / 2 + (Math.PI * 2 * index) / Math.max(total, 1);
    return { displayName: scene.display_name, description: "服务端公开场景。", icon: "•", biome: scene.scene_type, worldPlace: `generic-${index + 1}`, x: 50 + Math.cos(angle) * 34, y: 50 + Math.sin(angle) * 34, scale: scene.parent_scene_id === null ? 1 : 0.76 };
  }

  function friendlySceneName(authoritative, sceneId) {
    const scene = authoritative.scenes.byId[sceneId];
    return WORLD_PRESENTATION.scenes[sceneId]?.displayName ?? scene?.display_name ?? sceneId;
  }

  function actorPresentation(actor) {
    const configured = /^Resident \d+$/.test(actor.display_name)
      ? WORLD_PRESENTATION.actors[actor.actor_id]
      : null;
    return configured ?? {
      displayName: actor.display_name,
      descriptor: "居民",
    };
  }

  function friendlyActorName(authoritative, actorId) {
    if (actorId === null) {
      return "无";
    }
    const actor = authoritative.actors.byId[actorId];
    return actor ? actorPresentation(actor).displayName : actorId;
  }

  function objectPresentation(objectRecord) {
    return WORLD_PRESENTATION.objects[objectRecord.object_id] ?? {
      displayName: objectRecord.display_name,
      icon: "◆",
    };
  }

  function friendlyObjectName(authoritative, objectId) {
    const objectRecord = authoritative.objects.byId[objectId];
    return objectRecord ? objectPresentation(objectRecord).displayName : objectId;
  }

  function expressionDisplayText(expression) {
    const translations = {
      "The mine bell rings: wait by the red warning post before entering.": "矿门警铃响起：进入前，请在红色警示柱旁等待。",
      "I heard the warning. I will wait outside the mine gate.": "我听见警告了。我会在矿门外等待。",
      "Food is needed here.": "这里需要食物。",
    };
    return translations[expression.display_text] ?? expression.display_text;
  }

  function graphPresentation(authoritative) {
    const positions = {};
    authoritative.scenes.order.forEach((sceneId, index) => {
      positions[sceneId] = scenePresentation(
        authoritative.scenes.byId[sceneId],
        index,
        authoritative.scenes.order.length,
      );
    });
    return {
      kind: MINE_SCENE_IDS.every((sceneId) => Object.hasOwn(authoritative.scenes.byId, sceneId))
        ? "mine"
        : "generic",
      positions,
    };
  }

  function renderRoadNetwork(authoritative, positions) {
    const seen = new Set();
    const lines = [];
    authoritative.scenes.order.forEach((fromSceneId) => {
      const scene = authoritative.scenes.byId[fromSceneId];
      scene.exits.forEach((exit) => {
        if (!Object.hasOwn(positions, exit.to_scene_id)) {
          return;
        }
        const pair = [fromSceneId, exit.to_scene_id].sort();
        const key = `${exit.exit_kind}:${pair[0]}:${pair[1]}`;
        if (seen.has(key)) {
          return;
        }
        seen.add(key);
        const from = positions[fromSceneId];
        const to = positions[exit.to_scene_id];
        const label = `${friendlySceneName(authoritative, fromSceneId)}至${friendlySceneName(authoritative, exit.to_scene_id)}${exit.exit_kind === "portal" ? "门道" : "道路"}`;
        lines.push(`
          <line class="world-edge ${exit.exit_kind === "portal" ? "portal-edge" : "movement-edge"}"
            x1="${from.x}" y1="${from.y}" x2="${to.x}" y2="${to.y}"
            data-exit-kind="${escapeHtml(exit.exit_kind)}"
            data-from-scene="${escapeHtml(fromSceneId)}"
            data-to-scene="${escapeHtml(exit.to_scene_id)}"><title>${escapeHtml(label)}</title></line>`);
      });
    });
    return `<svg class="road-network" viewBox="0 0 100 100" preserveAspectRatio="none" aria-label="由场景出口生成的道路拓扑">${lines.join("")}</svg>`;
  }

  // @section:semantic_mine_world_markup

  function actorInitial(actor) {
    const displayName = actorPresentation(actor).displayName.trim();
    return displayName ? Array.from(displayName)[0] : "·";
  }

  function latestExpressionForScene(authoritative, sceneId, actorId = null) {
    const matches = authoritative.publicExpressions.order
      .map((expressionId) => authoritative.publicExpressions.byId[expressionId])
      .filter((expression) => expression.current_scene_id === sceneId && (actorId === null || expression.sender_actor_id === actorId));
    return matches.length > 0 ? matches[matches.length - 1] : null;
  }

  function expressionForEvent(authoritative, eventId) {
    return authoritative.publicExpressions.order
      .map((expressionId) => authoritative.publicExpressions.byId[expressionId])
      .find((expression) => expression.event_id === eventId) ?? null;
  }

  function storyExpressionTitle(authoritative, expression) {
    const sender = expression.sender_actor_id === null
      ? "世界"
      : friendlyActorName(authoritative, expression.sender_actor_id);
    const displayText = `“${expressionDisplayText(expression)}”`;
    if (expression.physical_form === "ring-threshold-bell") {
      return `${sender}在${friendlySceneName(authoritative, expression.current_scene_id)}发出警铃信号：${displayText}`;
    }
    if (expression.physical_form.startsWith("spoken-threshold-ack")) {
      return `${sender}回应：${displayText}`;
    }
    if (expression.physical_form.startsWith("spoken-")) {
      return `${sender}说：${displayText}`;
    }
    return `${sender}公开表达：${displayText}`;
  }

  function objectsForActor(authoritative, actorId) {
    return authoritative.objects.order
      .map((objectId) => authoritative.objects.byId[objectId])
      .filter((objectRecord) => objectRecord.holder_actor_id === actorId);
  }

  function representativeStoryEvent(events) {
    for (let index = events.length - 1; index >= 0; index -= 1) {
      if (events[index].payload.changes.length > 0) {
        return events[index];
      }
    }
    return events.at(-1) ?? null;
  }

  function storyReasonText(reason) {
    const presentations = {
      "physical-preconditions-met": "现场条件允许，这项公开行动已经完成。",
      "movement-progress-commitment-met": "沿当前相邻道路投入的移动工作量达到本步承诺。",
    };
    return reason === null
      ? "这是一件已经结算的公开事实。"
      : presentations[reason] ?? reason;
  }

  function storyBeatForEvent(authoritative, event) {
    if (event === null) {
      return { worldStep: authoritative.appliedWorldStep, kicker: "序章", title: "石坳镇与周边地区已经就位。", detail: "地图只呈现服务端快照中的地点、人物与物件；中文名称和位置属于展示层。" };
    }
    const actor = event.actor_id ? friendlyActorName(authoritative, event.actor_id) : "世界";
    const scene = event.scene_id ? friendlySceneName(authoritative, event.scene_id) : "整个地区";
    const expression = expressionForEvent(authoritative, event.event_id);
    const changedObject = event.payload.changes.find((item) => item.entity_type === "object");
    let title = `${actor}在${scene}完成了一次公开行动。`;
    if (expression !== null) {
      title = storyExpressionTitle(authoritative, expression);
    } else if (event.kind.includes("move_progress")) {
      title = `${actor}正在沿相邻道路前进。`;
    } else if (event.kind.includes("move_pause")) {
      title = `${actor}暂停移动，处理眼前的公开行动。`;
    } else if (event.kind === "actor_moved" || event.kind.includes("arriv")) {
      title = `${actor}抵达${scene}。`;
    } else if (event.kind.includes("object") && event.kind.includes("pick")) {
      title = `${actor}拿起了${changedObject ? friendlyObjectName(authoritative, changedObject.entity_id) : "身边的物件"}。`;
    } else if (event.kind.includes("time") || event.kind.includes("step")) {
      title = "世界向前推进了一步。";
    }
    return {
      worldStep: event.world_step,
      kicker: `世界步 ${event.world_step} · 公开事件 ${event.sequence}`,
      title,
      detail: storyReasonText(event.payload.reason),
    };
  }

  function storyBeats(authoritative) {
    const grouped = new Map();
    authoritative.appliedEvents.forEach((event) => {
      const group = grouped.get(event.world_step) ?? [];
      group.push(event);
      grouped.set(event.world_step, group);
    });
    const beats = [...grouped.entries()].map(([worldStep, events]) => {
      const visibleEvents = events.filter((event) => {
        if (
          event.kind === "actor_moved" ||
          event.kind.includes("move_progress") ||
          event.kind.includes("move_pause") ||
          expressionForEvent(authoritative, event.event_id) !== null
        ) {
          return true;
        }
        return event.payload.changes.some(
          (change) => change.entity_type === "object",
        );
      });
      const selectedEvents = visibleEvents.length > 0
        ? visibleEvents
        : [representativeStoryEvent(events)].filter(Boolean);
      const parts = selectedEvents.map((event) => storyBeatForEvent(authoritative, event));
      const titles = [...new Set(parts.map((part) => part.title))];
      const details = [...new Set(parts.map((part) => part.detail))];
      const joinedTitle = titles
        .map((title) => title.replace(/[。；]+$/u, ""))
        .join("；");
      const combinedTitle = titles.length > 1
        ? /[。！？…”」』]$/u.test(joinedTitle)
          ? joinedTitle
          : `${joinedTitle}。`
        : titles[0];
      return {
        worldStep,
        kicker: `世界步 ${worldStep} · ${titles.length} 个可见变化`,
        title: combinedTitle,
        detail: details.join("；"),
      };
    });
    return beats.length > 0 ? beats.slice(-8) : [storyBeatForEvent(authoritative, null)];
  }

  function worldActionLabel(actor, authoritative) {
    if (actor.pending_move !== null) {
      return `前往${friendlySceneName(authoritative, actor.pending_move.to_scene_id)}`;
    }
    if (actor.current_action === null) {
      return "此刻没有公开行动";
    }
    const operations = { move: "移动", remain: "留在原地", emit_signal: "发出公开信号", speak: "公开表达", pick_up_object: "拿取物件" };
    return operations[actor.current_action.operation] ?? actionLabel(actor.current_action);
  }

  function renderMapObject(objectRecord, className) {
    const presentation = objectPresentation(objectRecord);
    return `<button type="button" class="${className} entity-token map-object"
      data-action="inspect-entity" data-entity-type="object"
      data-entity-id="${escapeHtml(objectRecord.object_id)}"
      data-object-id="${escapeHtml(objectRecord.object_id)}"
      data-focus-key="object-${escapeHtml(objectRecord.object_id)}"
      aria-label="查看${escapeHtml(presentation.displayName)}；服务端名称${escapeHtml(objectRecord.display_name)}">
      <span aria-hidden="true">${escapeHtml(presentation.icon)}</span> ${escapeHtml(presentation.displayName)}</button>`;
  }

  function renderContainedItems(authoritative, containerObjectId) {
    const contained = authoritative.objects.order
      .map((objectId) => authoritative.objects.byId[objectId])
      .filter((objectRecord) => objectRecord.container_object_id === containerObjectId);
    if (contained.length === 0) {
      return "";
    }
    return `<span class="contained-items" data-container-object-id="${escapeHtml(containerObjectId)}"><span class="contained-label">内含</span>${contained.map((objectRecord) => renderMapObject(objectRecord, "contained-object")).join("")}</span>`;
  }

  function renderWorldActor(actor, authoritative, sceneId) {
    const presentation = actorPresentation(actor);
    const expression = latestExpressionForScene(authoritative, sceneId, actor.actor_id);
    const carried = objectsForActor(authoritative, actor.actor_id).filter(
      (objectRecord) => objectRecord.container_object_id === null,
    );
    const pending = actor.pending_move;
    const movement = pending === null ? "" : `<div class="movement-mini"><progress value="${pending.progress_work_u64}" max="${pending.required_work_u64}" aria-label="${escapeHtml(`${presentation.displayName} 的移动进度`)}"></progress>${pending.progress_work_u64} / ${pending.required_work_u64}</div>`;
    return `
      <article class="world-actor entity-token" data-actor-id="${escapeHtml(actor.actor_id)}" data-moving="${pending === null ? "false" : "true"}">
        ${expression === null ? "" : `<p class="actor-bubble"><span aria-hidden="true">${escapeHtml(expression.emoji)}</span> ${escapeHtml(expressionDisplayText(expression))}</p>`}
        <button type="button" class="actor-token-button" data-action="inspect-entity"
          data-entity-type="actor" data-entity-id="${escapeHtml(actor.actor_id)}"
          data-focus-key="actor-${escapeHtml(actor.actor_id)}" aria-label="查看${escapeHtml(presentation.displayName)}">
          <span class="actor-token" aria-hidden="true">${escapeHtml(actorInitial(actor))}</span>
          <strong class="actor-name">${escapeHtml(presentation.displayName)}</strong>
          <span class="actor-role">${escapeHtml(presentation.descriptor)}</span>
          <span class="actor-action">${escapeHtml(worldActionLabel(actor, authoritative))}</span>
          ${movement}
        </button>
        <span class="carried-items">${carried.map((objectRecord) => `<span class="carried-object-group">${renderMapObject(objectRecord, "carried-object")}${renderContainedItems(authoritative, objectRecord.object_id)}</span>`).join("")}</span>
      </article>`;
  }

  function renderWorldScene(scene, index, state, position) {
    const authoritative = state.authoritative;
    const actors = scene.occupant_actor_ids.map((actorId) => authoritative.actors.byId[actorId]);
    const looseObjects = authoritative.objects.order
      .map((objectId) => authoritative.objects.byId[objectId])
      .filter((objectRecord) => objectRecord.current_scene_id === scene.scene_id && objectRecord.holder_actor_id === null && objectRecord.container_object_id === null);
    const selected = state.presentation.selectedSceneId === scene.scene_id;
    const parent = scene.parent_scene_id ?? "";
    return `
      <section class="place-node scene-position-${index + 1}${scene.parent_scene_id === null ? "" : " interior-node"}"
        data-kind="${escapeHtml(scene.scene_type)}" data-world-place="${escapeHtml(position.worldPlace)}"
        data-biome="${escapeHtml(position.biome)}" data-scene-id="${escapeHtml(scene.scene_id)}"
        data-parent-scene="${escapeHtml(parent)}" data-selected="${selected}"
        aria-labelledby="world-scene-title-${escapeHtml(scene.scene_id)}">
        <button type="button" class="place-label" data-action="inspect-entity"
          data-entity-type="scene" data-entity-id="${escapeHtml(scene.scene_id)}"
          data-scene-id="${escapeHtml(scene.scene_id)}" data-focus-key="world-scene-${escapeHtml(scene.scene_id)}"
          aria-label="查看${escapeHtml(position.displayName)}；服务端场景${escapeHtml(scene.display_name)}">
          <span class="place-icon" aria-hidden="true">${escapeHtml(position.icon)}</span>
          <span><span class="place-type">${scene.parent_scene_id !== null ? "内部空间" : scene.scene_type === "route" ? "途径" : "地点"}</span>
          <strong id="world-scene-title-${escapeHtml(scene.scene_id)}">${escapeHtml(position.displayName)}</strong>
          <small class="source-name">${escapeHtml(scene.display_name)}</small></span>
          <span class="resident-count">${actors.length} 人</span>
        </button>
        <span class="place-ground">
          ${actors.length > 0 ? actors.map((actor) => renderWorldActor(actor, authoritative, scene.scene_id)).join("") : '<span class="empty-place">此刻无人停留</span>'}
          ${looseObjects.map((objectRecord) => `<span class="ground-object-group">${renderMapObject(objectRecord, "ground-object")}${renderContainedItems(authoritative, objectRecord.object_id)}</span>`).join("")}
        </span>
      </section>`;
  }

  function entityInspectButton(type, id, label, meta = "") {
    return `<button type="button" class="inspector-card" data-action="inspect-entity"
      data-entity-type="${escapeHtml(type)}" data-entity-id="${escapeHtml(id)}"
      data-focus-key="inspect-${escapeHtml(type)}-${escapeHtml(id)}"><strong>${escapeHtml(label)}</strong>${meta ? `<small>${escapeHtml(meta)}</small>` : ""}</button>`;
  }

  function renderSceneInspector(scene, authoritative) {
    const presentation = WORLD_PRESENTATION.scenes[scene.scene_id] ?? scenePresentation(scene, 0, 1);
    const parent = scene.parent_scene_id === null ? "地表地点" : `位于${friendlySceneName(authoritative, scene.parent_scene_id)}内部`;
    return `<div class="inspector-heading"><span class="inspector-icon" aria-hidden="true">${escapeHtml(presentation.icon)}</span><div><span class="presentation-badge">展示别名</span><h2>${escapeHtml(presentation.displayName)}</h2><p>${escapeHtml(scene.display_name)} · <code>${escapeHtml(scene.scene_id)}</code></p></div></div>
      <p>${escapeHtml(presentation.description)}</p>
      <dl class="inspector-facts"><div><dt>空间关系</dt><dd>${escapeHtml(parent)}</dd></div><div><dt>当前居民</dt><dd>${scene.occupant_actor_ids.length}</dd></div><div><dt>当前物件</dt><dd>${scene.object_ids.length}</dd></div></dl>
      <h3>可达地点</h3><div class="inspector-entity-list">${scene.exits.length ? scene.exits.map((exit) => entityInspectButton("scene", exit.to_scene_id, friendlySceneName(authoritative, exit.to_scene_id), exit.exit_kind === "portal" ? "门道" : `${exit.required_work_u64} 移动工作量`)).join("") : '<p class="empty-state">没有公开出口</p>'}</div>
      <h3>此刻在这里</h3><div class="inspector-entity-list">${scene.occupant_actor_ids.map((actorId) => entityInspectButton("actor", actorId, friendlyActorName(authoritative, actorId), authoritative.actors.byId[actorId].display_name)).join("") || '<p class="empty-state">没有存活居民</p>'}</div>
      <h3>场景物件</h3><div class="inspector-entity-list">${scene.object_ids.map((objectId) => entityInspectButton("object", objectId, friendlyObjectName(authoritative, objectId), authoritative.objects.byId[objectId].object_kind)).join("") || '<p class="empty-state">没有物件</p>'}</div>`;
  }

  function renderActorInspector(actor, authoritative) {
    const presentation = actorPresentation(actor);
    const carried = objectsForActor(authoritative, actor.actor_id);
    const move = actor.pending_move === null ? "没有进行中的移动" : `${friendlySceneName(authoritative, actor.pending_move.from_scene_id)} → ${friendlySceneName(authoritative, actor.pending_move.to_scene_id)}，${actor.pending_move.progress_work_u64}/${actor.pending_move.required_work_u64}`;
    return `<div class="inspector-heading"><span class="actor-token" aria-hidden="true">${escapeHtml(actorInitial(actor))}</span><div><span class="presentation-badge">展示称谓</span><h2>${escapeHtml(presentation.displayName)}</h2><p>${escapeHtml(actor.display_name)} · <code>${escapeHtml(actor.actor_id)}</code></p></div></div>
      <p>${escapeHtml(presentation.descriptor)}。这是帮助阅读的展示称谓，不是模拟器中的永久职业或私人动机。</p>
      <dl class="inspector-facts"><div><dt>当前位置</dt><dd>${escapeHtml(friendlySceneName(authoritative, actor.current_scene_id))}</dd></div><div><dt>生命状态</dt><dd>${actor.alive ? "存活" : "非存活"} · ${escapeHtml(actor.stage)}</dd></div><div><dt>身体压力</dt><dd>${actor.body.stress}</dd></div><div><dt>携带容量</dt><dd>${actor.body.carry_capacity_u64}</dd></div><div><dt>公开行动</dt><dd>${escapeHtml(worldActionLabel(actor, authoritative))}</dd></div><div><dt>移动</dt><dd>${escapeHtml(move)}</dd></div></dl>
      <h3>实际携带</h3><div class="inspector-entity-list">${carried.map((objectRecord) => entityInspectButton("object", objectRecord.object_id, objectPresentation(objectRecord).displayName, objectRecord.object_kind)).join("") || '<p class="empty-state">没有服务端声明的随身物</p>'}</div>`;
  }

  function renderObjectInspector(objectRecord, authoritative) {
    const presentation = objectPresentation(objectRecord);
    const booleanLabel = (value) => value === null ? "不适用" : value ? "是" : "否";
    return `<div class="inspector-heading"><span class="inspector-icon" aria-hidden="true">${escapeHtml(presentation.icon)}</span><div><span class="presentation-badge">展示别名</span><h2>${escapeHtml(presentation.displayName)}</h2><p>${escapeHtml(objectRecord.display_name)} · <code>${escapeHtml(objectRecord.object_id)}</code></p></div></div>
      <dl class="inspector-facts"><div><dt>种类</dt><dd>${escapeHtml(objectRecord.object_kind)}</dd></div><div><dt>当前位置</dt><dd>${escapeHtml(friendlySceneName(authoritative, objectRecord.current_scene_id))}</dd></div><div><dt>实际持有者</dt><dd>${escapeHtml(friendlyActorName(authoritative, objectRecord.holder_actor_id))}</dd></div><div><dt>服务端保管者</dt><dd>${escapeHtml(friendlyActorName(authoritative, objectRecord.custodian_actor_id))}</dd></div><div><dt>所在容器</dt><dd>${objectRecord.container_object_id === null ? "无" : escapeHtml(friendlyObjectName(authoritative, objectRecord.container_object_id))}</dd></div><div><dt>开启 / 上锁</dt><dd>${booleanLabel(objectRecord.open)} / ${booleanLabel(objectRecord.locked)}</dd></div></dl>`;
  }

  function selectedInspectorEntity(state) {
    const type = state.presentation.selectedEntityType;
    const id = state.presentation.selectedEntityId;
    if (INSPECTABLE_ENTITY_TYPES.has(type)) {
      const collection = collectionForEntity(state.authoritative, type);
      if (Object.hasOwn(collection.byId, id)) {
        return { type, record: collection.byId[id] };
      }
    }
    return { type: "scene", record: state.authoritative.scenes.byId[state.presentation.selectedSceneId] };
  }

  function renderWorldInspector(state) {
    const authoritative = state.authoritative;
    const selected = selectedInspectorEntity(state);
    const content = selected.type === "actor" ? renderActorInspector(selected.record, authoritative) : selected.type === "object" ? renderObjectInspector(selected.record, authoritative) : renderSceneInspector(selected.record, authoritative);
    return `<aside class="world-inspector" data-testid="entity-inspector" data-entity-type="${escapeHtml(selected.type)}" aria-label="世界实体检查器">${content}
      <p class="evidence-note"><strong>证据边界：</strong>地点坐标、图标、中文人名与称谓只属 world_presentation；位置、行动、持有、开合与移动进度只读取 mcsk-game-read-v1。</p>
      <details class="entity-directory"><summary>全部居民与物件</summary><h3>居民</h3><div class="inspector-entity-list">${authoritative.actors.order.map((actorId) => entityInspectButton("actor", actorId, friendlyActorName(authoritative, actorId), authoritative.actors.byId[actorId].display_name)).join("")}</div><h3>物件</h3><div class="inspector-entity-list">${authoritative.objects.order.map((objectId) => entityInspectButton("object", objectId, friendlyObjectName(authoritative, objectId), authoritative.objects.byId[objectId].object_kind)).join("")}</div></details>
    </aside>`;
  }

  function renderJudgmentPanel(authoritative) {
    const directedExits = authoritative.scenes.order.reduce((sum, sceneId) => sum + authoritative.scenes.byId[sceneId].exits.length, 0);
    const portalExits = authoritative.scenes.order.reduce((sum, sceneId) => sum + authoritative.scenes.byId[sceneId].exits.filter((exit) => exit.exit_kind === "portal").length, 0);
    const alive = authoritative.actors.order.filter((actorId) => authoritative.actors.byId[actorId].alive).length;
    const moving = authoritative.actors.order.filter((actorId) => authoritative.actors.byId[actorId].pending_move !== null).length;
    const held = authoritative.objects.order.filter((objectId) => authoritative.objects.byId[objectId].holder_actor_id !== null).length;
    return `<section id="judgment-panel" class="judgment-panel" role="tabpanel" aria-labelledby="view-tab-judgment">
      <div class="judgment-grid"><article class="judgment-card" data-check="population"><p class="section-kicker">位置一致性</p><h2>${alive} 名存活居民</h2><p>每人只有一个 current_scene_id；场景 occupant 清单已通过严格交叉校验。</p></article>
      <article class="judgment-card" data-check="topology"><p class="section-kicker">道路拓扑</p><h2>${directedExits} 个有向出口</h2><p>其中 ${portalExits} 个为室内门道。地图连线完全由 scene.exits 生成。</p></article>
      <article class="judgment-card" data-check="objects"><p class="section-kicker">实体物件</p><h2>${authoritative.objects.order.length} 件 · ${held} 件被实际持有</h2><p>位置、持有者、容器、开合与锁定均来自只读投影。</p></article>
      <article class="judgment-card" data-check="movement"><p class="section-kicker">移动状态</p><h2>${moving} 人正在路上</h2><p>进度只显示服务端 pending_move；地图动画不会改变世界状态。</p></article></div>
      <article class="truth-boundary-card"><h2>这一版不能判断什么</h2><p>v1 没有公开食物、矿石库存、职业、私人关系或动机。页面不会根据人物所在地点猜测这些事实；若要判断矿场经济，必须另行版本化 read model。</p></article>
    </section>`;
  }

  function renderViewSwitcher(state) {
    const labels = { world: "世界视图", judgment: "判断视图", developer: "开发者视图" };
    return `<nav class="view-switcher" role="tablist" aria-label="观察层级">${Object.entries(labels).map(([mode, label]) => `<button id="view-tab-${mode}" type="button" class="view-tab" role="tab" data-action="set-view" data-view-mode="${mode}" data-focus-key="view-${mode}" aria-selected="${state.presentation.viewMode === mode}" aria-controls="${mode === "developer" ? "developer-panel" : `${mode}-panel`}">${label}</button>`).join("")}</nav>`;
  }

  function runtimeStatusLabel(state) {
    const runtime = state.runtime;
    if (!runtime) {
      return { label: null, badge: "● 只读", tone: "replay" };
    }
    if (runtime.mode === "replay") {
      const labels = {
        replay_loading: "正在读取本会话历史",
        replay_playing: "正在回放已结算历史",
        replay_paused: "历史回放已暂停",
        replay_caught_up: "已回放至进入回放时的世界头",
        fatal: "历史回放校验失败",
      };
      return {
        label: labels[runtime.phase] ?? "本会话只读历史",
        badge: "● 只读回放",
        tone: "replay",
      };
    }
    if (runtime.lifecycleState === "ended") {
      return { label: "玩家角色已结束，世界不再接受行动", badge: "● 已结束", tone: "ended" };
    }
    if (runtime.lifecycleState === "faulted") {
      return { label: "会话发生服务端故障，已停止推进", badge: "● 故障", tone: "faulted" };
    }
    const labels = {
      creating: "正在创建独立矿场会话",
      resuming: "正在恢复本浏览器会话",
      ready: "实时运行：等待下一次服务端结算",
      step_pending: "服务端正在计算下一个 World Step",
      applying: "正在校验并应用已结算事件",
      paused: "本页自动推进已暂停；其他页面仍可能推进同一会话",
      recovering: "网络未确认；正在用同一 request ID 重试",
      resyncing: "请求发生并发冲突；正在读取服务端当前头",
      fatal: "实时会话契约校验失败，已安全停止",
    };
    return {
      label: labels[runtime.phase] ?? runtime.phase,
      badge: runtime.localPaused ? "Ⅱ 本页暂停" : "● 实时会话",
      tone: runtime.localPaused ? "paused" : runtime.phase,
    };
  }

  function renderRuntimeModeSwitcher(state) {
    if (!state.runtime) {
      return "";
    }
    const busy = ["step_pending", "applying", "resyncing", "recovering"].includes(
      state.runtime.phase,
    );
    return `<nav class="runtime-switcher" role="tablist" aria-label="运行模式">
      <button type="button" role="tab" class="runtime-tab" data-action="set-runtime-mode"
        data-runtime-mode="live" data-focus-key="runtime-live"
        aria-selected="${state.runtime.mode === "live"}" ${busy ? "disabled" : ""}>实时会话</button>
      <button type="button" role="tab" class="runtime-tab" data-action="set-runtime-mode"
        data-runtime-mode="replay" data-focus-key="runtime-replay"
        aria-selected="${state.runtime.mode === "replay"}" ${busy ? "disabled" : ""}>本会话回放</button>
    </nav>`;
  }

  function renderRuntimeNotice(state) {
    if (!state.runtime || (!state.runtime.notice && !state.runtime.error)) {
      return "";
    }
    const message = state.runtime.error?.message ?? state.runtime.notice;
    return `<p class="runtime-notice" ${state.runtime.error ? 'role="alert"' : 'role="status"'}>${escapeHtml(message)}</p>`;
  }

  function renderLiveCommandPanel(state) {
    if (!state.runtime || state.runtime.mode !== "live") {
      return "";
    }
    const runtime = state.runtime;
    const actor = state.authoritative.actors.byId[runtime.playerActorId];
    const actionable =
      runtime.lifecycleState === "ready" &&
      ["ready", "paused", "step_pending", "applying"].includes(runtime.phase);
    const pendingKey = runtime.pendingIntent
      ? liveIntentKey(runtime.pendingIntent)
      : null;
    const actions = runtime.availableIntents
      .map((intent) => {
        const key = liveIntentKey(intent);
        const selected = key === pendingKey;
        const label = intent.kind === "wait"
          ? "等待一轮"
          : `${actor?.pending_move?.to_scene_id === intent.to_scene_id ? "继续前往" : "前往"}${friendlySceneName(
              state.authoritative,
              intent.to_scene_id,
            )}`;
        return `<button type="button" class="intent-button" data-action="queue-intent"
          data-intent-kind="${escapeHtml(intent.kind)}"
          ${intent.kind === "move" ? `data-to-scene-id="${escapeHtml(intent.to_scene_id)}"` : ""}
          data-focus-key="intent-${escapeHtml(key)}" aria-pressed="${selected}"
          ${actionable ? "" : "disabled"}>${escapeHtml(label)}</button>`;
      })
      .join("");
    const queuedLabel = runtime.pendingIntent === null
      ? "没有可提交行动"
      : runtime.pendingIntent.kind === "wait"
        ? "下一步：等待"
        : `下一步：前往${friendlySceneName(
            state.authoritative,
            runtime.pendingIntent.to_scene_id,
          )}`;
    return `<section class="live-command-panel" data-live-phase="${escapeHtml(runtime.phase)}" aria-label="玩家下一步行动">
      <div class="player-command-copy">
        <p class="section-kicker">你控制 ${escapeHtml(actor ? friendlyActorName(state.authoritative, actor.actor_id) : runtime.playerActorId)}</p>
        <p><strong>${escapeHtml(queuedLabel)}</strong><span>当前位置：${escapeHtml(actor ? friendlySceneName(state.authoritative, actor.current_scene_id) : "未知")}</span></p>
        <p class="session-boundary">每次点击只安排下一步；浏览器不提交位置、进度或结算结果。</p>
      </div>
      <div class="intent-list" role="group" aria-label="服务端允许的下一步意图">
        ${actions || '<span class="empty-live-actions">服务端没有可用行动</span>'}
      </div>
    </section>`;
  }

  function renderExperienceControls(state) {
    const runtime = state.runtime;
    if (!runtime) {
      return `<div class="control-group"><button type="button" class="primary-control" data-action="toggle-play" data-focus-key="toggle-play" aria-pressed="${state.presentation.playing ? "true" : "false"}">${state.presentation.playing ? "Ⅱ 暂停" : "▶ 继续"}</button><button type="button" class="icon-button" data-action="replay" data-focus-key="replay" aria-label="从头重播">↺</button><button type="button" class="icon-button" data-action="toggle-camera" data-focus-key="camera" aria-pressed="${state.presentation.camera === "detail" ? "true" : "false"}" aria-label="切换世界镜头">${state.presentation.camera === "detail" ? "近" : "远"}</button><label>速度<select data-action="rate" data-focus-key="rate" aria-label="播放速度">${[0.5, 1, 2, 4].map((rate) => `<option value="${rate}" ${state.presentation.rate === rate ? "selected" : ""}>${rate}×</option>`).join("")}</select></label></div>`;
    }
    if (runtime.mode === "live") {
      if (runtime.lifecycleState === "ended") {
        return `<div class="control-group live-controls"><button type="button" class="primary-control" data-action="new-live-session" data-focus-key="new-live-session">✦ 新建矿场世界</button><button type="button" class="icon-button" data-action="set-runtime-mode" data-runtime-mode="replay" data-focus-key="open-replay" aria-label="回放本会话历史">↺</button><button type="button" class="icon-button" data-action="toggle-camera" data-focus-key="camera" aria-pressed="${state.presentation.camera === "detail" ? "true" : "false"}" aria-label="切换世界镜头">${state.presentation.camera === "detail" ? "近" : "远"}</button></div>`;
      }
      const pauseLabel = runtime.localPaused
        ? "▶ 恢复本页自动推进"
        : "Ⅱ 暂停本页自动推进";
      const replayBusy = ["step_pending", "applying", "resyncing", "recovering"].includes(runtime.phase);
      const pauseBlocked = ["resyncing", "recovering", "fatal"].includes(runtime.phase);
      return `<div class="control-group live-controls"><button type="button" class="primary-control" data-action="toggle-live-pause" data-focus-key="toggle-live-pause" aria-pressed="${runtime.localPaused}" ${runtime.lifecycleState === "ready" && !pauseBlocked ? "" : "disabled"}>${pauseLabel}</button><button type="button" class="icon-button" data-action="set-runtime-mode" data-runtime-mode="replay" data-focus-key="open-replay" aria-label="回放本会话历史" ${replayBusy ? "disabled" : ""}>↺</button><button type="button" class="icon-button" data-action="toggle-camera" data-focus-key="camera" aria-pressed="${state.presentation.camera === "detail" ? "true" : "false"}" aria-label="切换世界镜头">${state.presentation.camera === "detail" ? "近" : "远"}</button><label>动画速度<select data-action="rate" data-focus-key="rate" aria-label="结算动画速度">${[0.5, 1, 2, 4].map((rate) => `<option value="${rate}" ${state.presentation.rate === rate ? "selected" : ""}>${rate}×</option>`).join("")}</select></label></div>`;
    }
    return `<div class="control-group replay-controls"><button type="button" class="primary-control" data-action="toggle-play" data-focus-key="toggle-play" aria-pressed="${state.presentation.playing ? "true" : "false"}">${state.presentation.playing ? "Ⅱ 暂停回放" : "▶ 继续回放"}</button><button type="button" class="icon-button" data-action="replay" data-focus-key="replay" aria-label="从头重播本会话">↺</button><button type="button" data-action="set-runtime-mode" data-runtime-mode="live" data-focus-key="return-live">返回实时</button><button type="button" class="icon-button" data-action="toggle-camera" data-focus-key="camera" aria-pressed="${state.presentation.camera === "detail" ? "true" : "false"}" aria-label="切换世界镜头">${state.presentation.camera === "detail" ? "近" : "远"}</button><label>回放速度<select data-action="rate" data-focus-key="rate" aria-label="历史回放速度">${[0.5, 1, 2, 4].map((rate) => `<option value="${rate}" ${state.presentation.rate === rate ? "selected" : ""}>${rate}×</option>`).join("")}</select></label></div>`;
  }

  function renderStoryTimeline(authoritative) {
    const beats = storyBeats(authoritative);
    return `<div class="story-timeline" aria-label="按世界步合帧的故事时间线">${beats.map((beat, index) => `<article class="story-beat" data-world-step="${beat.worldStep}" data-active="${index === beats.length - 1}"><strong>第 ${beat.worldStep} 步</strong><span>${escapeHtml(beat.title)}</span></article>`).join("")}</div>`;
  }

  function renderMarkup(state) {
    if (!state || !state.authoritative || state.transport.error !== null) {
      return renderTechnicalMarkup(state);
    }
    const authoritative = state.authoritative;
    const graph = graphPresentation(authoritative);
    const beats = storyBeats(authoritative);
    const beat = beats.at(-1);
    const legacyStatusLabel = { ready: "等待故事", fetching: "世界读取中", playing: "故事正在发生", caught_up: "已抵达此刻", error: "世界已暂停" }[state.transport.status] ?? state.transport.status;
    const runtimeStatus = runtimeStatusLabel(state);
    const statusLabel = runtimeStatus.label ?? legacyStatusLabel;
    const availableHead = Math.max(authoritative.appliedSequence, state.transport.availableHeadSequence, 1);
    const progress = Math.min(100, Math.round((authoritative.appliedSequence / availableHead) * 100));
    const worldScenes = authoritative.scenes.order.map((sceneId, index) => renderWorldScene(authoritative.scenes.byId[sceneId], index, state, graph.positions[sceneId])).join("");
    const viewMode = state.presentation.viewMode ?? "world";
    return `
      <section class="world-shell" data-view-mode="${escapeHtml(viewMode)}" data-runtime-mode="${escapeHtml(state.runtime?.mode ?? "legacy-replay")}" data-runtime-tone="${escapeHtml(runtimeStatus.tone)}" aria-label="${graph.kind === "mine" ? "石坳镇矿场世界" : "小世界"}${state.runtime?.mode === "live" ? "实时会话" : "回放"}">
        <div class="world-hud"><div><p class="world-title"><span class="live-dot" aria-hidden="true"></span><strong>第 ${authoritative.appliedWorldStep} 步</strong><span>· ${graph.kind === "mine" ? "石坳镇实况" : "世界实况"}</span></p><p class="presentation-caption">具象名称与地图位置属于展示层，不写回模拟器。</p></div><p class="world-status" role="status" aria-live="polite" data-testid="transport-status"><span>${escapeHtml(statusLabel)}</span><strong>${escapeHtml(runtimeStatus.badge)}</strong></p></div>
        <div class="switcher-row">${renderRuntimeModeSwitcher(state)}
        ${renderViewSwitcher(state)}</div>
        ${renderRuntimeNotice(state)}
        <div class="world-layout" ${viewMode === "developer" ? "hidden" : ""}>
          <div class="world-primary">
            <section id="world-panel" class="world-view-panel" role="tabpanel" aria-labelledby="view-tab-world" ${viewMode === "world" ? "" : "hidden"}>
              <div class="world-stage" data-camera="${escapeHtml(state.presentation.camera)}" data-testid="scene-stage"><div class="world-map" data-world-kind="${graph.kind}">${renderRoadNetwork(authoritative, graph.positions)}${worldScenes}</div></div>
            </section>
            <div ${viewMode === "judgment" ? "" : "hidden"}>${renderJudgmentPanel(authoritative)}</div>
          </div>
          ${renderWorldInspector(state)}
        </div>
        ${renderLiveCommandPanel(state)}
        <section class="story-deck" aria-label="故事与播放控制"><div class="story-copy"><p class="section-kicker">${escapeHtml(beat.kicker)}</p><h2>${escapeHtml(beat.title)}</h2><p>${escapeHtml(beat.detail)}</p></div>
          ${renderExperienceControls(state)}
          <div class="timeline" aria-label="回放总进度"><progress class="timeline-fill" value="${progress}" max="100">${progress}%</progress></div>${renderStoryTimeline(authoritative)}
        </section>
      </section>
      <details id="developer-panel" class="developer-view" ${viewMode === "developer" ? "open" : ""}><summary>开发者视图 · 场景、原始事件与校验信息</summary>${renderTechnicalMarkup(state)}</details>`;
  }

  function renderInto(rootElement, state) {
    const ownerDocument = rootElement.ownerDocument;
    const activeElement = ownerDocument ? ownerDocument.activeElement : null;
    const focusKey =
      activeElement && typeof activeElement.getAttribute === "function"
        ? activeElement.getAttribute("data-focus-key")
        : null;
    rootElement.innerHTML = renderMarkup(state);
    rootElement.setAttribute(
      "aria-busy",
      state &&
        ((state.transport && state.transport.status === "fetching") ||
          ["creating", "resuming", "step_pending", "applying", "resyncing", "replay_loading"].includes(
            state.runtime?.phase,
          ))
        ? "true"
        : "false",
    );
    if (focusKey && typeof rootElement.querySelectorAll === "function") {
      const candidates = rootElement.querySelectorAll("[data-focus-key]");
      for (const candidate of candidates) {
        if (
          candidate.getAttribute("data-focus-key") === focusKey &&
          typeof candidate.focus === "function"
        ) {
          candidate.focus({ preventScroll: true });
          break;
        }
      }
    }
  }

  // @section:same_origin_json_transport

  async function requestJson(fetchImpl, url, method, requestPayload, signal) {
    const headers = { Accept: "application/json" };
    const request = {
      method,
      headers,
      cache: "no-store",
      credentials: "same-origin",
      signal,
    };
    if (requestPayload !== undefined) {
      headers["Content-Type"] = "application/json";
      request.body = JSON.stringify(requestPayload);
    }
    const response = await fetchImpl(url, request);
    let payload;
    try {
      payload = await response.json();
    } catch (_error) {
      const error = new ProjectionContractError(
        response.ok
          ? `${method} ${url} 未返回有效 JSON。`
          : `${method} ${url} 失败：HTTP ${response.status}，且错误响应不是 JSON。`,
        response.ok ? "invalid_json_response" : `http_${response.status}`,
      );
      error.httpStatus = response.status;
      throw error;
    }
    if (!response.ok) {
      const code =
        isRecord(payload) &&
        isRecord(payload.error) &&
        typeof payload.error.code === "string"
          ? payload.error.code
          : `http_${response.status}`;
      const message =
        isRecord(payload) &&
        isRecord(payload.error) &&
        typeof payload.error.message === "string"
          ? payload.error.message
          : `HTTP ${response.status}`;
      const error = new ProjectionContractError(
        `${method} ${url} 失败：${message}`,
        code,
      );
      error.httpStatus = response.status;
      throw error;
    }
    return payload;
  }

  function readJson(fetchImpl, url, signal) {
    return requestJson(fetchImpl, url, "GET", undefined, signal);
  }

  function writeJson(fetchImpl, url, payload, signal) {
    requireRecord(payload, "request payload");
    return requestJson(fetchImpl, url, "POST", payload, signal);
  }

  function hashOptions(locationLike) {
    const raw =
      locationLike && typeof locationLike.hash === "string"
        ? locationLike.hash.replace(/^#/, "")
        : "";
    const parameters = new URLSearchParams(raw);
    return {
      selectedSceneId: parameters.get("scene"),
    };
  }

  function delay(milliseconds, timerApi) {
    return new Promise((resolve) => timerApi.setTimeout(resolve, milliseconds));
  }

  // @section:live_and_replay_browser_controller

  function createBrowserController(options) {
    const rootElement = options.rootElement;
    contract(rootElement && typeof rootElement === "object", "rootElement 缺失。");
    const fetchImpl = options.fetchImpl ?? globalScope.fetch?.bind(globalScope);
    contract(typeof fetchImpl === "function", "浏览器缺少 fetch。");
    const timerApi = options.timerApi ?? globalScope;
    const nowImpl = options.nowImpl ?? (() => Date.now());
    contract(typeof nowImpl === "function", "nowImpl 必须是函数。", "invalid_clock");
    const locationLike = options.locationLike ?? globalScope.location;
    const historyLike = options.historyLike ?? globalScope.history;
    const matchMediaImpl =
      options.matchMediaImpl ??
      (typeof globalScope.matchMedia === "function"
        ? globalScope.matchMedia.bind(globalScope)
        : null);
    const eventDelayMs =
      options.eventDelayMs === undefined
        ? DEFAULT_EVENT_DELAY_MS
        : requireNonNegativeInteger(options.eventDelayMs, "eventDelayMs");
    const pollIntervalMs =
      options.pollIntervalMs === undefined
        ? DEFAULT_POLL_INTERVAL_MS
        : requirePositiveInteger(options.pollIntervalMs, "pollIntervalMs");
    let storageLike = options.storageLike;
    if (storageLike === undefined) {
      try {
        storageLike = globalScope.sessionStorage ?? null;
      } catch (_error) {
        storageLike = null;
      }
    }
    const requestIdFactory =
      options.requestIdFactory ??
      (() => {
        contract(
          globalScope.crypto && typeof globalScope.crypto.randomUUID === "function",
          "浏览器缺少 crypto.randomUUID，不能安全创建幂等 request ID。",
          "missing_request_id_factory",
        );
        return globalScope.crypto.randomUUID();
      });
    const initialMode = options.mode === "replay" ? "legacy_replay" : "live";

    let state = null;
    let generation = 0;
    let abortController = null;
    let pollTimer = null;
    let liveTimer = null;
    // Covers both the page request and every awaited playback frame from that page.
    let pumping = false;
    let stepping = false;
    let pendingLiveRequest = null;
    let pendingCreateRequestId = null;

    function currentState() {
      return state === null ? null : cloneJson(state);
    }

    function render() {
      renderInto(rootElement, state);
    }

    function clearNetworkWork() {
      if (abortController !== null) {
        abortController.abort();
        abortController = null;
      }
      if (pollTimer !== null) {
        timerApi.clearTimeout(pollTimer);
        pollTimer = null;
      }
      if (liveTimer !== null) {
        timerApi.clearTimeout(liveTimer);
        liveTimer = null;
      }
      pumping = false;
      stepping = false;
      pendingLiveRequest = null;
    }

    function fail(error) {
      if (error && error.name === "AbortError") {
        return;
      }
      const normalized =
        error instanceof ProjectionContractError
          ? error
          : new ProjectionContractError("页面发生未预期错误。", "unexpected_error");
      if (state === null) {
        rootElement.innerHTML = `
          <section class="error-card" role="alert" data-testid="fatal-error">
            <p class="section-kicker">启动失败</p>
            <h2>无法读取权威世界状态</h2>
            <p>${escapeHtml(normalized.message)}</p>
            <button type="button" data-action="retry-boot">重新连接</button>
          </section>
        `;
        return;
      }
      if (state.runtime) {
        state.runtime.phase = "fatal";
        state.runtime.error = { code: normalized.code, message: normalized.message };
        state.runtime.localPaused = true;
      } else {
        state.transport.status = "error";
        state.transport.error = {
          code: normalized.code,
          message: normalized.message,
        };
      }
      render();
    }

    async function waitForPlayback(localGeneration) {
      while (
        generation === localGeneration &&
        state !== null &&
        state.presentation.playing === false
      ) {
        await delay(80, timerApi);
      }
    }

    async function playPlan(plan, localGeneration) {
      state.transport.status = plan.frames.length > 0 ? "playing" : "ready";
      render();
      for (const frame of plan.frames) {
        await waitForPlayback(localGeneration);
        if (generation !== localGeneration) {
          return false;
        }
        const duration = state.presentation.reducedMotion
          ? 0
          : Math.round(eventDelayMs / state.presentation.rate);
        if (duration > 0) {
          await delay(duration, timerApi);
        }
        await waitForPlayback(localGeneration);
        if (generation !== localGeneration) {
          return false;
        }
        state.authoritative = cloneJson(frame.authoritative);
        render();
      }
      if (generation !== localGeneration) {
        return false;
      }
      state.authoritative = cloneJson(plan.finalAuthoritative);
      state.transport = cloneJson(plan.finalTransport);
      render();
      return true;
    }

    function scheduleLegacyPoll(localGeneration, delayMs) {
      if (generation !== localGeneration || state === null || state.transport.error) {
        return;
      }
      if (pollTimer !== null) {
        timerApi.clearTimeout(pollTimer);
      }
      pollTimer = timerApi.setTimeout(() => {
        pollTimer = null;
        void pumpLegacy(localGeneration);
      }, delayMs);
    }

    async function pumpLegacy(localGeneration = generation) {
      if (
        pumping ||
        generation !== localGeneration ||
        state === null ||
        state.transport.error !== null
      ) {
        return;
      }
      pumping = true;
      state.transport.status = "fetching";
      render();
      abortController = new AbortController();
      try {
        const page = await readJson(
          fetchImpl,
          eventsRequestUrl(
            state.transport.cursorSequence,
            state.transport.pageLimit,
          ),
          abortController.signal,
        );
        if (generation !== localGeneration) {
          return;
        }
        const plan = planEventsPage(state, page);
        abortController = null;
        const completed = await playPlan(plan, localGeneration);
        if (!completed) {
          return;
        }
        scheduleLegacyPoll(
          localGeneration,
          state.transport.hasMore ? 0 : pollIntervalMs,
        );
      } catch (error) {
        if (generation === localGeneration) {
          fail(error);
        }
      } finally {
        if (generation === localGeneration) {
          pumping = false;
          abortController = null;
        }
      }
    }

    async function bootLegacyReplay() {
      generation += 1;
      const localGeneration = generation;
      clearNetworkWork();
      state = null;
      render();
      abortController = new AbortController();
      try {
        const hash = hashOptions(locationLike);
        const snapshot = await readJson(
          fetchImpl,
          snapshotRequestUrl(DEFAULT_START_STEP),
          abortController.signal,
        );
        if (generation !== localGeneration) {
          return;
        }
        const reducedMotion =
          matchMediaImpl !== null &&
          matchMediaImpl("(prefers-reduced-motion: reduce)").matches === true;
        state = createClientState(snapshot, {
          selectedSceneId: hash.selectedSceneId,
          reducedMotion,
        });
        abortController = null;
        render();
        await pumpLegacy(localGeneration);
      } catch (error) {
        abortController = null;
        if (generation === localGeneration) {
          fail(error);
        }
      }
    }

    function reducedMotionPreference() {
      return (
        matchMediaImpl !== null &&
        matchMediaImpl("(prefers-reduced-motion: reduce)").matches === true
      );
    }

    function clientOptionsFromCurrent() {
      const hash = hashOptions(locationLike);
      return {
        selectedSceneId:
          state?.presentation?.selectedSceneId ?? hash.selectedSceneId,
        reducedMotion:
          state?.presentation?.reducedMotion ?? reducedMotionPreference(),
        playing: state?.presentation?.playing ?? true,
        rate: state?.presentation?.rate ?? 1,
        camera: state?.presentation?.camera ?? "overview",
        viewMode: state?.presentation?.viewMode ?? "world",
      };
    }

    function stateFromLiveEnvelope(envelope, runtimeOptions = {}) {
      const session = validateLiveSessionEnvelope(envelope);
      const client = createClientState(session.snapshot, {
        ...clientOptionsFromCurrent(),
        // Live animation is governed by localPaused, not the replay transport toggle.
        // A paused replay must therefore never strand a live receipt in applying.
        playing: true,
      });
      return attachLiveRuntime(client, session, runtimeOptions);
    }

    function scheduleLiveStep(localGeneration, delayMs = null) {
      if (
        generation !== localGeneration ||
        state === null ||
        !state.runtime ||
        state.runtime.mode !== "live" ||
        state.runtime.lifecycleState !== "ready" ||
        state.runtime.localPaused ||
        state.runtime.phase === "fatal" ||
        stepping
      ) {
        return;
      }
      if (liveTimer !== null) {
        timerApi.clearTimeout(liveTimer);
      }
      const waitMs = delayMs ?? state.runtime.stepIntervalMs;
      liveTimer = timerApi.setTimeout(() => {
        liveTimer = null;
        void submitLiveStep(localGeneration);
      }, waitMs);
    }

    function remainingLiveCadenceMs(startedAtMs) {
      const completedAtMs = Number(nowImpl());
      contract(Number.isFinite(completedAtMs), "实时步时钟必须返回有限数值。", "invalid_clock");
      const elapsedMs = Math.max(0, completedAtMs - startedAtMs);
      return Math.max(0, state.runtime.stepIntervalMs - elapsedMs);
    }

    function completeLiveBoot(envelope, localGeneration, notice = null) {
      if (generation !== localGeneration) {
        return;
      }
      const session = validateLiveSessionEnvelope(envelope);
      const stored = writeLiveSessionReference(storageLike, session.session_id);
      state = stateFromLiveEnvelope(session, {
        mode: "live",
        localPaused: false,
        notice:
          notice ??
          (stored
            ? null
            : "sessionStorage 不可用；本页仍可运行，但刷新后不能自动恢复。"),
      });
      abortController = null;
      pendingCreateRequestId = null;
      render();
      scheduleLiveStep(localGeneration);
    }

    async function createLiveSession(localGeneration, notice = null) {
      if (generation !== localGeneration) {
        return;
      }
      pendingCreateRequestId = pendingCreateRequestId ?? requestIdFactory();
      requireString(pendingCreateRequestId, "create request_id");
      abortController = new AbortController();
      try {
        const envelope = await writeJson(
          fetchImpl,
          liveSessionsRequestUrl(),
          { request_id: pendingCreateRequestId },
          abortController.signal,
        );
        completeLiveBoot(envelope, localGeneration, notice);
      } catch (error) {
        abortController = null;
        if (generation !== localGeneration || error?.name === "AbortError") {
          return;
        }
        if (!(error instanceof ProjectionContractError) || error.httpStatus >= 500) {
          rootElement.innerHTML = `<section class="loading-card" aria-live="polite"><p class="loading-symbol" aria-hidden="true">✦</p><h2>创建请求尚未确认</h2><p>正在用同一个 request ID 重试，不会重复创建已确认的会话。</p></section>`;
          liveTimer = timerApi.setTimeout(() => {
            liveTimer = null;
            void createLiveSession(localGeneration, notice);
          }, 1_000);
          return;
        }
        fail(error);
      }
    }

    async function startNewLiveSession(notice) {
      generation += 1;
      const localGeneration = generation;
      clearNetworkWork();
      clearLiveSessionReference(storageLike);
      pendingCreateRequestId = null;
      state = null;
      render();
      await createLiveSession(localGeneration, notice);
    }

    async function bootLive() {
      generation += 1;
      const localGeneration = generation;
      clearNetworkWork();
      state = null;
      render();
      const reference = readLiveSessionReference(storageLike);
      if (reference === null) {
        await createLiveSession(localGeneration);
        return;
      }
      abortController = new AbortController();
      try {
        const envelope = await readJson(
          fetchImpl,
          liveSessionRequestUrl(reference.session_id),
          abortController.signal,
        );
        completeLiveBoot(envelope, localGeneration);
      } catch (error) {
        abortController = null;
        if (generation !== localGeneration || error?.name === "AbortError") {
          return;
        }
        if (
          error instanceof ProjectionContractError &&
          (error.httpStatus === 404 || error.httpStatus === 410)
        ) {
          clearLiveSessionReference(storageLike);
          await createLiveSession(
            localGeneration,
            "旧会话已随服务进程结束或过期；已创建新的独立矿场世界。",
          );
          return;
        }
        fail(error);
      }
    }

    async function resyncLive(localGeneration, notice) {
      if (!state?.runtime || generation !== localGeneration) {
        return;
      }
      const sessionId = state.runtime.sessionId;
      const localPaused = state.runtime.localPaused;
      state.runtime.phase = "resyncing";
      state.runtime.notice = notice;
      render();
      abortController = new AbortController();
      try {
        const envelope = await readJson(
          fetchImpl,
          liveSessionRequestUrl(sessionId),
          abortController.signal,
        );
        if (generation !== localGeneration) {
          return;
        }
        state = stateFromLiveEnvelope(envelope, {
          mode: "live",
          localPaused,
          notice,
        });
        abortController = null;
        pendingLiveRequest = null;
        render();
        scheduleLiveStep(localGeneration);
      } catch (error) {
        abortController = null;
        if (generation === localGeneration) {
          fail(error);
        }
      }
    }

    async function submitLiveStep(localGeneration = generation) {
      if (
        stepping ||
        generation !== localGeneration ||
        state === null ||
        !state.runtime ||
        state.runtime.mode !== "live" ||
        state.runtime.lifecycleState !== "ready" ||
        state.runtime.localPaused ||
        state.runtime.phase === "fatal"
      ) {
        return;
      }
      if (pendingLiveRequest === null) {
        contract(state.runtime.pendingIntent !== null, "当前没有可提交的玩家意图。", "missing_live_intent");
        pendingLiveRequest = {
          requestId: requestIdFactory(),
          expectedWorldStep: state.runtime.worldStep,
          intent: cloneJson(state.runtime.pendingIntent),
          intentRevision: state.runtime.intentRevision,
        };
      }
      const request = cloneJson(pendingLiveRequest);
      requireString(request.requestId, "step request_id");
      const stepStartedAtMs = Number(nowImpl());
      contract(Number.isFinite(stepStartedAtMs), "实时步时钟必须返回有限数值。", "invalid_clock");
      stepping = true;
      state.runtime.phase = "step_pending";
      state.runtime.inFlightRequestId = request.requestId;
      state.runtime.error = null;
      render();
      abortController = new AbortController();
      try {
        const receipt = await writeJson(
          fetchImpl,
          liveStepRequestUrl(state.runtime.sessionId),
          {
            request_id: request.requestId,
            expected_world_step: request.expectedWorldStep,
            intent: cloneJson(request.intent),
          },
          abortController.signal,
        );
        if (generation !== localGeneration) {
          return;
        }
        const planned = planLiveStepReceipt(state, receipt, request);
        state.runtime.phase = "applying";
        render();
        abortController = null;
        const completed = await playPlan(planned.plan, localGeneration);
        if (!completed) {
          return;
        }
        const localPaused = state.runtime.localPaused;
        const queuedForNextStep =
          state.runtime.intentRevision > request.intentRevision
            ? cloneJson(state.runtime.pendingIntent)
            : { kind: "wait" };
        const nextIntentRevision = state.runtime.intentRevision;
        state.runtime = createLiveRuntime(planned.session, {
          mode: "live",
          localPaused,
          pendingIntent: queuedForNextStep,
          intentRevision: nextIntentRevision,
        });
        pendingLiveRequest = null;
        stepping = false;
        render();
        scheduleLiveStep(localGeneration, remainingLiveCadenceMs(stepStartedAtMs));
      } catch (error) {
        abortController = null;
        if (generation !== localGeneration || error?.name === "AbortError") {
          return;
        }
        stepping = false;
        if (
          !(error instanceof ProjectionContractError) ||
          (Number.isInteger(error.httpStatus) &&
            (error.httpStatus >= 500 || error.httpStatus === 429))
        ) {
          state.runtime.phase = "recovering";
          state.runtime.notice = "结算响应尚未确认；将复用同一个 request ID。";
          render();
          liveTimer = timerApi.setTimeout(() => {
            liveTimer = null;
            if (state?.runtime) {
              state.runtime.phase = "ready";
            }
            void submitLiveStep(localGeneration);
          }, 1_000);
          return;
        }
        if (error.httpStatus === 409) {
          pendingLiveRequest = null;
          await resyncLive(
            localGeneration,
            "服务端拒绝了过期或并发 step；已读取当前权威头，没有乐观推进。",
          );
          return;
        }
        if (error.httpStatus === 404 || error.httpStatus === 410) {
          await startNewLiveSession(
            "原实时会话已随服务进程结束、过期或被回收；已创建新的独立矿场世界。",
          );
          return;
        }
        if (error.httpStatus === 422) {
          pendingLiveRequest = null;
          state.runtime.phase = "ready";
          state.runtime.inFlightRequestId = null;
          state.runtime.pendingIntent = state.runtime.availableIntents[0]
            ? cloneJson(state.runtime.availableIntents[0])
            : null;
          state.runtime.notice = "所选行动已被服务端判定为非法；世界没有推进。";
          render();
          scheduleLiveStep(localGeneration);
          return;
        }
        fail(error);
      } finally {
        if (generation === localGeneration) {
          abortController = null;
        }
      }
    }

    function scheduleSessionReplay(localGeneration, delayMs) {
      if (
        generation !== localGeneration ||
        !state?.runtime ||
        state.runtime.mode !== "replay" ||
        state.runtime.phase === "fatal"
      ) {
        return;
      }
      if (pollTimer !== null) {
        timerApi.clearTimeout(pollTimer);
      }
      pollTimer = timerApi.setTimeout(() => {
        pollTimer = null;
        void pumpSessionReplay(localGeneration);
      }, delayMs);
    }

    function clipReplayPageToAnchor(rawPage) {
      const page = cloneJson(rawPage);
      validateEventsPage(state, page);
      const runtime = state.runtime;
      contract(
        page.head_sequence >= runtime.replayAnchorSequence,
        "服务端历史头早于本次回放锚点。",
        "replay_anchor_missing",
      );
      const nextSequence = Math.min(
        page.next_sequence,
        runtime.replayAnchorSequence,
      );
      return {
        ...page,
        events: page.events.filter(
          (event) => event.sequence <= runtime.replayAnchorSequence,
        ),
        next_sequence: nextSequence,
        head_sequence: runtime.replayAnchorSequence,
        head_world_step: runtime.replayAnchorWorldStep,
        head_state_hash: runtime.replayAnchorStateHash,
        has_more: nextSequence < runtime.replayAnchorSequence,
      };
    }

    function verifyReplayAnchor() {
      const runtime = state.runtime;
      contract(
        state.transport.cursorSequence === runtime.replayAnchorSequence &&
          state.authoritative.appliedWorldStep === runtime.replayAnchorWorldStep &&
          state.transport.availableHeadStateHash === runtime.replayAnchorStateHash,
        "回放终点与进入回放时的权威 head 不一致。",
        "replay_anchor_mismatch",
      );
      contract(
        settledProjectionFingerprint(state.authoritative) ===
          runtime.replayAnchorProjectionFingerprint,
        "回放后的实体投影与进入回放时的权威 snapshot 不一致。",
        "replay_projection_mismatch",
      );
    }

    async function pumpSessionReplay(localGeneration = generation) {
      if (
        pumping ||
        generation !== localGeneration ||
        !state?.runtime ||
        state.runtime.mode !== "replay" ||
        state.transport.error !== null
      ) {
        return;
      }
      pumping = true;
      state.runtime.phase = "replay_loading";
      state.transport.status = "fetching";
      render();
      abortController = new AbortController();
      try {
        const page = await readJson(
          fetchImpl,
          liveEventsRequestUrl(
            state.runtime.sessionId,
            state.transport.cursorSequence,
            state.transport.pageLimit,
          ),
          abortController.signal,
        );
        if (generation !== localGeneration) {
          return;
        }
        const plan = planEventsPage(state, clipReplayPageToAnchor(page));
        state.runtime.phase = "replay_playing";
        abortController = null;
        const completed = await playPlan(plan, localGeneration);
        if (!completed) {
          return;
        }
        if (state.transport.hasMore) {
          scheduleSessionReplay(localGeneration, 0);
        } else {
          verifyReplayAnchor();
          state.runtime.phase = state.presentation.playing
            ? "replay_caught_up"
            : "replay_paused";
          render();
        }
      } catch (error) {
        if (generation === localGeneration) {
          fail(error);
        }
      } finally {
        if (generation === localGeneration) {
          pumping = false;
          abortController = null;
        }
      }
    }

    async function startSessionReplay() {
      if (!state?.runtime || stepping) {
        return;
      }
      const sessionId = state.runtime.sessionId;
      const presentation = clientOptionsFromCurrent();
      generation += 1;
      const localGeneration = generation;
      clearNetworkWork();
      state.runtime.mode = "replay";
      state.runtime.localPaused = true;
      state.runtime.phase = "replay_loading";
      render();
      abortController = new AbortController();
      try {
        const envelope = validateLiveSessionEnvelope(
          await readJson(
            fetchImpl,
            liveSessionRequestUrl(sessionId),
            abortController.signal,
          ),
        );
        const snapshot = await readJson(
          fetchImpl,
          liveSnapshotRequestUrl(sessionId, DEFAULT_START_STEP),
          abortController.signal,
        );
        validateSnapshot(snapshot);
        contract(snapshot.run_id === envelope.run_id, "回放 snapshot run 不匹配。", "run_mismatch");
        if (generation !== localGeneration) {
          return;
        }
        state = createClientState(snapshot, {
          ...presentation,
          playing: true,
        });
        state.runtime = createLiveRuntime(envelope, {
          mode: "replay",
          localPaused: true,
          replayAnchorSequence: envelope.head_sequence,
        });
        state.runtime.phase = "replay_loading";
        abortController = null;
        render();
        await pumpSessionReplay(localGeneration);
      } catch (error) {
        abortController = null;
        if (generation === localGeneration) {
          fail(error);
        }
      }
    }

    async function returnToLive() {
      if (!state?.runtime) {
        return;
      }
      const sessionId = state.runtime.sessionId;
      generation += 1;
      const localGeneration = generation;
      clearNetworkWork();
      state.runtime.phase = "resuming";
      render();
      abortController = new AbortController();
      try {
        const envelope = await readJson(
          fetchImpl,
          liveSessionRequestUrl(sessionId),
          abortController.signal,
        );
        if (generation !== localGeneration) {
          return;
        }
        state = stateFromLiveEnvelope(envelope, {
          mode: "live",
          localPaused: true,
          notice: "已返回实时权威头；本页仍保持暂停，确认后再恢复自动推进。",
        });
        abortController = null;
        render();
      } catch (error) {
        abortController = null;
        if (generation === localGeneration) {
          fail(error);
        }
      }
    }

    function boot() {
      return initialMode === "legacy_replay" ? bootLegacyReplay() : bootLive();
    }

    function updateHash(sceneId) {
      if (!locationLike) {
        return;
      }
      const nextHash = `#scene=${encodeURIComponent(sceneId)}`;
      if (historyLike && typeof historyLike.replaceState === "function") {
        historyLike.replaceState(null, "", nextHash);
      } else {
        locationLike.hash = nextHash;
      }
    }

    function handleClick(event) {
      const target =
        event.target && typeof event.target.closest === "function"
          ? event.target.closest("[data-action]")
          : null;
      if (!target) {
        return;
      }
      const action = target.getAttribute("data-action");
      if (action === "retry-boot") {
        void boot();
        return;
      }
      if (action === "replay") {
        if (state?.runtime) {
          void startSessionReplay();
        } else {
          void bootLegacyReplay();
        }
        return;
      }
      if (state === null || state.transport.error !== null) {
        return;
      }
      if (action === "select-scene") {
        const sceneId = target.getAttribute("data-scene-id");
        state = withSelectedScene(state, sceneId);
        updateHash(sceneId);
        render();
      } else if (action === "inspect-entity") {
        const entityType = target.getAttribute("data-entity-type");
        const entityId = target.getAttribute("data-entity-id");
        state = withSelectedEntity(state, entityType, entityId);
        updateHash(state.presentation.selectedSceneId);
        render();
      } else if (action === "set-view") {
        state = withViewMode(state, target.getAttribute("data-view-mode"));
        render();
      } else if (action === "toggle-play") {
        state = withPlaying(state, !state.presentation.playing);
        if (state.runtime?.mode === "replay") {
          state.runtime.phase = state.presentation.playing
            ? state.transport.hasMore
              ? "replay_playing"
              : "replay_caught_up"
            : "replay_paused";
        }
        render();
        if (state.presentation.playing) {
          if (state.runtime?.mode === "replay") {
            void pumpSessionReplay(generation);
          } else {
            void pumpLegacy(generation);
          }
        }
      } else if (action === "toggle-live-pause") {
        state = withLocalLivePause(state, !state.runtime.localPaused);
        if (state.runtime.localPaused && liveTimer !== null) {
          timerApi.clearTimeout(liveTimer);
          liveTimer = null;
        }
        render();
        if (!state.runtime.localPaused) {
          scheduleLiveStep(generation);
        }
      } else if (action === "queue-intent") {
        const kind = target.getAttribute("data-intent-kind");
        const intent = kind === "move"
          ? { kind: "move", to_scene_id: target.getAttribute("data-to-scene-id") }
          : { kind: "wait" };
        state = withPendingLiveIntent(state, intent);
        render();
      } else if (action === "new-live-session") {
        void startNewLiveSession("已创建新的独立矿场世界。");
      } else if (action === "set-runtime-mode") {
        const runtimeMode = target.getAttribute("data-runtime-mode");
        if (runtimeMode === "replay" && state.runtime?.mode !== "replay") {
          void startSessionReplay();
        } else if (runtimeMode === "live" && state.runtime?.mode !== "live") {
          void returnToLive();
        }
      } else if (action === "toggle-camera") {
        state = withCamera(
          state,
          state.presentation.camera === "overview" ? "detail" : "overview",
        );
        render();
      }
    }

    function handleChange(event) {
      const target = event.target;
      if (
        state === null ||
        !target ||
        typeof target.getAttribute !== "function" ||
        target.getAttribute("data-action") !== "rate"
      ) {
        return;
      }
      state = withRate(state, Number(target.value));
      render();
    }

    rootElement.addEventListener("click", handleClick);
    rootElement.addEventListener("change", handleChange);

    return {
      boot,
      replay() {
        return state?.runtime ? startSessionReplay() : bootLegacyReplay();
      },
      pump() {
        if (state?.runtime?.mode === "live") {
          return submitLiveStep(generation);
        }
        if (state?.runtime?.mode === "replay") {
          return pumpSessionReplay(generation);
        }
        return pumpLegacy(generation);
      },
      getState: currentState,
      stop() {
        generation += 1;
        clearNetworkWork();
      },
    };
  }

  // @section:browser_bootstrap

  function bootstrapBrowser() {
    const rootElement = globalScope.document?.querySelector("[data-game-root]");
    if (!rootElement) {
      return null;
    }
    const controller = createBrowserController({ rootElement });
    void controller.boot();
    return controller;
  }

  const publicApi = Object.freeze({
    SCHEMA_VERSION,
    PROJECTION_VERSION,
    LIVE_SESSION_SCHEMA_VERSION,
    LIVE_STEP_SCHEMA_VERSION,
    LIVE_SESSION_STORAGE_KEY,
    WORLD_PRESENTATION,
    ProjectionContractError,
    validateSnapshot,
    validateAuthoritativeProjection,
    validateLiveIntent,
    expectedLiveIntents,
    validateLiveSessionEnvelope,
    validateLiveSessionReference,
    createClientState,
    validateEventsPage,
    planEventsPage,
    applyEventsPage,
    authoritativeFingerprint,
    settledProjectionFingerprint,
    createLiveRuntime,
    attachLiveRuntime,
    withPendingLiveIntent,
    withLocalLivePause,
    planLiveStepReceipt,
    withSelectedScene,
    withSelectedEntity,
    withPlaying,
    withRate,
    withCamera,
    withViewMode,
    snapshotRequestUrl,
    eventsRequestUrl,
    liveSessionsRequestUrl,
    liveSessionRequestUrl,
    liveStepRequestUrl,
    liveSnapshotRequestUrl,
    liveEventsRequestUrl,
    readLiveSessionReference,
    writeLiveSessionReference,
    clearLiveSessionReference,
    renderMarkup,
    renderInto,
    createBrowserController,
    hashOptions,
  });
  globalScope.MCSKFixedScene = publicApi;

  if (globalScope.document) {
    if (globalScope.document.readyState === "loading") {
      globalScope.document.addEventListener("DOMContentLoaded", bootstrapBrowser, {
        once: true,
      });
    } else {
      bootstrapBrowser();
    }
  }
})(globalThis);
