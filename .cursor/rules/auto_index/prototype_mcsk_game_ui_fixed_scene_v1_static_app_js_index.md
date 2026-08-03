# prototype/mcsk_game_ui/fixed_scene_v1/static/app.js 函数索引

> 确定性生成 | 总行数: 3748 | 定义数: 159 | 语言: javascript
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 1 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `ProjectionContractError` | class | `class ProjectionContractError` |  |
| `constructor` | method | `constructor(message, code = "projection_contract_error")` |  |
| `contract` | function | `contract(condition, message, code)` |  |
| `isRecord` | function | `isRecord(value)` |  |
| `requireRecord` | function | `requireRecord(value, label)` |  |
| `requireExactKeys` | function | `requireExactKeys(value, expectedKeys, label)` |  |
| `requireString` | function | `requireString(value, label)` |  |
| `requireNullableString` | function | `requireNullableString(value, label)` |  |
| `requireBoolean` | function | `requireBoolean(value, label)` |  |
| `requireNullableBoolean` | function | `requireNullableBoolean(value, label)` |  |
| `requireNonNegativeInteger` | function | `requireNonNegativeInteger(value, label)` |  |
| `requirePositiveInteger` | function | `requirePositiveInteger(value, label)` |  |
| `requireStringArray` | function | `requireStringArray(value, label)` |  |
| `cloneJson` | function | `cloneJson(value)` |  |
| `stableJson` | function | `stableJson(value)` |  |
| `jsonEqual` | function | `jsonEqual(left, right)` |  |
| `validateExit` | function | `validateExit(exit, label)` |  |
| `validateBody` | function | `validateBody(body, label)` |  |
| `validateCurrentAction` | function | `validateCurrentAction(action, label)` |  |
| `validatePendingMove` | function | `validatePendingMove(value, label)` |  |
| `validateScene` | function | `validateScene(scene, label = "scene")` |  |
| `validateActor` | function | `validateActor(actor, label = "actor")` |  |
| `validateObjectRecord` | function | `validateObjectRecord(objectRecord, label = "object")` |  |
| `validateExpression` | function | `validateExpression(expression, label = "public_expression")` |  |
| `validateEntity` | function | `validateEntity(entityType, value, label)` |  |
| `collectionFromRecords` | function | `collectionFromRecords(records, idField, label)` |  |
| `validateSnapshot` | function | `validateSnapshot(snapshot)` |  |
| `requireSessionId` | function | `requireSessionId(value, label = "session_id")` |  |
| `validateLiveIntent` | function | `validateLiveIntent(intent, label = "intent")` |  |
| `liveIntentKey` | function | `liveIntentKey(intent)` |  |
| `expectedLiveIntents` | function | `expectedLiveIntents(snapshot, playerActorId)` |  |
| `validateLiveSessionEnvelope` | function | `validateLiveSessionEnvelope(rawEnvelope, label = "live_session")` |  |
| `validateLiveSessionReference` | function | `validateLiveSessionReference(rawReference)` |  |
| `authoritativeFromSnapshot` | function | `authoritativeFromSnapshot(snapshot)` |  |
| `setOf` | function | `setOf(values)` |  |
| `sameSet` | function | `sameSet(left, right)` |  |
| `validateAuthoritativeProjection` | function | `validateAuthoritativeProjection(authoritative)` |  |
| `createClientState` | function | `createClientState(snapshot, options = {})` |  |
| `validateChange` | function | `validateChange(change, label)` |  |
| `validateEvent` | function | `validateEvent(event, label)` |  |
| `validateEventsPage` | function | `validateEventsPage(state, page)` |  |
| `collectionForEntity` | function | `collectionForEntity(authoritative, entityType)` |  |
| `applyChange` | function | `applyChange(authoritative, change, label)` |  |
| `planEventsPage` | function | `planEventsPage(state, rawPage)` |  |
| `applyEventsPage` | function | `applyEventsPage(state, page)` |  |
| `authoritativeFingerprint` | function | `authoritativeFingerprint(state)` |  |
| `settledProjectionFingerprint` | function | `settledProjectionFingerprint(authoritative)` |  |
| `createLiveRuntime` | function | `createLiveRuntime(envelope, options = {})` |  |
| `attachLiveRuntime` | function | `attachLiveRuntime(clientState, envelope, options = {})` |  |
| `withPendingLiveIntent` | function | `withPendingLiveIntent(state, intent)` |  |
| `withLocalLivePause` | function | `withLocalLivePause(state, paused)` |  |
| `planLiveStepReceipt` | function | `planLiveStepReceipt(state, rawReceipt, request)` |  |
| `withSelectedScene` | function | `withSelectedScene(state, sceneId)` |  |
| `withSelectedEntity` | function | `withSelectedEntity(state, entityType, entityId)` |  |
| `withPlaying` | function | `withPlaying(state, playing)` |  |
| `withRate` | function | `withRate(state, rate)` |  |
| `withCamera` | function | `withCamera(state, camera)` |  |
| `withViewMode` | function | `withViewMode(state, viewMode)` |  |
| `snapshotRequestUrl` | function | `snapshotRequestUrl(step = DEFAULT_START_STEP)` |  |
| `eventsRequestUrl` | function | `eventsRequestUrl(afterSequence, limit = DEFAULT_PAGE_LIMIT)` |  |
| `liveSessionsRequestUrl` | function | `liveSessionsRequestUrl()` |  |
| `liveSessionRequestUrl` | function | `liveSessionRequestUrl(sessionId)` |  |
| `liveStepRequestUrl` | function | `liveStepRequestUrl(sessionId)` |  |
| `liveSnapshotRequestUrl` | function | `liveSnapshotRequestUrl(sessionId, step = DEFAULT_START_STEP)` |  |
| `readLiveSessionReference` | function | `readLiveSessionReference(storageLike)` |  |
| `writeLiveSessionReference` | function | `writeLiveSessionReference(storageLike, sessionId)` |  |
| `clearLiveSessionReference` | function | `clearLiveSessionReference(storageLike)` |  |
| `escapeHtml` | function | `escapeHtml(value)` |  |
| `String` | method | `String(value)` |  |
| `labelForActor` | function | `labelForActor(authoritative, actorId)` |  |
| `actionLabel` | function | `actionLabel(action)` |  |
| `bodyLabel` | function | `bodyLabel(body)` |  |
| `renderMovement` | function | `renderMovement(actor, authoritative)` |  |
| `renderActorCard` | function | `renderActorCard(actor, authoritative)` |  |
| `renderObjectCard` | function | `renderObjectCard(objectRecord, authoritative)` |  |
| `renderExpression` | function | `renderExpression(expression, authoritative)` |  |
| `renderEventCard` | function | `renderEventCard(event, latest)` |  |
| `renderExit` | function | `renderExit(exit, authoritative)` |  |
| `renderTechnicalMarkup` | function | `renderTechnicalMarkup(state)` |  |
| `scenePresentation` | function | `scenePresentation(scene, index, total)` |  |
| `friendlySceneName` | function | `friendlySceneName(authoritative, sceneId)` |  |
| `actorPresentation` | function | `actorPresentation(actor)` |  |
| `friendlyActorName` | function | `friendlyActorName(authoritative, actorId)` |  |
| `objectPresentation` | function | `objectPresentation(objectRecord)` |  |
| `friendlyObjectName` | function | `friendlyObjectName(authoritative, objectId)` |  |
| `expressionDisplayText` | function | `expressionDisplayText(expression)` |  |
| `graphPresentation` | function | `graphPresentation(authoritative)` |  |
| `renderRoadNetwork` | function | `renderRoadNetwork(authoritative, positions)` |  |
| `actorInitial` | function | `actorInitial(actor)` |  |
| `latestExpressionForScene` | function | `latestExpressionForScene(authoritative, sceneId, actorId = null)` |  |
| `expressionForEvent` | function | `expressionForEvent(authoritative, eventId)` |  |
| `storyExpressionTitle` | function | `storyExpressionTitle(authoritative, expression)` |  |
| `objectsForActor` | function | `objectsForActor(authoritative, actorId)` |  |
| `representativeStoryEvent` | function | `representativeStoryEvent(events)` |  |
| `storyReasonText` | function | `storyReasonText(reason)` |  |
| `storyBeatForEvent` | function | `storyBeatForEvent(authoritative, event)` |  |
| `storyBeats` | function | `storyBeats(authoritative)` |  |
| `worldActionLabel` | function | `worldActionLabel(actor, authoritative)` |  |
| `renderMapObject` | function | `renderMapObject(objectRecord, className)` |  |
| `renderContainedItems` | function | `renderContainedItems(authoritative, containerObjectId)` |  |
| `renderWorldActor` | function | `renderWorldActor(actor, authoritative, sceneId)` |  |
| `renderWorldScene` | function | `renderWorldScene(scene, index, state, position)` |  |
| `entityInspectButton` | function | `entityInspectButton(type, id, label, meta = "")` |  |
| `renderSceneInspector` | function | `renderSceneInspector(scene, authoritative)` |  |
| `renderActorInspector` | function | `renderActorInspector(actor, authoritative)` |  |
| `renderObjectInspector` | function | `renderObjectInspector(objectRecord, authoritative)` |  |
| `booleanLabel` | function | `booleanLabel(value)` |  |
| `selectedInspectorEntity` | function | `selectedInspectorEntity(state)` |  |
| `renderWorldInspector` | function | `renderWorldInspector(state)` |  |
| `renderJudgmentPanel` | function | `renderJudgmentPanel(authoritative)` |  |
| `renderViewSwitcher` | function | `renderViewSwitcher(state)` |  |
| `runtimeStatusLabel` | function | `runtimeStatusLabel(state)` |  |
| `renderRuntimeModeSwitcher` | function | `renderRuntimeModeSwitcher(state)` |  |
| `renderRuntimeNotice` | function | `renderRuntimeNotice(state)` |  |
| `renderLiveCommandPanel` | function | `renderLiveCommandPanel(state)` |  |
| `renderExperienceControls` | function | `renderExperienceControls(state)` |  |
| `renderStoryTimeline` | function | `renderStoryTimeline(authoritative)` |  |
| `renderMarkup` | function | `renderMarkup(state)` |  |
| `renderInto` | function | `renderInto(rootElement, state)` |  |
| `requestJson` | function | `async requestJson(fetchImpl, url, method, requestPayload, signal)` |  |
| `readJson` | function | `readJson(fetchImpl, url, signal)` |  |
| `writeJson` | function | `writeJson(fetchImpl, url, payload, signal)` |  |
| `hashOptions` | function | `hashOptions(locationLike)` |  |
| `delay` | function | `delay(milliseconds, timerApi)` |  |
| `createBrowserController` | function | `createBrowserController(options)` | ⚠️ 巨型函数，见 @section 导航 |
| `currentState` | function | `currentState()` |  |
| `render` | function | `render()` |  |
| `clearNetworkWork` | function | `clearNetworkWork()` |  |
| `fail` | function | `fail(error)` |  |
| `waitForPlayback` | function | `async waitForPlayback(localGeneration)` |  |
| `playPlan` | function | `async playPlan(plan, localGeneration)` |  |
| `scheduleLegacyPoll` | function | `scheduleLegacyPoll(localGeneration, delayMs)` |  |
| `pumpLegacy` | function | `async pumpLegacy(localGeneration = generation)` |  |
| `bootLegacyReplay` | function | `async bootLegacyReplay()` |  |
| `reducedMotionPreference` | function | `reducedMotionPreference()` |  |
| `clientOptionsFromCurrent` | function | `clientOptionsFromCurrent()` |  |
| `stateFromLiveEnvelope` | function | `stateFromLiveEnvelope(envelope, runtimeOptions = {})` |  |
| `scheduleLiveStep` | function | `scheduleLiveStep(localGeneration, delayMs = null)` |  |
| `remainingLiveCadenceMs` | function | `remainingLiveCadenceMs(startedAtMs)` |  |
| `completeLiveBoot` | function | `completeLiveBoot(envelope, localGeneration, notice = null)` |  |
| `createLiveSession` | function | `async createLiveSession(localGeneration, notice = null)` |  |
| `startNewLiveSession` | function | `async startNewLiveSession(notice)` |  |
| `bootLive` | function | `async bootLive()` |  |
| `resyncLive` | function | `async resyncLive(localGeneration, notice)` |  |
| `submitLiveStep` | function | `async submitLiveStep(localGeneration = generation)` |  |
| `scheduleSessionReplay` | function | `scheduleSessionReplay(localGeneration, delayMs)` |  |
| `clipReplayPageToAnchor` | function | `clipReplayPageToAnchor(rawPage)` |  |
| `verifyReplayAnchor` | function | `verifyReplayAnchor()` |  |
| `pumpSessionReplay` | function | `async pumpSessionReplay(localGeneration = generation)` |  |
| `startSessionReplay` | function | `async startSessionReplay()` |  |
| `returnToLive` | function | `async returnToLive()` |  |
| `boot` | function | `boot()` |  |
| `updateHash` | function | `updateHash(sceneId)` |  |
| `handleClick` | function | `handleClick(event)` |  |
| `handleChange` | function | `handleChange(event)` |  |
| `replay` | method | `replay()` |  |
| `pump` | method | `pump()` |  |
| `stop` | method | `stop()` |  |
| `bootstrapBrowser` | function | `bootstrapBrowser()` |  |

## 文件级节点（@section）

| 节点标记 | 说明 |
|---|---|
| `@section:contract_constants_and_scalar_guards` |  |
| `@section:frozen_record_validation` |  |
| `@section:live_session_contract_and_validation` |  |
| `@section:authoritative_projection_and_consistency` |  |
| `@section:events_page_transactional_application` |  |
| `@section:presentation_only_transitions` |  |
| `@section:live_session_urls_and_storage` |  |
| `@section:safe_fixed_scene_markup` |  |
| `@section:world_presentation_manifest_and_graph` |  |
| `@section:semantic_mine_world_markup` |  |
| `@section:same_origin_json_transport` |  |
| `@section:live_and_replay_browser_controller` |  |
| `@section:browser_bootstrap` |  |
