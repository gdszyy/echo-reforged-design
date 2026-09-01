import assert from "node:assert/strict";
import vm from "node:vm";

const chunks = [];
for await (const chunk of process.stdin) {
  chunks.push(chunk);
}
const html = Buffer.concat(chunks).toString("utf8");
const scriptMatch = html.match(/<script>([\s\S]*?)<\/script>/);
assert.ok(scriptMatch, "preview must contain one inline script");
const dataMatch = html.match(/\/\* OWNER_DATA_START \*\/\s*var D=([\s\S]*?);\s*\/\* OWNER_DATA_END \*\//);
assert.ok(dataMatch, "preview must contain embedded trace data");
const trace = JSON.parse(dataMatch[1]);

const elements = new Map();
function element(id) {
  if (!elements.has(id)) {
    elements.set(id, {
      id,
      innerHTML: "",
      textContent: "",
      onclick: null,
      classList: { add() {}, remove() {} },
      getAttribute() { return null; },
      scrollIntoView() {},
    });
  }
  return elements.get(id);
}

let diagnosticButtons = [];
const document = {
  getElementById(id) {
    return element(id);
  },
  querySelectorAll(selector) {
    if (selector !== "[data-diagnostic-id]") {
      return [];
    }
    const markup = element("diagnostics").innerHTML;
    diagnosticButtons = [...markup.matchAll(/data-diagnostic-id="([^"]+)"/g)].map((match) => ({
      onclick: null,
      getAttribute(name) {
        return name === "data-diagnostic-id" ? match[1] : null;
      },
    }));
    return diagnosticButtons;
  },
  addEventListener() {},
};

const sandbox = {
  console,
  document,
  window: {},
  setInterval() { return 1; },
  clearInterval() {},
};
vm.createContext(sandbox);
vm.runInContext(scriptMatch[1], sandbox, { filename: "owner-diagnostics-preview-inline.js" });

const api = sandbox.MCSKOwnerDiagnostics;
assert.ok(api, "diagnostic API must be exposed for deterministic DOM testing");
let selectedAlert = null;
for (let frameIndex = 0; frameIndex < trace.frames.length && !selectedAlert; frameIndex += 1) {
  const alert = (trace.frames[frameIndex][8] || [])[0];
  if (alert) {
    selectedAlert = { frameIndex, alert };
  }
}
assert.ok(selectedAlert, "current trace must contain at least one diagnostic");
const selected = api.selectDiagnostic(selectedAlert.alert.diagnostic_id);
assert.equal(selected.frameIndex, selectedAlert.frameIndex);
assert.equal(selected.actorId, selectedAlert.alert.owner_actor_id);
assert.match(element("diagnostics").innerHTML, /data-diagnostic-id=/);

const button = diagnosticButtons.find(
  (row) => row.getAttribute("data-diagnostic-id") === selectedAlert.alert.diagnostic_id,
);
assert.ok(button && typeof button.onclick === "function", "diagnostic card must be clickable");
button.onclick();
const afterClick = api.getCurrent();
assert.equal(afterClick.frameIndex, selectedAlert.frameIndex);
if (selectedAlert.alert.owner_actor_id) {
  assert.equal(afterClick.actorId, selectedAlert.alert.owner_actor_id);
}

process.stdout.write(JSON.stringify({
  schema_version: trace.schema_version,
  selected_alert: true,
  click_round_trip: true,
  write_controls: (html.match(/POST |fetch\(|XMLHttpRequest/g) || []).length,
}));
