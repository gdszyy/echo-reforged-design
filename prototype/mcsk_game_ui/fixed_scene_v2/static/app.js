(function residentGameModule(globalScope) {
  "use strict";

  // @section:frozen_local_reference_bootstrap

  const REQUEST_SCHEMA = "mcsk-game-read-view-request-v2";
  const AUTH_SCHEMA = "mcsk-game-read-authorization-v2";
  const SNAPSHOT_SCHEMA = "mcsk-game-read-v2";
  const PROJECTION_VERSION = "mcsk-game-projection-v2";
  const SESSION_SCHEMA = "mcsk-resident-game-session-v1";
  const STEP_SCHEMA = "mcsk-resident-game-step-v1";
  const PAGE_SCHEMA = "mcsk-game-evidence-page-v2";
  const DETAIL_SCHEMA = "mcsk-game-evidence-detail-v2";
  const PUBLIC_EXPLANATION = "mcsk-resident-explanation-public-v1";
  const SELF_EXPLANATION = "mcsk-resident-explanation-self-v1";
  const AUDIT_EXPLANATION = "mcsk-resident-explanation-audit-v1";
  const PUBLIC_EVIDENCE = "mcsk-evidence-public-v1";
  const SELF_EVIDENCE = "mcsk-evidence-self-v1";
  const AUDIT_EVIDENCE = "mcsk-evidence-audit-v1";
  const STORAGE_SCHEMA = "mcsk-resident-game-browser-session-v1";
  const STORAGE_PREFIX = "mcsk.resident-game-v2.session";
  const STEP_INTERVAL_MS = 2_000;
  const PLAYBACK_INTERVALS_MS = Object.freeze([2_000, 4_000, 8_000]);
  const DEFAULT_PLAYBACK_BATCH = 3;
  const OBSERVATION_LOG_LIMIT = 21;
  const PARENT_SOCIAL_PROJECTION = "mcsk-resident-action-evidence-v10-draft";

  const INITIAL_SOURCE = Object.freeze({
    config_hash: "797c286d8a24d21b246c716117dd64c82737e984e037911aea2bde06632c3a88",
    head_sequence: 1754,
    head_event_id: "e000001754:a6e3593c941508f3",
    head_event_hash: "e6f268cd23aebd27873d28f1db24c51a28b5713ff5faa9bbf5b7e04aea65fb6a",
    state_hash: "b7887c8c1d6dc1b4d3811b20d9b183d62dad502d2e0d94859d46a5728585cc67",
  });

  const APPROVED_PACK_REFS = Object.freeze([
    Object.freeze({
      pack_kind: "read_v2_contract",
      pack_id: "m8-parent-read_v2_contract-calibration",
      pack_version: "v2",
      packet_id: "M8",
      status: "CALIBRATION_ONLY",
      content_sha256: "f2fb43e526e1d8c0715e5218ccbf3fccbe1e0c7c3d1f5962e8457034877d3a00",
    }),
    Object.freeze({
      pack_kind: "joint_fixture_evidence",
      pack_id: "m8-parent-joint_fixture_evidence-calibration",
      pack_version: "v2",
      packet_id: "M8",
      status: "CALIBRATION_ONLY",
      content_sha256: "a82ed0ff862fdb9724c30f144fe3e241ae22fcc42977e0999ba95914b1e1d2a1",
    }),
    Object.freeze({
      pack_kind: "session_runtime",
      pack_id: "m8-parent-session_runtime-calibration",
      pack_version: "v2",
      packet_id: "M8",
      status: "CALIBRATION_ONLY",
      content_sha256: "e54d33cfaea8a140414ee69ff3605b4ba6e480f752073928d7f18f28c7bb1273",
    }),
    Object.freeze({
      pack_kind: "ui_performance",
      pack_id: "m8-parent-ui_performance-calibration",
      pack_version: "v2",
      packet_id: "M8",
      status: "CALIBRATION_ONLY",
      content_sha256: "1680718f4028aa580ffabe84ec541fa07e400f5b66e07993fe337c4f1242be5a",
    }),
  ]);

  const BINDINGS = Object.freeze({
    public: Object.freeze({ view: "public", actorScope: "public" }),
    self: Object.freeze({ view: "self", actorScope: "p003" }),
    audit: Object.freeze({ view: "audit", actorScope: "all" }),
  });

  const PLACE_PRESENTATION = Object.freeze({
    settlement: Object.freeze({ label: "石坳镇", slot: "settlement" }),
    field: Object.freeze({ label: "北坡农田", slot: "field" }),
    mine: Object.freeze({ label: "板岩矿场", slot: "mine" }),
    outpost: Object.freeze({ label: "南方商站", slot: "outpost" }),
    river: Object.freeze({ label: "河湾", slot: "river" }),
  });

  const OPERATION_LABELS = Object.freeze({
    remain: "留在原地观察",
    consume_resource: "使用资源",
    gather_resource: "采集资源",
    transfer_resource: "转交物资",
    transform_resource: "加工资源",
    move: "沿道路移动",
    rest_body: "休息",
    provide_basic_care: "提供基础照料",
    emit_signal: "发出公开信号",
  });

  function clone(value) {
    return JSON.parse(JSON.stringify(value));
  }

  function bootstrapRequest(view) {
    const binding = BINDINGS[view];
    if (!binding) {
      throw new ProjectionContractError("reference view is not registered");
    }
    return {
      schema_version: REQUEST_SCHEMA,
      view: binding.view,
      actor_scope: binding.actorScope,
      authorization: {
        schema_version: AUTH_SCHEMA,
        authorization_id: `m8-parent-v13-${binding.view}-${binding.actorScope}-reference`,
        view: binding.view,
        actor_scope: binding.actorScope,
        grant_source: "local-reference-factory-no-production-identity",
      },
      source: clone(INITIAL_SOURCE),
      approved_pack_refs: clone(APPROVED_PACK_REFS),
    };
  }

  // @section:strict_contract_validation

  class ProjectionContractError extends Error {
    constructor(message) {
      super(message);
      this.name = "ProjectionContractError";
    }
  }

  class RequestError extends Error {
    constructor(status, code, message) {
      super(message);
      this.name = "RequestError";
      this.status = status;
      this.code = code;
    }
  }

  function requireContract(condition, message) {
    if (!condition) {
      throw new ProjectionContractError(message);
    }
  }

  function isObject(value) {
    return value !== null && typeof value === "object" && !Array.isArray(value);
  }

  function exactObject(value, fields, label) {
    requireContract(isObject(value), `${label} must be an object`);
    const actual = Object.keys(value).sort();
    const expected = [...fields].sort();
    requireContract(
      actual.length === expected.length && actual.every((key, index) => key === expected[index]),
      `${label} fields must be exact`,
    );
    return value;
  }

  function requireString(value, label) {
    requireContract(typeof value === "string" && value.length > 0 && value.trim() === value, `${label} must be a canonical string`);
    return value;
  }

  function requireInteger(value, label) {
    requireContract(Number.isSafeInteger(value) && value >= 0, `${label} must be a non-negative safe integer`);
    return value;
  }

  function requireSha(value, label) {
    requireContract(typeof value === "string" && /^[0-9a-f]{64}$/.test(value), `${label} must be a lowercase SHA-256`);
    return value;
  }

  function deepEqual(left, right) {
    return canonicalStringify(left) === canonicalStringify(right);
  }

  function validateSource(value, label = "source") {
    exactObject(value, ["config_hash", "head_sequence", "head_event_id", "head_event_hash", "state_hash"], label);
    requireSha(value.config_hash, `${label}.config_hash`);
    requireInteger(value.head_sequence, `${label}.head_sequence`);
    requireString(value.head_event_id, `${label}.head_event_id`);
    requireSha(value.head_event_hash, `${label}.head_event_hash`);
    requireSha(value.state_hash, `${label}.state_hash`);
    return value;
  }

  function validatePackRef(value, label) {
    exactObject(value, ["pack_kind", "pack_id", "pack_version", "packet_id", "status", "content_sha256"], label);
    for (const field of ["pack_kind", "pack_id", "pack_version", "packet_id", "status"]) {
      requireString(value[field], `${label}.${field}`);
    }
    requireSha(value.content_sha256, `${label}.content_sha256`);
    requireContract(value.packet_id === "M8", `${label} must belong to M8`);
    return value;
  }

  function validateReadRequest(value, expectedView = null) {
    exactObject(value, ["schema_version", "view", "actor_scope", "authorization", "source", "approved_pack_refs"], "read request");
    requireContract(value.schema_version === REQUEST_SCHEMA, "read request schema is unsupported");
    requireContract(Object.hasOwn(BINDINGS, value.view), "read request view is unknown");
    if (expectedView !== null) {
      requireContract(value.view === expectedView, "read request view differs from local factory selection");
    }
    const binding = BINDINGS[value.view];
    requireContract(value.actor_scope === binding.actorScope, "read request actor scope is invalid");
    exactObject(value.authorization, ["schema_version", "authorization_id", "view", "actor_scope", "grant_source"], "authorization");
    requireContract(value.authorization.schema_version === AUTH_SCHEMA, "authorization schema is unsupported");
    requireString(value.authorization.authorization_id, "authorization.authorization_id");
    requireString(value.authorization.grant_source, "authorization.grant_source");
    requireContract(value.authorization.view === value.view && value.authorization.actor_scope === value.actor_scope, "authorization differs from view binding");
    requireContract(value.authorization.authorization_id === `m8-parent-v13-${value.view}-${value.actor_scope}-reference`, "authorization ID differs from the parent reference factory");
    requireContract(value.authorization.grant_source === "local-reference-factory-no-production-identity", "authorization grant source differs from the local reference factory");
    validateSource(value.source, "read request source");
    requireContract(Array.isArray(value.approved_pack_refs) && value.approved_pack_refs.length === 4, "approved pack refs must contain four M8 refs");
    value.approved_pack_refs.forEach((ref, index) => validatePackRef(ref, `approved pack ref ${index}`));
    const kinds = value.approved_pack_refs.map((ref) => ref.pack_kind);
    requireContract(new Set(kinds).size === 4, "approved pack ref kinds must be unique");
    requireContract(deepEqual(value.approved_pack_refs, APPROVED_PACK_REFS), "approved pack refs differ from the frozen calibration binding");
    return value;
  }

  const PUBLIC_EXPLANATION_FIELDS = ["schema_version", "actor_id", "action_or_wait", "settlement", "why_status", "public_evidence_refs"];
  const SELF_EXPLANATION_FIELDS = [...PUBLIC_EXPLANATION_FIELDS, "body", "needs", "goals", "candidates", "selected", "unselected", "knowledge", "beliefs", "relations", "private_evidence_refs"];
  const AUDIT_EXPLANATION_FIELDS = [...SELF_EXPLANATION_FIELDS, "owner_actor_id", "causal_chain", "audit_evidence_refs", "unknowns"];
  const PRIVATE_KEY_NAMES = new Set(["body", "needs", "goals", "candidates", "selected", "unselected", "knowledge", "beliefs", "relations", "private_evidence_refs", "owner_actor_id", "causal_chain", "audit_evidence_refs", "audit_payload", "self_detail"]);

  function containsForbiddenKey(value, forbidden = PRIVATE_KEY_NAMES) {
    if (Array.isArray(value)) {
      return value.some((item) => containsForbiddenKey(item, forbidden));
    }
    if (!isObject(value)) {
      return false;
    }
    return Object.entries(value).some(([key, item]) => forbidden.has(key) || containsForbiddenKey(item, forbidden));
  }

  function validateAction(value, label) {
    if (value === null) {
      return value;
    }
    exactObject(value, ["operation", "status", "reason", "world_step", "event_id", "target_actor_id"], label);
    requireInteger(value.world_step, `${label}.world_step`);
    requireString(value.event_id, `${label}.event_id`);
    return value;
  }

  function validateExplanation(value, snapshotView, actorId, actorScope) {
    requireContract(isObject(value), "resident explanation must be an object");
    if (value.schema_version === PUBLIC_EXPLANATION) {
      exactObject(value, PUBLIC_EXPLANATION_FIELDS, "public explanation");
      requireContract(!containsForbiddenKey(value), "public explanation contains private or audit fields");
    } else if (value.schema_version === SELF_EXPLANATION) {
      exactObject(value, SELF_EXPLANATION_FIELDS, "self explanation");
      requireContract(snapshotView === "self" && actorId === actorScope, "self explanation leaked outside the actor scope");
      requireContract(value.body.actor_id === actorId, "self body owner differs from resident");
    } else if (value.schema_version === AUDIT_EXPLANATION) {
      exactObject(value, AUDIT_EXPLANATION_FIELDS, "audit explanation");
      requireContract(snapshotView === "audit", "audit explanation leaked outside audit view");
      requireContract(value.owner_actor_id === actorId, "audit explanation owner differs from resident");
      requireContract(Array.isArray(value.unknowns), "audit unknowns must be a list");
    } else {
      throw new ProjectionContractError("resident explanation schema is unknown");
    }
    if (value.schema_version !== PUBLIC_EXPLANATION) {
      const social = value.relations;
      if (social.schema_version === PARENT_SOCIAL_PROJECTION) {
        exactObject(social, ["schema_version", "relation", "threat", "coordination", "authorization_effect"], "parent social evidence");
        requireContract(social.authorization_effect === "none", "parent social evidence gained authority");
        requireContract(social.relation.audience_actor_id === actorId, "relation audience differs from resident");
        requireContract(social.relation.recognizer_write_authority === false, "relation recognizer gained write authority");
        requireContract(social.threat.audience_actor_id === actorId, "threat audience differs from resident");
        requireContract(social.threat.public_reputation === null && social.threat.recognition === null, "threat read invented reputation or recognition");
        requireContract(social.coordination.audience_actor_id === actorId, "coordination audience differs from resident");
        requireContract(social.coordination.authorization_effect === "none", "coordination certificates gained authority");
        requireContract(social.coordination.input_integrity.read_only_verified === true, "coordination read changed its input ledger");
      } else {
        requireContract(social.audience_actor_id === actorId, "relation audience differs from resident");
        requireContract(social.recognizer_write_authority === false, "relation recognizer gained write authority");
      }
    }
    requireContract(value.actor_id === actorId, "explanation actor differs from resident");
    validateAction(value.settlement, "explanation settlement");
    requireContract(Array.isArray(value.public_evidence_refs), "public evidence refs must be a list");
    return value;
  }

  function validateSnapshot(value, expectedRequest = null) {
    exactObject(value, ["schema_version", "projection_version", "run_id", "view", "actor_scope", "authorization_id", "approved_pack_refs", "source", "as_of_world_step", "world", "residents", "evidence_index", "recognizers"], "game-read-v2 snapshot");
    requireContract(value.schema_version === SNAPSHOT_SCHEMA, "snapshot schema is unsupported");
    requireContract(value.projection_version === PROJECTION_VERSION, "snapshot projection is unsupported");
    requireString(value.run_id, "snapshot run_id");
    requireContract(Object.hasOwn(BINDINGS, value.view), "snapshot view is unknown");
    requireContract(value.actor_scope === BINDINGS[value.view].actorScope, "snapshot actor scope is invalid");
    requireInteger(value.as_of_world_step, "snapshot world step");
    validateSource(value.source, "snapshot source");
    value.approved_pack_refs.forEach((ref, index) => validatePackRef(ref, `snapshot pack ref ${index}`));
    if (expectedRequest !== null) {
      validateReadRequest(expectedRequest, value.view);
      requireContract(value.actor_scope === expectedRequest.actor_scope, "snapshot scope differs from request");
      requireContract(value.authorization_id === expectedRequest.authorization.authorization_id, "snapshot authorization differs from request");
      requireContract(deepEqual(value.source, expectedRequest.source), "snapshot source differs from request");
      requireContract(deepEqual(value.approved_pack_refs, expectedRequest.approved_pack_refs), "snapshot packs differ from request");
    }

    exactObject(value.world, ["selected_scene_id", "scenes", "public_actions", "resource_ledger", "public_claims"], "snapshot world");
    requireContract(Array.isArray(value.world.scenes) && value.world.scenes.length === 11, "snapshot world must contain eleven exact scenes");
    const sceneIds = new Set();
    value.world.scenes.forEach((scene) => {
      exactObject(scene, ["scene_id", "display_name", "scene_type", "parent_scene_id", "exit_scene_ids", "occupant_actor_ids"], "scene");
      requireString(scene.scene_id, "scene.scene_id");
      requireContract(!sceneIds.has(scene.scene_id), "scene IDs must be unique");
      sceneIds.add(scene.scene_id);
      requireContract(["persistent", "route", "interior"].includes(scene.scene_type), "scene type is unknown");
      requireContract(Array.isArray(scene.exit_scene_ids) && Array.isArray(scene.occupant_actor_ids), "scene links and occupants must be lists");
    });
    for (const scene of value.world.scenes) {
      scene.exit_scene_ids.forEach((sceneId) => requireContract(sceneIds.has(sceneId), "scene exit points outside the projection"));
      if (scene.parent_scene_id !== null) {
        requireContract(sceneIds.has(scene.parent_scene_id), "interior parent points outside the projection");
      }
    }
    requireContract(Array.isArray(value.world.public_actions), "public actions must be a list");
    value.world.public_actions.forEach((action, index) => validateAction(action, `world public action ${index}`));
    requireContract(Array.isArray(value.world.resource_ledger), "resource ledger must be a list");
    value.world.resource_ledger.forEach((account) => {
      exactObject(account, ["account_id", "account_kind", "owner_id", "location_id", "balances"], "resource account");
      exactObject(account.balances, ["food", "ore", "marker", "water", "basic_care", "thermal_support", "fuel"], "resource balances");
      Object.values(account.balances).forEach((amount) => requireInteger(amount, "resource balance"));
      if (value.view === "public") {
        requireContract(account.account_kind !== "actor", "public snapshot leaked an actor account");
      }
      if (value.view === "self" && account.account_kind === "actor") {
        requireContract(account.owner_id === value.actor_scope, "self snapshot leaked another actor account");
      }
    });
    requireContract(Array.isArray(value.world.public_claims), "public claims must be a list");
    value.world.public_claims.forEach((claim) => {
      exactObject(claim, ["claim_event_id", "claimant_actor_id", "world_step", "statement", "truth_status", "source_event_ids"], "public claim");
      requireContract(claim.truth_status === "PUBLIC_CLAIM_NOT_SETTLED_TRUTH", "public claim was promoted to truth");
    });

    requireContract(Array.isArray(value.residents) && value.residents.length === 8, "snapshot must contain exactly eight residents");
    const residentIds = new Set();
    value.residents.forEach((resident) => {
      exactObject(resident, ["actor_id", "display_name", "alive", "stage", "current_scene_id", "public_action", "explanation"], "resident");
      requireString(resident.actor_id, "resident.actor_id");
      requireContract(!residentIds.has(resident.actor_id), "resident IDs must be unique");
      residentIds.add(resident.actor_id);
      requireContract(sceneIds.has(resident.current_scene_id), "resident points outside the scene projection");
      validateAction(resident.public_action, "resident public action");
      validateExplanation(resident.explanation, value.view, resident.actor_id, value.actor_scope);
      if (value.view === "public") {
        requireContract(resident.explanation.schema_version === PUBLIC_EXPLANATION, "public snapshot contains a private explanation");
      }
    });
    for (const scene of value.world.scenes) {
      scene.occupant_actor_ids.forEach((actorId) => requireContract(residentIds.has(actorId), "scene contains an unknown actor"));
    }

    exactObject(value.evidence_index, ["visible_record_count", "partition_counts", "head_sequence", "head_state_hash"], "evidence index");
    exactObject(value.evidence_index.partition_counts, ["WORLD/SETTLED FACT", "ACTOR-PRIVATE STATE", "OBSERVATION/CLAIM/BELIEF"], "partition counts");
    requireContract(value.evidence_index.head_sequence === value.source.head_sequence, "evidence head differs from source");
    requireContract(value.evidence_index.head_state_hash === value.source.state_hash, "evidence state hash differs from source");
    requireContract(Array.isArray(value.recognizers), "snapshot recognizers must be a list");
    const recognizerIds = new Set(value.recognizers.map((row) => row.recognizer_id));
    const parentRecognizers = recognizerIds.has("threat-contact-evidence") && recognizerIds.has("coordination-evidence");
    requireContract(Array.isArray(value.recognizers) && value.recognizers.length === (parentRecognizers ? 8 : 6), "snapshot recognizer registry size is invalid");
    value.recognizers.forEach((recognizer) => {
      exactObject(recognizer, ["recognizer_id", "display_name", "status", "source_event_ids", "write_authority"], "recognizer");
      requireContract(recognizer.write_authority === false, "recognizer gained write authority");
      requireContract(["READ_ONLY_AVAILABLE", "UNAVAILABLE_NOT_AUTHORIZED"].includes(recognizer.status), "recognizer status is unsupported");
    });
    for (const id of ["religion", "sacred"]) {
      requireContract(value.recognizers.find((row) => row.recognizer_id === id)?.status === "UNAVAILABLE_NOT_AUTHORIZED", `${id} must remain unavailable`);
    }
    if (parentRecognizers) {
      for (const id of ["threat-contact-evidence", "coordination-evidence", "ritual", "legitimacy", "order"]) {
        requireContract(value.recognizers.find((row) => row.recognizer_id === id)?.status === "READ_ONLY_AVAILABLE", `${id} parent evidence must be read-only available`);
      }
    }
    return value;
  }

  function validateSessionEnvelope(value, expectedRequest = null) {
    exactObject(value, ["schema_version", "session_id", "run_id", "lifecycle_state", "persistence_mode", "step_interval_ms", "max_world_steps", "world_step", "head_sequence", "state_hash", "source", "read_request", "snapshot"], "resident session envelope");
    requireContract(value.schema_version === SESSION_SCHEMA, "resident session schema is unsupported");
    requireString(value.session_id, "session_id");
    requireString(value.run_id, "run_id");
    requireContract(["ready", "ended", "faulted"].includes(value.lifecycle_state), "resident session lifecycle is unknown");
    requireContract(value.persistence_mode === "process_memory", "resident session persistence mode changed");
    requireContract(value.step_interval_ms === STEP_INTERVAL_MS, "resident session interval differs from M8 pack");
    requireContract(value.max_world_steps === 20, "resident session stop differs from M8 pack");
    requireInteger(value.world_step, "resident session world_step");
    requireInteger(value.head_sequence, "resident session head_sequence");
    requireSha(value.state_hash, "resident session state_hash");
    validateSource(value.source, "resident session source");
    validateReadRequest(value.read_request, value.snapshot.view);
    validateSnapshot(value.snapshot, value.read_request);
    requireContract(value.session_id.length > 0 && value.run_id === value.snapshot.run_id, "session run differs from snapshot");
    requireContract(value.world_step === value.snapshot.as_of_world_step, "session step differs from snapshot");
    requireContract(value.head_sequence === value.source.head_sequence, "session head differs from source");
    requireContract(value.state_hash === value.source.state_hash, "session state hash differs from source");
    requireContract(deepEqual(value.source, value.read_request.source), "session source differs from bound request");
    if (expectedRequest !== null) {
      requireContract(deepEqual(value.read_request, expectedRequest), "session read binding differs from submitted request");
    }
    return value;
  }

  function validateStepReceipt(value, priorSession, requestId) {
    exactObject(value, ["schema_version", "session_id", "run_id", "request_id", "expected_world_step", "applied_world_step", "from_source", "to_source", "session"], "resident step receipt");
    requireContract(value.schema_version === STEP_SCHEMA, "resident step schema is unsupported");
    requireContract(value.session_id === priorSession.session_id && value.run_id === priorSession.run_id, "resident step crossed its session or run");
    requireContract(value.request_id === requestId, "resident step request ID differs");
    requireContract(value.expected_world_step === priorSession.world_step, "resident step expected head differs");
    requireContract(value.applied_world_step === priorSession.world_step + 1, "resident step did not advance exactly once");
    requireContract(deepEqual(value.from_source, priorSession.source), "resident step from-source differs");
    validateSessionEnvelope(value.session);
    requireContract(deepEqual(value.to_source, value.session.source), "resident step to-source differs");
    return value;
  }

  function validateEvidenceRecord(value, view) {
    requireContract(isObject(value), "evidence record must be an object");
    const common = ["schema_version", "evidence_id", "sequence", "tick", "kind", "semantic_partition", "source_event_ids", "payload_sha256"];
    if (value.schema_version === PUBLIC_EVIDENCE) {
      exactObject(value, [...common, "public_summary"], "public evidence record");
      exactObject(value.public_summary, ["actor_id", "status", "reason", "contact_outcome", "response_kind", "proposal_id", "transition", "outcome_kind", "authorization_effect"], "public evidence summary");
      requireContract(value.public_summary.authorization_effect === "none", "public evidence summary gained authority");
      requireContract(!containsForbiddenKey(value), "public evidence contains a private or audit payload");
    } else if (value.schema_version === SELF_EVIDENCE) {
      exactObject(value, [...common, "owner_actor_id", "self_detail"], "self evidence record");
      requireContract(view === "self", "self evidence leaked outside self view");
    } else if (value.schema_version === AUDIT_EVIDENCE) {
      exactObject(value, [...common, "scope", "owner_actor_id", "phase", "audit_payload"], "audit evidence record");
      requireContract(view === "audit", "audit evidence leaked outside audit view");
    } else {
      throw new ProjectionContractError("evidence record schema is unknown");
    }
    requireString(value.evidence_id, "evidence_id");
    requireInteger(value.sequence, "evidence sequence");
    requireInteger(value.tick, "evidence tick");
    requireString(value.kind, "evidence kind");
    requireContract(["WORLD/SETTLED FACT", "ACTOR-PRIVATE STATE", "OBSERVATION/CLAIM/BELIEF", "READ-ONLY INFERENCE", "UNKNOWN/REDACTED"].includes(value.semantic_partition), "evidence semantic partition is unknown");
    requireContract(Array.isArray(value.source_event_ids), "evidence source IDs must be a list");
    requireSha(value.payload_sha256, "evidence payload hash");
    return value;
  }

  async function validateEvidencePage(value, session) {
    exactObject(value, ["schema_version", "projection_version", "run_id", "view", "actor_scope", "authorization_id", "source", "after_sequence", "next_sequence", "head_sequence", "head_world_step", "head_state_hash", "has_more", "records", "page_hash"], "evidence page");
    requireContract(value.schema_version === PAGE_SCHEMA && value.projection_version === PROJECTION_VERSION, "evidence page version is unsupported");
    requireContract(value.run_id === session.run_id && value.view === session.snapshot.view && value.actor_scope === session.snapshot.actor_scope, "evidence page crossed its read binding");
    requireContract(value.authorization_id === session.snapshot.authorization_id, "evidence page authorization differs");
    requireContract(deepEqual(value.source, session.source), "evidence page source differs from session");
    requireInteger(value.after_sequence, "evidence after sequence");
    requireInteger(value.next_sequence, "evidence next sequence");
    requireInteger(value.head_sequence, "evidence head sequence");
    requireContract(value.after_sequence <= value.next_sequence && value.next_sequence <= value.head_sequence, "evidence cursor is not monotonic");
    requireContract(value.head_sequence === session.head_sequence && value.head_world_step === session.world_step && value.head_state_hash === session.state_hash, "evidence page head differs from session");
    requireContract(value.has_more === (value.next_sequence < value.head_sequence), "evidence has_more differs from raw cursor position");
    requireContract(Array.isArray(value.records) && value.records.length <= 100, "evidence page records exceed the M8 pack");
    let previous = value.after_sequence;
    for (const record of value.records) {
      validateEvidenceRecord(record, value.view);
      requireContract(record.sequence > previous && record.sequence <= value.next_sequence, "visible evidence sequence is not strictly increasing");
      previous = record.sequence;
    }
    requireSha(value.page_hash, "evidence page hash");
    const withoutHash = clone(value);
    delete withoutHash.page_hash;
    requireContract(await sha256Hex(canonicalStringify(withoutHash)) === value.page_hash, "evidence page canonical hash differs");
    return value;
  }

  function validateEvidenceDetail(value, session, evidenceId) {
    exactObject(value, ["schema_version", "projection_version", "run_id", "view", "actor_scope", "authorization_id", "source", "record"], "evidence detail");
    requireContract(value.schema_version === DETAIL_SCHEMA && value.projection_version === PROJECTION_VERSION, "evidence detail version is unsupported");
    requireContract(value.run_id === session.run_id && value.view === session.snapshot.view && value.actor_scope === session.snapshot.actor_scope, "evidence detail crossed its read binding");
    requireContract(value.authorization_id === session.snapshot.authorization_id, "evidence detail authorization differs");
    requireContract(deepEqual(value.source, session.source), "evidence detail source differs from session");
    validateEvidenceRecord(value.record, value.view);
    requireContract(value.record.evidence_id === evidenceId, "evidence detail ID differs from request");
    return value;
  }

  function canonicalStringify(value) {
    if (value === null || typeof value !== "object") {
      return JSON.stringify(value);
    }
    if (Array.isArray(value)) {
      return `[${value.map((item) => canonicalStringify(item)).join(",")}]`;
    }
    return `{${Object.keys(value).sort().map((key) => `${JSON.stringify(key)}:${canonicalStringify(value[key])}`).join(",")}}`;
  }

  async function sha256Hex(text) {
    requireContract(globalScope.crypto?.subtle, "Web Crypto SHA-256 is required for evidence page validation");
    const digest = await globalScope.crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
    return [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, "0")).join("");
  }

  // @section:presentation_helpers

  function escapeHtml(value) {
    return String(value)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  function shortHash(value) {
    return typeof value === "string" ? `${value.slice(0, 10)}…${value.slice(-6)}` : "—";
  }

  function actionLabel(action) {
    if (!action) {
      return "尚无本轮公开结算";
    }
    return OPERATION_LABELS[action.operation] || action.operation || "未知操作";
  }

  function actorInitial(resident) {
    const number = Number(resident.actor_id.slice(1)) + 1;
    return Number.isFinite(number) ? String(number).padStart(2, "0") : resident.display_name.slice(0, 1);
  }

  function selectedResident(state) {
    return state.session.snapshot.residents.find((resident) => resident.actor_id === state.selectedActorId) || state.session.snapshot.residents[0];
  }

  function renderActorToken(resident, selected) {
    const action = resident.public_action;
    return `<button class="actor-token" type="button" data-action="select-resident" data-actor-id="${escapeHtml(resident.actor_id)}" data-action-state="${action ? "active" : "idle"}" aria-selected="${selected ? "true" : "false"}" title="${escapeHtml(`${resident.display_name} · ${actionLabel(action)}`)}"><strong>${escapeHtml(actorInitial(resident))}</strong><span>${escapeHtml(action ? actionLabel(action) : resident.display_name)}</span></button>`;
  }

  function renderMap(snapshot, selectedActorId) {
    const residentsByScene = new Map(snapshot.world.scenes.map((scene) => [scene.scene_id, []]));
    snapshot.residents.forEach((resident) => residentsByScene.get(resident.current_scene_id).push(resident));
    const interiorsByParent = new Map();
    snapshot.world.scenes.filter((scene) => scene.scene_type === "interior").forEach((scene) => {
      const rows = interiorsByParent.get(scene.parent_scene_id) || [];
      rows.push(scene);
      interiorsByParent.set(scene.parent_scene_id, rows);
    });
    const placeCards = Object.entries(PLACE_PRESENTATION).map(([sceneId, presentation]) => {
      const scene = snapshot.world.scenes.find((item) => item.scene_id === sceneId);
      requireContract(scene, `required map scene ${sceneId} is missing`);
      const direct = residentsByScene.get(sceneId);
      const rooms = interiorsByParent.get(sceneId) || [];
      const roomResidents = rooms.flatMap((room) => residentsByScene.get(room.scene_id));
      const allCount = direct.length + roomResidents.length;
      const roomMarkup = rooms.map((room) => {
        const occupants = residentsByScene.get(room.scene_id);
        return `<span class="room-chip">${escapeHtml(room.display_name)} · ${occupants.length} 人</span>`;
      }).join("");
      const visibleResidents = [...direct, ...roomResidents];
      return `<article class="place-card" data-slot="${presentation.slot}"><div class="place-heading"><div><p class="section-kicker">${escapeHtml(scene.scene_type)}</p><h2>${escapeHtml(presentation.label)}</h2><small>${escapeHtml(scene.display_name)}</small></div><span class="resident-count">${allCount} 人</span></div><div class="actor-cluster">${visibleResidents.map((resident) => renderActorToken(resident, resident.actor_id === selectedActorId)).join("") || '<span class="empty-place">此处无人</span>'}</div>${roomMarkup ? `<div class="room-row">${roomMarkup}</div>` : ""}</article>`;
    }).join("");
    const routes = snapshot.world.scenes.filter((scene) => scene.scene_type === "route").map((scene) => {
      const occupants = residentsByScene.get(scene.scene_id);
      return `<article class="route-card"><strong>${escapeHtml(scene.display_name)}</strong><span>${escapeHtml(scene.exit_scene_ids.join(" ↔ "))}</span><div class="route-actors">${occupants.map((resident) => `<button class="route-actor" type="button" data-action="select-resident" data-actor-id="${escapeHtml(resident.actor_id)}" aria-selected="${resident.actor_id === selectedActorId}">${escapeHtml(resident.display_name)}</button>`).join("") || "路上无人"}</div></article>`;
    }).join("");
    return `<section class="world-stage" aria-label="八人矿镇地图"><div class="world-hud"><span>权威位置 · ${snapshot.residents.length} 名居民</span><span>地图、动画与选择不写回 state</span></div><div class="map-board"><svg class="map-paths" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d="M50 22 L50 36 M42 44 L22 51 M58 44 L78 51 M50 49 L50 75 M22 55 Q37 67 50 76 M78 55 Q63 67 50 76"/></svg>${placeCards}<div class="route-rail">${routes}</div></div></section>`;
  }

  function evidenceButtons(refs) {
    if (!refs || refs.length === 0) {
      return '<span class="empty-place">没有该视角可下钻的证据引用</span>';
    }
    return refs.map((evidenceId) => `<button class="evidence-link" type="button" data-action="open-evidence" data-evidence-id="${escapeHtml(evidenceId)}">证据 ${escapeHtml(shortHash(evidenceId))}</button>`).join("");
  }

  function renderBody(body) {
    return Object.entries(body.channels).map(([key, value]) => {
      const normalized = key === "thermal_load_i64" ? Math.abs(value) : Math.min(100, value);
      return `<div class="body-meter"><span>${escapeHtml(key.replace(/_(u|i)64$/, ""))}</span><progress max="100" value="${escapeHtml(normalized)}"></progress><strong>${escapeHtml(value)}</strong></div>`;
    }).join("");
  }

  function compactList(values, formatter, emptyText) {
    if (!Array.isArray(values) || values.length === 0) {
      return `<p>${escapeHtml(emptyText)}</p>`;
    }
    return `<ul>${values.slice(0, 12).map((value) => `<li>${formatter(value)}</li>`).join("")}</ul>`;
  }

  function renderPrivateSections(explanation) {
    const needs = compactList(explanation.needs, (need) => escapeHtml(need.need_id || need.domain || canonicalStringify(need)), "本轮没有激活 Need 证据");
    const goals = compactList(explanation.goals, (goal) => escapeHtml(goal.goal_id || goal.status || canonicalStringify(goal)), "本轮没有激活 Goal 证据");
    const candidates = compactList(explanation.candidates, (candidate) => escapeHtml(`${candidate.signature || "candidate"} · ${candidate.operation_intent || ""}`), "本轮没有候选");
    const beliefs = compactList(explanation.beliefs, (belief) => `${escapeHtml(belief.epistemic_kind)} · ${escapeHtml(belief.content)} · confidence ${escapeHtml(belief.confidence_u64)} · write=${escapeHtml(belief.world_write_authority)}`, "没有可见 belief");
    const knowledge = compactList(explanation.knowledge, (item) => escapeHtml(`${item.knowledge_id} · ${item.physical_spec?.operation || "unknown"}`), "没有可调用知识");
    const parentSocial = explanation.relations.schema_version === PARENT_SOCIAL_PROJECTION;
    const relationProjection = parentSocial ? explanation.relations.relation : explanation.relations;
    const relations = compactList(relationProjection.directed_edges || [], (edge) => escapeHtml(canonicalStringify(edge)), "没有本 actor 的有向关系边");
    const threatEvidence = parentSocial
      ? compactList(explanation.relations.threat.evidence || [], (row) => escapeHtml(`${row.subject_actor_id} · ${row.outcome} · ${shortHash(row.source_event_id)}`), "没有本 actor 可见的威胁后果")
      : "";
    const threatEdges = parentSocial
      ? compactList(explanation.relations.threat.directed_components || [], (row) => escapeHtml(canonicalStringify(row)), "没有本 actor 的恐惧 / 敌意 / 服从历史")
      : "";
    const certificateRows = parentSocial
      ? Object.entries(explanation.relations.coordination.certificates || {}).flatMap(([kind, rows]) => (rows || []).map((row) => ({ kind, row })))
      : [];
    const coordination = parentSocial
      ? compactList(certificateRows, ({ kind, row }) => escapeHtml(`${kind} · ${row.status} · evidence ${(row.evidence_event_ids || []).length} · authority=${row.authorization_effect}`), "没有满足窗口的协作证书")
      : "";
    const unselectedRows = Object.entries(explanation.unselected || {});
    const unselected = unselectedRows.length === 0 ? "<p>没有保留的未选原因</p>" : `<ul>${unselectedRows.slice(0, 12).map(([signature, reason]) => `<li>${escapeHtml(signature)} · ${escapeHtml(typeof reason === "string" ? reason : canonicalStringify(reason))}</li>`).join("")}</ul>`;
    return `<div class="private-sections"><details class="evidence-section" open><summary>身体通道 · ACTOR-PRIVATE</summary><div class="section-body">${renderBody(explanation.body)}</div></details><details class="evidence-section"><summary>Need / Goal</summary><div class="section-body"><strong>Needs</strong>${needs}<strong>Goals</strong>${goals}</div></details><details class="evidence-section"><summary>候选与 why-not</summary><div class="section-body">${candidates}<strong>未选原因</strong>${unselected}</div></details><details class="evidence-section"><summary>知识与信念</summary><div class="section-body"><strong>Knowledge</strong>${knowledge}<strong>Beliefs</strong>${beliefs}</div></details><details class="evidence-section"><summary>有向关系 · 只读</summary><div class="section-body">${relations}<p>recognizer_write_authority=${escapeHtml(relationProjection.recognizer_write_authority)}</p></div></details>${parentSocial ? `<details class="evidence-section parent-evidence"><summary>M7A 威胁 / 接触 · 本人证据</summary><div class="section-body"><strong>可见后果</strong>${threatEvidence}<strong>私有定向分量</strong>${threatEdges}<p>public_reputation=${escapeHtml(explanation.relations.threat.public_reputation)} · recognition=${escapeHtml(explanation.relations.threat.recognition)}</p></div></details><details class="evidence-section parent-evidence"><summary>M7B 协作 / 仪式证据 · 只读证书</summary><div class="section-body">${coordination}<p>authorization_effect=${escapeHtml(explanation.relations.coordination.authorization_effect)} · input_read_only=${escapeHtml(explanation.relations.coordination.input_integrity.read_only_verified)}</p></div></details>` : ""}</div>`;
  }

  function renderInspector(state) {
    const resident = selectedResident(state);
    const explanation = resident.explanation;
    const privateVariant = explanation.schema_version !== PUBLIC_EXPLANATION;
    const action = explanation.action_or_wait;
    const actionText = action ? actionLabel({ operation: action.operation || action.physical_commitment?.operation }) : actionLabel(explanation.settlement);
    const statusText = explanation.why_status === "UNKNOWN_REDACTED" ? "该视角没有合法动机证据；页面不会按结果、位置或动画猜测。" : `本轮选择：${actionText}。结算：${explanation.settlement ? `${explanation.settlement.status} / ${explanation.settlement.reason}` : "尚未结算"}。`;
    const refs = [
      ...explanation.public_evidence_refs,
      ...(privateVariant ? explanation.private_evidence_refs : []),
      ...(explanation.schema_version === AUDIT_EXPLANATION ? explanation.audit_evidence_refs : []),
    ];
    return `<section class="panel resident-inspector"><div class="panel-header"><div><p class="section-kicker">RESIDENT INSPECTOR</p><h2>为什么做，或为什么没做</h2></div><span class="actor-stage">${escapeHtml(resident.stage)}</span></div><div class="resident-summary"><div class="portrait">${escapeHtml(actorInitial(resident))}</div><div><h3>${escapeHtml(resident.display_name)}</h3><p>${escapeHtml(resident.actor_id)} · ${escapeHtml(resident.current_scene_id)} · ${resident.alive ? "存活" : "已死亡"}</p><p>公开动作：${escapeHtml(actionLabel(resident.public_action))}</p></div></div><div class="why-card" data-status="${escapeHtml(explanation.why_status)}"><p class="meta-label">${escapeHtml(explanation.why_status)}</p><h3>${escapeHtml(actionText)}</h3><p>${escapeHtml(statusText)}</p><div class="evidence-links">${evidenceButtons(refs)}</div></div>${privateVariant ? renderPrivateSections(explanation) : '<p class="boundary-note">PUBLIC 仅交付合法的公开结算；主体私意和审计载荷在该序列化器中不存在。</p>'}</section>`;
  }

  function renderLedger(snapshot) {
    const rows = snapshot.world.resource_ledger.map((account) => {
      const balances = Object.entries(account.balances).filter(([, amount]) => amount !== 0);
      return `<article class="ledger-card"><p class="meta-label">${escapeHtml(account.account_kind)}</p><h3>${escapeHtml(account.account_id)}</h3><p>${escapeHtml(account.location_id)} · ${balances.length ? balances.map(([name, amount]) => `${name} ${amount}`).join(" · ") : "零余额"}</p></article>`;
    }).join("");
    const claims = snapshot.world.public_claims.length === 0 ? '<p class="empty-state">当前没有公开主张；没有主张不等于共同知识。</p>' : snapshot.world.public_claims.map((claim) => `<article class="claim-card"><span class="partition-badge">PUBLIC CLAIM ≠ FACT</span><p>${escapeHtml(claim.statement || "（无可公开文本）")}</p><p>${escapeHtml(claim.claimant_actor_id)} · step ${claim.world_step}</p></article>`).join("");
    return `<section class="panel"><div class="panel-header"><div><p class="section-kicker">WORLD / SETTLED FACT</p><h2>资源账本与公开主张</h2></div><span class="view-badge" data-view="${escapeHtml(snapshot.view)}">${escapeHtml(snapshot.view)}</span></div><div class="ledger-grid">${rows}</div><div class="ledger-grid">${claims}</div></section>`;
  }

  function renderRecognizers(state) {
    if (!state.recognizersVisible) {
      return `<section class="panel"><div class="panel-header"><div><p class="section-kicker">READ-ONLY INFERENCE</p><h2>识别器已在本地隐藏</h2></div><button type="button" data-action="toggle-recognizers">显示</button></div><p class="boundary-note">隐藏仅改变 DOM；当前 state hash 仍为 ${escapeHtml(shortHash(state.session.state_hash))}。</p></section>`;
    }
    const aliases = {
      "relation-reputation": "关系证据镜片",
      "threat-contact-evidence": "威胁接触证据镜片",
      "coordination-evidence": "协作参与证据镜片",
      religion: "宗教识别器",
      ritual: "仪式识别器",
      sacred: "神圣识别器",
      legitimacy: "正当性识别器",
      order: "秩序识别器",
    };
    const cards = state.session.snapshot.recognizers.map((recognizer) => `<article class="recognizer-card"><span class="recognizer-status">${escapeHtml(recognizer.status)}</span><h3>${escapeHtml(state.recognizerAliases ? aliases[recognizer.recognizer_id] : recognizer.display_name)}</h3><p>${escapeHtml(recognizer.recognizer_id)} · write_authority=${escapeHtml(recognizer.write_authority)}</p></article>`).join("");
    const parentAvailable = state.session.snapshot.recognizers.some((row) => row.recognizer_id === "coordination-evidence");
    const note = parentAvailable
      ? "M7A 后果与 M7B 协作、仪式呈现、正当性分维证据可只读查看；religion / sacred、群体 actor、领导权与超自然世界事实仍未授权。"
      : "legacy-v10 仅有关系证据；M7 分区未授权。";
    return `<section class="panel"><div class="panel-header"><div><p class="section-kicker">READ-ONLY INFERENCE</p><h2>识别器不是世界状态</h2></div><div class="panel-actions"><button type="button" data-action="rename-recognizers" aria-pressed="${state.recognizerAliases}">本地改名</button><button type="button" data-action="toggle-recognizers">隐藏</button></div></div><div class="recognizer-grid">${cards}</div><p class="boundary-note">${escapeHtml(note)}</p></section>`;
  }

  function residentObservation(resident) {
    const explanation = resident.explanation;
    const privateVisible = explanation.schema_version !== PUBLIC_EXPLANATION;
    const relationProjection = privateVisible
      ? explanation.relations?.schema_version === PARENT_SOCIAL_PROJECTION
        ? explanation.relations.relation
        : explanation.relations
      : null;
    const observation = {
      actor_id: resident.actor_id,
      display_name: resident.display_name,
      scene_id: resident.current_scene_id,
      action: resident.public_action?.operation || "wait",
      why_status: explanation.why_status,
      private_visible: privateVisible,
    };
    if (privateVisible) {
      observation.body_channels = clone(explanation.body?.channels || {});
      observation.private_counts = {
        needs: explanation.needs?.length || 0,
        goals: explanation.goals?.length || 0,
        candidates: explanation.candidates?.length || 0,
        knowledge: explanation.knowledge?.length || 0,
        beliefs: explanation.beliefs?.length || 0,
        relations: relationProjection?.directed_edges?.length || 0,
      };
    }
    return observation;
  }

  function resourceObservation(snapshot) {
    const balances = {};
    snapshot.world.resource_ledger.forEach((account) => {
      Object.entries(account.balances).forEach(([resource, amount]) => {
        balances[`${account.account_id}::${resource}`] = {
          account_id: account.account_id,
          account_kind: account.account_kind,
          resource,
          amount,
        };
      });
    });
    return balances;
  }

  function evidencePartitionCounts(records) {
    const counts = {};
    records.forEach((record) => {
      counts[record.semantic_partition] = (counts[record.semantic_partition] || 0) + 1;
    });
    return counts;
  }

  function buildObservationEntry(priorSnapshot, nextSnapshot, newEvidenceRecords = []) {
    const priorActors = new Map((priorSnapshot?.residents || []).map((resident) => [resident.actor_id, residentObservation(resident)]));
    const actors = nextSnapshot.residents.map(residentObservation);
    const actorChanges = actors.map((actor) => {
      const prior = priorActors.get(actor.actor_id) || null;
      const bodyChanges = [];
      if (prior?.body_channels && actor.body_channels) {
        const keys = new Set([...Object.keys(prior.body_channels), ...Object.keys(actor.body_channels)]);
        [...keys].sort().forEach((channel) => {
          const before = prior.body_channels[channel] ?? 0;
          const after = actor.body_channels[channel] ?? 0;
          if (before !== after) {
            bodyChanges.push({ channel, before, after, delta: after - before });
          }
        });
      }
      const change = {
        actor_id: actor.actor_id,
        display_name: actor.display_name,
        from_scene_id: prior?.scene_id ?? actor.scene_id,
        to_scene_id: actor.scene_id,
        from_action: prior?.action ?? actor.action,
        to_action: actor.action,
        why_status: actor.why_status,
        private_visible: actor.private_visible,
        moved: Boolean(prior && prior.scene_id !== actor.scene_id),
        action_changed: Boolean(prior && prior.action !== actor.action),
      };
      if (actor.private_visible) {
        change.private_counts = actor.private_counts;
        change.body_changes = bodyChanges;
      }
      return change;
    });
    const priorResources = priorSnapshot ? resourceObservation(priorSnapshot) : {};
    const nextResources = resourceObservation(nextSnapshot);
    const resourceKeys = new Set([...Object.keys(priorResources), ...Object.keys(nextResources)]);
    const resourceChanges = [...resourceKeys].sort().flatMap((key) => {
      const before = priorResources[key]?.amount ?? 0;
      const after = nextResources[key]?.amount ?? 0;
      if (!priorSnapshot || before === after) {
        return [];
      }
      const source = nextResources[key] || priorResources[key];
      return [{ ...source, before, after, delta: after - before }];
    });
    const changedActorIds = actorChanges.filter((change) => change.moved || change.action_changed || (change.body_changes || []).length > 0).map((change) => change.actor_id);
    return {
      world_step: nextSnapshot.as_of_world_step,
      baseline: priorSnapshot === null,
      actors,
      actor_changes: actorChanges,
      changed_actor_ids: changedActorIds,
      movement_count: actorChanges.filter((change) => change.moved).length,
      action_change_count: actorChanges.filter((change) => change.action_changed).length,
      body_change_count: actorChanges.reduce((total, change) => total + (change.body_changes || []).length, 0),
      resource_changes: resourceChanges,
      evidence_partition_counts: evidencePartitionCounts(newEvidenceRecords),
      new_evidence_count: newEvidenceRecords.length,
    };
  }

  function signedNumber(value) {
    return value > 0 ? `+${value}` : String(value);
  }

  function renderPlaybackOptions(state) {
    const interval = state.playbackIntervalMs ?? STEP_INTERVAL_MS;
    const batch = state.playbackBatchSteps ?? DEFAULT_PLAYBACK_BATCH;
    const intervalButtons = PLAYBACK_INTERVALS_MS.map((value) => `<button type="button" data-action="set-playback-speed" data-speed-ms="${value}" aria-pressed="${interval === value}">${value / 1000} 秒</button>`).join("");
    const batchButtons = [3, 5, "stop"].map((value) => `<button type="button" data-action="set-playback-batch" data-batch-steps="${value}" aria-pressed="${batch === value}">${value === "stop" ? "到 Stop" : `${value} 步`}</button>`).join("");
    const remaining = state.paused ? "尚未开始" : `剩余 ${state.playStepsRemaining ?? 0} 步`;
    return `<section class="playground-deck" aria-label="观察 Playground 控制"><div class="playground-title"><span class="new-badge">NEW</span><div><p class="section-kicker">OWNER ACCEPTANCE PLAYGROUND</p><h2>观看节奏与短程连播</h2></div></div><div class="playback-option"><span>每步间隔</span><div class="segmented-control">${intervalButtons}</div></div><div class="playback-option"><span>每轮连播</span><div class="segmented-control">${batchButtons}</div></div><p class="playback-status">${escapeHtml(remaining)} · 服务端仍逐步结算，最短 2 秒</p></section>`;
  }

  function renderObservationInsight(state) {
    const log = state.observationLog || [];
    const latest = state.lastObservation || log.at(-1) || buildObservationEntry(null, state.session.snapshot, []);
    const selectedId = state.selectedActorId;
    const selectedChange = latest.actor_changes.find((change) => change.actor_id === selectedId);
    const actorRows = latest.actor_changes.filter((change) => change.moved || change.action_changed).map((change) => `<li><strong>${escapeHtml(change.display_name)}</strong> · ${change.moved ? `${escapeHtml(change.from_scene_id)} → ${escapeHtml(change.to_scene_id)}` : escapeHtml(change.to_scene_id)} · ${escapeHtml(change.from_action)} → ${escapeHtml(change.to_action)}</li>`).join("");
    const resourceRows = latest.resource_changes.map((change) => `<li><strong>${escapeHtml(change.account_id)}</strong> · ${escapeHtml(change.resource)} ${escapeHtml(change.before)} → ${escapeHtml(change.after)} (${escapeHtml(signedNumber(change.delta))})</li>`).join("");
    const bodyRows = (selectedChange?.body_changes || []).slice(0, 8).map((change) => `<li>${escapeHtml(change.channel)} ${escapeHtml(change.before)} → ${escapeHtml(change.after)} (${escapeHtml(signedNumber(change.delta))})</li>`).join("");
    const partitionRows = Object.entries(latest.evidence_partition_counts).map(([partition, count]) => `<span class="insight-chip">${escapeHtml(partition)} · ${count}</span>`).join("");
    const trajectory = log.slice(-8).reverse().map((entry) => {
      const actor = entry.actors.find((item) => item.actor_id === selectedId);
      if (!actor) {
        return "";
      }
      const privateText = actor.private_visible
        ? `Need ${actor.private_counts.needs} · Goal ${actor.private_counts.goals} · belief ${actor.private_counts.beliefs}`
        : "私有动机未构造";
      return `<article class="trajectory-row"><span>S${entry.world_step}</span><div><strong>${escapeHtml(actor.scene_id)} · ${escapeHtml(actor.action)}</strong><small>${escapeHtml(privateText)}</small></div></article>`;
    }).join("");
    const boundary = state.session.snapshot.view === "public"
      ? "PUBLIC 洞察只比较公开位置、动作、账本与公开证据；不会反推动机。"
      : state.session.snapshot.view === "self"
        ? "SELF 只为 p003 增加本人私有变化；其他居民仍按 PUBLIC 比较。"
        : "AUDIT 保留逐 actor 私有差分，但这里只生成浏览器内摘要，不写回世界。";
    const evidenceMetricLabel = latest.baseline ? "当前窗口可见证据" : "本步新增可见证据";
    const changeEmpty = latest.baseline ? "完成一步后展示动作与位置差分。" : "动作与位置保持稳定。";
    const resourceEmpty = latest.baseline ? "完成一步后展示合法账本差分。" : "当前合法账本没有数量变化。";
    const bodyEmpty = latest.baseline ? "完成一步后展示可见身体通道差分。" : "本步可见身体通道稳定。";
    return `<section class="panel insight-panel"><div class="panel-header"><div><p class="section-kicker">OBSERVE / COMPARE / INSPECT</p><h2>变化洞察台</h2></div><span class="state-badge">LOCAL · VIEW ONLY</span></div><div class="insight-metrics"><article><strong>${latest.changed_actor_ids.length}</strong><span>居民发生可见变化</span></article><article><strong>${latest.movement_count}</strong><span>位置变化</span></article><article><strong>${latest.resource_changes.length}</strong><span>账本条目变化</span></article><article><strong>${latest.new_evidence_count}</strong><span>${escapeHtml(evidenceMetricLabel)}</span></article></div><div class="insight-grid"><div class="insight-block"><h3>本步行动 / 位置</h3>${actorRows ? `<ul>${actorRows}</ul>` : `<p class="stable-copy">${escapeHtml(changeEmpty)}</p>`}<h3>资源变化</h3>${resourceRows ? `<ul>${resourceRows}</ul>` : `<p class="stable-copy">${escapeHtml(resourceEmpty)}</p>`}</div><div class="insight-block"><h3>${escapeHtml(selectedChange?.display_name || selectedId)} · 身体变化</h3>${selectedChange?.private_visible ? (bodyRows ? `<ul>${bodyRows}</ul>` : `<p class="stable-copy">${escapeHtml(bodyEmpty)}</p>`) : '<p class="stable-copy">该视角没有合法身体通道。</p>'}<h3>${latest.baseline ? "当前证据分区" : "新增证据分区"}</h3><div class="insight-chips">${partitionRows || '<span class="stable-copy">尚无新增可见证据</span>'}</div></div></div><div class="trajectory-head"><div><p class="section-kicker">VERIFIED BROWSER TRAJECTORY</p><h3>所选居民 · 最近观察轨迹</h3></div><span>${log.length} 个本标签页采样点</span></div><div class="trajectory-list">${trajectory || '<p class="stable-copy">完成一次世界步后开始记录。</p>'}</div><p class="boundary-note">${escapeHtml(boundary)}</p></section>`;
  }

  function renderTimeline(state) {
    const rows = [...state.evidenceRecords].slice(-40).reverse().map((record) => `<article class="timeline-card" data-partition="${escapeHtml(record.semantic_partition)}"><span class="timeline-tick">S${record.tick}</span><div><span class="partition-badge">${escapeHtml(record.semantic_partition)}</span><p><strong>${escapeHtml(record.kind)}</strong> · seq ${record.sequence}</p><p>${escapeHtml(shortHash(record.evidence_id))} · sources ${record.source_event_ids.length}</p></div><button class="evidence-link" type="button" data-action="open-evidence" data-evidence-id="${escapeHtml(record.evidence_id)}">下钻</button></article>`).join("");
    return `<section class="panel"><div class="panel-header"><div><p class="section-kicker">SOURCE-BOUND TIMELINE</p><h2>世界时间线与可见证据</h2></div><span class="state-badge">cursor ${escapeHtml(state.evidenceCursor ?? "—")}</span></div><div class="timeline-list">${rows || '<p class="empty-state">该视角当前没有可见证据。</p>'}</div>${state.evidenceHasMore ? '<button type="button" data-action="load-more-evidence">加载下一页</button>' : '<p class="boundary-note">已扫描到当前 source head；不可见事件允许形成 raw-sequence 间隔。</p>'}</section>`;
  }

  function renderDetail(state) {
    if (!state.evidenceDetail) {
      return "";
    }
    const record = state.evidenceDetail.record;
    const payload = record.public_summary ?? record.self_detail ?? record.audit_payload;
    const provenance = record.schema_version === AUDIT_EVIDENCE
      ? `<p class="detail-provenance" data-evidence-variant="audit">AUDIT · scope=${escapeHtml(record.scope)} · owner=${escapeHtml(record.owner_actor_id ?? "WORLD")} · phase=${escapeHtml(record.phase)}</p>`
      : record.schema_version === SELF_EVIDENCE
        ? `<p class="detail-provenance" data-evidence-variant="self">SELF · owner=${escapeHtml(record.owner_actor_id)}</p>`
        : '<p class="detail-provenance" data-evidence-variant="public">PUBLIC · owner-private fields not constructed</p>';
    return `<aside class="detail-drawer" aria-label="证据详情"><div class="panel-header"><div><p class="section-kicker">EVIDENCE DETAIL</p><h2>${escapeHtml(record.kind)}</h2></div><button type="button" data-action="close-evidence">关闭</button></div><p><span class="partition-badge">${escapeHtml(record.semantic_partition)}</span></p>${provenance}<p>tick ${record.tick} · sequence ${record.sequence}</p><p>payload hash <code>${escapeHtml(record.payload_sha256)}</code></p><p>source IDs：${escapeHtml(record.source_event_ids.join(", ") || "无")}</p><pre>${escapeHtml(JSON.stringify(payload, null, 2))}</pre></aside>`;
  }

  function renderMarkup(state) {
    const session = state.session;
    const paused = state.paused || session.lifecycle_state !== "ready";
    const status = session.lifecycle_state === "ended" ? "已到 20 步 Stop" : state.busy ? "正在校验并结算一世界步" : paused ? "已暂停，本地可继续检查" : "实时观察中";
    const parentLineage = session.read_request.approved_pack_refs.some((ref) => ref.pack_version === "v2");
    const batch = state.playbackBatchSteps ?? DEFAULT_PLAYBACK_BATCH;
    const playLabel = batch === "stop" ? "播放到 Stop" : `播放 ${batch} 步`;
    return `<div class="game-shell"><section class="control-deck"><div class="status-deck"><span class="live-dot" data-paused="${paused}"></span><div class="status-copy"><strong>${escapeHtml(status)}</strong><span>${escapeHtml(session.run_id)} · 单授权 ${escapeHtml(session.snapshot.view)} / ${escapeHtml(session.snapshot.actor_scope)}</span></div><span class="view-badge" data-view="${escapeHtml(session.snapshot.view)}">${escapeHtml(session.snapshot.view)}</span></div><div class="control-actions"><button class="primary-button" type="button" data-action="toggle-play" aria-pressed="${!paused}" ${session.lifecycle_state !== "ready" ? "disabled" : ""}>${paused ? playLabel : "暂停观察"}</button><button type="button" data-action="step-once" ${state.busy || session.lifecycle_state !== "ready" ? "disabled" : ""}>下一世界步</button><button type="button" data-action="new-session" ${state.busy ? "disabled" : ""}>重新开局</button><button type="button" data-action="retry-resume" ${state.busy ? "disabled" : ""}>核对恢复</button></div></section>${renderPlaybackOptions(state)}<section class="head-strip" aria-label="权威 source commitment"><div class="head-stat"><span>LINEAGE</span><strong>${parentLineage ? "PARENT V13" : "LEGACY V10"}</strong></div><div class="head-stat"><span>WORLD STEP</span><strong>${session.world_step} / ${session.max_world_steps}</strong></div><div class="head-stat"><span>HEAD SEQUENCE</span><strong>${session.head_sequence}</strong></div><div class="head-stat"><span>STATE HASH</span><code title="${escapeHtml(session.state_hash)}">${escapeHtml(shortHash(session.state_hash))}</code></div><div class="head-stat"><span>CONFIG HASH</span><code title="${escapeHtml(session.source.config_hash)}">${escapeHtml(shortHash(session.source.config_hash))}</code></div></section>${renderMap(session.snapshot, state.selectedActorId)}<div class="judgment-grid"><div class="column-stack">${renderInspector(state)}${renderLedger(session.snapshot)}${renderRecognizers(state)}</div><div class="column-stack">${renderObservationInsight(state)}${renderTimeline(state)}</div></div>${renderDetail(state)}</div>`;
  }

  function renderError(error) {
    return `<section class="error-card" role="alert"><p class="eyebrow">FAIL CLOSED</p><h2>页面拒绝提交未验证的世界</h2><p>${escapeHtml(error.message || String(error))}</p><p><code>${escapeHtml(error.code || error.name || "unknown_error")}</code></p><button type="button" data-action="retry-boot">重新核对</button></section>`;
  }

  // @section:source_bound_transport

  function sessionsUrl() {
    return "/api/resident-live/v2/sessions";
  }

  function sessionOperationUrl(sessionId, operation) {
    return `/api/resident-live/v2/sessions/${encodeURIComponent(sessionId)}/${operation}`;
  }

  function evidenceDetailUrl(sessionId, evidenceId) {
    return `/api/resident-live/v2/sessions/${encodeURIComponent(sessionId)}/evidence/${encodeURIComponent(evidenceId)}`;
  }

  async function postJson(fetchImpl, url, payload, signal) {
    const response = await fetchImpl(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      cache: "no-store",
      credentials: "same-origin",
      body: JSON.stringify(payload),
      signal,
    });
    let data;
    try {
      data = await response.json();
    } catch (_error) {
      throw new RequestError(response.status, "invalid_json_response", "服务端没有返回合法 JSON");
    }
    if (!response.ok) {
      throw new RequestError(response.status, data?.error?.code || "request_failed", data?.error?.message || `HTTP ${response.status}`);
    }
    return data;
  }

  function referenceView(locationObject = globalScope.location) {
    const hash = locationObject?.hash || "";
    const params = new URLSearchParams(hash.startsWith("#") ? hash.slice(1) : hash);
    const view = params.get("view") || "public";
    requireContract(Object.hasOwn(BINDINGS, view), "URL reference view must be public, self, or audit");
    return view;
  }

  function storageKey(view) {
    return `${STORAGE_PREFIX}.${view}`;
  }

  function readStoredSession(storage, view) {
    if (!storage) {
      return null;
    }
    try {
      const raw = storage.getItem(storageKey(view));
      if (!raw) {
        return null;
      }
      const value = JSON.parse(raw);
      exactObject(value, ["schema_version", "view", "session_id", "read_request"], "stored session reference");
      requireContract(value.schema_version === STORAGE_SCHEMA && value.view === view, "stored session reference version or view changed");
      validateReadRequest(value.read_request, view);
      requireString(value.session_id, "stored session_id");
      return value;
    } catch (_error) {
      storage.removeItem(storageKey(view));
      return null;
    }
  }

  function writeStoredSession(storage, session) {
    if (!storage) {
      return;
    }
    storage.setItem(storageKey(session.snapshot.view), JSON.stringify({
      schema_version: STORAGE_SCHEMA,
      view: session.snapshot.view,
      session_id: session.session_id,
      read_request: session.read_request,
    }));
  }

  function randomRequestId(prefix) {
    const token = globalScope.crypto?.randomUUID?.() || `${Date.now()}-${Math.random().toString(16).slice(2)}`;
    return `${prefix}-${token}`.replace(/[^A-Za-z0-9_.:-]/g, "-");
  }

  function viewOnlyFingerprint(state) {
    return canonicalStringify({
      source: state.session.source,
      world_step: state.session.world_step,
      head_sequence: state.session.head_sequence,
      state_hash: state.session.state_hash,
    });
  }

  // @section:browser_controller

  function createBrowserController({
    rootElement,
    fetchImpl = globalScope.fetch?.bind(globalScope),
    storage = globalScope.sessionStorage,
    locationObject = globalScope.location,
    timerApi = globalScope,
  }) {
    requireContract(rootElement && typeof rootElement.addEventListener === "function", "browser controller requires a root element");
    requireContract(typeof fetchImpl === "function", "browser controller requires fetch");
    const view = referenceView(locationObject);
    const bootstrap = bootstrapRequest(view);
    let generation = 0;
    let timer = null;
    let abortController = null;
    let state = null;

    function render() {
      if (state?.error) {
        rootElement.innerHTML = renderError(state.error);
      } else if (state?.session) {
        rootElement.innerHTML = renderMarkup(state);
      }
      rootElement.setAttribute("aria-busy", state?.busy ? "true" : "false");
    }

    function clearWork() {
      if (timer !== null) {
        timerApi.clearTimeout(timer);
        timer = null;
      }
      if (abortController !== null) {
        abortController.abort();
        abortController = null;
      }
    }

    function commitSession(session, { resetEvidence = false } = {}) {
      validateSessionEnvelope(session);
      const preferred = session.snapshot.view === "self" ? session.snapshot.actor_scope : state?.selectedActorId;
      const selected = session.snapshot.residents.some((resident) => resident.actor_id === preferred) ? preferred : session.snapshot.residents.find((resident) => resident.stage === "capable")?.actor_id || session.snapshot.residents[0].actor_id;
      state = {
        session,
        selectedActorId: selected,
        paused: state?.paused ?? true,
        busy: false,
        error: null,
        evidenceRecords: resetEvidence ? [] : state?.evidenceRecords || [],
        evidenceCursor: resetEvidence ? null : state?.evidenceCursor ?? null,
        evidenceHasMore: resetEvidence ? false : state?.evidenceHasMore || false,
        evidenceDetail: null,
        recognizersVisible: state?.recognizersVisible ?? true,
        recognizerAliases: state?.recognizerAliases ?? false,
        playbackIntervalMs: state?.playbackIntervalMs ?? STEP_INTERVAL_MS,
        playbackBatchSteps: state?.playbackBatchSteps ?? DEFAULT_PLAYBACK_BATCH,
        playStepsRemaining: state?.playStepsRemaining ?? 0,
        observationLog: resetEvidence ? [] : state?.observationLog || [],
        lastObservation: resetEvidence ? null : state?.lastObservation || null,
      };
      writeStoredSession(storage, session);
    }

    function resetObservationBaseline() {
      state.observationLog = [buildObservationEntry(null, state.session.snapshot, state.evidenceRecords)];
      state.lastObservation = null;
    }

    async function createSession() {
      const requestId = randomRequestId(`create-${view}`);
      const session = await postJson(fetchImpl, sessionsUrl(), { request_id: requestId, read_request: clone(bootstrap) }, abortController?.signal);
      validateSessionEnvelope(session, bootstrap);
      commitSession(session, { resetEvidence: true });
      await loadEvidence(true);
      resetObservationBaseline();
      render();
      schedule();
      return session;
    }

    async function resumeSession(reference) {
      const session = await postJson(fetchImpl, sessionOperationUrl(reference.session_id, "resume"), { read_request: reference.read_request }, abortController?.signal);
      validateSessionEnvelope(session, reference.read_request);
      commitSession(session, { resetEvidence: true });
      await loadEvidence(true);
      resetObservationBaseline();
      render();
      schedule();
      return session;
    }

    async function boot() {
      generation += 1;
      const selectedGeneration = generation;
      clearWork();
      abortController = new AbortController();
      state = { busy: true, error: null };
      rootElement.setAttribute("aria-busy", "true");
      try {
        const reference = readStoredSession(storage, view);
        if (reference) {
          try {
            await resumeSession(reference);
          } catch (error) {
            if (!(error instanceof RequestError) || ![404, 409, 422].includes(error.status)) {
              throw error;
            }
            storage?.removeItem(storageKey(view));
            await createSession();
          }
        } else {
          await createSession();
        }
      } catch (error) {
        if (selectedGeneration !== generation) {
          return null;
        }
        state = { busy: false, error };
        render();
      }
      return state;
    }

    async function loadEvidence(reset = false) {
      if (!state?.session) {
        return null;
      }
      const session = state.session;
      const afterSequence = reset ? Math.max(0, session.head_sequence - 100) : state.evidenceCursor ?? Math.max(0, session.head_sequence - 100);
      const page = await postJson(fetchImpl, sessionOperationUrl(session.session_id, "evidence"), {
        read_request: session.read_request,
        after_sequence: afterSequence,
        limit: 100,
      }, abortController?.signal);
      await validateEvidencePage(page, session);
      const existing = reset ? [] : state.evidenceRecords;
      const byId = new Map(existing.map((record) => [record.evidence_id, record]));
      page.records.forEach((record) => byId.set(record.evidence_id, record));
      state.evidenceRecords = [...byId.values()].sort((left, right) => left.sequence - right.sequence).slice(-120);
      state.evidenceCursor = page.next_sequence;
      state.evidenceHasMore = page.has_more;
      return page;
    }

    async function stepOnce() {
      if (!state?.session || state.busy || state.session.lifecycle_state !== "ready") {
        return null;
      }
      clearWork();
      abortController = new AbortController();
      const prior = state.session;
      const wasPlaying = !state.paused;
      const priorEvidenceIds = new Set(state.evidenceRecords.map((record) => record.evidence_id));
      const requestId = randomRequestId(`step-${prior.world_step + 1}`);
      state.busy = true;
      state.error = null;
      render();
      try {
        const receipt = await postJson(fetchImpl, sessionOperationUrl(prior.session_id, "steps"), {
          request_id: requestId,
          expected_world_step: prior.world_step,
          read_request: prior.read_request,
        }, abortController.signal);
        validateStepReceipt(receipt, prior, requestId);
        commitSession(receipt.session);
        await loadEvidence(false);
        const newEvidence = state.evidenceRecords.filter((record) => !priorEvidenceIds.has(record.evidence_id));
        const observation = buildObservationEntry(prior.snapshot, state.session.snapshot, newEvidence);
        state.lastObservation = observation;
        state.observationLog = [...state.observationLog, observation].slice(-OBSERVATION_LOG_LIMIT);
        if (wasPlaying) {
          state.playStepsRemaining = Math.max(0, state.playStepsRemaining - 1);
          if (state.playStepsRemaining === 0 || state.session.lifecycle_state !== "ready") {
            state.paused = true;
          }
        }
        render();
        schedule();
        return receipt;
      } catch (error) {
        state.busy = false;
        state.error = error;
        state.paused = true;
        render();
        return null;
      }
    }

    async function openEvidence(evidenceId) {
      if (!state?.session || state.busy) {
        return null;
      }
      state.busy = true;
      render();
      try {
        const detail = await postJson(fetchImpl, evidenceDetailUrl(state.session.session_id, evidenceId), { read_request: state.session.read_request }, abortController?.signal);
        validateEvidenceDetail(detail, state.session, evidenceId);
        state.evidenceDetail = detail;
        state.busy = false;
        render();
        return detail;
      } catch (error) {
        state.busy = false;
        state.error = error;
        state.paused = true;
        render();
        return null;
      }
    }

    function schedule() {
      if (timer !== null) {
        timerApi.clearTimeout(timer);
        timer = null;
      }
      if (!state?.session || state.paused || state.busy || state.session.lifecycle_state !== "ready") {
        return;
      }
      const selectedGeneration = generation;
      timer = timerApi.setTimeout(() => {
        timer = null;
        if (selectedGeneration === generation && !state.paused) {
          void stepOnce();
        }
      }, state.playbackIntervalMs ?? STEP_INTERVAL_MS);
    }

    async function handleClick(event) {
      const target = event.target?.closest?.("[data-action]");
      if (!target) {
        return;
      }
      const action = target.getAttribute("data-action");
      if (action === "retry-boot") {
        await boot();
      } else if (!state?.session) {
        return;
      } else if (action === "select-resident") {
        const before = viewOnlyFingerprint(state);
        state.selectedActorId = target.getAttribute("data-actor-id");
        requireContract(before === viewOnlyFingerprint(state), "resident selection changed the authoritative fingerprint");
        render();
      } else if (action === "toggle-play") {
        if (state.paused) {
          const availableSteps = Math.max(0, state.session.max_world_steps - state.session.world_step);
          const requestedSteps = state.playbackBatchSteps === "stop" ? availableSteps : state.playbackBatchSteps;
          state.playStepsRemaining = Math.min(availableSteps, requestedSteps);
          state.paused = state.playStepsRemaining === 0;
        } else {
          state.paused = true;
          state.playStepsRemaining = 0;
        }
        render();
        schedule();
      } else if (action === "step-once") {
        state.paused = true;
        state.playStepsRemaining = 0;
        await stepOnce();
      } else if (action === "set-playback-speed") {
        const before = viewOnlyFingerprint(state);
        const interval = Number(target.getAttribute("data-speed-ms"));
        requireContract(PLAYBACK_INTERVALS_MS.includes(interval), "playback interval is not registered");
        state.playbackIntervalMs = interval;
        requireContract(before === viewOnlyFingerprint(state), "playback speed changed the authoritative fingerprint");
        render();
        schedule();
      } else if (action === "set-playback-batch") {
        const before = viewOnlyFingerprint(state);
        const rawBatch = target.getAttribute("data-batch-steps");
        const batch = rawBatch === "stop" ? "stop" : Number(rawBatch);
        requireContract(batch === "stop" || [3, 5].includes(batch), "playback batch is not registered");
        state.playbackBatchSteps = batch;
        requireContract(before === viewOnlyFingerprint(state), "playback batch changed the authoritative fingerprint");
        render();
      } else if (action === "new-session") {
        clearWork();
        storage?.removeItem(storageKey(view));
        state.paused = true;
        state.playStepsRemaining = 0;
        await createSession();
      } else if (action === "retry-resume") {
        state.paused = true;
        state.playStepsRemaining = 0;
        await resumeSession({ session_id: state.session.session_id, read_request: state.session.read_request });
      } else if (action === "load-more-evidence") {
        state.busy = true;
        render();
        await loadEvidence(false);
        state.busy = false;
        render();
      } else if (action === "open-evidence") {
        await openEvidence(target.getAttribute("data-evidence-id"));
      } else if (action === "close-evidence") {
        state.evidenceDetail = null;
        render();
      } else if (action === "toggle-recognizers") {
        const before = viewOnlyFingerprint(state);
        state.recognizersVisible = !state.recognizersVisible;
        requireContract(before === viewOnlyFingerprint(state), "recognizer visibility changed the authoritative fingerprint");
        render();
      } else if (action === "rename-recognizers") {
        const before = viewOnlyFingerprint(state);
        state.recognizerAliases = !state.recognizerAliases;
        requireContract(before === viewOnlyFingerprint(state), "recognizer rename changed the authoritative fingerprint");
        render();
      }
    }

    rootElement.addEventListener("click", (event) => {
      void handleClick(event);
    });

    return {
      boot,
      stepOnce,
      loadEvidence,
      openEvidence,
      getState() {
        return state === null ? null : clone(state);
      },
      stop() {
        generation += 1;
        clearWork();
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
    REQUEST_SCHEMA,
    SNAPSHOT_SCHEMA,
    SESSION_SCHEMA,
    STEP_SCHEMA,
    PAGE_SCHEMA,
    DETAIL_SCHEMA,
    ProjectionContractError,
    RequestError,
    bootstrapRequest,
    validateReadRequest,
    validateSnapshot,
    validateSessionEnvelope,
    validateStepReceipt,
    validateEvidenceRecord,
    validateEvidencePage,
    validateEvidenceDetail,
    canonicalStringify,
    sha256Hex,
    containsForbiddenKey,
    referenceView,
    renderMarkup,
    buildObservationEntry,
    viewOnlyFingerprint,
    sessionsUrl,
    sessionOperationUrl,
    evidenceDetailUrl,
    createBrowserController,
  });
  globalScope.MCSKResidentGame = publicApi;

  if (globalScope.document) {
    if (globalScope.document.readyState === "loading") {
      globalScope.document.addEventListener("DOMContentLoaded", bootstrapBrowser, { once: true });
    } else {
      bootstrapBrowser();
    }
  }
})(globalThis);
