import assert from "node:assert/strict";
import { webcrypto } from "node:crypto";
import { createRequire } from "node:module";

if (!globalThis.crypto) {
  Object.defineProperty(globalThis, "crypto", { value: webcrypto });
}
const require = createRequire(import.meta.url);
require("../static/app.js");
const UI = globalThis.MCSKResidentGame;
assert.ok(UI, "app.js must expose MCSKResidentGame");

const chunks = [];
for await (const chunk of process.stdin) {
  chunks.push(chunk);
}
const fixtures = JSON.parse(Buffer.concat(chunks).toString("utf8"));

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

function mustReject(callback, label) {
  assert.throws(callback, UI.ProjectionContractError, label);
}

let contractAssertions = 0;
let privacyAssertions = 0;
let evidenceAssertions = 0;
let presentationAssertions = 0;
let negativeAssertions = 0;
let routeAssertions = 0;
let playgroundAssertions = 0;

for (const view of ["public", "self", "audit"]) {
  const request = UI.bootstrapRequest(view);
  assert.equal(UI.validateReadRequest(request, view), request);
  assert.equal(request.view, view);
  assert.equal(request.approved_pack_refs.length, 4);
  assert.equal(new Set(request.approved_pack_refs.map((ref) => ref.pack_kind)).size, 4);
  assert.equal(request.authorization.view, view);
  contractAssertions += 5;

  const session = fixtures[view].session;
  assert.equal(UI.validateSessionEnvelope(session), session);
  assert.equal(session.snapshot.residents.length, 8);
  assert.equal(session.snapshot.world.scenes.length, 11);
  assert.equal(session.snapshot.recognizers.length, 8);
  assert.ok(session.snapshot.recognizers.every((recognizer) => recognizer.write_authority === false));
  for (const recognizerId of ["threat-contact-evidence", "coordination-evidence", "ritual", "legitimacy", "order"]) {
    assert.equal(
      session.snapshot.recognizers.find((recognizer) => recognizer.recognizer_id === recognizerId)?.status,
      "READ_ONLY_AVAILABLE",
    );
  }
  for (const recognizerId of ["religion", "sacred"]) {
    assert.equal(
      session.snapshot.recognizers.find((recognizer) => recognizer.recognizer_id === recognizerId)?.status,
      "UNAVAILABLE_NOT_AUTHORIZED",
    );
  }
  assert.equal(session.source.state_hash, session.snapshot.source.state_hash);
  contractAssertions += 13;

  const markup = UI.renderMarkup({
    session,
    selectedActorId: view === "self" ? "p003" : "p004",
    paused: true,
    busy: false,
    error: null,
    evidenceRecords: fixtures[view].page.records,
    evidenceCursor: fixtures[view].page.next_sequence,
    evidenceHasMore: fixtures[view].page.has_more,
    evidenceDetail: null,
    recognizersVisible: true,
    recognizerAliases: false,
  });
  assert.match(markup, /八人矿镇地图/);
  assert.match(markup, /为什么做，或为什么没做/);
  assert.match(markup, /世界时间线与可见证据/);
  assert.match(markup, /write_authority=false/);
  assert.match(markup, /ritual/);
  assert.match(markup, /PARENT V13/);
  assert.match(markup, /M7A/);
  assert.match(markup, /M7B/);
  assert.match(markup, /观看节奏与短程连播/);
  assert.match(markup, /变化洞察台/);
  presentationAssertions += 10;

  await UI.validateEvidencePage(fixtures[view].page, session);
  assert.equal(fixtures[view].page.page_hash.length, 64);
  assert.equal(fixtures[view].page.has_more, fixtures[view].page.next_sequence < fixtures[view].page.head_sequence);
  assert.ok(fixtures[view].page.records.every((record) => record.sequence > fixtures[view].page.after_sequence));
  evidenceAssertions += 4;
}

const publicSession = fixtures.public.session;
const selfSession = fixtures.self.session;
const auditSession = fixtures.audit.session;
assert.ok(publicSession.snapshot.residents.every((resident) => resident.explanation.schema_version === "mcsk-resident-explanation-public-v1"));
assert.ok(publicSession.snapshot.world.resource_ledger.every((account) => account.account_kind !== "actor"));
assert.equal(UI.containsForbiddenKey(publicSession.snapshot.residents[0].explanation), false);
assert.ok(fixtures.public.page.records.every((record) => record.schema_version === "mcsk-evidence-public-v1"));
assert.ok(fixtures.public.page.records.every((record) => !("audit_payload" in record) && !("self_detail" in record)));
privacyAssertions += 5;

const selfPrivate = selfSession.snapshot.residents.filter((resident) => resident.explanation.schema_version === "mcsk-resident-explanation-self-v1");
assert.equal(selfPrivate.length, 1);
assert.equal(selfPrivate[0].actor_id, "p003");
assert.ok(selfSession.snapshot.residents.filter((resident) => resident.actor_id !== "p003").every((resident) => resident.explanation.schema_version === "mcsk-resident-explanation-public-v1"));
assert.ok(selfSession.snapshot.world.resource_ledger.filter((account) => account.account_kind === "actor").every((account) => account.owner_id === "p003"));
assert.ok(fixtures.self.page.records.every((record) => record.schema_version !== "mcsk-evidence-self-v1" || record.owner_actor_id === "p003"));
assert.equal(selfPrivate[0].explanation.relations.schema_version, "mcsk-resident-action-evidence-v10-draft");
assert.equal(selfPrivate[0].explanation.relations.authorization_effect, "none");
assert.equal(selfPrivate[0].explanation.relations.threat.audience_actor_id, "p003");
assert.equal(selfPrivate[0].explanation.relations.threat.public_reputation, null);
assert.equal(selfPrivate[0].explanation.relations.coordination.authorization_effect, "none");
assert.equal(selfPrivate[0].explanation.relations.coordination.input_integrity.read_only_verified, true);
privacyAssertions += 11;

assert.ok(auditSession.snapshot.residents.every((resident) => resident.explanation.schema_version === "mcsk-resident-explanation-audit-v1"));
assert.ok(auditSession.snapshot.residents.every((resident) => resident.explanation.owner_actor_id === resident.actor_id));
assert.ok(fixtures.audit.page.records.some((record) => record.schema_version === "mcsk-evidence-audit-v1"));
assert.ok(fixtures.audit.page.records.every((record) => "tick" in record && "semantic_partition" in record && "source_event_ids" in record));
privacyAssertions += 4;

assert.equal(UI.validateStepReceipt(fixtures.public.receipt, publicSession, fixtures.public.receipt.request_id), fixtures.public.receipt);
assert.equal(fixtures.public.receipt.applied_world_step, publicSession.world_step + 1);
assert.notEqual(fixtures.public.receipt.to_source.state_hash, fixtures.public.receipt.from_source.state_hash);
assert.ok(!("intent" in fixtures.public.receipt));
contractAssertions += 4;

const publicObservation = UI.buildObservationEntry(
  publicSession.snapshot,
  fixtures.public.receipt.session.snapshot,
  fixtures.public.receipt_page.records,
);
assert.equal(publicObservation.world_step, publicSession.world_step + 1);
assert.equal(publicObservation.actors.length, 8);
assert.ok(publicObservation.actors.every((actor) => actor.private_visible === false));
assert.ok(publicObservation.actors.every((actor) => !("body_channels" in actor) && !("private_counts" in actor)));
assert.ok(publicObservation.actor_changes.every((change) => !("body_changes" in change)));
assert.equal(publicObservation.new_evidence_count, fixtures.public.receipt_page.records.length);
assert.equal(
  Object.values(publicObservation.evidence_partition_counts).reduce((total, count) => total + count, 0),
  publicObservation.new_evidence_count,
);
assert.ok(Array.isArray(publicObservation.resource_changes));
assert.doesNotMatch(JSON.stringify(publicObservation), /body_channels|private_counts|body_changes/);
playgroundAssertions += 9;

const selfObservation = UI.buildObservationEntry(null, selfSession.snapshot, []);
const selfActorObservations = selfObservation.actors.filter((actor) => "body_channels" in actor);
assert.equal(selfActorObservations.length, 1);
assert.equal(selfActorObservations[0].actor_id, "p003");
assert.ok(selfObservation.actors.filter((actor) => actor.actor_id !== "p003").every((actor) => !("body_channels" in actor)));
playgroundAssertions += 3;

const auditObservation = UI.buildObservationEntry(null, auditSession.snapshot, []);
assert.equal(auditObservation.actors.filter((actor) => "body_channels" in actor).length, 8);
assert.ok(auditObservation.actors.every((actor) => actor.private_visible === true));
playgroundAssertions += 2;

for (const view of ["public", "self", "audit"]) {
  const detail = fixtures[view].detail;
  assert.equal(UI.validateEvidenceDetail(detail, fixtures[view].session, detail.record.evidence_id), detail);
  evidenceAssertions += 1;
}
assert.ok(!("audit_payload" in fixtures.public.detail.record));
assert.ok(!("self_detail" in fixtures.public.detail.record));
assert.ok("audit_payload" in fixtures.audit.detail.record);
evidenceAssertions += 3;

const publicDetailMarkup = UI.renderMarkup({
  session: publicSession,
  selectedActorId: "p003",
  paused: true,
  busy: false,
  error: null,
  evidenceRecords: fixtures.public.page.records,
  evidenceCursor: fixtures.public.page.next_sequence,
  evidenceHasMore: fixtures.public.page.has_more,
  evidenceDetail: fixtures.public.detail,
  recognizersVisible: true,
  recognizerAliases: false,
});
const auditDetailMarkup = UI.renderMarkup({
  session: auditSession,
  selectedActorId: "p003",
  paused: true,
  busy: false,
  error: null,
  evidenceRecords: fixtures.audit.page.records,
  evidenceCursor: fixtures.audit.page.next_sequence,
  evidenceHasMore: fixtures.audit.page.has_more,
  evidenceDetail: fixtures.audit.detail,
  recognizersVisible: true,
  recognizerAliases: false,
});
assert.match(publicDetailMarkup, /data-evidence-variant="public"/);
assert.doesNotMatch(publicDetailMarkup, /data-evidence-variant="audit"/);
assert.match(auditDetailMarkup, /data-evidence-variant="audit"/);
assert.match(auditDetailMarkup, /scope=/);
assert.match(auditDetailMarkup, /owner=/);
presentationAssertions += 5;

const baseRequest = UI.bootstrapRequest("public");
for (const field of ["schema_version", "view", "actor_scope", "authorization", "source", "approved_pack_refs"]) {
  const changed = clone(baseRequest);
  delete changed[field];
  mustReject(() => UI.validateReadRequest(changed), `missing ${field} must fail`);
  negativeAssertions += 1;
}
const extraRequest = clone(baseRequest);
extraRequest.guessed_goal = "survive";
mustReject(() => UI.validateReadRequest(extraRequest), "extra request fields must fail");
negativeAssertions += 1;
const wrongScope = clone(baseRequest);
wrongScope.actor_scope = "p003";
mustReject(() => UI.validateReadRequest(wrongScope), "wrong scope must fail");
negativeAssertions += 1;
const wrongGrant = clone(baseRequest);
wrongGrant.authorization.authorization_id = "wrong";
const wrongGrantSession = clone(publicSession);
wrongGrantSession.read_request = wrongGrant;
mustReject(() => UI.validateSessionEnvelope(wrongGrantSession, baseRequest), "wrong grant must fail");
negativeAssertions += 1;
const wrongPack = clone(baseRequest);
wrongPack.approved_pack_refs[0].content_sha256 = "0".repeat(64);
mustReject(() => UI.validateReadRequest(wrongPack), "wrong approved pack must fail");
negativeAssertions += 1;

const leakedPublic = clone(publicSession);
leakedPublic.snapshot.residents[0].explanation.body = { actor_id: "p000" };
mustReject(() => UI.validateSessionEnvelope(leakedPublic), "public private field must fail");
negativeAssertions += 1;
const leakedSelf = clone(selfSession);
const selfExplanation = leakedSelf.snapshot.residents.find((resident) => resident.actor_id === "p003").explanation;
leakedSelf.snapshot.residents.find((resident) => resident.actor_id === "p004").explanation = selfExplanation;
mustReject(() => UI.validateSessionEnvelope(leakedSelf), "self actor isolation must fail");
negativeAssertions += 1;
const wrongAuditOwner = clone(auditSession);
wrongAuditOwner.snapshot.residents[0].explanation.owner_actor_id = "p001";
mustReject(() => UI.validateSessionEnvelope(wrongAuditOwner), "audit owner mismatch must fail");
negativeAssertions += 1;
const writableRecognizer = clone(publicSession);
writableRecognizer.snapshot.recognizers[0].write_authority = true;
mustReject(() => UI.validateSessionEnvelope(writableRecognizer), "writable recognizer must fail");
negativeAssertions += 1;
const authorizedReligion = clone(publicSession);
authorizedReligion.snapshot.recognizers.find((recognizer) => recognizer.recognizer_id === "religion").status = "READ_ONLY_AVAILABLE";
mustReject(() => UI.validateSessionEnvelope(authorizedReligion), "authorized religion recognizer must fail");
negativeAssertions += 1;
const leakedActorAccount = clone(publicSession);
leakedActorAccount.snapshot.world.resource_ledger.push(
  clone(auditSession.snapshot.world.resource_ledger.find((account) => account.account_kind === "actor")),
);
mustReject(() => UI.validateSessionEnvelope(leakedActorAccount), "public actor account must fail");
negativeAssertions += 1;
const promotedClaim = clone(publicSession);
promotedClaim.snapshot.world.public_claims.push({
  claim_event_id: "claim:forged",
  claimant_actor_id: "p004",
  world_step: 1,
  statement: "the mine is certainly safe",
  truth_status: "SETTLED_TRUE",
  source_event_ids: [],
});
mustReject(() => UI.validateSessionEnvelope(promotedClaim), "claim truth promotion must fail");
negativeAssertions += 1;
const forgedPublicRecord = clone(fixtures.public.page.records[0]);
forgedPublicRecord.audit_payload = { private: true };
mustReject(() => UI.validateEvidenceRecord(forgedPublicRecord, "public"), "public audit payload must fail");
negativeAssertions += 1;
const stalePage = clone(fixtures.public.page);
stalePage.source.state_hash = "0".repeat(64);
await assert.rejects(() => UI.validateEvidencePage(stalePage, publicSession), UI.ProjectionContractError);
negativeAssertions += 1;
const wrongHashPage = clone(fixtures.public.page);
wrongHashPage.page_hash = "0".repeat(64);
await assert.rejects(() => UI.validateEvidencePage(wrongHashPage, publicSession), UI.ProjectionContractError);
negativeAssertions += 1;

const fingerprintState = {
  session: publicSession,
  selectedActorId: "p003",
  recognizersVisible: true,
  recognizerAliases: false,
};
const beforeFingerprint = UI.viewOnlyFingerprint(fingerprintState);
fingerprintState.selectedActorId = "p005";
fingerprintState.recognizersVisible = false;
fingerprintState.recognizerAliases = true;
fingerprintState.playbackIntervalMs = 8_000;
fingerprintState.playbackBatchSteps = "stop";
fingerprintState.observationLog = [publicObservation];
assert.equal(UI.viewOnlyFingerprint(fingerprintState), beforeFingerprint);
presentationAssertions += 1;

assert.equal(UI.referenceView({ hash: "" }), "public");
assert.equal(UI.referenceView({ hash: "#view=self" }), "self");
assert.equal(UI.referenceView({ hash: "#view=audit" }), "audit");
mustReject(() => UI.referenceView({ hash: "#view=production" }), "unknown view must fail");
routeAssertions += 4;
assert.equal(UI.sessionsUrl(), "/api/resident-live/v2/sessions");
assert.equal(UI.sessionOperationUrl("resident:one", "steps"), "/api/resident-live/v2/sessions/resident%3Aone/steps");
assert.equal(UI.evidenceDetailUrl("resident:one", "event:one"), "/api/resident-live/v2/sessions/resident%3Aone/evidence/event%3Aone");
routeAssertions += 3;

const rootListeners = {};
const rootAttributes = {};
const fakeRoot = {
  innerHTML: "",
  addEventListener(type, listener) {
    rootListeners[type] = listener;
  },
  setAttribute(name, value) {
    rootAttributes[name] = value;
  },
};
const storageValues = new Map();
const fakeStorage = {
  getItem(key) {
    return storageValues.get(key) ?? null;
  },
  setItem(key, value) {
    storageValues.set(key, value);
  },
  removeItem(key) {
    storageValues.delete(key);
  },
};
let timerId = 0;
const timers = new Map();
const fakeTimerApi = {
  setTimeout(callback, delay) {
    timerId += 1;
    timers.set(timerId, { callback, delay });
    return timerId;
  },
  clearTimeout(id) {
    timers.delete(id);
  },
};
let evidenceCall = 0;
const fakeFetch = async (url, options) => {
  const payload = JSON.parse(options.body);
  let responsePayload;
  if (url === UI.sessionsUrl()) {
    responsePayload = publicSession;
  } else if (url.endsWith("/steps")) {
    responsePayload = clone(fixtures.public.receipt);
    responsePayload.request_id = payload.request_id;
  } else if (url.endsWith("/evidence")) {
    responsePayload = evidenceCall === 0 ? fixtures.public.page : fixtures.public.receipt_page;
    evidenceCall += 1;
  } else {
    assert.fail(`unexpected playground route ${url}`);
  }
  return {
    ok: true,
    status: 200,
    async json() {
      return clone(responsePayload);
    },
  };
};
const controller = UI.createBrowserController({
  rootElement: fakeRoot,
  fetchImpl: fakeFetch,
  storage: fakeStorage,
  locationObject: { hash: "#view=public" },
  timerApi: fakeTimerApi,
});
await controller.boot();
assert.equal(
  controller.getState().error,
  null,
  fakeRoot.innerHTML,
);
assert.equal(controller.getState().paused, true);
assert.equal(controller.getState().observationLog.length, 1);
assert.match(fakeRoot.innerHTML, /OWNER ACCEPTANCE PLAYGROUND/);
assert.equal(rootAttributes["aria-busy"], "false");
playgroundAssertions += 5;

function clickAction(action, attributes = {}) {
  const target = {
    closest() {
      return this;
    },
    getAttribute(name) {
      if (name === "data-action") {
        return action;
      }
      return attributes[name] ?? null;
    },
  };
  rootListeners.click({ target });
}

clickAction("set-playback-speed", { "data-speed-ms": "4000" });
clickAction("set-playback-batch", { "data-batch-steps": "3" });
const controllerFingerprint = UI.viewOnlyFingerprint(controller.getState());
clickAction("toggle-play");
assert.equal(controller.getState().paused, false);
assert.equal(controller.getState().playStepsRemaining, 3);
assert.equal(UI.viewOnlyFingerprint(controller.getState()), controllerFingerprint);
assert.equal([...timers.values()].at(-1).delay, 4_000);
playgroundAssertions += 4;

await controller.stepOnce();
const steppedControllerState = controller.getState();
assert.equal(steppedControllerState.session.world_step, publicSession.world_step + 1);
assert.equal(steppedControllerState.playStepsRemaining, 2);
assert.equal(steppedControllerState.observationLog.length, 2);
assert.equal(steppedControllerState.lastObservation.world_step, publicSession.world_step + 1);
assert.ok(steppedControllerState.lastObservation.actors.every((actor) => !("body_channels" in actor)));
assert.equal([...timers.values()].at(-1).delay, 4_000);
controller.stop();
playgroundAssertions += 6;

const total = contractAssertions + privacyAssertions + evidenceAssertions + presentationAssertions + negativeAssertions + routeAssertions + playgroundAssertions;
process.stdout.write(JSON.stringify({
  schema_version: "mcsk-resident-game-dom-harness-v1",
  contract_assertions: contractAssertions,
  privacy_assertions: privacyAssertions,
  evidence_assertions: evidenceAssertions,
  presentation_assertions: presentationAssertions,
  negative_assertions: negativeAssertions,
  route_assertions: routeAssertions,
  playground_assertions: playgroundAssertions,
  total_assertion_groups: total,
}));
