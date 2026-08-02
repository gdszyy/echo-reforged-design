import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const testDirectory = path.dirname(fileURLToPath(import.meta.url));
const appPath = path.resolve(testDirectory, "..", "static", "app.js");
const source = fs.readFileSync(appPath, "utf8");
const exportsTarget = { exportOnly: true };
const context = vm.createContext({
  __MCSK_EVIDENCE_DOM_HARNESS__: exportsTarget,
});
vm.runInContext(source, context, { filename: appPath });

const { createEvidenceLoadCoordinator, evidenceSnapshotKey } = exportsTarget;
assert.equal(typeof createEvidenceLoadCoordinator, "function");
assert.equal(typeof evidenceSnapshotKey, "function");

class FakeAbortController {
  constructor() {
    this.aborted = false;
    this.signal = { marker: Symbol("signal") };
  }

  abort() {
    this.aborted = true;
  }
}

const dom = {
  label: "全局事实",
  summary: "audit-private-summary",
  output: "audit-private-output",
};
const clearReceipts = [];
const coordinator = createEvidenceLoadCoordinator({
  controllerFactory: () => new FakeAbortController(),
  clearContent: (message) => {
    clearReceipts.push({
      labelAtClear: dom.label,
      previousSummary: dom.summary,
      previousOutput: dom.output,
      message,
    });
    dom.summary = "";
    dom.output = "";
  },
});

const auditSnapshot = {
  eventId: "e000000294:3d7426210c1676da",
  runId: "E15",
  viewerMode: "audit",
  subjectId: null,
  knowledgeAnchorEventId: null,
};
const auditToken = coordinator.begin(auditSnapshot, "loading audit");
dom.summary = "resident04 private preparation";
dom.output = "resident04 private candidates";

// The UI listener calls invalidate before it updates the privacy label.
coordinator.invalidate("viewer changed");
assert.equal(dom.summary, "");
assert.equal(dom.output, "");
assert.equal(clearReceipts.at(-1).labelAtClear, "全局事实");
dom.label = "人物当时所知 / resident01";
assert.equal(dom.summary.includes("resident04"), false);
assert.equal(dom.output.includes("resident04"), false);
assert.equal(auditToken.controller.aborted, true);
assert.equal(coordinator.canCommit(auditToken, auditSnapshot), false);

const subjectOne = {
  ...auditSnapshot,
  viewerMode: "subject",
  subjectId: "p000",
  knowledgeAnchorEventId: "e000000142:aaaaaaaaaaaaaaaa",
};
const subjectOneToken = coordinator.begin(subjectOne, "loading subject one");
dom.summary = "p000-private";
dom.output = "p000-private-trace";

const subjectTwo = {
  ...subjectOne,
  subjectId: "p007",
};
const subjectTwoToken = coordinator.begin(subjectTwo, "loading subject two");
assert.equal(subjectOneToken.controller.aborted, true);
assert.equal(coordinator.canCommit(subjectOneToken, subjectOne), false);
assert.equal(coordinator.canCommit(subjectTwoToken, subjectTwo), true);
assert.equal(coordinator.canCommit(subjectTwoToken, subjectOne), false);

// Every captured identity dimension participates in the stale-response guard.
for (const mutation of [
  { eventId: "e000000295:bbbbbbbbbbbbbbbb" },
  { runId: "E14" },
  { viewerMode: "audit" },
  { subjectId: "p003" },
  { knowledgeAnchorEventId: "e000000143:cccccccccccccccc" },
]) {
  assert.notEqual(
    evidenceSnapshotKey(subjectTwo),
    evidenceSnapshotKey({ ...subjectTwo, ...mutation }),
  );
}

coordinator.invalidate("dialog closed");
assert.equal(subjectTwoToken.controller.aborted, true);
assert.equal(coordinator.canCommit(subjectTwoToken, subjectTwo), false);
