# prototype/mcsk_game_ui/fixed_scene_v2/static/app.js 函数索引

> 确定性生成 | 总行数: 1328 | 定义数: 78 | 语言: javascript
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `clone` | function | `clone(value)` |  |
| `bootstrapRequest` | function | `bootstrapRequest(view)` |  |
| `ProjectionContractError` | class | `class ProjectionContractError` |  |
| `constructor` | method | `constructor(message)` |  |
| `RequestError` | class | `class RequestError` |  |
| `constructor` | method | `constructor(status, code, message)` |  |
| `requireContract` | function | `requireContract(condition, message)` |  |
| `isObject` | function | `isObject(value)` |  |
| `exactObject` | function | `exactObject(value, fields, label)` |  |
| `requireString` | function | `requireString(value, label)` |  |
| `requireInteger` | function | `requireInteger(value, label)` |  |
| `requireSha` | function | `requireSha(value, label)` |  |
| `deepEqual` | function | `deepEqual(left, right)` |  |
| `validateSource` | function | `validateSource(value, label = "source")` |  |
| `validatePackRef` | function | `validatePackRef(value, label)` |  |
| `validateReadRequest` | function | `validateReadRequest(value, expectedView = null)` |  |
| `containsForbiddenKey` | function | `containsForbiddenKey(value, forbidden = PRIVATE_KEY_NAMES)` |  |
| `validateAction` | function | `validateAction(value, label)` |  |
| `validateExplanation` | function | `validateExplanation(value, snapshotView, actorId, actorScope)` |  |
| `validateSnapshot` | function | `validateSnapshot(value, expectedRequest = null)` |  |
| `validateSessionEnvelope` | function | `validateSessionEnvelope(value, expectedRequest = null)` |  |
| `validateStepReceipt` | function | `validateStepReceipt(value, priorSession, requestId)` |  |
| `validateEvidenceRecord` | function | `validateEvidenceRecord(value, view)` |  |
| `validateEvidencePage` | function | `async validateEvidencePage(value, session)` |  |
| `validateEvidenceDetail` | function | `validateEvidenceDetail(value, session, evidenceId)` |  |
| `canonicalStringify` | function | `canonicalStringify(value)` |  |
| `sha256Hex` | function | `async sha256Hex(text)` |  |
| `escapeHtml` | function | `escapeHtml(value)` |  |
| `String` | method | `String(value)` |  |
| `shortHash` | function | `shortHash(value)` |  |
| `actionLabel` | function | `actionLabel(action)` |  |
| `actorInitial` | function | `actorInitial(resident)` |  |
| `selectedResident` | function | `selectedResident(state)` |  |
| `renderActorToken` | function | `renderActorToken(resident, selected)` |  |
| `renderMap` | function | `renderMap(snapshot, selectedActorId)` |  |
| `evidenceButtons` | function | `evidenceButtons(refs)` |  |
| `renderBody` | function | `renderBody(body)` |  |
| `compactList` | function | `compactList(values, formatter, emptyText)` |  |
| `renderPrivateSections` | function | `renderPrivateSections(explanation)` |  |
| `renderInspector` | function | `renderInspector(state)` |  |
| `renderLedger` | function | `renderLedger(snapshot)` |  |
| `renderRecognizers` | function | `renderRecognizers(state)` |  |
| `residentObservation` | function | `residentObservation(resident)` |  |
| `resourceObservation` | function | `resourceObservation(snapshot)` |  |
| `evidencePartitionCounts` | function | `evidencePartitionCounts(records)` |  |
| `buildObservationEntry` | function | `buildObservationEntry(priorSnapshot, nextSnapshot, newEvidenceRecords = [])` |  |
| `signedNumber` | function | `signedNumber(value)` |  |
| `renderPlaybackOptions` | function | `renderPlaybackOptions(state)` |  |
| `renderObservationInsight` | function | `renderObservationInsight(state)` |  |
| `renderTimeline` | function | `renderTimeline(state)` |  |
| `renderDetail` | function | `renderDetail(state)` |  |
| `renderMarkup` | function | `renderMarkup(state)` |  |
| `renderError` | function | `renderError(error)` |  |
| `sessionsUrl` | function | `sessionsUrl()` |  |
| `sessionOperationUrl` | function | `sessionOperationUrl(sessionId, operation)` |  |
| `evidenceDetailUrl` | function | `evidenceDetailUrl(sessionId, evidenceId)` |  |
| `postJson` | function | `async postJson(fetchImpl, url, payload, signal)` |  |
| `referenceView` | function | `referenceView(locationObject = globalScope.location)` |  |
| `storageKey` | function | `storageKey(view)` |  |
| `readStoredSession` | function | `readStoredSession(storage, view)` |  |
| `writeStoredSession` | function | `writeStoredSession(storage, session)` |  |
| `randomRequestId` | function | `randomRequestId(prefix)` |  |
| `viewOnlyFingerprint` | function | `viewOnlyFingerprint(state)` |  |
| `render` | function | `render()` |  |
| `clearWork` | function | `clearWork()` |  |
| `commitSession` | function | `commitSession(session, { resetEvidence = false } = {})` |  |
| `resetObservationBaseline` | function | `resetObservationBaseline()` |  |
| `createSession` | function | `async createSession()` |  |
| `resumeSession` | function | `async resumeSession(reference)` |  |
| `boot` | function | `async boot()` |  |
| `loadEvidence` | function | `async loadEvidence(reset = false)` |  |
| `stepOnce` | function | `async stepOnce()` |  |
| `openEvidence` | function | `async openEvidence(evidenceId)` |  |
| `schedule` | function | `schedule()` |  |
| `handleClick` | function | `async handleClick(event)` |  |
| `getState` | method | `getState()` |  |
| `stop` | method | `stop()` |  |
| `bootstrapBrowser` | function | `bootstrapBrowser()` |  |

## 文件级节点（@section）

| 节点标记 | 说明 |
|---|---|
| `@section:frozen_local_reference_bootstrap` |  |
| `@section:strict_contract_validation` |  |
| `@section:presentation_helpers` |  |
| `@section:source_bound_transport` |  |
| `@section:browser_controller` |  |
| `@section:browser_bootstrap` |  |
