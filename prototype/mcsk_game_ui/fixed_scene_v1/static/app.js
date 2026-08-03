(function attachMCSKFixedScene(globalScope) {
  "use strict";

  // @section Contract constants and scalar guards

  const SCHEMA_VERSION = "mcsk-game-read-v1";
  const PROJECTION_VERSION = "mcsk-game-projection-v1";
  const DEFAULT_START_STEP = 0;
  const DEFAULT_PAGE_LIMIT = 3;
  const DEFAULT_EVENT_DELAY_MS = 720;
  const DEFAULT_POLL_INTERVAL_MS = 2_000;
  const ALLOWED_ENTITY_TYPES = new Set([
    "scene",
    "actor",
    "object",
    "public_expression",
  ]);
  const ALLOWED_RATES = new Set([0.5, 1, 2, 4]);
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

  // @section Frozen record validation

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

  // @section Authoritative projection and cross-record consistency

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
    const requestedSceneId =
      typeof options.selectedSceneId === "string"
        ? options.selectedSceneId
        : snapshot.selected_scene_id;
    const selectedSceneId = Object.hasOwn(authoritative.scenes.byId, requestedSceneId)
      ? requestedSceneId
      : snapshot.selected_scene_id;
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
        playing,
        rate,
        camera: options.camera === "detail" ? "detail" : "overview",
        reducedMotion,
      },
    };
  }

  // @section Events page validation and transactional application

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
      frames.push({
        event: cloneJson(event),
        authoritative: cloneJson(candidate),
      });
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

  // @section Presentation-only transitions

  function withSelectedScene(state, sceneId) {
    requireString(sceneId, "sceneId");
    contract(
      Object.hasOwn(state.authoritative.scenes.byId, sceneId),
      `未知 scene：${sceneId}。`,
      "unknown_selected_scene",
    );
    const next = cloneJson(state);
    next.presentation.selectedSceneId = sceneId;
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

  // @section Safe fixed-scene markup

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

  // @section Visual world-stage markup

  function actorInitial(actor) {
    const displayName = actor.display_name.trim();
    const displayNumber = displayName.match(/\d+$/);
    if (displayNumber !== null) {
      return displayNumber[0].slice(-2);
    }
    return displayName ? Array.from(displayName)[0] : "·";
  }

  function latestExpressionForScene(authoritative, sceneId, actorId = null) {
    const matches = authoritative.publicExpressions.order
      .map((expressionId) => authoritative.publicExpressions.byId[expressionId])
      .filter(
        (expression) =>
          expression.current_scene_id === sceneId &&
          (actorId === null || expression.sender_actor_id === actorId),
      );
    return matches.length > 0 ? matches[matches.length - 1] : null;
  }

  function objectsForActor(authoritative, actorId) {
    return authoritative.objects.order
      .map((objectId) => authoritative.objects.byId[objectId])
      .filter((objectRecord) => objectRecord.holder_actor_id === actorId);
  }

  function storyBeat(authoritative) {
    const event = authoritative.appliedEvents.at(-1) ?? null;
    if (event === null) {
      return {
        kicker: "序章",
        title: "世界安静地等待第一件事发生。",
        detail: "人物、地点与物件已从权威快照中就位。",
      };
    }
    const actorRecord = event.actor_id
      ? authoritative.actors.byId[event.actor_id]
      : null;
    const actor = actorRecord?.display_name ?? "世界";
    const scene = event.scene_id
      ? authoritative.scenes.byId[event.scene_id]?.display_name ?? event.scene_id
      : "这个世界";
    const reason = event.payload.reason ?? "这是一件已经结算的公开事实。";
    const expression = latestExpressionForScene(
      authoritative,
      event.scene_id,
      event.actor_id,
    );
    let title = `${actor}在${scene}完成了一次行动。`;
    if (event.kind.includes("move_progress")) {
      title = `${actor}踏上道路，旅程仍在继续。`;
    } else if (event.kind.includes("move_pause")) {
      title = `${actor}暂时停下脚步，回应眼前的事。`;
    } else if (event.kind === "actor_moved" || event.kind.includes("arriv")) {
      title = `${actor}抵达了${scene}。`;
    } else if (event.kind.includes("object") && event.kind.includes("pick")) {
      title = `${actor}拿起了身边的物件。`;
    } else if (event.kind.includes("expression") && expression !== null) {
      title = `${actor}说：“${expression.display_text}”`;
    } else if (event.kind.includes("time") || event.kind.includes("step")) {
      title = "世界向前推进了一步。";
    }
    return {
      kicker: `世界步 ${event.world_step} · 事件 ${event.sequence}`,
      title,
      detail: reason,
    };
  }

  function renderWorldActor(actor, authoritative, sceneId) {
    const expression = latestExpressionForScene(authoritative, sceneId, actor.actor_id);
    const carried = objectsForActor(authoritative, actor.actor_id);
    const pending = actor.pending_move;
    const movement =
      pending === null
        ? ""
        : `<div class="movement-mini">
            <progress value="${pending.progress_work_u64}" max="${pending.required_work_u64}"
              aria-label="${escapeHtml(`${actor.display_name} 的移动进度`)}"></progress>
            ${pending.progress_work_u64} / ${pending.required_work_u64}
          </div>`;
    return `
      <article class="world-actor" data-actor-id="${escapeHtml(actor.actor_id)}"
        data-moving="${pending === null ? "false" : "true"}">
        ${
          expression === null
            ? ""
            : `<p class="actor-bubble"><span aria-hidden="true">${escapeHtml(
                expression.emoji,
              )}</span> ${escapeHtml(expression.display_text)}</p>`
        }
        <div class="actor-token" aria-hidden="true">${escapeHtml(actorInitial(actor))}</div>
        <strong class="actor-name">${escapeHtml(actor.display_name)}</strong>
        <span class="actor-action">${escapeHtml(actionLabel(actor.current_action))}</span>
        ${movement}
        ${carried
          .map(
            (objectRecord) =>
              `<span class="carried-object" data-object-id="${escapeHtml(
                objectRecord.object_id,
              )}">◆ ${escapeHtml(objectRecord.display_name)}</span>`,
          )
          .join("")}
      </article>`;
  }

  function renderWorldScene(scene, index, state) {
    const authoritative = state.authoritative;
    const actors = scene.occupant_actor_ids.map(
      (actorId) => authoritative.actors.byId[actorId],
    );
    const looseObjects = authoritative.objects.order
      .map((objectId) => authoritative.objects.byId[objectId])
      .filter(
        (objectRecord) =>
          objectRecord.current_scene_id === scene.scene_id &&
          objectRecord.holder_actor_id === null,
      );
    const selected = state.presentation.selectedSceneId === scene.scene_id;
    return `
      <section class="place-node scene-position-${index + 1}"
        data-kind="${escapeHtml(scene.scene_type)}" data-selected="${selected}"
        aria-labelledby="world-scene-title-${escapeHtml(scene.scene_id)}">
        <button type="button" class="place-label" data-action="select-scene"
          data-scene-id="${escapeHtml(scene.scene_id)}"
          data-focus-key="world-scene-${escapeHtml(scene.scene_id)}"
          aria-label="查看${escapeHtml(scene.display_name)}的技术细节">
          <span>
            <span class="place-type">${scene.scene_type === "route" ? "ROUTE" : "PLACE"}</span>
            <strong id="world-scene-title-${escapeHtml(scene.scene_id)}">${escapeHtml(scene.display_name)}</strong>
          </span>
          <span class="resident-count">${actors.length} 人</span>
        </button>
        <span class="place-ground">
          ${
            actors.length > 0
              ? actors.map((actor) => renderWorldActor(actor, authoritative, scene.scene_id)).join("")
              : '<span class="empty-place">此刻无人停留</span>'
          }
          ${looseObjects
            .map(
              (objectRecord) =>
                `<span class="ground-object" data-object-id="${escapeHtml(
                  objectRecord.object_id,
                )}">◆ ${escapeHtml(objectRecord.display_name)}</span>`,
            )
            .join("")}
        </span>
      </section>`;
  }

  function renderMarkup(state) {
    if (!state || !state.authoritative || state.transport.error !== null) {
      return renderTechnicalMarkup(state);
    }
    const authoritative = state.authoritative;
    const beat = storyBeat(authoritative);
    const statusLabel = {
      ready: "等待故事",
      fetching: "世界读取中",
      playing: "故事正在发生",
      caught_up: "已抵达此刻",
      error: "世界已暂停",
    }[state.transport.status] ?? state.transport.status;
    const availableHead = Math.max(
      authoritative.appliedSequence,
      state.transport.availableHeadSequence,
      1,
    );
    const progress = Math.min(
      100,
      Math.round((authoritative.appliedSequence / availableHead) * 100),
    );
    const routeSceneIds = authoritative.scenes.order.filter(
      (sceneId) => authoritative.scenes.byId[sceneId].scene_type === "route",
    );
    const placeSceneIds = authoritative.scenes.order.filter(
      (sceneId) => authoritative.scenes.byId[sceneId].scene_type !== "route",
    );
    const visualSceneOrder =
      placeSceneIds.length >= 2
        ? [placeSceneIds[0], ...routeSceneIds, ...placeSceneIds.slice(1)]
        : authoritative.scenes.order;
    const worldScenes = visualSceneOrder
      .map((sceneId, index) =>
        renderWorldScene(authoritative.scenes.byId[sceneId], index, state),
      )
      .join("");
    return `
      <section class="world-shell" aria-label="抽象小世界回放">
        <div class="world-hud">
          <p class="world-title"><span class="live-dot" aria-hidden="true"></span><strong>第 ${
            authoritative.appliedWorldStep
          } 步</strong><span>· 小世界实况</span></p>
          <p class="world-status" role="status" aria-live="polite"
            data-testid="transport-status"><span>${escapeHtml(statusLabel)}</span><strong>● 只读</strong></p>
        </div>
        <div class="world-stage" data-camera="${escapeHtml(
          state.presentation.camera,
        )}" data-testid="scene-stage">
          <div class="world-map">
            <div class="road-network" aria-hidden="true"></div>
            ${worldScenes}
          </div>
        </div>
        <section class="story-deck" aria-label="故事与播放控制">
          <div class="story-copy">
            <p class="section-kicker">${escapeHtml(beat.kicker)}</p>
            <h2>${escapeHtml(beat.title)}</h2>
            <p>${escapeHtml(beat.detail)}</p>
          </div>
          <div class="control-group">
            <button type="button" class="primary-control" data-action="toggle-play"
              data-focus-key="toggle-play" aria-pressed="${state.presentation.playing ? "true" : "false"}">
              ${state.presentation.playing ? "Ⅱ 暂停" : "▶ 继续"}
            </button>
            <button type="button" class="icon-button" data-action="replay"
              data-focus-key="replay" aria-label="从头重播">↺</button>
            <button type="button" class="icon-button" data-action="toggle-camera"
              data-focus-key="camera" aria-pressed="${state.presentation.camera === "detail" ? "true" : "false"}"
              aria-label="切换世界镜头">${state.presentation.camera === "detail" ? "近" : "远"}</button>
            <label>速度
              <select data-action="rate" data-focus-key="rate" aria-label="播放速度">
                ${[0.5, 1, 2, 4]
                  .map(
                    (rate) =>
                      `<option value="${rate}" ${state.presentation.rate === rate ? "selected" : ""}>${rate}×</option>`,
                  )
                  .join("")}
              </select>
            </label>
          </div>
          <div class="timeline" aria-hidden="true"><span class="timeline-fill"
            style="--timeline-progress: ${progress}%"></span></div>
        </section>
      </section>
      <details class="developer-view">
        <summary>开发者视图 · 场景、原始事件与校验信息</summary>
        ${renderTechnicalMarkup(state)}
      </details>
    `;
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
      state && state.transport && state.transport.status === "fetching"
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

  // @section Same-origin read-only browser controller

  async function readJson(fetchImpl, url, signal) {
    const response = await fetchImpl(url, {
      method: "GET",
      headers: { Accept: "application/json" },
      cache: "no-store",
      credentials: "same-origin",
      signal,
    });
    let payload;
    try {
      payload = await response.json();
    } catch (_error) {
      throw new ProjectionContractError(
        `GET ${url} 未返回有效 JSON。`,
        "invalid_json_response",
      );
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
      throw new ProjectionContractError(`GET ${url} 失败：${message}`, code);
    }
    return payload;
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

  function createBrowserController(options) {
    const rootElement = options.rootElement;
    contract(rootElement && typeof rootElement === "object", "rootElement 缺失。");
    const fetchImpl = options.fetchImpl ?? globalScope.fetch?.bind(globalScope);
    contract(typeof fetchImpl === "function", "浏览器缺少 fetch。");
    const timerApi = options.timerApi ?? globalScope;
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

    let state = null;
    let generation = 0;
    let abortController = null;
    let pollTimer = null;
    let pumping = false;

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
      pumping = false;
    }

    function fail(error) {
      if (error && error.name === "AbortError") {
        return;
      }
      const normalized =
        error instanceof ProjectionContractError
          ? error
          : new ProjectionContractError("只读页面发生未预期错误。", "unexpected_error");
      if (state === null) {
        rootElement.innerHTML = `
          <section class="error-card" role="alert" data-testid="fatal-error">
            <p class="section-kicker">启动失败</p>
            <h2>无法读取权威 snapshot</h2>
            <p>${escapeHtml(normalized.message)}</p>
            <button type="button" data-action="replay">重新读取 snapshot</button>
          </section>
        `;
        return;
      }
      state.transport.status = "error";
      state.transport.error = {
        code: normalized.code,
        message: normalized.message,
      };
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

    function schedulePoll(localGeneration, delayMs) {
      if (generation !== localGeneration || state === null || state.transport.error) {
        return;
      }
      if (pollTimer !== null) {
        timerApi.clearTimeout(pollTimer);
      }
      pollTimer = timerApi.setTimeout(() => {
        pollTimer = null;
        void pump(localGeneration);
      }, delayMs);
    }

    async function pump(localGeneration = generation) {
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
        schedulePoll(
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

    async function boot() {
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
        await pump(localGeneration);
      } catch (error) {
        abortController = null;
        if (generation === localGeneration) {
          fail(error);
        }
      }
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
      if (action === "replay") {
        void boot();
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
      } else if (action === "toggle-play") {
        state = withPlaying(state, !state.presentation.playing);
        render();
        if (state.presentation.playing) {
          void pump(generation);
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
      replay: boot,
      pump,
      getState: currentState,
      stop() {
        generation += 1;
        clearNetworkWork();
      },
    };
  }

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
    ProjectionContractError,
    validateSnapshot,
    validateAuthoritativeProjection,
    createClientState,
    validateEventsPage,
    planEventsPage,
    applyEventsPage,
    authoritativeFingerprint,
    withSelectedScene,
    withPlaying,
    withRate,
    withCamera,
    snapshotRequestUrl,
    eventsRequestUrl,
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
